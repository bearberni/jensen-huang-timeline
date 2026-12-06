import json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from collect import Collector
from primary_discovery import EDGAR, HOUSE, HFAC, SELECT, TRANSCRIPT, INDEXES, WARREN, articles, filings, meeting, discover_primary
from quality import digest

def feed(rows):
    fields=('accessionNumber','form','filingDate','acceptanceDateTime','primaryDocument')
    return json.dumps({'cik':'0001045810','filings':{'recent':dict(zip(fields, map(list, zip(*rows))))}})
def event(day='10'):
    return f'<div id="previewPanel"><h1>Hearing: Example (CLOSED)<small>Committee</small></h1><p class="meetingTime">December {day}, 2026 (2:00 PM)</p><strong class="status-alert">Meeting was rescheduled.</strong><div class="witnessPanel">Mr. Jensen Huang</div></div>'
NT=('0001045810-26-000095','NT 10-Q','2026-12-04','2026-12-04T21:45:13Z','q3fy27nt10-q.htm')
FULL=('0001045810-26-000096','10-Q','2026-12-09','2026-12-09T21:00:00Z','q3fy27.htm') # Synthetic, not a filing claim.

class TestPrimary(unittest.TestCase):
    def test_edgar_identity(self):
        records=filings(feed([NT,FULL,NT]),date(2026,11,29))
        self.assertEqual(list(records),[NT[0], FULL[0]])
        self.assertEqual(records[NT[0]]['accepted_at'],'2026-12-04T21:45:13+00:00')
        self.assertTrue(records[NT[0]]['url'].endswith('/000104581026000095/q3fy27nt10-q.htm'))
    def test_invalid_parallel_arrays_and_paths(self):
        r=json.loads(feed([NT])); r['filings']['recent']['form']=[]
        with self.assertRaises(ValueError): filings(json.dumps(r),date(2026,11,29))
        with self.assertRaises(ValueError): filings(feed([NT[:-1]+('../bad.htm',)]),date(2026,11,29))
    def test_group_transcript_aliases(self):
        index=list(INDEXES)[0]
        html=''.join(f'<a href="{u}">Release Complete Transcript of Jensen Huang</a>' for u in (HFAC,HFAC+'-0'))
        self.assertEqual(list(articles(html,index,INDEXES[index])),[TRANSCRIPT])
        other=list(INDEXES)[1]
        self.assertEqual(list(articles(f'<a href="{SELECT}">Jensen Huang</a>',other,INDEXES[other])),[TRANSCRIPT])
    def test_event_ignores_navigation(self):
        self.assertEqual(meeting(event()),meeting('<nav>New link here</nav>'+event()))
        self.assertNotEqual(meeting(event()),meeting(event('11')))
    def test_replay_new_filing_and_reschedule(self):
        index=list(INDEXES)[0]; other=list(INDEXES)[1]
        with tempfile.TemporaryDirectory() as d:
            c=Collector(Path(d))
            responses={}
            def run(edgar, house, prev):
                responses.update({EDGAR:edgar,HOUSE:house,index:f'<a href="{HFAC}-0">Jensen Huang</a>',
                     other:f'<a href="{SELECT}">Jensen Huang</a>',WARREN:'<h1>Warren Questioning of NVIDIA CEO Jensen Huang</h1>'})
                c.state={'sources':prev}; c.new_state={'sources':dict(prev)}
                c.report={'warnings':[],'candidates':[]}
                c.fetch_many=lambda urls:{u:dict(body=responses[u],sha256=digest(responses[u])) for u in urls if responses.get(u)}
                discover_primary(c,{'primary_discovery':True},lambda:'2026-12-06T15:00:00+00:00',digest)
                return list(c.report['candidates']),dict(c.new_state['sources'])
            first, state=run(feed([NT]),event(),{EDGAR:{'last_success':'2026-12-06T00:00:00+00:00'}})
            self.assertEqual(sum(x['url']==TRANSCRIPT for x in first),1)
            self.assertEqual(set(x['url'] for x in first),{TRANSCRIPT,HOUSE,WARREN,filings(feed([NT]),date(2026,11,29))[NT[0]]['url']})
            replay, next_state=run(feed([NT]),event(),state)
            self.assertEqual(replay,[])
            new, changed=run(feed([FULL,NT]),event('11'),next_state)
            self.assertEqual([(x['kind'],x['payload'].get('form')) for x in new],[('new_source','10-Q'),('source_changed',None)])
            self.assertTrue(all(x['status']=='needs_human_review' for x in new))
            failed, saved=run('{}','forbidden',changed)
            self.assertEqual(failed,[])
            self.assertEqual(saved[EDGAR],changed[EDGAR])
            self.assertEqual(saved[HOUSE],changed[HOUSE])

    def test_nvidia_issuer_fallback_and_replay(self):
        from primary_discovery import ISSUER_RSS
        url='https://investor.nvidia.com/financial-info/sec-filings/sec-filings-details/default.aspx?FilingId=19989834'
        xml=f'<rss><channel><title>NVIDIA Corporation SEC filings</title><item><title>NVIDIA Corporation - NT 10-Q - Late</title><guid>19989834</guid><link>{url}</link><pubDate>Fri, 04 Dec 2026 00:00:00 -0500</pubDate></item></channel></rss>'
        with tempfile.TemporaryDirectory() as d:
            c=Collector(Path(d))
            def run(responses,state):
                c.state={'sources':state}; c.new_state={'sources':dict(state)}; c.report={'warnings':[],'candidates':[]}
                c.fetch_many=lambda urls:{u:dict(body=responses[u],sha256=digest(responses[u])) for u in urls if u in responses}
                discover_primary(c,{'primary_discovery':True},lambda:'2026-12-06T15:00:00+00:00',digest)
                return c.report,c.new_state['sources']
            report,state=run({ISSUER_RSS:xml},{})
            self.assertEqual([i['url'] for i in report['candidates']],[url])
            self.assertEqual(report['candidates'][0]['payload']['form'],'NT 10-Q')
            self.assertNotIn('accession',report['candidates'][0]['payload'])
            self.assertNotIn(EDGAR,state)
            self.assertEqual(run({ISSUER_RSS:xml},state)[0]['candidates'],[])
            self.assertEqual(len(run({EDGAR:feed([NT]),ISSUER_RSS:xml},{})[0]['candidates']),1)
            self.assertEqual(run({ISSUER_RSS:xml.replace('investor.nvidia.com','example.org')},{})[1],{})
