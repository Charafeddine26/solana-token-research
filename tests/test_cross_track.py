"""Unit tests for cross-track empirical comparison engine (suite/cross_track.py)."""
import unittest

from suite.cross_track import (
    cliffs_delta,
    compute_cross_track_metrics,
    is_persistent,
    load_track1_launches,
    load_track2_launches,
    mann_whitney_u,
    stats,
)


class CrossTrackTests(unittest.TestCase):
    def test_stats_math(self):
        # Empty array
        s0 = stats([])
        self.assertEqual(s0['n'], 0)
        self.assertEqual(s0['mean'], 0.0)

        # Single element
        s1 = stats([42.0])
        self.assertEqual(s1['n'], 1)
        self.assertEqual(s1['mean'], 42.0)
        self.assertEqual(s1['median'], 42.0)
        self.assertEqual(s1['std'], 0.0)

        # Known array
        arr = [1.0, 2.0, 3.0, 4.0, 5.0]
        s = stats(arr)
        self.assertEqual(s['n'], 5)
        self.assertAlmostEqual(s['mean'], 3.0)
        self.assertAlmostEqual(s['median'], 3.0)
        self.assertAlmostEqual(s['q25'], 2.0)
        self.assertAlmostEqual(s['q75'], 4.0)
        self.assertAlmostEqual(s['iqr'], 2.0)

    def test_cliffs_delta_and_mann_whitney(self):
        # Perfectly separated groups
        g1 = [1, 2, 3]
        g2 = [10, 20, 30]
        self.assertAlmostEqual(cliffs_delta(g2, g1), 1.0)
        self.assertAlmostEqual(cliffs_delta(g1, g2), -1.0)

        # Identical groups
        self.assertAlmostEqual(cliffs_delta([1, 2, 3], [1, 2, 3]), 0.0)

        # Mann-Whitney U test on separated groups
        ux, uy, z, p = mann_whitney_u(g1, g2)
        self.assertLess(p, 0.05)

    def test_track1_and_track2_cohort_counts(self):
        t1 = load_track1_launches()
        t2 = load_track2_launches()
        self.assertEqual(len(t1), 103, "Track 1 benchmark must contain exactly 103 comparable launches")
        self.assertEqual(len(t2), 84, "Track 2 recovered active cohort must contain exactly 84 launches")

        # Verify batch allocations in Track 1
        b_t1 = [x['batch'] for x in t1]
        self.assertEqual(b_t1.count('batch-100-01'), 72)
        self.assertEqual(b_t1.count('batch-100-02'), 24)
        self.assertEqual(b_t1.count('batch-100-03'), 7)

        # Verify batch allocations in Track 2
        b_t2 = [x['batch'] for x in t2]
        self.assertEqual(b_t2.count('batch-100-01'), 22)
        self.assertEqual(b_t2.count('batch-100-02'), 55)
        self.assertEqual(b_t2.count('batch-100-03'), 7)

    def test_selection_bias_empirical_findings(self):
        metrics = compute_cross_track_metrics()

        # Inactivity rate: Track 1 has ~40% zero-trade launches, Track 2 has 0%
        self.assertEqual(metrics['inactivity_60']['t2_count'], 0)
        self.assertGreater(metrics['inactivity_60']['t1_pct'], 0.35)

        # Trade volume effect size: Cliff's delta > 0.70 (very large effect)
        self.assertGreater(metrics['features']['trades_60']['cliff_delta'], 0.70)
        self.assertLess(metrics['features']['trades_60']['mw_p'], 1e-10)

        # Prior-buyer selling prevalence: Track 2 has > 95% selling vs Track 1 < 50%
        self.assertGreater(metrics['pbs']['t2_pct'], 0.95)
        self.assertLess(metrics['pbs']['t1_pct'], 0.50)

        # Creator dumping: Track 2 creator dump rate > 60% vs Track 1 < 15%
        self.assertGreater(metrics['creator_dump']['t2_pct'], 0.60)
        self.assertLess(metrics['creator_dump']['t1_pct'], 0.15)

    def test_persistent_flow_reversal_in_active_market(self):
        metrics = compute_cross_track_metrics()

        # In Track 2, persistent flow produces severe price collapse at +180s
        t2_pers_60_180 = metrics['outcomes']['60+180']['t2_pers']
        self.assertLess(t2_pers_60_180['mean'], -2000.0)
        self.assertLess(t2_pers_60_180['median'], -2000.0)

        # Across all batches in Track 2, 60+180 persistent mean is consistently negative
        for b_name, b_data in metrics['t2_batches'].items():
            self.assertLess(b_data['60+180_pers']['mean'], -1000.0)

    def test_track_isolation_guarantee(self):
        # Ensure that no token mint is simultaneously in Track 1 and Track 2
        t1 = load_track1_launches()
        t2 = load_track2_launches()
        mints1 = {x['mint'] for x in t1}
        mints2 = {x['mint'] for x in t2}
        intersection = mints1.intersection(mints2)
        self.assertEqual(len(intersection), 0, "Track 1 and Track 2 mints must be strictly mutually exclusive")


if __name__ == '__main__':
    unittest.main()
