"""Synthetic scenario tests plus independent checks of the tracked v3 replay pair."""

from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import unittest

from scripts.audit_execution_replay import fixture_cash_check
from suite.execution_model import (
    Boundary, FeeTier, HistoricalFees, HistoricalPath, HistoricalPermissions,
    HistoricalState, LegCosts, LegEvidence, MECHANICS, REFERENCE_POSITION,
    Reserves, Scenario, VARIANT, quote, round_trip,
)
from suite.execution_observed import replay_observed_v3


def synthetic_leg(second, slot):
    at = Boundary('synthetic-mint', 'synthetic-curve', second, slot, 0)
    state = HistoricalState(at, Reserves(31_000_000_000, 1_038_387_096_774_194,
                                        1_000_000_000, 758_487_096_774_194),
                            900_000_000_000_000, 1_000_000_000, False, ('synthetic-state',))
    fees = HistoricalFees(at, (FeeTier(0, 95, 30),), 5000, True, False, 0, ('synthetic-fees',))
    permissions = HistoricalPermissions(at, VARIANT, 6, MECHANICS, True, True, ('synthetic-permission',))
    return LegEvidence(state, fees, permissions)


class SyntheticExecutionTests(unittest.TestCase):
    def setUp(self):
        self.entry = synthetic_leg(105, 10)
        self.exit = synthetic_leg(165, 20)
        self.path = HistoricalPath(self.entry.state.at, self.exit.state.at, True, True,
                                   ('synthetic-ordered-history',))
        costs = LegCosts(5000, 0, 0, 0, 0, 0)
        self.scenario = Scenario(100, 60, costs, costs, 1000)

    def test_buy_sell_round_trip_and_costs(self):
        costs = LegCosts(5000, 12_000, 4000, 2_000_000, 1000, 5000)
        scenario = replace(self.scenario, entry_costs=costs)
        result = round_trip(self.entry, self.exit, self.path, scenario)
        self.assertEqual(result['status'], 'supported')
        buy, sell = (result[leg]['quote'] for leg in ('entry', 'exit'))
        self.assertEqual(buy['token_raw'], sell['token_raw'])
        self.assertEqual(buy['post_trade_reserves'].real_sol, 1_000_000_000 + buy['gross_lamports'])
        self.assertEqual(buy['post_trade_reserves'].real_tokens,
                         self.entry.state.reserves.real_tokens - buy['token_raw'])
        self.assertLessEqual(buy['trade_lamports'], REFERENCE_POSITION)
        self.assertEqual(sell['gross_lamports'],
                         sell['token_raw'] * 31_000_000_000 // (1_038_387_096_774_194 + sell['token_raw']))
        self.assertGreater(buy['price_impact'], 0)
        self.assertEqual(result['gross_pnl_lamports'], sell['gross_lamports'] - buy['gross_lamports'])
        outlay = buy['trade_lamports'] + costs.total
        net = sell['trade_lamports'] - scenario.exit_costs.total - outlay
        self.assertEqual(result['net_pnl_lamports'], net)
        self.assertEqual(result['net_return'], Fraction(net, outlay))
        self.assertIn('synthetic-ordered-history', result['evidence_refs'])
        self.assertEqual(result['entry']['kind'], 'hypothetical_delayed_fill')

    def test_buy_rounds_each_fee_on_pre_correction_amount(self):
        # 34,533 -> initial net 34,106 -> fees 325 and 103 -> corrected 34,105.
        result = quote(self.entry, 'buy', 34_533)
        self.assertEqual(result['gross_lamports'], 34_105)
        self.assertEqual(result['fees_lamports'], {'protocol': 325, 'creator': 103,
                                                  'buyback_in_protocol': 162})
        self.assertEqual(result['trade_lamports'], 34_533)
        self.assertEqual(result['token_raw'], 34_104 * 1_038_387_096_774_194 // (31_000_000_000 + 34_104))
        self.assertEqual(quote(self.entry, 'buy', 1)['status'], 'unavailable')

    def test_insufficient_real_reserves_and_completion(self):
        buy = quote(self.entry, 'buy', REFERENCE_POSITION)
        depth = buy['token_raw']
        for reserve, reason in ((depth - 1, 'insufficient_real_tokens_or_synthetic_migration'),
                                (depth, 'purchase_would_complete_curve')):
            state = replace(self.entry.state, reserves=replace(self.entry.state.reserves, real_tokens=reserve))
            self.assertIn(reason, quote(replace(self.entry, state=state), 'buy', REFERENCE_POSITION)['reasons'])
        state = replace(self.exit.state, reserves=replace(self.exit.state.reserves, real_sol=0))
        self.assertIn('insufficient_real_sol', quote(replace(self.exit, state=state), 'sell', depth)['reasons'])

    def test_configuration_changes_between_legs_and_tier_boundary(self):
        r = self.exit.state.reserves
        cap = r.virtual_sol * 1_000_000_000_000_000 // r.virtual_tokens
        tiers = (FeeTier(0, 20, 10), FeeTier(cap, 100, 25), FeeTier(cap + 1, 200, 30))
        fees = replace(self.exit.fees, tiers=tiers,
                       creator_fee_configurable=True, curve_creator_bps=50)
        result = round_trip(self.entry, replace(self.exit, fees=fees), self.path, self.scenario)
        self.assertEqual(result['entry']['quote']['effective_rates_bps'], (95, 30, 5000))
        self.assertEqual(result['exit']['quote']['effective_rates_bps'], (100, 50, 5000))
        no_creator = replace(fees, has_creator=False)
        result = quote(replace(self.exit, fees=no_creator), 'sell', 10_000_000_000)
        self.assertEqual(result['effective_rates_bps'], (100, 0, 5000))

    def test_unverified_split_or_exact_input_cash_residual(self):
        fees = replace(self.entry.fees, buyback_bps=2000)
        self.assertIn('unsupported_buyback_split',
                      quote(replace(self.entry, fees=fees), 'buy', REFERENCE_POSITION)['reasons'])
        result = quote(self.entry, 'buy', 2026)
        self.assertEqual(result['reasons'], ('unverified_exact_input_budget_residual',))

    def test_conflicting_witnesses_at_same_transaction_position(self):
        same_order = synthetic_leg(165, 10)
        path = replace(self.path, exit=same_order.state.at)
        self.assertEqual(round_trip(self.entry, same_order, path, self.scenario)['status'], 'supported')
        cases = (
            replace(same_order, state=replace(same_order.state, spendable_sol=1_000_000_001)),
            replace(same_order, state=replace(same_order.state, vault_tokens=900_000_000_000_001)),
            replace(same_order, fees=replace(same_order.fees, tiers=(*same_order.fees.tiers,
                                                                   FeeTier(10**15, 100, 40)))),
        )
        for exit_evidence in cases:
            result = round_trip(self.entry, exit_evidence, path, self.scenario)
            self.assertEqual(result['reasons'], ('conflicting_state_at_same_order',))
            self.assertNotIn('net_pnl_lamports', result)

    def test_missing_exit_fees_preserve_entry_without_return(self):
        result = round_trip(self.entry, replace(self.exit, fees=None), self.path, self.scenario)
        self.assertEqual(result['entry']['status'], 'supported')
        self.assertEqual(result['exit']['status'], 'unavailable')
        self.assertIn('missing_historical_fee_configuration', result['reasons'])
        self.assertNotIn('net_pnl_lamports', result)
        missing = quote(LegEvidence(), 'buy', REFERENCE_POSITION)
        self.assertEqual(len(missing['reasons']), 3)

    def test_inconsistent_evidence_and_unsupported_permissions(self):
        mismatched = replace(self.entry, fees=self.exit.fees)
        self.assertIn('inconsistent_fee_configuration_boundary', quote(mismatched, 'buy', 50_000)['reasons'])
        missing_proof = replace(self.entry, fees=replace(self.entry.fees, refs=()))
        self.assertIn('missing_historical_fee_configuration', quote(missing_proof, 'buy', 50_000)['reasons'])
        impossible = replace(self.entry, state=replace(self.entry.state, vault_tokens=1))
        self.assertIn('inconsistent_reserves_or_vault', quote(impossible, 'buy', 50_000)['reasons'])
        restricted = replace(self.entry.permissions, buy_allowed=False, variant='cashback')
        reasons = quote(replace(self.entry, permissions=restricted), 'buy', 50_000)['reasons']
        self.assertIn('historical_trade_permission_unverified_or_denied', reasons)
        self.assertIn('unsupported_variant_or_deployment', reasons)

    def test_path_barrier_delay_and_ambiguous_timing(self):
        for path, reason in ((None, 'missing_ordered_path_evidence'),
                             (replace(self.path, uninterrupted=False), 'unsupported_transition_or_gap'),
                             (replace(self.path, timing_resolved=False), 'ambiguous_insertion_timing')):
            result = round_trip(self.entry, self.exit, path, self.scenario)
            self.assertEqual(result['status'], 'unavailable')
            self.assertIn(reason, result['reasons'])
            self.assertEqual(result['exit']['kind'], 'historical_state_quote')
        delayed = round_trip(self.entry, self.exit, self.path, replace(self.scenario, exit_delay_seconds=6))
        self.assertIn('exit_delay_boundary_mismatch', delayed['reasons'])

    def test_position_limit_slippage_and_network_fees_are_separate(self):
        result = round_trip(self.entry, self.exit, self.path, replace(self.scenario, max_liquidity_share_bps=1))
        self.assertIn('position_exceeds_scenario_liquidity_limit', result['reasons'])
        result = round_trip(self.entry, self.exit, self.path, replace(self.scenario, min_exit_lamports=REFERENCE_POSITION))
        self.assertIn('slippage_limit_exceeded', result['reasons'])
        self.assertEqual(result['exit']['quote']['status'], 'supported')
        tiny = round_trip(self.entry, self.exit, self.path, replace(self.scenario, position_lamports=1000))
        self.assertEqual(tiny['status'], 'supported')
        self.assertLess(tiny['net_return'], -1)
        self.assertGreater(tiny['exit']['wallet_outlay_lamports'], 0)


class SavedV3ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'fixtures/live-v3.json'
        cls.buy, cls.sell = [row['transaction'] for row in json.loads(path.read_bytes())]

    def test_saved_pair_instruction_quantities_and_cash(self):
        buy, = replay_observed_v3(self.buy)
        sell, = replay_observed_v3(self.sell, {'2': buy['post_reserves']})
        self.assertEqual((buy['status'], sell['status']), ('supported', 'supported'))
        self.assertEqual(buy['token_raw'], 38_850_947_065_560)
        self.assertEqual(buy['trade_lamports'], 1_220_000_000)
        self.assertEqual(sell['trade_lamports'], 1_189_876_541)
        self.assertEqual(sell['prestate_basis'], 'separate_anchor')
        self.assertTrue(fixture_cash_check(self.buy, buy)['reconciled'])
        self.assertTrue(fixture_cash_check(self.sell, sell)['reconciled'])

    def test_failed_saved_shape_is_not_a_fill(self):
        # Synthetic failed variant, even with stale or misleading inner events.
        tx = deepcopy(self.buy)
        tx['meta']['err'] = {'InstructionError': [3, {'Custom': 6004}]}
        result, = replay_observed_v3(tx)
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(result['reasons'], ('transaction_failed',))
        self.assertEqual(result['network_fee_lamports'], 3_505_000)
        self.assertNotIn('trade_lamports', result)

    def test_observed_transfer_checks_mint_and_decimals(self):
        for key in ('mint', 'decimals'):
            tx = deepcopy(self.buy)
            for group in tx['meta']['innerInstructions']:
                for ix in group['instructions']:
                    parsed = ix.get('parsed', {})
                    if parsed.get('type') == 'transferChecked':
                        if key == 'mint':
                            parsed['info']['mint'] = '11111111111111111111111111111111'
                        else:
                            parsed['info']['tokenAmount']['decimals'] = 9
            result, = replay_observed_v3(tx)
            self.assertEqual(result['reasons'], ('token_transfer_mismatch_or_missing',))

    def test_observed_buy_checks_native_curve_transfer(self):
        tx = deepcopy(self.buy)
        for group in tx['meta']['innerInstructions']:
            for ix in group['instructions']:
                parsed = ix.get('parsed', {})
                if parsed.get('type') == 'transfer' and 'lamports' in parsed['info']:
                    parsed['info']['lamports'] -= 1
        result, = replay_observed_v3(tx)
        self.assertEqual(result['reasons'], ('buy_sol_transfer_mismatch_or_missing',))

    def test_missing_status_and_inconsistent_anchor(self):
        tx = deepcopy(self.buy)
        del tx['meta']['err']
        result, = replay_observed_v3(tx)
        self.assertEqual(result['reasons'], ('missing_transaction_status',))
        result, = replay_observed_v3(self.sell, {'2': Reserves(100, 100, 10, 10)})
        self.assertEqual(result['reasons'], ('independent_prestate_mismatch',))
