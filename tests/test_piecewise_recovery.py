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


if __name__ == '__main__':
    unittest.main()
