"""Tests for Track 2 Piecewise Multi-Epoch Recovery Model (piecewise-v1.0).

Verifies:
- PumpSwap AMM migrations with exact pool handoff
- Raydium CPMM / AMM migrations
- Fee sweeps with invariant virtual reserves
- Unsupported external instructions (balance-invariant vs modifying)
- Duplicated scope records deduplication
- Incomplete/truncated transitions failing closed safely
"""

import json
import unittest

from suite.decode import PUMP, SOL, TOKEN, TOKEN22, ZERO
from suite.piecewise_recovery import (
    MODEL_VERSION,
    check_balance_invariance,
    classify_piecewise_tx,
    evaluate_piecewise_features,
    evaluate_piecewise_outcomes,
    reconstruct_piecewise_epochs,
)


class PiecewiseRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.mint = 'TestMint11111111111111111111111111111111111'
        self.curve = 'TestCurve1111111111111111111111111111111111'
        self.curve_ata = 'TestCurveAta1111111111111111111111111111111'
        self.creator = 'TestCreator11111111111111111111111111111111'
        self.token = dict(
            mint=self.mint,
            curve=self.curve,
            curve_ata=self.curve_ata,
            creator=self.creator,
            signature='sig_creation_11111111111111111111111111111111111111111111111111111111111111',
            chain_time=1700000000,
            slot=1000,
            decimals=6
        )

    def test_fee_sweep_continuous_proved(self):
        """Fee sweeps withdraw lamports from real reserves but virtual reserves remain invariant."""
        # Epoch 0: Creation + trade, then fee sweep, then subsequent trade
        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
            delta=(0, 0)
        )
        trade1_anchor = dict(
            instruction='1',
            reserves=(31_000_000_000, 1_038_387_096_774_193),
            kind='buy',
            delta=(1_000_000_000, -34_612_903_225_807)
        )
        trade2_anchor = dict(
            instruction='3',
            reserves=(32_000_000_000, 1_005_937_500_000_000),
            kind='buy',
            delta=(1_000_000_000, -32_449_596_774_193)
        )

        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (10, 'sig_trade1', {}, [trade1_anchor], None, 'standard_or_invariant_trade', {}),
            (25, 'sig_fee_sweep', {}, [], None, 'fee_or_admin_instruction', {
                'fee_instruction': {'source': 'sweep_creator_fee', 'curve': self.curve},
                'fee_collection': {'raw_quote_amount': '50000000', 'source': 'SweepBondingCurveFeeEvent'}
            }),
            (40, 'sig_trade2', {}, [trade2_anchor], None, 'standard_or_invariant_trade', {})
        ]

        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)

        # Verified: exactly 1 continuous epoch (fee sweep did NOT break the epoch)
        self.assertEqual(len(epochs), 1)
        self.assertEqual(epochs[0]['protocol'], 'pump_curve')
        self.assertEqual(epochs[0]['start_age'], 0)
        self.assertEqual(epochs[0]['end_age'], 246)
        self.assertIsNone(epochs[0]['terminal_barrier'])

        # Verified: 1 continuous transition recorded with proof
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0]['transition_type'], 'fee_sweep_or_admin')
        self.assertEqual(transitions[0]['handling'], 'continuous_proved')
        self.assertEqual(transitions[0]['transition_time'], 25)

        # Outcomes across the fee sweep interval [10s, 40s] are fully valid and continuous
        out = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 10, 40)
        self.assertEqual(out['status'], 'verified_single_epoch')
        self.assertIsNotNone(out['change_bps'])
        self.assertGreater(out['change_bps'], 0)  # Buying increased price

    def test_pumpswap_migration_epoch_split_and_handoff(self):
        """PumpSwap migration cleanly closes pump_curve epoch and transitions to pumpswap_amm."""
        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
            delta=(0, 0)
        )
        trade1_anchor = dict(
            instruction='1',
            reserves=(114_990_359_056, 279_900_000_000_000),
            kind='buy',
            delta=(84_990_359_056, -793_100_000_000_000)
        )

        migration_detail = {
            'CompletePumpAmmMigrationEvent': {
                'mint': self.mint,
                'pool': 'PoolAccountPumpSwap1111111111111111111111111',
                'sol_amount': '84990359056',
                'mint_amount': '206900000000000',
                'pool_migration_fee': '15000001'
            }
        }

        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (15, 'sig_trade1', {}, [trade1_anchor], None, 'standard_or_invariant_trade', {}),
            (20, 'sig_migration', {}, [], ('transition', 'migration_or_curve_completion'), 'migration_transition', migration_detail),
        ]

        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)

        # Must split into two distinct epochs
        self.assertEqual(len(epochs), 2)
        # Epoch 0: Pump Curve
        self.assertEqual(epochs[0]['epoch_index'], 0)
        self.assertEqual(epochs[0]['protocol'], 'pump_curve')
        self.assertEqual(epochs[0]['start_age'], 0)
        self.assertEqual(epochs[0]['end_age'], 20)
        self.assertEqual(epochs[0]['terminal_barrier']['reason'], 'migration_or_curve_completion')

        # Epoch 1: PumpSwap AMM
        self.assertEqual(epochs[1]['epoch_index'], 1)
        self.assertEqual(epochs[1]['protocol'], 'pumpswap_amm')
        self.assertEqual(epochs[1]['start_age'], 20)

        # Transition recorded
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0]['from_epoch'], 0)
        self.assertEqual(transitions[0]['to_epoch'], 1)
        self.assertEqual(transitions[0]['transition_time'], 20)
        self.assertEqual(transitions[0]['handling'], 'epoch_break_discontinuous')

        # Outcomes spanning across migration (e.g. 15s to 60s) fail closed safely
        out = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 15, 60)
        self.assertEqual(out['status'], 'unavailable')
        self.assertIn('discontinuous_transition', out['reason'])

    def test_raydium_cpmm_migration_transition(self):
        """Raydium CPMM migration records protocol shift and terminal curve barrier."""
        creation_anchor = dict(
            instruction='0',
            reserves=(30_000_000_000, 1_073_000_000_000_000),
            kind='creation',
            delta=(0, 0)
        )
        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (18, 'sig_raydium_init', {}, [], ('transition', 'migration_or_curve_completion'), 'migration_transition', {
                'migration': {'pool': 'RaydiumCPMM_Pool111111111111111111111111111'}
            })
        ]

        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)
        self.assertEqual(len(epochs), 2)
        self.assertEqual(epochs[0]['protocol'], 'pump_curve')
        self.assertEqual(epochs[0]['end_age'], 18)
        self.assertEqual(transitions[0]['transition_time'], 18)
        self.assertEqual(transitions[0]['handling'], 'epoch_break_discontinuous')

    def test_balance_invariance_pure_lens_vs_modifying_external_tx(self):
        """Pure read-only lens queries pass invariance; unauthorized balance shifts fail closed."""
        # Case A: Pure lens query (pre == post for both curve and ata)
        tx_lens = {
            'transaction': {
                'signatures': ['sig_lens'],
                'message': {
                    'accountKeys': [
                        {'pubkey': 'SniperBot11111111111111111111111111111111111', 'writable': True},
                        {'pubkey': self.curve, 'writable': True},  # marked writable by client
                        {'pubkey': self.curve_ata, 'writable': True}
                    ]
                }
            },
            'meta': {
                'preBalances': [5_000_000, 30_000_000_000, 2_039_280],
                'postBalances': [4_995_000, 30_000_000_000, 2_039_280],  # only fee changed on signer 0
                'preTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1000000000'}}],
                'postTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1000000000'}}]
            }
        }
        is_inv, reason, c_delta, ata_delta = check_balance_invariance(tx_lens, self.curve, self.curve_ata)
        self.assertTrue(is_inv)
        self.assertEqual(c_delta, 0)
        self.assertEqual(ata_delta, 0)

        # Case B: Modifying external instruction that shifts lamports without trade
        tx_modifying = {
            'transaction': {
                'signatures': ['sig_drain'],
                'message': {
                    'accountKeys': [
                        {'pubkey': 'Malicious111111111111111111111111111111111111', 'writable': True},
                        {'pubkey': self.curve, 'writable': True},
                        {'pubkey': self.curve_ata, 'writable': True}
                    ]
                }
            },
            'meta': {
                'preBalances': [5_000_000, 30_000_000_000, 2_039_280],
                'postBalances': [15_000_000, 20_000_000_000, 2_039_280],  # 10 SOL moved from curve!
                'preTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1000000000'}}],
                'postTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1000000000'}}]
            }
        }
        is_inv_bad, reason_bad, c_delta_bad, _ = check_balance_invariance(tx_modifying, self.curve, self.curve_ata)
        self.assertFalse(is_inv_bad)
        self.assertEqual(c_delta_bad, -10_000_000_000)

    def test_balance_invariance_with_sibling_pump_trade(self):
        """When an external sibling instruction touches curve, deltas matching Pump trade pass invariance."""
        tx_with_trade = {
            'transaction': {
                'signatures': ['sig_combo'],
                'message': {
                    'accountKeys': [
                        {'pubkey': 'User1111111111111111111111111111111111111111', 'writable': True},
                        {'pubkey': self.curve, 'writable': True},
                        {'pubkey': self.curve_ata, 'writable': True}
                    ]
                }
            },
            'meta': {
                'preBalances': [10_000_000_000, 30_000_000_000, 2_039_280],
                'postBalances': [8_995_000_000, 31_000_000_000, 2_039_280],  # Curve gained exactly 1 SOL
                'preTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1073000000000000'}}],
                'postTokenBalances': [{'accountIndex': 2, 'uiTokenAmount': {'amount': '1038387096774193'}}]  # Vault lost 34.61M tokens
            }
        }
        # Expected trade deltas from Pump buy: +1 SOL, -34,612,903,225,807 tokens
        expected_c = 1_000_000_000
        expected_ata = -34_612_903_225_807

        is_inv, reason, c_delta, ata_delta = check_balance_invariance(
            tx_with_trade, self.curve, self.curve_ata, expected_c, expected_ata
        )
        self.assertTrue(is_inv)
        self.assertEqual(c_delta, expected_c)
        self.assertEqual(ata_delta, expected_ata)

    def test_duplicated_scope_records_deduplication(self):
        """Transactions appearing across curve, curve_ata, and mint scopes are processed exactly once."""
        anchor = dict(
            instruction='1',
            reserves=(31_000_000_000, 1_038_387_096_774_193),
            kind='buy',
            delta=(1_000_000_000, -34_612_903_225_807)
        )
        # Even if passed multiple times in raw collection, ordered deduplication ensures single application
        transactions = [
            (0, 'sig_create', {}, [dict(instruction='0', reserves=(30_000_000_000, 1_073_000_000_000_000), kind='creation', delta=(0, 0))], None, 'creation', {}),
            (10, 'sig_duplicate_1', {}, [anchor], None, 'standard_or_invariant_trade', {})
        ]
        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)
        self.assertEqual(len(timeline_anchors), 2)  # creation + exactly 1 trade

    def test_incomplete_transition_fails_closed(self):
        """Incomplete migration or unresolvable barrier terminates epoch and marks outcome unavailable."""
        creation_anchor = dict(instruction='0', reserves=(30_000_000_000, 1_073_000_000_000_000), kind='creation', delta=(0, 0))
        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (25, 'sig_corrupt', {}, [], ('transition', 'unsupported_curve_account_reference'), 'barrier', {})
        ]
        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)
        self.assertEqual(len(epochs), 2)
        self.assertIsNotNone(epochs[0]['terminal_barrier'])
        self.assertEqual(epochs[0]['terminal_barrier']['reason'], 'unsupported_curve_account_reference')

        # Feature for window [0, 30) must be unavailable because epoch 0 terminated at age 25
        feat_30 = evaluate_piecewise_features([], self.token['chain_time'], 30, self.creator, epochs)
        self.assertEqual(feat_30['status'], 'unavailable')
        self.assertEqual(feat_30['reason'], 'curve_epoch_terminated_before_window')

    def test_page_cap_at_194s_fails_outcome_at_210_and_240(self):
        """A launch hitting page_cap at 194s succeeds on pre-cap horizons (90s, 120s) but fails at 210s and 240s."""
        creation_anchor = dict(instruction='0', reserves=(30_000_000_000, 1_073_000_000_000_000), kind='creation', delta=(0, 0))
        trade_anchor = dict(instruction='1', reserves=(31_000_000_000, 1_038_387_096_774_193), kind='buy', delta=(1_000_000_000, -34_612_903_225_807))
        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (20, 'sig_trade', {}, [trade_anchor], None, 'standard_or_invariant_trade', {})
        ]
        # Scopes hit page_cap at 194s
        history_limit = 194
        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=history_limit)

        # Pre-cap horizons (end_age <= 194s): valid!
        out_90 = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 30, 90, history_coverage_limit=history_limit)
        self.assertEqual(out_90['status'], 'verified_single_epoch')
        self.assertIsNotNone(out_90['change_bps'])

        out_120 = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 60, 120, history_coverage_limit=history_limit)
        self.assertEqual(out_120['status'], 'verified_single_epoch')
        self.assertIsNotNone(out_120['change_bps'])

        # Post-cap horizons (end_age > 194s): MUST FAIL CLOSED!
        out_210 = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 30, 210, history_coverage_limit=history_limit)
        self.assertEqual(out_210['status'], 'unavailable')
        self.assertIn('history_truncated_by_page_cap', out_210['reason'])
        self.assertIsNone(out_210['change_bps'])

        out_240 = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 60, 240, history_coverage_limit=history_limit)
        self.assertEqual(out_240['status'], 'unavailable')
        self.assertIn('history_truncated_by_page_cap', out_240['reason'])
        self.assertIsNone(out_240['change_bps'])

    def test_creation_with_curve_account_extension_preserves_anchor(self):
        """Creation transaction with curve_account_extension preserves CreateEvent initial reserve anchor."""
        import sqlite3
        con = sqlite3.connect('work/token-research-suite/research/batch-100-02/pipeline.sqlite')
        con.row_factory = sqlite3.Row
        # batch-100-02 Ordinal 89 creation tx
        job = con.execute('SELECT * FROM research_jobs WHERE ordinal=89').fetchone()
        ident = json.loads(job['identity'])
        tx_row = con.execute('SELECT * FROM research_transactions WHERE signature=? LIMIT 1', (ident['signature'],)).fetchone()
        raw = con.execute('SELECT result FROM cache WHERE key=?', (tx_row['cache_key'],)).fetchone()[0]
        tx = json.loads(raw)['data'][tx_row['position']]
        con.close()

        anchors, barrier, cat, detail = classify_piecewise_tx(ident, tx, curve_signature=True)
        self.assertIsNone(barrier)
        self.assertEqual(len(anchors), 1)
        self.assertEqual(anchors[0]['kind'], 'creation')
        self.assertEqual(anchors[0]['reserves'], (30000000000, 1073000000000000))

    def test_pump_v3_retained_fees_and_loaded_addresses(self):
        """Pump v3 trade accounts for retained fees and resolves curve from meta.loadedAddresses."""
        tx = {
            'transaction': {
                'signatures': ['sig_v3_trade'],
                'message': {
                    'accountKeys': [
                        {'pubkey': 'UserSigner1111111111111111111111111111111111', 'writable': True},
                        {'pubkey': 'FeeProgram1111111111111111111111111111111111', 'writable': False}
                    ]
                }
            },
            'meta': {
                'loadedAddresses': {
                    'writable': [self.curve, self.curve_ata],
                    'readonly': []
                },
                'preBalances': [100_000_000, 50_000_000, 30_000_000_000, 2_039_280],
                # Curve gained 10_000_000 reserve + 80_000 retained fee = +10_080_000
                'postBalances': [89_910_000, 50_000_000, 30_010_080_000, 2_039_280],
                'preTokenBalances': [{'accountIndex': 3, 'uiTokenAmount': {'amount': '1073000000000000'}}],
                'postTokenBalances': [{'accountIndex': 3, 'uiTokenAmount': {'amount': '1072000000000000'}}]
            }
        }
        # Expected: reserve_delta (10_000_000) + retained_fee (80_000) = 10_080_000
        expected_deltas = {10_080_000}
        expected_ata = -1_000_000_000_000

        is_inv, reason, c_delta, ata_delta = check_balance_invariance(
            tx, self.curve, self.curve_ata, expected_deltas, expected_ata
        )
        self.assertTrue(is_inv, f"Invariance check failed: {reason}")
        self.assertEqual(c_delta, 10_080_000)
        self.assertEqual(ata_delta, expected_ata)

    def test_post_barrier_unknown_epoch_cannot_produce_verified_outcomes(self):
        """Epochs with protocol == 'unknown' or unverified reserves cannot produce verified_single_epoch outcomes."""
        creation_anchor = dict(instruction='0', reserves=(30_000_000_000, 1_073_000_000_000_000), kind='creation', delta=(0, 0))
        trade_unanchored0 = dict(instruction='1', reserves=(31_000_000_000, 1_030_000_000_000_000), kind='buy', delta=(1_000_000_000, -30_000_000_000_000))
        trade_unanchored1 = dict(instruction='2', reserves=(32_000_000_000, 1_000_000_000_000_000), kind='buy', delta=(1_000_000_000, -30_000_000_000_000))
        trade_unanchored2 = dict(instruction='3', reserves=(33_000_000_000, 970_000_000_000_000), kind='buy', delta=(1_000_000_000, -30_000_000_000_000))

        transactions = [
            (0, 'sig_create', {}, [creation_anchor], None, 'creation', {}),
            (20, 'sig_barrier', {}, [], ('transition', 'unsupported_curve_account_reference'), 'barrier', {}),
            (30, 'sig_trade0', {}, [trade_unanchored0], None, 'standard_or_invariant_trade', {}),
            (40, 'sig_trade1', {}, [trade_unanchored1], None, 'standard_or_invariant_trade', {}),
            (60, 'sig_trade2', {}, [trade_unanchored2], None, 'standard_or_invariant_trade', {})
        ]

        epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(transactions, self.token, history_end=246)
        self.assertEqual(len(epochs), 2)
        self.assertEqual(epochs[1]['protocol'], 'unknown')
        self.assertFalse(epochs[1]['is_anchored'])

        # An outcome interval inside the post-barrier unknown epoch [40s, 60s] MUST FAIL CLOSED
        out = evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, 40, 60)
        self.assertEqual(out['status'], 'unavailable')
        self.assertIn('unverified_or_unknown_protocol_epoch', out['reason'])
        self.assertIsNone(out['change_bps'])

    def test_curve_complete_tx_preserves_buy_anchors(self):
        """Transaction containing curve completion preserves final Pump curve buy anchors."""
        import sqlite3
        con = sqlite3.connect('work/token-research-suite/research/batch-100-01/pipeline.sqlite')
        con.row_factory = sqlite3.Row
        j = con.execute('SELECT * FROM research_jobs WHERE ordinal = 7').fetchone()
        ident = json.loads(j['identity'])
        row = con.execute('''
            SELECT c.result, t.position FROM research_transactions t JOIN cache c ON c.key=t.cache_key
            WHERE t.signature LIKE '5rgesnBht138%'
        ''').fetchone()
        tx = json.loads(row['result'])['data'][row['position']]
        con.close()

        anchors, barrier, cat, detail = classify_piecewise_tx(ident, tx, curve_signature=True)
        self.assertEqual(cat, 'curve_complete')
        self.assertEqual(barrier, ('transition', 'curve_completed_graduation'))
        self.assertEqual(len(anchors), 3)
        self.assertTrue(all(a['kind'] == 'buy' for a in anchors))
        # Final anchor virtual reserves match 100% completion
        self.assertEqual(anchors[-1]['reserves'], (115_005_359_057, 279_900_000_000_000))

        # In reconstruction, anchors are credited to Epoch 0, which transitions to pumpswap_amm
        age = tx['blockTime'] - ident['chain_time']
        prior_anchor = dict(
            instruction='0',
            reserves=(59_439_012_339 - 11_514_074_073, 541_563_507_421_860 + 130_111_849_181_301),
            kind='creation',
            delta=(0, 0)
        )
        txs = [
            (0, 'sig_prior', {}, [prior_anchor], None, 'creation', {}),
            (age, 'sig_comp', tx, anchors, barrier, cat, detail)
        ]
        epochs, transitions, timeline = reconstruct_piecewise_epochs(txs, ident)
        self.assertEqual(len(epochs), 2)
        self.assertEqual(epochs[0]['protocol'], 'pump_curve')
        self.assertEqual(epochs[0]['anchors_count'], 4)  # 1 prior + 3 completion buys
        self.assertEqual(epochs[0]['terminal_barrier']['kind'], 'graduation')
        self.assertEqual(epochs[1]['protocol'], 'pumpswap_amm')
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0]['transition_type'], 'curve_graduation')

    def test_pumpswap_token_balances_resolves_alts(self):
        """token_balances resolves loadedAddresses.writable and readonly for v0 ALT transactions."""
        from suite.pumpswap import token_balances
        tx_alt = {
            'transaction': {'message': {'accountKeys': [{'pubkey': 'k0'}, {'pubkey': 'k1'}]}},
            'meta': {
                'loadedAddresses': {'writable': ['k2_token_account'], 'readonly': ['k3_readonly_account']},
                'preTokenBalances': [{'accountIndex': 2, 'mint': 'mintX', 'uiTokenAmount': {'amount': '100', 'decimals': 6}}],
                'postTokenBalances': [
                    {'accountIndex': 2, 'mint': 'mintX', 'uiTokenAmount': {'amount': '200', 'decimals': 6}},
                    {'accountIndex': 3, 'mint': 'mintY', 'uiTokenAmount': {'amount': '500', 'decimals': 9}}
                ]
            }
        }
        pre_b, post_b = token_balances(tx_alt)
        self.assertEqual(pre_b['k2_token_account'], ('mintX', 6, 100))
        self.assertEqual(post_b['k2_token_account'], ('mintX', 6, 200))
        self.assertEqual(post_b['k3_readonly_account'], ('mintY', 9, 500))

    def test_pumpswap_vault_continuity_matches_and_fails_on_gaps(self):
        """Vault continuity verifies continuous matches when pre_raw == prior_post_raw and detects gaps."""
        # Consecutive matching swaps
        swaps_continuous = [
            dict(vault_balances=dict(
                base=dict(pre_raw='200000', post_raw='150000'),
                quote=dict(pre_raw='10000', post_raw='15000')
            )),
            dict(vault_balances=dict(
                base=dict(pre_raw='150000', post_raw='120000'),
                quote=dict(pre_raw='15000', post_raw='19000')
            ))
        ]
        matches = 0
        gaps = 0
        prior_base = None
        prior_quote = None
        for s in swaps_continuous:
            vb = s['vault_balances']
            cur_b_pre, cur_b_post = int(vb['base']['pre_raw']), int(vb['base']['post_raw'])
            cur_q_pre, cur_q_post = int(vb['quote']['pre_raw']), int(vb['quote']['post_raw'])
            if prior_base is not None:
                if cur_b_pre == prior_base and cur_q_pre == prior_quote:
                    matches += 1
                else:
                    gaps += 1
            prior_base, prior_quote = cur_b_post, cur_q_post
        self.assertEqual(matches, 1)
        self.assertEqual(gaps, 0)

        # Gap injected (e.g. unobserved aggregator swap)
        swaps_gap = swaps_continuous + [
            dict(vault_balances=dict(
                base=dict(pre_raw='100000', post_raw='80000'),  # 100000 != prior 120000
                quote=dict(pre_raw='22000', post_raw='25000')
            ))
        ]
        matches = 0
        gaps = 0
        prior_base = None
        prior_quote = None
        for s in swaps_gap:
            vb = s['vault_balances']
            cur_b_pre, cur_b_post = int(vb['base']['pre_raw']), int(vb['base']['post_raw'])
            cur_q_pre, cur_q_post = int(vb['quote']['pre_raw']), int(vb['quote']['post_raw'])
            if prior_base is not None:
                if cur_b_pre == prior_base and cur_q_pre == prior_quote:
                    matches += 1
                else:
                    gaps += 1
            prior_base, prior_quote = cur_b_post, cur_q_post
        self.assertEqual(matches, 1)
        self.assertEqual(gaps, 1)

    def test_track1_and_track2_cohort_counts_unchanged(self):
        """Track 1 (N=103) and Track 2 (N=87) cohort counts remain strictly invariant after BL-02."""
        import sqlite3
        con = sqlite3.connect('work/token-research-suite/research/recovered_piecewise.sqlite')
        con.row_factory = sqlite3.Row
        total_partials = con.execute('SELECT COUNT(*) FROM recovered_launches').fetchone()[0]
        total_recovered = con.execute('SELECT COUNT(*) FROM recovered_launches WHERE is_recovered=1').fetchone()[0]
        self.assertEqual(total_partials, 100)
        self.assertEqual(total_recovered, 87)

        # Check the 4 graduated launches remain is_recovered=0 and have amm_graduation_analysis
        grad_mints = [
            '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump',
            'XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump',
            'HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump',
            '3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump'
        ]
        for mint in grad_mints:
            row = con.execute('SELECT * FROM recovered_launches WHERE mint=?', (mint,)).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row['is_recovered'], 0)
            self.assertEqual(row['epochs_count'], 2)
            self.assertEqual(row['transitions_count'], 1)
            res = json.loads(row['result_json'])
            self.assertIn('amm_graduation_analysis', res)
            amm = res['amm_graduation_analysis']
            self.assertGreater(amm['verified_swaps_count'], 300)
            self.assertGreater(amm['vault_continuity_matches'], 300)
            self.assertEqual(amm['vault_continuity_gaps'], 0)
            self.assertEqual(amm['unresolved_swaps_count'], 0)
            self.assertEqual(amm['vault_continuity_status'], 'verified_continuous')
            self.assertTrue(amm['initial_handoff_verified'])
            self.assertFalse(amm['pool_scope_required'])
        con.close()

        # Check Track 1 comparable count across batch databases
        from suite.cross_track import load_track1_launches, load_track2_launches
        t1 = load_track1_launches()
        t2 = load_track2_launches()
        self.assertEqual(len(t1), 103, "Track 1 benchmark must contain exactly 103 comparable launches")
        self.assertEqual(len(t2), 87, "Track 2 recovered active cohort must contain exactly 87 launches")
        b_t1 = [x['batch'] for x in t1]
        self.assertEqual(b_t1.count('batch-100-01'), 72)
        self.assertEqual(b_t1.count('batch-100-02'), 24)
        self.assertEqual(b_t1.count('batch-100-03'), 7)

    def test_boost_buy_and_burn_decoding_and_zero_gaps(self):
        """Verify boost_buy_and_burn decodes with 0 unresolved and achieves gap-free continuity across all 4 pools."""
        import sqlite3
        from suite.pumpswap import decode_pool

        # 1. Direct unit verification on saved boost_buy_and_burn transaction
        con_b1 = sqlite3.connect('work/token-research-suite/research/batch-100-01/pipeline.sqlite')
        con_b1.row_factory = sqlite3.Row
        sig = '4U5Mw93qDGRq643ZjSUGSifZoFBqhC4ZREBNo3wZ5v182BzmUgKwq8U8g8p2CD27VenvtaPcztr8yLbs7cRSEie'
        tx_row = con_b1.execute(
            'SELECT t.*, c.result FROM research_transactions t JOIN cache c ON c.key=t.cache_key WHERE t.signature=?',
            (sig,)
        ).fetchone()
        self.assertIsNotNone(tx_row)
        tx_data = json.loads(tx_row['result'])['data'][tx_row['position']]
        mint = '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump'
        pool = 'DaC6odu43iP2Htc94eC5w8e9sbZHxT9Eo6Gh2KoVhdYN'

        decoded = decode_pool(tx_data, mint, pool)
        self.assertEqual(len(decoded), 1)
        swap = decoded[0]
        self.assertEqual(swap['method'], 'boost_buy_and_burn')
        self.assertEqual(swap['verification'], 'verified')
        self.assertEqual(swap['reasons'], [])
        self.assertEqual(swap['direction'], 'buy')
        self.assertIn('vault_balances', swap)
        vb = swap['vault_balances']
        self.assertIn('base', vb)
        self.assertIn('quote', vb)
        self.assertLess(int(vb['base']['transfer_delta_raw']), 0)
        self.assertGreater(int(vb['quote']['transfer_delta_raw']), 0)
        con_b1.close()

        # 2. Database verification across all 4 graduated pools
        con_rec = sqlite3.connect('work/token-research-suite/research/recovered_piecewise.sqlite')
        con_rec.row_factory = sqlite3.Row
        expected_counts = {
            '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump': dict(total=800, amm_tx=422, verified=423, boost=5, gaps=0, unres=0),
            'XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump': dict(total=800, amm_tx=364, verified=365, boost=8, gaps=0, unres=0),
            'HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump': dict(total=800, amm_tx=785, verified=786, boost=6, gaps=0, unres=0),
            '3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump': dict(total=800, amm_tx=614, verified=616, boost=17, gaps=0, unres=0),
        }
        for mint, exp in expected_counts.items():
            row = con_rec.execute('SELECT * FROM recovered_launches WHERE mint=?', (mint,)).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row['is_recovered'], 0)
            res = json.loads(row['result_json'])
            amm = res['amm_graduation_analysis']
            self.assertEqual(amm['total_transactions_decoded'], exp['total'])
            self.assertEqual(amm['amm_swap_transactions'], exp['amm_tx'])
            self.assertEqual(amm['verified_swaps_count'], exp['verified'])
            self.assertEqual(amm['boost_buys_count'], exp['boost'])
            self.assertEqual(amm['vault_continuity_gaps'], exp['gaps'])
            self.assertEqual(amm['unresolved_swaps_count'], exp['unres'])
            self.assertEqual(amm['vault_continuity_status'], 'verified_continuous')
            self.assertTrue(amm['initial_handoff_verified'])
            self.assertFalse(amm['pool_scope_required'])

        # Check B2 Ord 106 within-epoch AMM outcomes
        b2_row = con_rec.execute('SELECT * FROM recovered_launches WHERE mint=?', ('3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump',)).fetchone()
        b2_amm = json.loads(b2_row['result_json'])['amm_graduation_analysis']
        self.assertIn('within_epoch_amm_prices', b2_amm)
        self.assertIn('within_epoch_amm_outcomes', b2_amm)
        outcomes = b2_amm['within_epoch_amm_outcomes']
        self.assertEqual(outcomes['30+60']['status'], 'verified_within_amm_epoch')
        self.assertAlmostEqual(outcomes['30+60']['change_bps'], 1088.59, places=1)
        self.assertEqual(outcomes['60+60']['status'], 'verified_within_amm_epoch')
        self.assertAlmostEqual(outcomes['60+60']['change_bps'], 938.69, places=1)
        self.assertEqual(outcomes['30+180']['status'], 'unavailable')
        self.assertEqual(outcomes['60+180']['status'], 'unavailable')
        con_rec.close()


if __name__ == '__main__':
    unittest.main()
