"""Independent acceptance checks using synthetic records, never a provider."""
from pathlib import Path
import tempfile
import unittest

from suite import knowledge, knowledge_dashboard
from suite.indicator import VERSION


TARGET = '5cUyhn4k5a2AC2bN9dUR4gpvSfzqJ6WeLRDquQjApump'
PRIOR = '5fLjyd1fft2rcStJ2GsiYyW8jxVnGYy5NnqTuNGXpump'
UNKNOWN = '11111111111111111111111111111111'


class IndependentAuditChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = knowledge.connect(Path(directory.name)/'acceptance.sqlite')
        self.addCleanup(self.db.close)

    def test_render_missing_features_for_all_v1_decision_states(self):
        decisions = [
            ('watch', 'on_time', {'bins': []}),
            ('avoid', 'on_time', {'bins': []}),
            ('paper_entry_candidate', 'on_time', {'bins': []}),
            ('insufficient_data', 'startup_censored', None),
            ('insufficient_data', 'unavailable', None),
            ('insufficient_data', 'late', None),
        ]
        for i, (signal, availability, features) in enumerate(decisions):
            with self.subTest(signal=signal, availability=availability):
                cohort = f'indicator-fixture-{i}'
                knowledge.insert(self.db, cohort, TARGET, 'decision',
                    dict(signal=signal, availability=availability, features=features, version=VERSION),
                    'synthetic', age=60, mode='observed', version=VERSION)
                page = knowledge_dashboard.view(knowledge.contract(self.db, TARGET))
                self.assertIn(signal, page)
                self.assertIn(availability, page)

    def test_legacy_decision_unavailable_outcome_and_unknown_address(self):
        knowledge.insert(self.db, 'legacy-fixture', TARGET, 'decision',
            dict(availability='unavailable', signal='insufficient_data', version={'features': {'legacy_fixture_value': 12}}),
            'synthetic', age=30, mode='observed')
        knowledge.insert(self.db, 'legacy-fixture', TARGET, 'outcome',
            dict(price={'status':'unavailable'}, execution={'status':'unavailable'}),
            'synthetic', age=30, horizon=60)
        found = knowledge.contract(self.db, TARGET)
        self.assertTrue(found['found'])
        self.assertIn('legacy_fixture_value', knowledge_dashboard.view(found))
        outcome = next(row['payload'] for row in found['records'] if row['kind']=='outcome')
        self.assertIsNone(outcome['price'].get('change_bps'))
        unknown = knowledge.contract(self.db, UNKNOWN)
        self.assertFalse(unknown['found'])
        self.assertIn(UNKNOWN, knowledge_dashboard.view(unknown))

    def test_comparables_exclude_late_decisions_and_late_outcome_publication(self):
        def decision(mint, cohort, scheduled, commit, version=VERSION, windows=((31,45),(45,59))):
            knowledge.insert(self.db, cohort, mint, 'decision',
                dict(availability='on_time', signal='watch', features={'bins': []},
                     scheduled_at=scheduled, committed_at=commit, required_windows=windows),
                'synthetic', age=60, mode='observed', version=version)

        decision(TARGET, 'indicator-target', 1000, 999.9)
        decision(PRIOR, 'indicator-late', 750, 751)
        decision(PRIOR, 'indicator-other-version', 800, 800, version='future-rules')
        decision(PRIOR, 'indicator-other-window', 850, 850, windows=((0,30),(30,60)))
        decision(PRIOR, 'indicator-comparable', 900, 900)
        for cohort, published in [('indicator-late', 880), ('indicator-comparable', 1001)]:
            knowledge.insert(self.db, cohort, PRIOR, 'outcome',
                dict(recorded_at=published, price={'change_bps': 400}), 'synthetic', age=60, horizon=60)
        short, long = knowledge.contract(self.db, TARGET)['observed_comparisons']
        self.assertEqual((short['similar']['total'], short['similar']['observed'], short['similar']['missing']),
                         (1, 0, 1))
        self.assertIsNone(short['similar']['median_bps'])
        self.assertEqual(long['similar']['total'], 0)

    def test_relocated_sync_deduplicates_sources_and_audit_queue_reuses_discovery_hint(self):
        from contextlib import closing
        from suite import audit_jobs
        from suite.decode import b58e
        from suite.research_pipeline import Pipeline
        signature = b58e(b'\x07'*64)
        curve = b58e(b'\x08'*32)
        payload = dict(mint=TARGET, signature=signature, curve=curve, received_at=100)
        with self.db:
            knowledge.insert(self.db, 'batch-1', TARGET, 'discovery', payload, '/old/path/discovery.sqlite')
            knowledge.insert(self.db, 'batch-1', TARGET, 'discovery', payload, '/new/path/discovery.sqlite')
        rows = knowledge.records(self.db, 'WHERE mint=?', (TARGET,))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['source'], '/old/path/discovery.sqlite')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'audits'
            index_path = Path(self.db.execute('PRAGMA database_list').fetchone()['file'])
            self.assertEqual(audit_jobs.queue(TARGET, audit_jobs.token(), True,
                                              root=root, index_path=index_path), 303)
            with closing(Pipeline(audit_jobs.path(TARGET, root), readonly=True)) as pipeline:
                job = pipeline.status(TARGET)
                self.assertEqual(len(job['hints']), 1)
                self.assertEqual((job['hints'][0]['signature'], job['hints'][0]['curve']), (signature, curve))
