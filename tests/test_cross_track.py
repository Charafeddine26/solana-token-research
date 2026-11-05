"""Unit tests for cross-track empirical comparison engine (suite/cross_track.py)."""
import unittest

from suite.cross_track import (
    cliffs_delta,
    compute_cross_track_metrics,
    get_pbs_proceeds_sol,
    get_total_sell_proceeds_sol,
    has_prior_buyer_selling,
    has_secondary_selling,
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
        self.assertEqual(len(t2), 87, "Track 2 recovered active cohort must contain exactly 87 launches")

        # Verify batch allocations in Track 1
        b_t1 = [x['batch'] for x in t1]
        self.assertEqual(b_t1.count('batch-100-01'), 72)
        self.assertEqual(b_t1.count('batch-100-02'), 24)
        self.assertEqual(b_t1.count('batch-100-03'), 7)

        # Verify batch allocations in Track 2
        b_t2 = [x['batch'] for x in t2]
        self.assertEqual(b_t2.count('batch-100-01'), 23)
        self.assertEqual(b_t2.count('batch-100-02'), 56)
        self.assertEqual(b_t2.count('batch-100-03'), 8)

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

    def test_cross_track_keeps_pbs_distinct_from_total_sells(self):
        """Verify that Prior-Buyer Selling is strictly distinguished from total secondary sells."""
        # 1. Synthetic case: Launch with secondary sell by non-prior buyer (e.g. creator or airdrop)
        synthetic_launch = {
            'f60': {
                'total': {
                    'sells': 5,
                    'sell_lamports': 10_000_000_000,
                },
                'repeat': {
                    'prior_buyer_sell': {
                        'instructions': 0,
                        'lamports': 0,
                    }
                }
            }
        }
        self.assertFalse(has_prior_buyer_selling(synthetic_launch, 'f60'))
        self.assertEqual(get_pbs_proceeds_sol(synthetic_launch, 'f60'), 0.0)
        self.assertTrue(has_secondary_selling(synthetic_launch, 'f60'))
        self.assertEqual(get_total_sell_proceeds_sol(synthetic_launch, 'f60'), 10.0)

        # 2. Synthetic case: Launch with prior buyer selling only
        synthetic_pbs = {
            'f60': {
                'total': {
                    'sells': 3,
                    'sell_lamports': 4_000_000_000,
                    'repeat': {
                        'prior_buyer_sell': {
                            'instructions': 2,
                            'lamports': 3_000_000_000,
                        }
                    }
                }
            }
        }
        self.assertTrue(has_prior_buyer_selling(synthetic_pbs, 'f60'))
        self.assertEqual(get_pbs_proceeds_sol(synthetic_pbs, 'f60'), 3.0)
        self.assertTrue(has_secondary_selling(synthetic_pbs, 'f60'))
        self.assertEqual(get_total_sell_proceeds_sol(synthetic_pbs, 'f60'), 4.0)

        # 3. Empirical check: compute_cross_track_metrics exposes separate keys with correct accounting
        metrics = compute_cross_track_metrics()
        self.assertIn('pbs', metrics)
        self.assertIn('total_sells', metrics)
        self.assertIn('pbs_proceeds_sol', metrics['features'])
        self.assertIn('total_sell_proceeds_sol', metrics['features'])

        # Total sells volume must be >= PBS proceeds across cohorts
        pbs_med_t2 = metrics['features']['pbs_proceeds_sol']['t2']['median']
        tot_med_t2 = metrics['features']['total_sell_proceeds_sol']['t2']['median']
        self.assertGreater(tot_med_t2, pbs_med_t2)
        self.assertAlmostEqual(pbs_med_t2, 11.20, delta=0.5)
        self.assertAlmostEqual(tot_med_t2, 20.25, delta=0.5)


if __name__ == '__main__':
    unittest.main()
