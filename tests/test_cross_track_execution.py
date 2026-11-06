"""Unit tests for offline cross-track execution friction and net-return evaluation.

Verifies:
- Accurate simulated round-trip mechanics using exact Pump v3 integer math.
- Correct decomposition of friction drag (curve fees, price impact, fixed tip/priority fees, inclusion delay).
- Strict population disjointness (Track 1 N=103 vs Track 2 N=87) and pooling prohibition.
- Complete collapse of net profitability on opening persistent flow in the active market.
"""

from pathlib import Path
import unittest

from suite.cross_track_execution import (
    DELAYS, HORIZONS, POSITION_SIZES, REGIMES,
    extract_dual_track_launches, get_reserves_at_age,
    simulate_hypothetical_round_trip
)
from suite.execution_model import Reserves


class CrossTrackExecutionTests(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path('work/token-research-suite/research')

    def test_synthetic_hypothetical_execution_and_drag_decomposition(self):
        """Verify round-trip trade math and friction decomposition on a synthetic launch."""
        v_sol = 30_000_000_000
        v_tok = 1_073_000_191_000_000
        mock_launch = dict(
            mint='mock_mint',
            ordinal=1,
            history_coverage_limit=246,
            epochs=[dict(
                epoch_index=0,
                protocol='pump_curve',
                is_anchored=True,
                terminal_barrier=None
            )],
            timeline_anchors=[
                dict(age=0, reserves=(v_sol, v_tok), epoch=0),
                dict(age=60, reserves=(v_sol, v_tok), epoch=0),
                dict(age=120, reserves=(v_sol, v_tok), epoch=0),
            ]
        )

        # Zero price movement, 0.05 SOL position, optimistic regime (30k lamports fixed cost)
        res = simulate_hypothetical_round_trip(
            mock_launch, decision_age=60, horizon=60, dt_in=0, dt_out=0,
            pos_lamports=50_000_000, regime_name='optimistic'
        )

        self.assertEqual(res['status'], 'supported')
        self.assertEqual(res['executable_return_status'], 'unavailable')
        self.assertEqual(res['label'], 'parameterized_hypothetical_simulation')

        # Gross price change is zero
        self.assertEqual(res['gross_marginal_bps'], 0.0)

        # Net return must be negative (curve fee + price impact + fixed costs)
        self.assertLess(res['net_return_bps'], -270.0)
        self.assertGreater(res['net_return_bps'], -290.0)
        self.assertFalse(res['profitable'])

        # Drag decomposition check
        drag = res['drag_components']
        self.assertGreater(drag['curve_fees_bps'], 240.0)
        self.assertLess(drag['curve_fees_bps'], 260.0)
        self.assertGreater(drag['price_impact_bps'], 25.0)
        self.assertLess(drag['price_impact_bps'], 35.0)
        self.assertGreater(drag['fixed_hurdle_bps'], 5.0)
        self.assertLess(drag['fixed_hurdle_bps'], 7.0)

    def test_unavailable_when_epoch_terminated_or_truncated(self):
        """Verify fail-closed behavior when target age hits a barrier or exceeds limit."""
        mock_launch = dict(
            mint='mock_mint_barrier',
            ordinal=2,
            history_coverage_limit=100,
            epochs=[dict(
                epoch_index=0,
                protocol='pump_curve',
                is_anchored=True,
                terminal_barrier=dict(age=75, kind='barrier', reason='modifying_tx')
            )],
            timeline_anchors=[
                dict(age=0, reserves=(30_000_000_000, 1_000_000_000_000_000), epoch=0),
                dict(age=50, reserves=(31_000_000_000, 950_000_000_000_000), epoch=0)
            ]
        )

        # Exit at 120s is past the epoch barrier at 75s and past history limit 100s
        res = simulate_hypothetical_round_trip(
            mock_launch, decision_age=60, horizon=60, dt_in=0, dt_out=0,
            pos_lamports=50_000_000, regime_name='realistic'
        )
        self.assertEqual(res['status'], 'unavailable')
        self.assertEqual(res['executable_return_status'], 'unavailable')
        self.assertIn('exit_reserves_unavailable_or_barrier', res['reasons'])

    def test_regime_and_position_size_hurdle_scaling(self):
        """Verify fixed hurdles scale inversely with position size and penalize small budgets."""
        v_sol = 30_000_000_000
        v_tok = 1_073_000_191_000_000
        mock_launch = dict(
            mint='mock_mint_scale',
            ordinal=3,
            history_coverage_limit=246,
            epochs=[dict(epoch_index=0, protocol='pump_curve', is_anchored=True, terminal_barrier=None)],
            timeline_anchors=[
                dict(age=0, reserves=(v_sol, v_tok), epoch=0),
                dict(age=60, reserves=(v_sol, v_tok), epoch=0),
                dict(age=120, reserves=(v_sol, v_tok), epoch=0)
            ]
        )

        # 0.01 SOL on Realistic regime (fixed cost 2.11M lamports on 10M lamports = ~21.1% hurdle)
        res_01 = simulate_hypothetical_round_trip(
            mock_launch, decision_age=60, horizon=60, dt_in=0, dt_out=0,
            pos_lamports=10_000_000, regime_name='realistic'
        )
        self.assertLess(res_01['net_return_bps'], -2000.0)

        # 0.01 SOL on Pessimistic regime (fixed cost 10.41M lamports on 10M lamports = >100% loss)
        res_01_pess = simulate_hypothetical_round_trip(
            mock_launch, decision_age=60, horizon=60, dt_in=0, dt_out=0,
            pos_lamports=10_000_000, regime_name='pessimistic'
        )
        self.assertLess(res_01_pess['net_return_bps'], -6000.0)

        # 0.10 SOL on Realistic regime (fixed cost 2.11M lamports on 100M lamports = ~2.1% hurdle)
        res_10 = simulate_hypothetical_round_trip(
            mock_launch, decision_age=60, horizon=60, dt_in=0, dt_out=0,
            pos_lamports=100_000_000, regime_name='realistic'
        )
        self.assertGreater(res_10['net_return_bps'], -600.0)
        self.assertLess(res_10['net_return_bps'], -450.0)

    def test_disjoint_cohort_denominators_and_pooling_prohibition(self):
        """Verify extraction across saved batches reproduces exact disjoint denominators."""
        cohorts = extract_dual_track_launches(self.base_dir)

        t1 = cohorts['track_1']
        t2 = cohorts['track_2']
        t2_pers = cohorts['track_2_persistent']

        # Exact population counts
        self.assertEqual(len(t1), 103)
        self.assertEqual(len(t2), 87)
        self.assertEqual(len(t2_pers), 16)

        # Strict disjointness invariant
        t1_mints = {l['mint'] for l in t1}
        t2_mints = {l['mint'] for l in t2}
        self.assertTrue(t1_mints.isdisjoint(t2_mints))

        # Check all launches have valid timeline_anchors
        self.assertTrue(all(len(l.get('timeline_anchors', [])) > 0 for l in t1))
        self.assertTrue(all(len(l.get('timeline_anchors', [])) > 0 for l in t2))

    def test_net_profitability_collapse_on_persistent_flow(self):
        """Verify that opening persistent flow in Track 2 achieves 0% win rate under realistic friction."""
        cohorts = extract_dual_track_launches(self.base_dir)
        t2_pers = cohorts['track_2_persistent']

        # At 60+60s and 60+180s, realistic regime, 0.05 SOL
        sims_60 = [
            simulate_hypothetical_round_trip(
                l, decision_age=60, horizon=60, dt_in=0, dt_out=0,
                pos_lamports=50_000_000, regime_name='realistic'
            )
            for l in t2_pers
        ]
        sims_180 = [
            simulate_hypothetical_round_trip(
                l, decision_age=60, horizon=180, dt_in=0, dt_out=0,
                pos_lamports=50_000_000, regime_name='realistic'
            )
            for l in t2_pers
        ]

        # Both horizons must have 0% win rate
        wins_60 = sum(s['profitable'] for s in sims_60 if s['status'] == 'supported')
        wins_180 = sum(s['profitable'] for s in sims_180 if s['status'] == 'supported')

        self.assertEqual(wins_60, 0)
        self.assertEqual(wins_180, 0)


if __name__ == '__main__':
    unittest.main()
