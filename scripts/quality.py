#!/usr/bin/env python3
"""Offline release gate. Reachability is never evidence verification."""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile
from collections import Counter
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote, parse_qs

ROOT = Path(__file__).resolve().parents[1]
GRADES = {'T1', 'T2', 'T3', 'T4'}
FIELDS = {'likes':'favorite_count', 'discussions':'conversation_count', 'replies':'reply_count', 'reposts':'retweet_count'}

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def load(root, name):
    return json.loads((root / name).read_text(encoding='utf-8'))

def stamp(value):
    d = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if d.tzinfo is None: raise ValueError('timezone required')
    return d

def walk(value, path=''):
    if isinstance(value, dict):
        yield path, value
        for k,v in value.items(): yield from walk(v, path+'/'+k)
    elif isinstance(value, list):
        for i,v in enumerate(value): yield from walk(v,path+'/'+str(i))

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids=[]; self.links=[]; self.assets=[]; self.refs=[]; self.rows={}; self.panel=None
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.append(a['id'])
        if tag=='a' and a.get('href'): self.links.append(a['href'])
        if tag in ('script','img','image','link'):
            url=a.get('src') or a.get('href') or a.get('xlink:href')
            if url: self.assets.append(url)
        for name in ('aria-controls','aria-labelledby','aria-describedby','for'):
            self.refs.extend(a.get(name,'').split())
        if 'data-engagement-panel' in a:
            self.panel=a['data-engagement-panel']; self.rows[self.panel]=[]
        if 'data-post-id' in a:
            self.rows.setdefault(self.panel,[]).append((a['data-post-id'],int(a['data-metric-value'])))

def editorial(data):
    result={}
    for filename in ('content.json','summary.json','relationships.json','visuals.json'):
        d=data[filename]
        if filename=='content.json':
            for e in d['timeline']: result['event:'+e['stable_id']]=e
            for s in d['sources']: result['source:'+s['id']]=s
            for i,e in enumerate(d['documents']): result[f'document:{i}']=e
        else: result[filename]=d
    for p in data.get('social-primary.json',{}).get('posts',[]):
        obj={k:v for k,v in p.items() if k not in ('metrics','metric_fields','captured_at','captured_at_beijing','source')}
        obj['source']={k:v for k,v in p['source'].items() if k not in ('response_sha256','raw_file')}
        result['post:'+p['id']]=obj
    for p in data.get('social-hn.json',{}).get('selected_threads',[]):
        result['hn:'+str(p['id'])]={k:v for k,v in p.items() if k not in ('score','comment_count','captured_at_utc','raw_file','response_sha256')}
    return result

class Audit:
    def __init__(self, root=ROOT): self.root=Path(root); self.findings=[]
    def add(self, rule, level, location, message, action):
        self.findings.append(dict(rule=rule,severity=level,location=location,message=message,action=action))
    def check(self, condition, rule, location, message, action='修正记录后重新运行校验'):
        if not condition: self.add(rule,'error',location,message,action)
    def run(self, build=True):
        names=['content.json','summary.json','relationships.json','visuals.json','social-primary.json','social-engagement.json','social-hn.json']
        data={n:load(self.root,'data/'+n) for n in names}
        content=data['content.json']; social=data['social-engagement.json']
        self.check(content.get('content_state')=='audit-revisions-applied','STATE001','content.json','未应用审校状态')
        for n,d in data.items():
            for path,obj in walk(d):
                if 'grade' in obj: self.check(obj['grade'] in GRADES,'GRADE001',n+path,'未知证据等级')
                for k in ('url','href','discussion_url','metric_source','official_api'):
                    u=obj.get(k)
                    if isinstance(u,str): self.url(u,n+path+'/'+k)
        for field,key in [('timeline','stable_id'),('sources','id')]:
            ids=[x[key] for x in content[field]]
            self.check(len(ids)==len(set(ids)),'ID001',field,'标识重复')
        for e in content['timeline']:
            self.check(bool(e.get('links')),'SOURCE002',e['stable_id'],'事件缺少信源')
            try: datetime.strptime(e['date'],'%Y-%m-%d')
            except ValueError: self.check(False,'TIME001',e['stable_id'],'事件日期不合法')
        nodes={n['id'] for n in data['relationships.json']['nodes']}
        for r in data['relationships.json']['relations']:
            self.check(r['subject'] in nodes and r['object'] in nodes,'REL001',r['id'],'关系端点不存在')
            self.check(bool(r.get('sources')) and bool(r.get('boundary')),'REL002',r['id'],'关系缺少证据或限定')
        self.social(data)
        self.reviews(data)
        self.pages(social)
        if build: self.reproducible()
        self.add('HUMAN001','manual','editorial','复杂命题、因果推断、摘录语境和证据充分性不能由链接状态或模型评分确认','审核新增/变更陈述与原文，保留审核记录；不自动升级')
        return self.findings
    def url(self,u,loc):
        p=urlsplit(u)
        if p.scheme:
            self.check(p.scheme in ('http','https') and bool(p.hostname) and not p.username,'SOURCE001',loc,'非有效公共信源链接')
            self.check(not (p.hostname in ('news.google.com','www.google.com') and ('/rss/' in p.path or '/search' in p.path)),'SOURCE003',loc,'搜索或 RSS 中转不能充当正式证据')
        else:
            self.check(not p.path.startswith('/') and '..' not in Path(p.path).parts,'SOURCE001',loc,'不安全的相对路径')
    def times(self,p,loc,posted='posted_at',captured='captured_at'):
        try:
            c=stamp(p[captured]); t=stamp(p[posted])
            self.check(t<=c<=datetime.now(timezone.utc)+timedelta(minutes=5),'TIME002',loc,'采集早于发布或位于未来')
            if p.get('captured_at_beijing'): self.check(c==stamp(p['captured_at_beijing']),'TIME003',loc,'UTC 与北京时间标签冲突')
        except (ValueError,TypeError,KeyError): self.check(False,'TIME001',loc,'缺失或无时区的时间')
    def social(self,data):
        s=data['social-engagement.json']; posts={p['id']:p for p in data['social-primary.json']['posts']}
        baseline=load(self.root,'data/automation/baseline.json')
        ids=[p['id'] for p in s['primary_records']]
        self.check(len(ids)==len(set(ids)),'METRIC001','primary_records','原帖ID重复')
        captures=[]
        for p in s['primary_records']:
            loc=p['key']; self.times(p,loc); captures.append(p['captured_at'])
            match=re.search(r'/status/(\d+)',p['url'])
            self.check(bool(match) and match[1]==p['id'],'METRIC002',loc,'指标对象ID与原帖链接不符')
            src=p['source']; path=src.get('object_path'); q=parse_qs(urlsplit(src.get('url','')).query)
            self.check(urlsplit(src.get('url','')).hostname=='cdn.syndication.twimg.com' and path in ('$','$.quoted_tweet','$.parent'),'METRIC003',loc,'未知原平台接口或对象路径')
            if path=='$': self.check(q.get('id')==[p['id']],'METRIC002',loc,'根响应对象ID错误')
            for key,m in p['metrics'].items():
                val=m['value']
                self.check(val is None or (type(val)==int and val>=0),'METRIC004',loc+'/'+key,'计数必须为非负整数或 null')
                self.check(val is None or m.get('raw_value')==val,'METRIC005',loc+'/'+key,'原值和展示值不一致')
                if val is not None and key in FIELDS: self.check(m.get('field')==FIELDS[key],'METRIC006',loc+'/'+key,'字段归属错误；回复数不能冒充讨论数')
                if val is not None: self.check(m.get('status')=='verified_primary_snapshot','METRIC007',loc+'/'+key,'正式快照状态错误')
            if p['id'] in posts:
                other=posts[p['id']]
                self.check(other['captured_at']==p['captured_at'] and other['source']['response_sha256']==src['response_sha256'],'SYNC001',loc,'原帖卡片和比较图的采集记录不一致')
                mappings={'likes':'likes','reposts':'reposts','views':'views','conversation_count': 'replies' if other['metric_fields'].get('conversation_count')=='reply_count' else 'discussions'}
                for a,b in mappings.items(): self.check(other['metrics'].get(a)==p['metrics'][b]['value'],'SYNC002',loc+'/'+a,'原帖卡片与比较图指标不一致')
            raw=src.get('raw_file')
            if raw:
                f=self.root/raw
                self.check(f.is_file(),'RAW001',loc,'原始响应文件缺失')
                if f.is_file():
                    self.check(hashlib.sha256(f.read_bytes()).hexdigest()==src['response_sha256'],'RAW002',loc,'原始响应哈希不符')
                    obj=json.loads(f.read_bytes())
                    for part in path.split('.')[1:]: obj=obj.get(part,{})
                    self.check(str(obj.get('id_str'))==p['id'],'METRIC002',loc,'响应中的实际对象ID不符')
                    for k,m in p['metrics'].items():
                        if m['value'] is not None: self.check(obj.get(m['field'])==m['value'],'RAW003',loc+'/'+k,'指标不能由原始响应复算')
            else:
                original=baseline.get('snapshots',{}).get(p['id'])
                self.check(original==digest({'metrics':p['metrics'],'captured_at':p['captured_at'],'response_sha256':src['response_sha256']}),'RAW001',loc,'新增或变化的快照缺少原始响应')
                self.add('RAW004','warning',loc,'基线快照保留哈希但未随库提供原始响应','沿用历史审核；下次有效采集保存响应，不能声称已复算旧快照')
        try:
            self.check(stamp(s['primary_window']['start'])==min(map(stamp,captures)) and stamp(s['primary_window']['end'])==max(map(stamp,captures)),'TIME004','primary_window','整体时间范围与逐帖时间不符')
        except (ValueError,TypeError): self.check(False,'TIME001','primary_window','非法采集区间')
        for p in s['historical_records']:
            self.check(p['grade']=='T4' and p.get('captured_at') is None and p.get('capture_status')=='unverified_conflicting_archive_labels','HISTORY001',p['key'],'历史时间冲突记录被升级或虚填时间')
            self.add('HISTORY002','warning',p['key'],'历史采集标签冲突：'+', '.join(p.get('reported_capture_labels',[])),'保持 T4、未知时间和独立历史视图；找回逐帖原始快照后人工审核')
        for p in data['social-hn.json']['selected_threads']:
            self.times(p,'HN:'+str(p['id']),'created_at_utc','captured_at_utc')
            self.check(parse_qs(urlsplit(p['discussion_url']).query).get('id')==[str(p['id'])],'METRIC002','HN','讨论楼ID不符')
    def reviews(self,data):
        base=load(self.root,'data/automation/baseline.json')
        reviews=load(self.root,'data/automation/editorial-reviews.json')
        for key,obj in editorial(data).items():
            sha=digest(obj)
            if base['editorial'].get(key)==sha: continue
            record=next((x for x in reviews if x.get('record')==key and x.get('sha256')==sha),None)
            valid = bool(record and record.get('reviewed_by') and record.get('reviewed_at') and record.get('evidence') and record.get('rationale'))
            if valid and record.get('reviewer_type') == 'ai':
                valid = bool(record.get('owner_authorization') and record.get('reviewed_by') != 'human')
            elif valid and record.get('reviewer_type', 'human') != 'human':
                valid = False
            self.check(valid,'REVIEW001',key,'新增或变更的编辑内容尚无对应版本的有效编辑审核记录','提交陈述—证据对应关系、审核身份及理由；AI 审核须明确维护者授权，自动采集不得代填')
            self.add('REVIEW002','manual',key,'审核记录的语义充分性与身份真实性不能仅由机器确认','检查审核类型、原文与理由；AI 审核不得冒充人工审核')
    def pages(self,social):
        pages={n:Page((self.root/n).read_text()) for n in ('index.html','tldr.html')}
        baseline=load(self.root,'data/automation/baseline.json')
        for name,p in pages.items():
            self.check(len(p.ids)==len(set(p.ids)),'HTML001',name,'重复 HTML ID')
            for ref in p.refs: self.check(ref in p.ids,'HTML002',name+'#'+ref,'ARIA/label 引用不存在')
            for anchor in baseline['anchors'][name]: self.check(anchor in p.ids,'ANCHOR001',name+'#'+anchor,'历史锚点丢失')
            for url in p.links+p.assets:
                q=urlsplit(url)
                if q.scheme or q.netloc:
                    if url in p.links: self.url(url,name+':'+url)
                    continue
                path=unquote(q.path) or name
                target=self.root/path
                self.check(target.is_file(),'ASSET001',name+':'+url,'本地引用目标不存在')
                if q.fragment and path in pages: self.check(unquote(q.fragment) in pages[path].ids,'ANCHOR002',name+':'+url,'内部锚点断裂')
                if path.startswith('assets/') and path.endswith(('.css','.js')) and target.is_file():
                    self.check(parse_qs(q.query).get('v')==[hashlib.sha256(target.read_bytes()).hexdigest()[:12]],'HASH001',name+':'+url,'资源哈希与文件不符')
            for metric in ('views','likes','discussions','reposts'):
                records=social['historical_records'] if metric=='views' else social['primary_records']
                expected=sorted([(x['id'],x['metrics'][metric]['value']) for x in records if x['metrics'][metric]['value'] is not None],key=lambda t:(-t[1],t[0]))
                self.check(p.rows.get(metric)==expected,'EDITION001',name+':'+metric,'指标对象、数值或降序排列与共享数据不一致')
        self.check(pages['index.html'].rows==pages['tldr.html'].rows,'EDITION002','both','两版社交指标不一致')
    def reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'repo'
            shutil.copytree(self.root,target,ignore=shutil.ignore_patterns('.git','node_modules','reports','.cache','site-dist','__pycache__','test-results','playwright-report'))
            first={}
            for i in range(2):
                proc=subprocess.run([sys.executable,'scripts/build.py'],cwd=target,capture_output=True,text=True)
                self.check(proc.returncode==0,'BUILD001','scripts/build.py',proc.stderr or '构建失败')
                if proc.returncode: break
                for n in ('index.html','tldr.html'):
                    b=(target/n).read_bytes()
                    self.check(b==(self.root/n).read_bytes(),'BUILD002',n,'已提交页面与当前共享数据/模板生成结果不一致')
                    if i: self.check(b==first[n],'BUILD003',n,'重复构建不确定')
                    first[n]=b
    def write(self, directory):
        directory.mkdir(parents=True,exist_ok=True)
        counts=dict(Counter(f['severity'] for f in self.findings))
        result={'schema_version':1,'checked_at':datetime.now(timezone.utc).isoformat(),'passed':not counts.get('error'),'counts':counts,'findings':self.findings}
        (directory/'quality.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        lines=['# 发布前质量报告','',json.dumps(counts,ensure_ascii=False),'','网页可访问不等于证据已核实。warning 保留限定；manual 不代表通过语义审计。','']
        for f in self.findings: lines.append(f"- **{f['severity']} {f['rule']}** `{f['location']}`：{f['message']}。处理：{f['action']}")
        (directory/'quality.md').write_text('\n'.join(lines)+'\n')
        return result

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--root',type=Path,default=ROOT); parser.add_argument('--output',type=Path,default=Path('reports')); parser.add_argument('--no-build',action='store_true'); args=parser.parse_args()
    audit=Audit(args.root)
    try: audit.run(not args.no_build)
    except Exception as e: audit.add('SCHEMA001','error','input',f'{type(e).__name__}: {e}','修复数据结构；校验异常不得放行')
    result=audit.write(args.output); print(json.dumps({'passed':result['passed'],'counts':result['counts']})); return 0 if result['passed'] else 1
if __name__=='__main__': sys.exit(main())
