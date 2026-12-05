import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_candidates import audit, policy, render
from quality import ROOT

class CandidateAuditTests(unittest.TestCase):
    def setUp(self):
        self.policy = policy(ROOT)

    def entry(self, kind, url, payload=None, id='1'*64, status='needs_human_review'):
        return dict(id=id, kind=kind, url=url, payload=payload or {}, status=status)

    def decision(self, item):
        original = copy.deepcopy(item)
        result = audit([item], self.policy)['items'][0]
        self.assertEqual(item, original)
        self.assertFalse(result['editorial_approval'])
        return result['decision']

    def test_google_even_if_marked_official(self):
        self.assertEqual(self.decision(self.entry('new_source','https://news.google.com/rss/articles/test',
                                                  {'source_kind':'official'})), 'discovery_only')

    def test_existing_link_canonicalization(self):
        known = 'https://www.govinfo.gov/content/pkg/FR-2026-11-25/html/2026-23999.htm'
        self.assertEqual(self.decision(self.entry('new_source',known+'?utm_medium=test#p2')), 'known_link')
        self.assertEqual(self.decision(self.entry('source_changed',known)), 'changed_review')

    def test_official_feed_is_only_a_priority(self):
        feed = next(iter(self.policy[1]))
        item = self.entry('new_source','https://example.test/original',{'source_kind':'official','feed':feed})
        self.assertEqual(self.decision(item), 'primary_review')
        item['payload']['feed'] = 'https://example.test/feed'
        self.assertEqual(self.decision(item), 'source_review')

    def test_preexisting_human_outcome_preserved(self):
        item = self.entry('new_source','https://example.test/original',status='rejected')
        self.assertEqual(self.decision(item), 'resolved')

    def test_malformed_duplicate_unknown_and_credential_urls(self):
        item = self.entry('other','https://example.test')
        self.assertEqual(self.decision(item), 'blocked')
        self.assertEqual(audit([item,item],self.policy)['items'][1]['rule'],'ID001')
        self.assertEqual(self.decision(self.entry('new_source','https://name@example.test')), 'blocked')
        self.assertEqual(self.decision(self.entry('new_source','https://[malformed')), 'blocked')
        self.assertIsNone(audit([42],self.policy)['items'][0]['id'])

    def test_x_metrics_kept_only_as_candidate(self):
        p = next(iter(self.policy[2].values()))
        item = self.entry('metric_anomaly', p['url'],
                          {'record':p['key'],'source':p['source']['url'],
                           'response':{'id_str':p['id']},'captured_at':p['captured_at']})
        self.assertEqual(self.decision(item), 'metric_hold')
        item['payload']['captured_at'] = '2020-01-01T00:00:00Z'
        self.assertEqual(self.decision(item), 'blocked')
        item['payload']['response']['id_str'] = '000'
        self.assertEqual(audit([item],self.policy)['items'][0]['rule'],'METRIC002')

    def test_hn_object_mismatch_and_valid_hold(self):
        p = next(iter(self.policy[3].values()))
        item = self.entry('hn_metric_anomaly',p['discussion_url'],{'response':{'id':p['id']},
                                                                  'captured_at':p['captured_at_utc']})
        self.assertEqual(self.decision(item), 'metric_hold')
        item['url'] = item['url'].replace('news.ycombinator.com','example.test')
        self.assertEqual(self.decision(item), 'blocked')

    def test_report_is_deterministic_and_no_feed_markup(self):
        item = self.entry('source_changed','https://example.test',{'title':'[bad](https://example.test) @everyone <b>'})
        out = audit([item],self.policy)
        self.assertEqual(out,audit([item],self.policy))
        self.assertNotIn('@everyone',render(out))
        self.assertNotIn('](https:',render(out))
        self.assertNotIn('<b>',render(out))
