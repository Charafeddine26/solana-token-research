from contextlib import closing
from pathlib import Path
import tempfile
import unittest

from suite import knowledge

TARGET='5cUyhn4k5a2AC2bN9dUR4gpvSfzqJ6WeLRDquQjApump'
OLDER='5fLjyd1fft2rcStJ2GsiYyW8jxVnGYy5NnqTuNGXpump'


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = knowledge.connect(Path(self.directory.name)/'index.db')
        self.addCleanup(self.db.close)

    def test_repeat_discovery_import_preserves_missing_outcomes_and_gaps(self):
        capture = Path(self.directory.name)/'capture.jsonl'
        capture.write_text(f'{{"mint":"{TARGET}","cohort":"broad","received_at":1}}\n'
                           '{"kind":"gap","cohort":"broad","received_at":2}\n'
                           '{partial')
        for _ in range(2):
            knowledge.discovery(self.db,capture)
        self.assertEqual(knowledge.population(self.db),[dict(cohort='broad',known_contracts=1,enrolled=0,
              with_recorded_decisions=0,gap_evidence_records=1)])
        target = knowledge.contract(self.db,TARGET)
        self.assertTrue(target['found'])
        self.assertIsNone(target['comparison'])

    def test_pilot_analogue_requires_prior_horizon_and_preserves_verified_zero(self):
        cohort = 'pilot-100-frozen'
        for mint,timestamp in [(TARGET,1000),(OLDER,900)]:
            knowledge.insert(self.db,cohort,mint,'identity',dict(chain_time=timestamp),'a')
            knowledge.insert(self.db,cohort,mint,'features',dict(coverage='complete',
                             retrospective_patterns=dict(participation=True,persistence=False,early_selling=True)),
                             'a',age=120)
            for horizon in (60,180):
                knowledge.insert(self.db,cohort,mint,'outcome',dict(price_change_bps=0),'a',age=120,horizon=horizon)
        result = knowledge.contract(self.db,TARGET)['comparison']['horizons']
        self.assertEqual(result['60']['similar']['flat'],1)
        self.assertEqual(result['180']['similar']['total'],0)

    def test_observed_analogue_uses_outcome_publication_cutoff(self):
        cohort = 'indicator-x'
        for mint,timestamp in [(TARGET,1000),(OLDER,900)]:
            decision = dict(availability='on_time',signal='watch',features={},scheduled_at=timestamp,
                            committed_at=timestamp,required_windows=[[15,29]])
            knowledge.insert(self.db,cohort,mint,'decision',decision,'a',age=30,mode='observed')
        knowledge.insert(self.db,cohort,OLDER,'outcome',dict(recorded_at=1001,price=dict(change_bps=70)),
                         'a',age=30,horizon=60)
        short,long = knowledge.observed_comparisons(self.db,TARGET)
        self.assertEqual(short['similar']['missing'],1)
        self.assertEqual(long['similar']['total'],0)

    def test_retrospective_analogue_excludes_audits_and_outcomes_after_cutoff(self):
        version = 'finalized-research-v1'
        earlier = '11111111111111111111111111111111'
        excluded = 'So11111111111111111111111111111111111111112'

        def add(cohort, mint, born, *, status='verified'):
            payload = dict(status=status, chain_time=born, windows=[[0,30],[30,60]],
                           features=dict(total=dict(non_creator_buyers=5),
                                         bins=[dict(net_lamports=1),dict(net_lamports=2)]))
            knowledge.insert(self.db,cohort,mint,'features',payload,'synthetic',age=60,
                             mode='retrospective',version=version)
            for horizon in (60,180):
                knowledge.insert(self.db,cohort,mint,'outcome',
                                 dict(chain_time=born,change_bps=0), 'synthetic', age=60,horizon=horizon,
                                 mode='marginal_curve',version=version)

        add('audit-target',TARGET,1000)
        add('cohort-1',OLDER,900)
        add('cohort-2',OLDER,900)
        add('cohort-2',earlier,750,status='unavailable')
        add('audit-excluded',excluded,600)
        short,long = knowledge.contract(self.db,TARGET)['retrospective_comparisons']
        self.assertEqual(short['members'],[OLDER])
        self.assertEqual(short['baseline']['total'],1)
        self.assertEqual(short['similar']['flat'],1)
        self.assertEqual(long['baseline']['total'],0)
        self.assertEqual(len(knowledge.population(self.db)),2)
