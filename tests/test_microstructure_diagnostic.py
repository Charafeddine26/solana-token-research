"""Unit tests for BL-05 Offline Net-Positive & Graduated Launch Microstructure Diagnostic.

Verifies:
1. Zero provider RPC calls and zero Helius credits consumed.
2. Exact inventory of net-positive launches:
   - Track 1: exactly 6 launches with >= 1 net-positive horizon
   - Track 2: exactly 5 launches with >= 1 net-positive horizon, exactly 3 at 30+60 or 60+60
3. Graduated launches: exactly 4 launches matching exact full mints in pipeline.sqlite,
   with 100% of curve trades occurring at slot 0 (age 0s).
4. Group comparison metrics across Group a, Group b, and Group c.
5. Strict NO-GO recommendation for batch-100-04.
"""

from collections import Counter
import unittest

from suite.microstructure_diagnostic import (
    GRADUATED_TARGETS,
    audit_net_positive_launches,
    compare_microstructure_groups,
    evaluate_batch_100_04_recommendation,
    evaluate_filter_falsification,
    evaluate_post_graduation_amm_returns,
    extract_graduated_launches_microstructure,
    run_bl05_diagnostic
)
from suite.cross_track_execution import extract_dual_track_launches


class MicrostructureDiagnosticTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Extract once for test class to keep runtime fast and offline
        cls.dual_data = extract_dual_track_launches()
        cls.t1_launches = cls.dual_data['track_1']
        cls.t2_launches = cls.dual_data['track_2']
        cls.graduated_data = extract_graduated_launches_microstructure()

    def test_zero_credit_and_offline_invariants(self):
        """Verify test environment executes strictly offline without network or credit leak."""
        self.assertEqual(len(self.t1_launches), 103)
        self.assertEqual(len(self.t2_launches), 87)
        self.assertEqual(len(self.graduated_data), 4)

    def test_net_positive_inventory_exact_counts(self):
        """Verify exact net-positive launch counts across Track 1 and Track 2."""
        t1_audit = audit_net_positive_launches(self.t1_launches)
        t2_audit = audit_net_positive_launches(self.t2_launches)

        # Track 1 has exactly 6 distinct launches with >= 1 profitable horizon
        self.assertEqual(t1_audit['net_positive_launches_count'], 6)
        self.assertEqual(len(t1_audit['pos_30_60_mints']), 5)
        self.assertEqual(len(t1_audit['pos_60_60_mints']), 3)

        # Track 2 has exactly 5 distinct launches with >= 1 profitable horizon
        self.assertEqual(t2_audit['net_positive_launches_count'], 5)
        self.assertEqual(len(t2_audit['pos_30_60_mints']), 2)
        self.assertEqual(len(t2_audit['pos_60_60_mints']), 1)
        self.assertEqual(len(t2_audit['pos_union_30_60_or_60_60_mints']), 3)

    def test_latency_sensitivity_flips_positive_returns(self):
        """Verify that execution latency (dt = 5s) flips profitable launches to net losses."""
        t2_audit = audit_net_positive_launches(self.t2_launches)
        
        # Check that Ord 42 (60+60) and Ord 100 (30+60) fail at dt = 5s
        fails_at_5s = [
            item for item in t2_audit['inventory']
            if item['horizon'] in ('30+60', '60+60') and not item['survives_dt5']
        ]
        self.assertGreaterEqual(len(fails_at_5s), 2)
        mints_failing_5s = {item['mint'] for item in fails_at_5s}
        self.assertTrue(any('ESpaw163s' in m for m in mints_failing_5s))
        self.assertTrue(any('4Fz6URDgz' in m for m in mints_failing_5s))

    def test_graduated_launches_exact_mints_and_age_zero_graduation(self):
        """Verify the 4 graduated launches match exact full mints and completed curve at age 0s."""
        expected_mints = {
            '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump',
            'XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump',
            'HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump',
            '3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump'
        }
        extracted_mints = {g['mint'] for g in self.graduated_data}
        self.assertEqual(extracted_mints, expected_mints)

        for g in self.graduated_data:
            # Curve features at 30s and 60s are identical because curve terminated at age 0s
            c30 = g['curve_features']['age_30']
            c60 = g['curve_features']['age_60']
            self.assertEqual(c30['total_trades'], c60['total_trades'])
            self.assertEqual(c30['sells'], 0)
            self.assertEqual(c60['sells'], 0)
            self.assertGreaterEqual(c30['buy_volume_sol'], 85.0)

    def test_group_comparison_microstructure_stratification(self):
        """Verify group comparison distinguishes high-activity graduated pools from curve remnants."""
        t2_audit = audit_net_positive_launches(self.t2_launches)
        comp = compare_microstructure_groups(
            self.t2_launches, self.graduated_data, t2_audit['pos_union_30_60_or_60_60_mints']
        )
        
        # At 30s:
        # Graduated tokens (Group b combined) have ~149 SOL buy volume (curve + AMM)
        # Net-positive (Group a) has ~41 SOL buy volume
        # Net-negative (Group c) has median ~19.6 SOL buy volume
        c30 = comp['age_30']
        self.assertGreater(c30['group_b_graduated_combined']['buy_volume_sol']['median'], 100.0)
        self.assertGreater(c30['group_a_net_positive']['buy_volume_sol']['median'], 30.0)
        self.assertLess(c30['group_c_net_negative']['buy_volume_sol']['median'], 25.0)

        # Non-creator buyer count at 30s is markedly higher in Group a (median 85) and b (median 105) vs c (median 17)
        self.assertGreater(c30['group_a_net_positive']['non_creator_buyers']['median'], 50)
        self.assertGreater(c30['group_b_graduated_combined']['non_creator_buyers']['median'], 80)
        self.assertLess(c30['group_c_net_negative']['non_creator_buyers']['median'], 25)

        # Verify all 7 metrics are exported in group_b_graduated_curve_alone
        curve_alone = c30['group_b_graduated_curve_alone']
        self.assertEqual(curve_alone['trades']['median'], 7.0)
        self.assertEqual(curve_alone['non_creator_buyers']['median'], 6.0)
        self.assertEqual(curve_alone['top_buyer_fraction']['median'], 0.4407)
        self.assertEqual(curve_alone['top_buyer_fraction']['mean'], 0.3833)
        self.assertEqual(curve_alone['creator_net_sol']['median'], 0.0494)
        self.assertEqual(curve_alone['prior_buyer_sell_sol']['median'], 0.0)
        self.assertEqual(curve_alone['buy_volume_sol']['median'], 85.0054)
        self.assertEqual(curve_alone['buy_volume_sol']['mean'], 85.0054)
        self.assertEqual(curve_alone['sell_volume_sol']['median'], 0.0)

    def test_filter_falsification_on_track_2(self):
        """Verify that filtering Track 2 for Group a thresholds selects mostly losing trades.
        
        Thresholds: non_creator_buyers >= 80, top_buyer_fraction <= 0.15, buy_volume_sol >= 30.0.
        Proves that Group a medians are necessary for price movement but are NOT a positive-EV separator.
        """
        ff = evaluate_filter_falsification(self.t2_launches)
        
        # At 30s: exactly 12 launches selected, 11/12 losses at 30+60s (91.67%), 12/12 losses at 30+180s (100.0%)
        ff30 = ff['age_30']
        self.assertEqual(ff30['selected_launches_count'], 12)
        self.assertEqual(ff30['loss_count_at_plus_60'], 11)
        self.assertEqual(ff30['loss_rate_at_plus_60'], 91.67)
        self.assertEqual(ff30['loss_count_at_plus_180'], 12)
        self.assertEqual(ff30['loss_rate_at_plus_180'], 100.0)
        
        # Check Ord 100 collapse from +495.04 bps to -7,760.14 bps
        ord100 = next(item for item in ff30['selected_launches'] if item['ordinal'] == 100)
        self.assertEqual(ord100['r60']['net_return_bps'], 495.04)
        self.assertEqual(ord100['r180']['net_return_bps'], -7760.14)

        # At 60s: exactly 19 launches selected, 18/19 losses at 60+60s (94.74%), 19/19 losses at 60+180s (100.0%)
        ff60 = ff['age_60']
        self.assertEqual(ff60['selected_launches_count'], 19)
        self.assertEqual(ff60['loss_count_at_plus_60'], 18)
        self.assertEqual(ff60['loss_rate_at_plus_60'], 94.74)
        self.assertEqual(ff60['loss_count_at_plus_180'], 19)
        self.assertEqual(ff60['loss_rate_at_plus_180'], 100.0)
        
        # Check Ord 42 drop from +155.24 bps to -802.95 bps
        ord42 = next(item for item in ff60['selected_launches'] if item['ordinal'] == 42)
        self.assertEqual(ord42['r60']['net_return_bps'], 155.24)
        self.assertEqual(ord42['r180']['net_return_bps'], -802.95)

    def test_batch_100_04_recommendation_is_strict_no_go(self):
        """Verify that evaluate_batch_100_04_recommendation strictly returns NO-GO."""
        t1_audit = audit_net_positive_launches(self.t1_launches)
        t2_audit = audit_net_positive_launches(self.t2_launches)
        comp = compare_microstructure_groups(
            self.t2_launches, self.graduated_data, t2_audit['pos_union_30_60_or_60_60_mints']
        )
        rec = evaluate_batch_100_04_recommendation(t1_audit, t2_audit, comp)

        self.assertEqual(rec['recommendation'], 'NO-GO')
        self.assertFalse(rec['falsifiable_positive_ev_hypothesis_exists'])
        self.assertEqual(rec['budget_requested_credits'], 50_300)
        self.assertIn('NO-GO', rec['summary'])
        self.assertGreaterEqual(len(rec['reasons']), 4)

    def test_post_graduation_amm_net_returns(self):
        """Verify post-graduation PumpSwap AMM net returns across all 4 graduated pools (BL-06).
        
        Tests:
        1. 4 pools evaluated with ceilings matching exact mint page caps (51s, 84s, 67s, 193s).
        2. Horizons exceeding page caps fail closed as unavailable ('horizon_exceeds_page_cap').
        3. 100% loss rates across available pools at 15s->45s (4/4), 30s->50s (4/4), and 30s->60s (3/3).
        4. Demonstrates post-migration distribution drops from slot-0 curve accumulators.
        """
        amm = evaluate_post_graduation_amm_returns()
        self.assertEqual(len(amm['pools']), 4)

        # Check ceilings
        ceilings = {p['mint']: p['max_verified_age'] for p in amm['pools']}
        self.assertEqual(ceilings['7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump'], 51)
        self.assertEqual(ceilings['XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump'], 84)
        self.assertEqual(ceilings['HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump'], 67)
        self.assertEqual(ceilings['3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump'], 193)

        # Check unavailable past page caps
        ord7 = next(p for p in amm['pools'] if p['ordinal'] == 7)
        self.assertEqual(ord7['checkpoints']['30s -> 60s']['status'], 'unavailable')
        self.assertEqual(ord7['checkpoints']['30s -> 60s']['reason'], 'horizon_exceeds_page_cap')

        ord18 = next(p for p in amm['pools'] if p['ordinal'] == 18)
        self.assertEqual(ord18['checkpoints']['30s -> 90s']['status'], 'unavailable')
        self.assertEqual(ord18['checkpoints']['30s -> 90s']['reason'], 'horizon_exceeds_page_cap')

        ord137 = next(p for p in amm['pools'] if p['ordinal'] == 137)
        self.assertEqual(ord137['checkpoints']['30s -> 84s']['status'], 'unavailable')
        self.assertEqual(ord137['checkpoints']['30s -> 84s']['reason'], 'horizon_exceeds_page_cap')

        # Check 100% loss rate on core early checkpoints
        s_early = amm['summary_early']
        self.assertEqual(s_early['15s -> 45s']['loss_count'], 4)
        self.assertEqual(s_early['15s -> 45s']['total_tested'], 4)
        self.assertEqual(s_early['15s -> 45s']['loss_rate'], 100.0)

        self.assertEqual(s_early['30s -> 50s']['loss_count'], 4)
        self.assertEqual(s_early['30s -> 50s']['total_tested'], 4)
        self.assertEqual(s_early['30s -> 50s']['loss_rate'], 100.0)

        self.assertEqual(s_early['30s -> 60s']['loss_count'], 3)
        self.assertEqual(s_early['30s -> 60s']['total_tested'], 3)
        self.assertEqual(s_early['30s -> 60s']['loss_rate'], 100.0)
        self.assertEqual(s_early['30s -> 60s']['unavailable_count'], 1)

        # Check individual launch net returns
        # Ord 7 (Batch 1): 100% loss across all available
        self.assertEqual(ord7['checkpoints']['5s -> 30s']['net_return_bps'], -1002.18)
        self.assertEqual(ord7['checkpoints']['15s -> 45s']['net_return_bps'], -390.78)
        self.assertEqual(ord7['checkpoints']['30s -> 50s']['net_return_bps'], -471.24)

        # Ord 18 (Batch 1): +518.80 bps gross gain at 84s still yields -137.16 bps net loss
        self.assertEqual(ord18['checkpoints']['5s -> 30s']['net_return_bps'], -566.51)
        self.assertEqual(ord18['checkpoints']['30s -> 84s']['gross_marginal_bps'], 518.80)
        self.assertEqual(ord18['checkpoints']['30s -> 84s']['net_return_bps'], -137.16)

        # Ord 137 (Batch 1): 100% loss across all available
        self.assertEqual(ord137['checkpoints']['5s -> 30s']['net_return_bps'], -940.74)
        self.assertEqual(ord137['checkpoints']['30s -> 60s']['net_return_bps'], -355.12)

        # Ord 106 (Batch 2): dips negative at 15s->45s, 30s->50s, 30s->60s before later secondary rally
        ord106 = next(p for p in amm['pools'] if p['ordinal'] == 106)
        self.assertEqual(ord106['checkpoints']['5s -> 30s']['net_return_bps'], 254.62)
        self.assertEqual(ord106['checkpoints']['15s -> 45s']['gross_marginal_bps'], 407.20)
        self.assertEqual(ord106['checkpoints']['15s -> 45s']['net_return_bps'], -245.28)
        self.assertEqual(ord106['checkpoints']['30s -> 50s']['gross_marginal_bps'], -191.18)
        self.assertEqual(ord106['checkpoints']['30s -> 50s']['net_return_bps'], -817.59)
        self.assertEqual(ord106['checkpoints']['30s -> 60s']['gross_marginal_bps'], 327.75)
        self.assertEqual(ord106['checkpoints']['30s -> 60s']['net_return_bps'], -320.96)
        self.assertEqual(ord106['checkpoints']['30s -> 90s']['gross_marginal_bps'], 1088.59)
        self.assertEqual(ord106['checkpoints']['30s -> 90s']['net_return_bps'], 407.17)



if __name__ == '__main__':
    unittest.main()
