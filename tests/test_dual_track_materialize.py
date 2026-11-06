"""Offline unit tests for dual-track materialization helper.

Verifies:
- Track 1 (standard single-epoch benchmark) and Track 2 (piecewise multi-epoch recovery)
  populations and denominators remain strictly disjoint and never pooled.
- Exact reproduction of verified cohort invariants across saved batches:
  * Track 1: N = 103 (72 + 24 + 7)
  * Track 2 Outcome-Recovered: N = 87 (23 + 56 + 8)
  * Track 2 Behavior-Complete: N = 93 (24 + 59 + 10)
  * Track 2 Behavior-Only: N = 6 (1 + 3 + 2)
  * Track 2 Unverified Partials: N = 7 (4 + 3 + 0)
  * Graduated AMM Pools: Exactly 4 pools (B1 Ords 7, 18, 137; B2 Ord 106),
    all with 0 vault continuity gaps and status 'verified_continuous'.
"""

from pathlib import Path
import unittest

from suite.research_materialize import (
    materialize_dual_track_cohort,
    materialize_dual_track_all_batches
)


class DualTrackMaterializeTest(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path('work/token-research-suite/research')
        self.b3_db = self.base_dir / 'batch-100-03' / 'pipeline.sqlite'

    def test_single_batch_dual_track_materialization_b3(self):
        """Test dual-track materialization on batch-100-03."""
        if not self.b3_db.exists():
            self.skipTest('batch-100-03 database not found')

        res = materialize_dual_track_cohort(self.b3_db, batch_name='batch-100-03')
        self.assertEqual(res['batch'], 'batch-100-03')
        self.assertEqual(res['total_jobs'], 17)
        self.assertTrue(res['pooling_prohibited'])

        # Track 1 Benchmark invariants
        t1 = res['track_1']
        self.assertEqual(t1['count'], 7)
        self.assertEqual(t1['denominator'], 7)
        self.assertEqual(len(t1['benchmark_complete']), 7)
        for item in t1['benchmark_complete']:
            self.assertEqual(item['track'], 'track_1_benchmark')
            self.assertEqual(item['coverage'], 'complete')

        # Track 2 Piecewise recovery invariants
        t2 = res['track_2']
        self.assertEqual(t2['total_partials_count'], 10)
        self.assertEqual(t2['outcome_recovered_count'], 8)
        self.assertEqual(t2['behavior_complete_count'], 10)
        self.assertEqual(t2['behavior_only_count'], 2)
        self.assertEqual(t2['unverified_count'], 0)
        self.assertEqual(t2['denominator_outcomes'], 8)
        self.assertEqual(t2['denominator_behavior'], 10)

        # Invariant: Disjoint populations
        t1_mints = {x['mint'] for x in t1['benchmark_complete']}
        t2_mints = {x['mint'] for x in t2['behavior_complete']}
        self.assertTrue(t1_mints.isdisjoint(t2_mints))

    def test_cross_batch_dual_track_invariants(self):
        """Verify full dual-track reproduction across all 3 saved batches."""
        res = materialize_dual_track_all_batches(self.base_dir)
        totals = res['totals']

        # Population sizes
        self.assertEqual(totals['total_jobs'], 203)  # 100 + 86 + 17
        self.assertEqual(totals['track_1_benchmark_complete'], 103)
        self.assertEqual(totals['track_2_total_partials'], 100)
        self.assertEqual(totals['track_2_outcome_recovered'], 87)
        self.assertEqual(totals['track_2_behavior_complete'], 93)
        self.assertEqual(totals['track_2_behavior_only'], 6)
        self.assertEqual(totals['track_2_unverified'], 7)

        # AMM Pool invariants
        self.assertEqual(totals['graduated_amm_pools_count'], 4)
        self.assertEqual(totals['graduated_amm_continuous_count'], 4)

        # Verify per-batch details
        b1 = res['batches']['batch-100-01']
        self.assertEqual(b1['track_1']['count'], 72)
        self.assertEqual(b1['track_2']['total_partials_count'], 28)
        self.assertEqual(b1['track_2']['outcome_recovered_count'], 23)
        self.assertEqual(b1['track_2']['behavior_complete_count'], 24)
        self.assertEqual(b1['track_2']['behavior_only_count'], 1)
        self.assertEqual(b1['track_2']['unverified_count'], 4)
        self.assertEqual(b1['track_2']['graduated_amm_pools_count'], 3)

        b2 = res['batches']['batch-100-02']
        self.assertEqual(b2['track_1']['count'], 24)
        self.assertEqual(b2['track_2']['total_partials_count'], 62)
        self.assertEqual(b2['track_2']['outcome_recovered_count'], 56)
        self.assertEqual(b2['track_2']['behavior_complete_count'], 59)
        self.assertEqual(b2['track_2']['behavior_only_count'], 3)
        self.assertEqual(b2['track_2']['unverified_count'], 3)
        self.assertEqual(b2['track_2']['graduated_amm_pools_count'], 1)

        b3 = res['batches']['batch-100-03']
        self.assertEqual(b3['track_1']['count'], 7)
        self.assertEqual(b3['track_2']['total_partials_count'], 10)
        self.assertEqual(b3['track_2']['outcome_recovered_count'], 8)
        self.assertEqual(b3['track_2']['behavior_complete_count'], 10)
        self.assertEqual(b3['track_2']['behavior_only_count'], 2)
        self.assertEqual(b3['track_2']['unverified_count'], 0)
        self.assertEqual(b3['track_2']['graduated_amm_pools_count'], 0)

        # Verify AMM pools details
        amm_pools = [
            p for b in res['batches'].values()
            for p in b['track_2']['graduated_amm_pools']
        ]
        self.assertEqual(len(amm_pools), 4)
        for pool_info in amm_pools:
            analysis = pool_info['analysis']
            self.assertEqual(analysis['vault_continuity_gaps'], 0)
            self.assertEqual(analysis['vault_continuity_status'], 'verified_continuous')
            self.assertEqual(analysis['unresolved_swaps_count'], 0)
            self.assertTrue(analysis['initial_handoff_verified'])

        # Strict pooling prohibition check
        self.assertTrue(res['pooling_prohibited'])


if __name__ == '__main__':
    unittest.main()
