import copy, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from quality import Audit, ROOT, load, digest
from collect import extract_x, metric_risks, Collector

class GateTests(unittest.TestCase):
    def setUp(self):
        names=['social-engagement.json','social-primary.json','social-hn.json']
        self.data={n:load(ROOT,'data/'+n) for n in names}
    def codes(self):
        a=Audit(); a.social(self.data); return {x['rule'] for x in a.findings if x['severity']=='error'}
    def test_valid_current_data(self): self.assertEqual(self.codes(),set())
    def test_wrong_object(self):
        self.data['social-engagement.json']['primary_records'][0]['id']='123'; self.assertIn('METRIC002',self.codes())
    def test_reply_is_not_discussion(self):
        self.data['social-engagement.json']['primary_records'][0]['metrics']['discussions']['field']='reply_count'; self.assertIn('METRIC006',self.codes())
    def test_capture_before_publication(self):
        self.data['social-engagement.json']['primary_records'][0]['captured_at']='2020-01-01T00:00:00Z'; self.assertIn('TIME002',self.codes())
    def test_timezone_conflict(self):
        self.data['social-engagement.json']['primary_records'][0]['captured_at_beijing']='2026-01-01T00:00:00+08:00'; self.assertIn('TIME003',self.codes())
    def test_historical_upgrade(self):
        self.data['social-engagement.json']['historical_records'][0]['grade']='T1'; self.assertIn('HISTORY001',self.codes())
    def test_card_chart_divergence(self):
        self.data['social-primary.json']['posts'][0]['metrics']['likes']+=1; self.assertIn('SYNC002',self.codes())
    def test_google_is_discovery_not_evidence(self):
        a=Audit(); a.url('https://news.google.com/rss/articles/abc','sample'); self.assertEqual(a.findings[0]['rule'],'SOURCE003')
    def test_html_faults(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            shutil.copytree(ROOT/'data',root/'data'); shutil.copytree(ROOT/'assets',root/'assets')
            for name in ('index.html','tldr.html'): (root/name).write_bytes((ROOT/name).read_bytes())
            p=root/'tldr.html'; text=p.read_text().replace('id="relation-board-huang"','id="removed-anchor"').replace('assets/site.css?v=','assets/site.css?v=bad')
            text=text.replace('data-metric-value="','data-metric-value="9',1); p.write_text(text)
            a=Audit(root); a.pages(self.data['social-engagement.json']); codes={f['rule'] for f in a.findings}
            self.assertTrue({'ANCHOR001','HASH001','EDITION001','EDITION002'}<=codes)
    def test_editorial_changes_require_review(self):
        d={n:load(ROOT,'data/'+n) for n in ['content.json','summary.json','relationships.json','visuals.json']}
        d['summary.json']['lead']='调查已全面免责'
        a=Audit(); a.reviews(d); self.assertIn('REVIEW001',{f['rule'] for f in a.findings})


    def test_ai_review_needs_explicit_owner_authorization_and_exact_version(self):
        from unittest.mock import patch
        d={n:load(ROOT,'data/'+n) for n in ['content.json','summary.json','relationships.json','visuals.json']}
        base={'editorial': {k:digest(v) for k,v in __import__('quality').editorial(d).items()}}
        d['summary.json']['lead']='test only'
        review={'record':'summary.json','sha256':digest(d['summary.json']),'reviewed_by':'AI editor','reviewer_type':'ai','reviewed_at':'2026-12-22T14:00:00Z','evidence':['https://example.com/source'],'rationale':'test only'}
        def check(records):
            with patch('quality.load',side_effect=lambda root,path: base if path.endswith('baseline.json') else records):
                a=Audit();a.reviews(d);return {f['rule'] for f in a.findings if f['severity']=='error'}
        self.assertIn('REVIEW001',check([review]))
        review['owner_authorization']='explicit owner instruction'
        self.assertEqual(check([review]),set())
        d['summary.json']['lead']='edited again'
        self.assertIn('REVIEW001',check([review]))

class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.p=copy.deepcopy(load(ROOT,'data/social-engagement.json')['primary_records'][0])
        self.p['captured_at']='2026-11-29T15:00:00+00:00'
    def test_no_video_views(self):
        obj={'id_str':self.p['id'],'user':{'screen_name':self.p['handle'][1:]},'created_at':self.p['posted_at'],'favorite_count':1,'video':{'viewCount':200}}
        _,m=extract_x(self.p,{'body':json.dumps(obj),'captured_at':'2026-11-30T05:00:00+00:00'})
        self.assertIsNone(m['views']['value']); self.assertIsNone(m['discussions']['value'])
    def test_decreases_and_missing_are_quarantined(self):
        old={'likes':{'value':50},'discussions':{'value':12}}
        new={'likes':{'value':49},'discussions':{'value':None}}
        self.assertEqual(len(metric_risks(old,new)),2)
    def test_id_mismatch_rejected(self):
        with self.assertRaises(ValueError): extract_x(self.p,{'body':'{"id_str":"1"}','captured_at':'2026-11-30T05:00:00Z'})
    def test_total_failure_preserves_files(self):
        import shutil
        class Failing:
            def get(self,url): raise OSError('offline fixture')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); shutil.copytree(ROOT/'data',root/'data')
            paths=[root/'data'/n for n in ['social-primary.json','social-engagement.json','social-hn.json']]
            before=[p.read_bytes() for p in paths]
            c=Collector(root,transport=Failing()); c.social(); report=c.finish()
            self.assertEqual(before,[p.read_bytes() for p in paths]); self.assertEqual(report['updated'],[])
            self.assertEqual(report['successful_checks'],0)

    def test_unchanged_snapshots_do_not_touch_dates(self):
        self.simulate(False)
    def test_partial_failure_only_updates_valid_object(self):
        self.simulate(True)
    def simulate(self, partial):
        import shutil
        from datetime import datetime, timezone, timedelta
        baseline=load(ROOT,'data/social-engagement.json')
        cards={p['id']:p for p in load(ROOT,'data/social-primary.json')['posts']}
        bodies={}
        target=baseline['primary_records'][0]
        for p in baseline['primary_records']:
            obj={'id_str':p['id'],'user':{'screen_name':p['handle'][1:]},'created_at':p['posted_at'],'text':cards.get(p['id'],{}).get('quote','')}
            for m in p['metrics'].values():
                if m['value'] is not None: obj[m['field']]=m['value']
            if partial and p['id']==target['id']: obj['favorite_count']+=1
            url=p['source']['url']; path=p['source']['object_path']
            if path=='$': bodies.setdefault(url,{}).update(obj)
            else: bodies.setdefault(url,{})[path.split('.')[1]]=obj
        for p in load(ROOT,'data/social-hn.json')['verified_index']:
            bodies[p['metric_source']]={'id':p['id'],'type':'story','title':p['title'],'score':p['score'],'descendants':p['comment_count'],'time':int(datetime.fromisoformat(p['created_at_utc'].replace('Z','+00:00')).timestamp())}
        class Fake:
            def get(self,url):
                if partial and url!=target['source']['url']: raise OSError('fixture unavailable')
                import hashlib
                body=json.dumps(bodies[url]); return {'body':body,'captured_at':(datetime.now(timezone.utc)+timedelta(seconds=1)).isoformat(),'sha256':hashlib.sha256(body.encode()).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); shutil.copytree(ROOT/'data',root/'data')
            paths=[root/'data'/n for n in ['social-primary.json','social-engagement.json','social-hn.json']]
            before=[p.read_bytes() for p in paths]
            c=Collector(root,transport=Fake()); c.social(); report=c.finish()
            if not partial:
                self.assertEqual(report['updated'],[]); self.assertEqual(before,[p.read_bytes() for p in paths])
            else:
                self.assertEqual(len(report['updated']),1)
                result=load(root,'data/social-engagement.json')
                self.assertEqual(result['primary_records'][1:],baseline['primary_records'][1:])
                self.assertTrue(report['warnings'])

if __name__=='__main__': unittest.main()
