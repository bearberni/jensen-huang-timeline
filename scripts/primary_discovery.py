"""Targeted original-source discovery. These records never update editorial data."""
import re, json
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from urllib.parse import parse_qs, urlsplit, urljoin

EDGAR='https://data.sec.gov/submissions/CIK0001045810.json'
ISSUER_RSS='https://investor.nvidia.com/rss/SECFiling.aspx?Exchange=CIK&Symbol=0001045810'
HOUSE='https://docs.house.gov/Committee/Calendar/ByEvent.aspx?EventID=119632'
INDEXES={
    'https://foreignaffairs.house.gov/news/press-releases':'/news/press-releases/',
    'https://chinaselectcommittee.house.gov/media/press-releases':'/media/press-releases/',
    'https://www.banking.senate.gov/newsroom/':'/newsroom/minority/',
    'https://www.finance.senate.gov/ranking-members-news':'/ranking-members-news/',
}
HFAC='https://foreignaffairs.house.gov/news/press-releases/chairmen-mast-and-moolenaar-release-complete-transcript-of-jensen-huang-transcribed-interview'
SELECT='https://chinaselectcommittee.house.gov/media/press-releases/chairmen-moolenaar-and-mast-release-complete-transcript-of-jensen-huang-transcribed-interview'
TRANSCRIPT='https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/HFAC-SCC-HUANG-TI-TRANSCRIPT_R2.pdf'
WARREN='https://www.banking.senate.gov/newsroom/minority/warren-questioning-of-nvidia-ceo-jensen-huang'
WYDEN='https://www.finance.senate.gov/wp-content/uploads/2026/12/12.02.2026-Wyden-and-Warren-Letter-to-Nvidia-on-Accounting-Tax-Reporting-Practices.pdf'
WARREN_RECORD=dict(title='参院银行委员会 · Warren质询黄仁勋逐字稿',url=WARREN,published_at='2026-12-03')
FORMS={'8-K','8-K/A','10-K','10-K/A','10-Q','10-Q/A','NT 10-Q','NT 10-K'}
REVIEW=['打开官方原文','核对陈述与文件支持范围','核对日期和证据等级','同步两个版本']

def filings(body, cutoff):
    data=json.loads(body)
    if str(data['cik']).lstrip('0')!='1045810':
        raise ValueError('unexpected CIK')
    fields=('accessionNumber','form','filingDate','acceptanceDateTime','primaryDocument')
    recent=data['filings']['recent']
    columns=[recent[f] for f in fields]
    if not all(isinstance(x,list) for x in columns) or len({len(x) for x in columns})!=1:
        raise ValueError('invalid submissions columns')
    records={}
    for acc,form,date,accepted,document in zip(*columns):
        if form not in FORMS:
            continue
        filing=datetime.strptime(date,'%Y-%m-%d').date()
        if filing<cutoff:
            continue
        if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:html?|txt)',document):
            raise ValueError('invalid filing path')
        accepted=datetime.fromisoformat(accepted.replace('Z','+00:00'))
        if accepted.utcoffset() is None:
            raise ValueError('filing acceptance needs timezone')
        base='https://www.sec.gov/Archives/edgar/data/1045810/'+acc.replace('-','')+'/'
        records[acc]=dict(title=f'NVIDIA · {form} · {date}',url=base+document,published_at=date,
                          accepted_at=accepted.astimezone(timezone.utc).isoformat(),accession=acc,form=form,
                          filing_index=base+acc+'-index.htm')
    return records

def issuer_filings(body, cutoff):
    """Issuer-published backup; dates are not SEC acceptance timestamps."""
    if '<!doctype' in body.lower() or '<!entity' in body.lower():
        raise ValueError('unexpected XML declarations')
    try:
        channel=ET.fromstring(body).find('channel')
    except ET.ParseError as exc:
        raise ValueError('invalid investor RSS') from exc
    if channel is None or 'NVIDIA' not in channel.findtext('title','').upper():
        raise ValueError('unexpected investor RSS channel')
    records={}
    for entry in channel.findall('item'):
        title=entry.findtext('title','')
        parts=title.split(' - ',2)
        if len(parts)!=3 or parts[1] not in FORMS:
            continue
        ident=entry.findtext('guid','')
        link=urlsplit(entry.findtext('link',''))
        if (not re.fullmatch(r'[0-9]+',ident) or link.scheme!='https' or link.netloc!='investor.nvidia.com'
                or link.path!='/financial-info/sec-filings/sec-filings-details/default.aspx'
                or parse_qs(link.query)!={'FilingId':[ident]}):
            raise ValueError('invalid investor filing URL')
        date=parsedate_to_datetime(entry.findtext('pubDate','')).date()
        if date>=cutoff:
            records[ident]=dict(title=f'NVIDIA · {parts[1]} · {date}',url=link.geturl(),
                published_at=date.isoformat(),issuer_filing_id=ident,form=parts[1],
                filing_discovery='issuer_rss_no_sec_accession')
    return records


class Links(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True); self.current=None; self.links=[]; self.feed(body)
    def handle_starttag(self,tag,values):
        if tag=='a': self.current=(dict(values).get('href'),[])
    def handle_data(self,value):
        if self.current: self.current[1].append(value)
    def handle_endtag(self,tag):
        if tag=='a' and self.current:
            href, parts=self.current
            self.links.append((href,' '.join(' '.join(parts).split())))
            self.current=None

def articles(body,index, prefix):
    matches={}
    has_articles=False
    for href,title in Links(body).links:
        if not href or not title: continue
        parsed=urlsplit(urljoin(index,href))
        if parsed.scheme!='https' or parsed.netloc!=urlsplit(index).netloc or not parsed.path.startswith(prefix): continue
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]+/?',parsed.path[len(prefix):]): continue
        has_articles=True
        if not re.search(r'(?i)\b(?:NVIDIA|Jensen\s+Huang|Megaspeed|Tim\s+Teter)\b',title): continue
        url=f'https://{parsed.netloc}{parsed.path.rstrip("/")}'
        if url in {HFAC, HFAC+'-0', SELECT}:
            matches[TRANSCRIPT]=dict(title='众院两委员会公布黄仁勋访谈逐字稿',url=TRANSCRIPT,
                    published_at='2026-12-04',release_urls=[SELECT,HFAC+'-0',HFAC])
        elif url==WARREN:
            matches[url]=dict(WARREN_RECORD)
        else:
            item=dict(title=title,url=url)
            if parsed.netloc=='www.finance.senate.gov' and parsed.path.startswith('/ranking-members-news/wyden-warren-question-nvidia-over-financial-reporting-changes'):
                item['release_url']=url
                item['url']=WYDEN
            matches[url]=item
    if not has_articles:
        raise ValueError('no article navigation in official index')
    return matches

def clean_html(fragment):
    class Text(HTMLParser):
        def handle_data(self,value): self.parts.append(value)
    t=Text(convert_charrefs=True); t.parts=[]; t.feed(fragment)
    return ' '.join(' '.join(t.parts).split())

def meeting(body):
    fields={}
    for element, cls, key in [('p','meetingTime','date_text'),('strong','status-alert','status'),
                              ('blockquote','location','location'),('div','witnessPanel','witnesses')]:
        m=re.search(r'<'+element+r'\b[^>]*\bclass=["\x27]'+cls+r'["\x27][^>]*>(.*?)</'+element+r'>',body,re.I|re.S)
        fields[key]=clean_html(m[1]) if m else ''
    title=re.search(r'<div\s+id=["\x27]previewPanel["\x27][^>]*>.*?<h1>(.*?)(?:<small\b|</h1>)',body,re.I|re.S)
    if not title or (not fields['date_text'] and not fields['status']):
        raise ValueError('unreadable meeting notice')
    return dict(title=clean_html(title[1]),**fields)

def source_urls():
    return [EDGAR,*INDEXES,HOUSE,WARREN]

def discover_primary(collector, config, now, digest):
    if not config.get('primary_discovery'): return
    sources=[*source_urls(),ISSUER_RSS]
    emitted=set()
    responses=collector.fetch_many(sources)
    edgar_ok=False
    for url in sources:
        if url==ISSUER_RSS and edgar_ok: continue
        r=responses.get(url)
        if not r: continue
        last=collector.state['sources'].get(url, {})
        payload=dict(source_kind='official',discovery_only=True,
                     response_sha256=r['sha256'],required_review=REVIEW,feed=url)
        try:
            if urlsplit(r.get('final_url',url)).netloc!=urlsplit(url).netloc:
                raise ValueError('unexpected final host')
            if url==EDGAR:
                anchor=datetime.fromisoformat(last['last_success']) if last.get('last_success') else datetime.fromisoformat(now())
                found=filings(r['body'],(anchor-timedelta(days=14)).date())
                edgar_ok=True
            elif url==ISSUER_RSS:
                # Use the last successful EDGAR day so the fallback doesn't backfill already seen dates.
                edgar_last=collector.state['sources'].get(EDGAR,{}).get('last_success')
                anchor=datetime.fromisoformat(last.get('last_success') or now())
                cutoff=(anchor-timedelta(days=14)).date()
                if edgar_last:
                    cutoff=max(cutoff,datetime.fromisoformat(edgar_last).date())
                found=issuer_filings(r['body'],cutoff)
            elif url==HOUSE:
                item=meeting(r['body'])
                found={digest(item):dict(item,url=url)}
            elif url==WARREN:
                if not re.search(r'Warren Questioning of NVIDIA CEO Jensen Huang', r['body'], re.I):
                    raise ValueError('unreadable hearing transcript')
                found={url:dict(WARREN_RECORD)}
            else:
                found=articles(r['body'],url,INDEXES[url])
            seen=set(last.get('seen',[]))
            pending=[]
            for key,item in found.items():
                if key not in seen:
                    pending.append(item)
                    seen.add(key)
            for item in pending:
                # Both committees' linked notice yields one candidate; the second feed does not alter its ID.
                identity=digest(item)
                if identity in emitted: continue
                emitted.add(identity)
                kind='source_changed' if url==HOUSE and last.get('seen') else 'new_source'
                collector.candidate(kind,item['url'],{**item,**payload})
            # Anchor EDGAR by the last successful run. Parsing/transport failures never replace state.
            collector.new_state['sources'][url]={'last_success':now(),'seen':sorted(seen)}
        except (KeyError, TypeError, ValueError) as exc:
            collector.warning(url,'official source parse: '+str(exc))
