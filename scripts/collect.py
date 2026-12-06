#!/usr/bin/env python3
"""Incremental public-source collection; editorial changes always stay in review."""
import argparse, copy, hashlib, json, re, time, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import xml.etree.ElementTree as ET
from quality import ROOT, FIELDS, stamp, digest

UTC=timezone.utc
BEIJING=timezone(timedelta(hours=8))

def now(): return datetime.now(UTC).isoformat()
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def canonical(url):
    p=urlsplit(url)
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path,urlencode(sorted((k,v) for k,v in parse_qsl(p.query) if not k.startswith('utm_'))),''))

class Transport:
    def __init__(self, cache, timeout=15): self.cache=cache; self.timeout=timeout; self.cache.mkdir(parents=True,exist_ok=True)
    def get(self,url):
        if urlsplit(url).scheme!='https': raise ValueError('HTTPS only')
        file=self.cache/(hashlib.sha256(url.encode()).hexdigest()+'.json')
        cached=json.loads(file.read_text()) if file.exists() else {}
        headers={'User-Agent':'JensenTimelineQuality/1.0 (+https://github.com/bearberni/jensen-huang-timeline)','Accept':'application/json, application/rss+xml, text/html;q=0.8'}
        for name,key in [('If-None-Match','etag'),('If-Modified-Since','last_modified')]:
            if cached.get(key): headers[name]=cached[key]
        for attempt in range(3):
            try:
                with urlopen(Request(url,headers=headers),timeout=self.timeout) as r:
                    raw=r.read(8_000_001)
                    if len(raw)>8_000_000: raise ValueError('response exceeds 8MB')
                    item={'url':url,'final_url':r.url,'status':r.status,'captured_at':now(),'body':raw.decode('utf-8'),'sha256':hashlib.sha256(raw).hexdigest(),'etag':r.headers.get('ETag'),'last_modified':r.headers.get('Last-Modified')}
                    write(file,item); return item
            except HTTPError as e:
                if e.code==304 and cached:
                    # 304 is a successful check, NOT a fresh metric capture.
                    return dict(cached,not_modified=True)
                if e.code not in (429,500,502,503,504) or attempt==2: raise
            except (TimeoutError,OSError):
                if attempt==2: raise
            time.sleep(0.5*(2**attempt))

def extract_x(record,response):
    obj=json.loads(response['body'])
    for key in record['source']['object_path'].split('.')[1:]: obj=obj.get(key,{})
    if str(obj.get('id_str'))!=record['id']: raise ValueError('object ID mismatch')
    if obj.get('user',{}).get('screen_name','').lower()!=record['handle'].lstrip('@').lower(): raise ValueError('author mismatch')
    if stamp(obj['created_at'])!=stamp(record['posted_at']): raise ValueError('publication time mismatch')
    if stamp(response['captured_at'])<stamp(record['captured_at']): raise ValueError('response older than published snapshot')
    if stamp(response['captured_at'])<stamp(obj['created_at']): raise ValueError('capture predates post')
    metrics={}
    for key in record['metrics']:
        field=FIELDS.get(key) # Never substitute video.viewCount for post impressions.
        value=obj.get(field) if field else None
        if value is not None and (type(value)!=int or value<0): raise ValueError('invalid metric '+key)
        metrics[key]={'value':value,'raw_value':value,'unit':'count','field':field if value is not None else None,'status':'verified_primary_snapshot' if value is not None else 'not_returned'}
    return obj,metrics

def metric_risks(old,new):
    reasons=[]
    for key,prev in old.items():
        a=prev['value']; b=new[key]['value']
        if a is not None and b is None: reasons.append(key+': previously available field missing')
        elif a is not None and b is not None:
            if b<a: reasons.append(key+': decrease requires review')
            elif b>max(a*3,a+10000): reasons.append(key+': unusual increase requires review')
    return reasons

class Text(HTMLParser):
    def __init__(self,html):
        super().__init__(); self.skip=0; self.parts=[]; self.feed(html)
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','footer','header'): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','header'): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)
    def value(self): return re.sub(r'\s+',' ',' '.join(self.parts)).strip()

class Collector:
    def __init__(self,root=ROOT,output=None,transport=None):
        self.root=Path(root); self.output=output or self.root/'reports'; self.output.mkdir(parents=True,exist_ok=True)
        self.transport=transport or Transport(self.root/'.cache/http')
        self.report={'started_at':now(),'updated':[],'warnings':[],'candidates':[],'checks':[]}
        self.state_path=self.root/'data/automation/state.json'
        self.state=json.loads(self.state_path.read_text()) if self.state_path.exists() else {'sources':{}}
        self.new_state=copy.deepcopy(self.state)
    def warning(self,source,message): self.report['warnings'].append({'source':source,'message':message})
    def candidate(self,kind,url,payload):
        item={'kind':kind,'url':url,'payload':payload,'status':'needs_human_review'}
        # Dedupe the substantive change, not a new fetch timestamp or RSS envelope.
        stable={k:v for k,v in payload.items() if k not in ('captured_at','response_sha256','response','feed','required_review')}
        item['id']=digest({'kind':kind,'url':canonical(url),'payload':stable})
        item['discovered_at']=now(); self.report['candidates'].append(item)
    def fetch_many(self,urls):
        def one(url):
            try: return url,self.transport.get(url),None
            except Exception as e: return url,None,f'{type(e).__name__}: {e}'
        results={}
        with ThreadPoolExecutor(max_workers=4) as pool:
            for url,res,error in pool.map(one,sorted(set(urls))):
                if error: self.warning(url,error)
                else: results[url]=res
                self.report['checks'].append({'url':url,'ok':res is not None,'captured_at':res.get('captured_at') if res else None})
        return results
    def raw(self,response):
        path='data/automation/raw/'+response['sha256']+'.json'
        file=self.root/path; file.parent.mkdir(parents=True,exist_ok=True)
        if not file.exists(): file.write_text(response['body'],encoding='utf-8')
        return path
    def social(self):
        sf=self.root/'data/social-engagement.json'; pf=self.root/'data/social-primary.json'; hf=self.root/'data/social-hn.json'
        social=json.loads(sf.read_text()); primary=json.loads(pf.read_text()); hn=json.loads(hf.read_text())
        before={p.name:json.loads(p.read_text()) for p in (sf,pf,hf)}
        posts={p['id']:p for p in primary['posts']}
        urls=[p['source']['url'] for p in social['primary_records']]+[p['metric_source'] for p in hn['verified_index']]
        responses=self.fetch_many(urls)
        for p in social['primary_records']:
            response=responses.get(p['source']['url'])
            if not response or response.get('not_modified'): continue
            try:
                obj,metrics=extract_x(p,response)
                card=posts.get(p['id'])
                # Existing excerpt must still be supported by the returned object text.
                if card:
                    clean=lambda s: re.sub(r'\s+',' ',unescape(s)).strip().strip('…').rstrip('.')
                    if clean(card['quote']) not in clean(obj.get('text','')): raise ValueError('original excerpt changed or truncated; editorial review required')
                risks=metric_risks(p['metrics'],metrics)
                if risks:
                    self.candidate('metric_anomaly',p['url'],{'record':p['key'],'reasons':risks,'old':p['metrics'],'new':metrics,'response':obj,'source':p['source']['url'],'captured_at':response['captured_at'],'response_sha256':response['sha256']}); continue
                if metrics==p['metrics']: continue
                old=copy.deepcopy(p)
                p['metrics']=metrics; p['captured_at']=response['captured_at']; p['captured_at_beijing']=stamp(response['captured_at']).astimezone(BEIJING).isoformat()
                p['source']['response_sha256']=response['sha256']; p['source']['raw_file']=self.raw(response)
                if card:
                    card['captured_at']=p['captured_at']; card['captured_at_beijing']=p['captured_at_beijing']; card['source'].update({k:p['source'][k] for k in ('response_sha256','raw_file')})
                    discussion='discussions' if metrics['discussions']['value'] is not None else 'replies'
                    for a,b in {'likes':'likes','conversation_count':discussion,'reposts':'reposts','views':'views'}.items():
                        card['metrics'][a]=metrics[b]['value']; card['metric_fields'][a]=metrics[b]['field']
                self.report['updated'].append({'platform':'X','id':p['id'],'old_captured_at':old['captured_at'],'captured_at':p['captured_at']})
            except Exception as e:
                self.warning(p['url'],str(e)); self.candidate('object_review',p['url'],{'reason':str(e),'source':p['source']['url'],'response_sha256':response['sha256']})
        for p in hn['verified_index']:
            response=responses.get(p['metric_source'])
            if not response or response.get('not_modified'): continue
            try:
                obj=json.loads(response['body'])
                if obj.get('id')!=p['id'] or obj.get('type')!='story' or obj.get('deleted') or obj.get('dead'): raise ValueError('HN object missing, deleted or mismatched')
                if obj.get('title')!=p['title']: raise ValueError('HN title changed')
                if datetime.fromtimestamp(obj['time'],UTC)!=stamp(p['created_at_utc']): raise ValueError('HN publication time changed')
                if stamp(response['captured_at'])<stamp(p['captured_at_utc']): raise ValueError('HN stale response')
                vals={'score':obj.get('score'),'comment_count':obj.get('descendants')}
                if any(type(v)!=int or v<0 for v in vals.values()): raise ValueError('HN metric missing')
                if any(v<p[k] or v>max(p[k]*3,p[k]+10000) for k,v in vals.items()):
                    self.candidate('hn_metric_anomaly',p['discussion_url'],{'old':{k:p[k] for k in vals},'new':vals,'response':obj,'captured_at':response['captured_at']}); continue
                if all(p[k]==v for k,v in vals.items()): continue
                updates=dict(vals,captured_at_utc=response['captured_at'],raw_file=self.raw(response),response_sha256=response['sha256'])
                p.update(updates)
                for selected in hn['selected_threads']:
                    if selected['id']==p['id']: selected.update(updates)
                self.report['updated'].append({'platform':'HN','id':p['id'],'captured_at':response['captured_at']})
            except Exception as e:
                self.warning(p['discussion_url'],str(e)); self.candidate('hn_object_review',p['discussion_url'],{'reason':str(e),'response_sha256':response['sha256']})
        if social!=before[sf.name]:
            times=sorted(stamp(p['captured_at']) for p in social['primary_records'])
            label=times[0].astimezone(BEIJING).strftime('%m/%d %H:%M')+'—'+times[-1].astimezone(BEIJING).strftime('%m/%d %H:%M')+' 北京时间'
            social['primary_window']={'start':times[0].isoformat(),'end':times[-1].isoformat(),'label':label}
        for file,updated in [(sf,social),(pf,primary),(hf,hn)]:
            if updated!=before[file.name]:
                historical=self.root/'data/automation/snapshots'/f'{file.stem}-{digest(before[file.name])}.json'
                if not historical.exists(): write(historical,before[file.name])
                write(file,updated)
    def discover(self):
        from primary_discovery import discover_primary
        config=json.loads((self.root/'data/automation/sources.json').read_text())
        discover_primary(self,config,now,digest)
        for source in config['feeds']:
            url=source['url']
            response=self.fetch_many([url]).get(url)
            if not response: continue
            previous=self.state['sources'].get(url,{})
            seen=set(previous.get('seen',[]))
            try:
                items=[]
                if source['format']=='federal_register':
                    d=json.loads(response['body'])
                    for x in d.get('results',[]): items.append({'title':x['title'],'url':x['html_url'],'published_at':x['publication_date'],'excerpt':x.get('abstract') or ''})
                else:
                    root=ET.fromstring(response['body'])
                    for entry in root.findall('.//item'):
                        items.append({'title':entry.findtext('title') or '', 'url':entry.findtext('link') or '', 'published_at':entry.findtext('pubDate'), 'excerpt':Text(entry.findtext('description') or '').value()[:3000]})
                # Keep a 7-day overlap, but never advance a failed source's watermark.
                cutoff=stamp(previous['last_success'])-timedelta(days=7) if previous.get('last_success') else datetime.now(UTC)-timedelta(days=14)
                for item in items:
                    text=item['title']+' '+item['excerpt']
                    if not any(re.search(term,text,re.I) for term in source['keywords']): continue
                    item['url']=canonical(item['url'])
                    if urlsplit(item['url']).scheme not in ('https','http'): continue
                    key=digest({k:item[k] for k in ('url','title','excerpt')})
                    if key in seen: continue
                    try:
                        date=parsedate_to_datetime(item['published_at']) if ',' in (item['published_at'] or '') else datetime.fromisoformat(item['published_at']).replace(tzinfo=UTC)
                        if date<cutoff: continue
                    except (TypeError,ValueError): pass # Unknown dates stay review-only.
                    item.update({'feed':url,'discovery_only':True,'source_kind':source['kind'],'response_sha256':response['sha256'],'required_review':['打开原始文件或原报道','逐条对应陈述与证据','判定等级与限定','同步摘要、关系及时间线']})
                    self.candidate('new_source',item['url'],item); seen.add(key)
                self.new_state['sources'][url]={'last_success':now(),'seen':sorted(seen)}
            except Exception as e: self.warning(url,'feed parse: '+str(e))
        # Read only a bounded watchlist of core original sources; never re-audit the whole archive daily.
        for url in config['watch_urls']:
            response=self.fetch_many([url]).get(url)
            if not response: continue
            text=Text(response['body']).value(); sha=hashlib.sha256(text.encode()).hexdigest()
            old=self.state['sources'].get(url,{})
            if len(text)<100 or any(x in text.lower() for x in ('verify you are human','access denied','just a moment...')):
                self.warning(url,'unreadable or challenge response; no evidence verification'); continue
            if old.get('text_sha256') and old['text_sha256']!=sha:
                self.candidate('source_changed',url,{'previous_sha256':old['text_sha256'],'text_sha256':sha,'excerpt':text[:5000],'captured_at':response['captured_at'],'note':'正文差异只是审计线索；导航/版式变化也可能触发。'})
            self.new_state['sources'][url]={'text_sha256':sha,'last_success':now()}
    def finish(self):
        self.report['finished_at']=now(); self.report['successful_checks']=sum(x['ok'] for x in self.report['checks'])
        write(self.output/'collection.json',self.report)
        write(self.output/'candidates.json',self.report['candidates'])
        write(self.output/'state.json',self.new_state)
        (self.output/'collection.md').write_text('# 每日采集报告\n\n'+f"有效更新 {len(self.report['updated'])}；待审核 {len(self.report['candidates'])}；访问/解析警告 {len(self.report['warnings'])}。\n\n"+'\n'.join('- '+x['source']+'：'+x['message'] for x in self.report['warnings'])+'\n')
        return self.report

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=ROOT); p.add_argument('--output',type=Path); p.add_argument('--metrics-only',action='store_true'); a=p.parse_args()
    c=Collector(a.root,a.output)
    c.social()
    if not a.metrics_only: c.discover()
    report=c.finish()
    print(json.dumps({k:len(report[k]) for k in ('updated','warnings','candidates')}))
    return 0 if report['successful_checks'] else 2
if __name__=='__main__': sys.exit(main())
