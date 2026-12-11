"""Regression tests for the dated post-publication review handoff."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reference_engine.core import atomic, digest, seal
from reference_engine.performance_review import persist_checkpoints, publication_plan
from topic_opportunity import next_step, persist_run


class PerformanceReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run_id = 'test-post-review'
        self.brand = 'PlasticHubs'
        self.url = 'https://plastichubs.com/blog/test-review/'
        self.published = datetime.now(timezone.utc) - timedelta(days=100)
        self.article = self.write('article.json', {'text': 'local fixture'})
        writer_plan = seal('WriterPlanBundle', {}, brand=self.brand, run_id=self.run_id, producer='test')
        writer = seal('WriterReleaseReceipt', {
            'status': 'PASS', 'scope': 'LIVE', 'article_hash': self.article['sha256'],
        }, brand=self.brand, run_id=self.run_id, producer='test',
           dependencies={'WriterPlanBundle': writer_plan['content_hash']})
        self.publication = {
            'scope': 'LIVE', 'terminal_state': 'COMPLETED', 'timestamp': self.published.isoformat(),
            'url': self.url, 'post_id': 20, 'article': self.article,
            'final_gate': self.write('gate.json', {'final_blog_release_gate': 'PASS', 'writer_v9_release': writer}),
            'router': self.write('router.json', {'result': {
                'current_stage': 'final-output', 'terminal_state': 'COMPLETED', 'detail': {'scope': 'LIVE'},
            }}),
            'public_verification': self.write('verification.json', {
                'status': 'PASS', 'url': self.url, 'post_id': 20, 'article': self.article,
                'timestamp': self.published.isoformat(),
            }),
        }
        self.publication_ref = self.write('publication.json', self.publication)
        self.checkpoints = publication_plan(self.root, self.publication_ref, run_id=self.run_id)['checkpoints']
        self.request = {
            'publication_receipt': self.publication_ref, 'review_day': 30, 'brand': self.brand,
            'plan_brief': self.write('plan.json', {
                'RUN_ID': self.run_id, 'BRAND': self.brand, 'ARTICLE_ARCHETYPE': 'engineering guide',
                'WRITER_PLAN_BUNDLE': writer_plan, 'STRUCTURE_REFERENCE_MODE': 'multi-source',
            }),
            'internal_link_manifest': self.write('links.json', {
                'run_id': self.run_id, 'brand': self.brand, 'target_url': self.url,
            }),
        }
        self.state = {'mode': 'performance_review', 'run_id': self.run_id, 'performance_review': self.request}

    def write(self, name, data):
        target = self.root / name
        atomic(target, data)
        return {'path': name, 'sha256': digest(target.read_bytes())}

    def capture(self, source, *, wrong_page=False, wrong_window=False, unavailable=False, empty=False):
        window = self.checkpoints[0]['data_window']
        metrics = ['clicks', 'impressions', 'ctr', 'position'] if source == 'gsc' else ['sessions', 'conversions']
        ref = {
            'source': source, 'published_url': self.url, 'data_window': window,
            'captured_at': datetime.now(timezone.utc).isoformat(),
            'status': 'UNAVAILABLE' if unavailable else 'AVAILABLE',
        }
        if unavailable:
            ref['reason'] = 'GA4 source was not available in this window'
        else:
            row = {'page': self.url, 'query': 'test', 'clicks': 0, 'impressions': 1, 'ctr': 0,
                   'position': 29.5} if source == 'gsc' else {
                'landing_page': self.url, 'sessions': 1, 'conversions': 0,
            }
            if wrong_page:
                row['page' if source == 'gsc' else 'landing_page'] = 'https://plastichubs.com/blog/other/'
            ref['raw_response'] = self.write(source + '-raw.json', {
                'source': source, 'published_url': self.url,
                'data_window': {'start': '2001-01-01', 'end': '2001-01-30'} if wrong_window else window,
                'dimensions': ['page', 'query'] if source == 'gsc' else ['landing_page'],
                'metrics': metrics, 'rows': [] if empty else [row],
            })
        self.request[source] = self.write(source + '.json', ref)

    def test_original_no_evidence_replay_waits_for_both_entry_styles(self):
        for request in ({'mode': 'performance_review'}, {'detected': 'published_article'}):
            result = next_step({'run_id': self.run_id, **request}, self.root)
            self.assertEqual(result['current_stage'], 'performance-review')
            self.assertEqual(result['terminal_state'], 'WAITING_FOR_PERFORMANCE_DATA')

    def test_checkpoints_persist_once_without_approving_data_or_completing_review(self):
        first = next_step(self.state, self.root)
        self.assertEqual(first['terminal_state'], 'WAITING_FOR_PERFORMANCE_DATA')
        plan = first['detail']['performance_checkpoint_plan']
        self.assertEqual([row['review_day'] for row in plan['checkpoints']], [30, 60, 90])
        self.assertFalse(plan['provider_execution_authorized'])
        for _ in range(2):
            persist_run(self.root, self.state, first)
        self.assertEqual(len(tuple((self.root / 'performance-checkpoints').glob('*.json'))), 1)
        self.assertEqual(len(tuple((self.root / 'decision-events').glob('*.json'))), 1)

    def test_identical_receipt_bytes_at_another_locator_reuse_checkpoint_ids(self):
        original = publication_plan(self.root, self.publication_ref, run_id=self.run_id)
        alias = self.root / 'copied-publication.json'
        alias.write_bytes((self.root / self.publication_ref['path']).read_bytes())
        alternate = publication_plan(self.root, {**self.publication_ref, 'path': alias.name}, run_id=self.run_id)
        self.assertEqual(original['checkpoint_plan_id'], alternate['checkpoint_plan_id'])
        self.assertEqual(original['checkpoints'], alternate['checkpoints'])
        persist_checkpoints(self.root, original)
        persist_checkpoints(self.root, alternate)
        stored = list((self.root / 'performance-checkpoints').glob('*.json'))
        self.assertEqual(len(stored), 1)
        before = stored[0].read_bytes()
        with self.assertRaisesRegex(ValueError, 'stored performance checkpoint plan changed'):
            persist_checkpoints(self.root, {**alternate, 'article_sha256': '0' * 64})
        self.assertEqual(stored[0].read_bytes(), before)

    def test_actual_dated_inputs_enter_analysis_only(self):
        self.capture('gsc')
        self.capture('ga4')
        result = next_step(self.state, self.root)
        self.assertEqual(result['terminal_state'], 'PHASE_READY', result)
        self.assertFalse(result['detail']['performance_verified'])
        self.assertFalse(result['detail']['provider_execution_authorized'])

    def test_wrong_row_scope_and_window_are_rejected(self):
        self.capture('ga4')
        self.capture('gsc', wrong_page=True)
        result = next_step(self.state, self.root)
        self.assertEqual(result['terminal_state'], 'WAITING_FOR_PERFORMANCE_DATA')
        self.assertIn('outside', result['detail']['reason'])
        self.capture('gsc', wrong_window=True)
        result = next_step(self.state, self.root)
        self.assertEqual(result['terminal_state'], 'WAITING_FOR_PERFORMANCE_DATA')
        self.assertIn('scope', result['detail']['reason'])

    def test_other_brand_or_unrelated_host_never_plans_review(self):
        for url in ('https://www.xmake.com/blog/another-owner/',
                    'https://unrelated.invalid/blog/another-owner/'):
            with self.subTest(url=url):
                self.publication['url'] = url
                self.publication['public_verification'] = self.write('verification.json', {
                    'status': 'PASS', 'url': url, 'post_id': 20, 'article': self.article,
                    'timestamp': self.published.isoformat(),
                })
                self.request['publication_receipt'] = self.write('publication.json', self.publication)
                result = next_step(self.state, self.root)
                self.assertEqual(result['terminal_state'], 'WAITING_FOR_PERFORMANCE_DATA')
                self.assertEqual(result['detail']['reason'], 'published URL differs from the publishing owner')
                self.assertNotIn('performance_checkpoint_plan', result['detail'])

    def test_empty_measured_gsc_and_documented_ga4_gap_are_distinct(self):
        self.capture('gsc', empty=True)
        self.capture('ga4', unavailable=True)
        result = next_step(self.state, self.root)
        self.assertEqual(result['terminal_state'], 'PHASE_READY', result)
        self.assertEqual(result['detail']['provider_evidence_status'],
                         {'gsc': 'MEASURED_EMPTY', 'ga4': 'UNAVAILABLE'})

    def test_package_and_tampered_public_evidence_never_create_checkpoints(self):
        self.publication['scope'] = 'PACKAGE'
        self.request['publication_receipt'] = self.write('publication.json', self.publication)
        self.assertNotIn('performance_checkpoint_plan', next_step(self.state, self.root)['detail'])
        self.publication['scope'] = 'LIVE'
        self.request['publication_receipt'] = self.write('publication.json', self.publication)
        atomic(self.root / 'verification.json', {'status': 'PASS'})
        self.assertNotIn('performance_checkpoint_plan', next_step(self.state, self.root)['detail'])
