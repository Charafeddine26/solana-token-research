"""Unit tests for Track 3 Prospective Real-Time Shadow Engine Prototype (BL-01).

Tests:
1. Zero Lookahead Guarantee:
   - A transaction with block_time = 29s that arrives late at recv_time = 30.2s is
     strictly excluded from the 30s decision snapshot and quarantined as late.
2. Out-of-Order Frame Handling:
   - Frames arriving out of slot order before t_cutoff are deduplicated and ordered
     deterministically without leaking post-cutoff data.
3. Disconnect / Sequence Gap Fail-Closed:
   - A quiet token on a healthy socket produces verified zero-trade features.
   - A socket disconnect or sequence gap during [0, 30s] produces status = 'unavailable'
     (missing data is never zero).
4. Inclusion Lag Quote Drift:
   - Curve trades occurring during the 400ms-800ms inclusion window shift the fill price
     relative to the decision-time quote.
5. Executable Return & Score Prohibition:
   - live_scoring is False, no buy score is emitted, and executable_return_status fails
     closed ('unavailable') when execution boundary evidence is missing.
6. Cohort Invariants:
   - Track 1 (N=103) and Track 2 (N=87) databases remain untouched.
"""

import json
from pathlib import Path
import sqlite3
import unittest

from suite.cross_track import load_track1_launches, load_track2_launches
from suite.shadow_engine import (
    DEFAULT_VIRTUAL_SOL,
    DEFAULT_VIRTUAL_TOKENS,
    JitterProfile,
    ShadowEngine,
    StreamFrame,
    StreamSimulator,
    TransportEvent,
    init_shadow_db
)


class TestShadowEngine(unittest.TestCase):
    """Test suite validating Track 3 Shadow Engine specifications."""

    def test_zero_lookahead_guarantee(self):
        """Verify transaction with block_time=29s arriving late at recv_time=30.2s is quarantined."""
        engine = ShadowEngine()
        engine.transport_ledger.record_connect(100.0)

        # On-chain launch at block_time=100.0s, client receipt at recv_time=100.0s
        # Frame 1: block_time=120.0s (age 20s), arrives on time at recv_time=120.2s
        f1 = StreamFrame(
            seq_id=1,
            recv_time=120.2,
            recv_ns=int(120.2e9),
            block_time=120.0,
            slot=100,
            tx_index=1,
            signature='sig_on_time',
            mint='mint_test',
            raw_payload=b'{}',
            parsed={'kind': 'buy', 'curve_lamports': 100_000_000, 'address': 'buyer1'}
        )
        # Frame 2: block_time=129.0s (age 29s on chain), but arrives late at recv_time=130.2s (after 30s cutoff)
        f2 = StreamFrame(
            seq_id=2,
            recv_time=130.2,
            recv_ns=int(130.2e9),
            block_time=129.0,
            slot=105,
            tx_index=1,
            signature='sig_late_arrival',
            mint='mint_test',
            raw_payload=b'{}',
            parsed={'kind': 'buy', 'curve_lamports': 200_000_000, 'address': 'buyer2'}
        )

        engine.ingest_frames([f1, f2])

        # Retrospective finalized history has both transactions
        retro_trades = [
            {'kind': 'buy', 'curve_lamports': 100_000_000, 'address': 'buyer1', 'block_time': 120.0},
            {'kind': 'buy', 'curve_lamports': 200_000_000, 'address': 'buyer2', 'block_time': 129.0}
        ]

        dec = engine.evaluate_decision_snapshot(
            mint='mint_test',
            launch_recv=100.0,
            launch_block=100.0,
            age=30,
            retrospective_trades=retro_trades
        )

        # Verified status, but late frame must be quarantined and excluded
        self.assertEqual(dec['status'], 'verified')
        self.assertEqual(dec['snapshot_trades_count'] if 'snapshot_trades_count' in dec else dec['trade_count'], 1)
        self.assertEqual(dec['trade_count'], 1)
        self.assertEqual(dec['net_lamports'], 100_000_000)
        self.assertEqual(dec['quarantined_late_count'], 1)
        self.assertTrue(dec['discrepancy']['has_discrepancy'])
        self.assertEqual(dec['discrepancy']['trade_count_difference'], 1)
        self.assertEqual(dec['discrepancy']['net_lamports_difference'], 200_000_000)
        self.assertIn('late_frames_quarantined(1)', dec['discrepancy']['reasons'])

        # Quarantined list in engine must contain f2
        self.assertEqual(len(engine.quarantined_frames), 1)
        qf = engine.quarantined_frames[0]
        self.assertEqual(qf.signature, 'sig_late_arrival')
        self.assertTrue(qf.is_quarantined)
        self.assertEqual(qf.quarantine_reason, 'arrived_after_decision_cutoff')

    def test_out_of_order_frame_handling_and_deduplication(self):
        """Verify out-of-order frames before cutoff are deduplicated and ordered without leakage."""
        engine = ShadowEngine()
        engine.transport_ledger.record_connect(100.0)

        # Frame A: slot 105, tx 2, arrives at 110.0s
        fa = StreamFrame(1, 110.0, int(110e9), 110.0, 105, 2, 'sigA', 'mint_ooo', b'', {'kind': 'buy', 'curve_lamports': 1000, 'address': 'addrA'})
        # Frame B: slot 102, tx 5 (earlier slot), arrives later at 110.5s
        fb = StreamFrame(2, 110.5, int(110.5e9), 110.0, 102, 5, 'sigB', 'mint_ooo', b'', {'kind': 'buy', 'curve_lamports': 2000, 'address': 'addrB'})
        # Duplicate Frame A: arrives at 111.0s
        fa_dup = StreamFrame(3, 111.0, int(111e9), 110.0, 105, 2, 'sigA', 'mint_ooo', b'', {'kind': 'buy', 'curve_lamports': 1000, 'address': 'addrA'})
        # Frame C: arrives at 135.0s (post cutoff 130.0s)
        fc = StreamFrame(4, 135.0, int(135e9), 135.0, 115, 1, 'sigC', 'mint_ooo', b'', {'kind': 'buy', 'curve_lamports': 5000, 'address': 'addrC'})

        engine.ingest_frames([fa, fb, fa_dup, fc])

        dec = engine.evaluate_decision_snapshot('mint_ooo', 100.0, 100.0, age=30)
        self.assertEqual(dec['status'], 'verified')
        self.assertEqual(dec['trade_count'], 2, "Duplicate frame must be deduplicated")
        self.assertEqual(dec['net_lamports'], 3000)

        # Check bins: both trades are included in age 30 window
        bins = dec['features']['bins']
        self.assertEqual(len(bins), 1)
        self.assertEqual(bins[0]['buys'], 2)
        self.assertEqual(bins[0]['buy_lamports'], 3000)

    def test_disconnect_and_sequence_gap_fail_closed(self):
        """Verify quiet token on healthy socket is verified, while disconnect or gap fails closed."""
        # 1. Quiet token on healthy socket: verified 0-trade features
        eng_healthy = ShadowEngine()
        eng_healthy.transport_ledger.record_connect(100.0)
        dec_healthy = eng_healthy.evaluate_decision_snapshot('quiet_token', 100.0, 100.0, age=30)
        self.assertEqual(dec_healthy['status'], 'verified')
        self.assertIsNone(dec_healthy['reason'])
        self.assertEqual(dec_healthy['trade_count'], 0)
        self.assertEqual(dec_healthy['net_lamports'], 0)
        self.assertEqual(dec_healthy['features']['total']['buys'], 0)
        self.assertEqual(dec_healthy['features']['total']['sells'], 0)
        self.assertEqual(dec_healthy['rule_signal'], 'watch')

        # 2. Quiet token with disconnect during [100, 130]: must fail closed as unavailable
        eng_disc = ShadowEngine()
        eng_disc.transport_ledger.record_connect(100.0)
        eng_disc.transport_ledger.record_disconnect(115.0, reason='network_drop')
        dec_disc = eng_disc.evaluate_decision_snapshot('quiet_token', 100.0, 100.0, age=30)
        self.assertEqual(dec_disc['status'], 'unavailable')
        self.assertEqual(dec_disc['reason'], 'transport_gap_or_disconnect_in_window')
        self.assertIsNone(dec_disc['features'], "Features must be None during transport gap (not zero)")
        self.assertEqual(dec_disc['rule_signal'], 'insufficient_data')

        # 3. Quiet token with sequence gap during [100, 130]: must fail closed as unavailable
        eng_gap = ShadowEngine()
        eng_gap.transport_ledger.record_event(TransportEvent(seq_id=1, recv_time=100.0, recv_ns=int(100e9), event_type='connect'))
        eng_gap.transport_ledger.record_event(TransportEvent(seq_id=5, recv_time=110.0, recv_ns=int(110e9), event_type='pong'))
        dec_gap = eng_gap.evaluate_decision_snapshot('quiet_token', 100.0, 100.0, age=30)
        self.assertEqual(dec_gap['status'], 'unavailable')
        self.assertEqual(dec_gap['reason'], 'transport_gap_or_disconnect_in_window')
        self.assertIsNone(dec_gap['features'])

        # 4. Quiet token with dropped frames: must fail closed as unavailable
        eng_drop = ShadowEngine()
        eng_drop.transport_ledger.record_connect(100.0)
        eng_drop.transport_ledger.record_dropped(120.0, count=3)
        dec_drop = eng_drop.evaluate_decision_snapshot('quiet_token', 100.0, 100.0, age=30)
        self.assertEqual(dec_drop['status'], 'unavailable')
        self.assertEqual(dec_drop['reason'], 'transport_gap_or_disconnect_in_window')

    def test_inclusion_lag_quote_drift(self):
        """Verify curve trades occurring during 400ms-800ms inclusion lag shift execution quote."""
        engine = ShadowEngine()
        mint = 'drift_token'
        t_decision = 130.0
        reserves = (DEFAULT_VIRTUAL_SOL, DEFAULT_VIRTUAL_TOKENS)

        # Baseline: No trades in lag window -> 0 drift
        drift_empty = engine.evaluate_inclusion_drift(mint, t_decision, reserves, [], lag_ms=400)
        self.assertEqual(drift_empty['drift_bps'], 0.0)
        self.assertEqual(drift_empty['trades_in_lag'], 0)

        # Ingestion of trade occurring at t = 130.2s (200ms after decision)
        f_trade = StreamFrame(
            seq_id=1,
            recv_time=130.2,
            recv_ns=int(130.2e9),
            block_time=130.2,
            slot=101,
            tx_index=1,
            signature='sig_drift_buy',
            mint=mint,
            raw_payload=b'{}',
            parsed={'kind': 'buy', 'curve_lamports': 1_000_000_000, 'token_raw': '0'}  # 1 SOL buy
        )

        drift_400 = engine.evaluate_inclusion_drift(mint, t_decision, reserves, [f_trade], lag_ms=400)
        self.assertEqual(drift_400['trades_in_lag'], 1)
        self.assertGreater(drift_400['drift_bps'], 600.0, "1 SOL buy on 30 SOL reserve shifts curve price by ~670 bps")
        self.assertGreater(drift_400['impact_bps'], 0.0)
        self.assertGreater(drift_400['hurdle_rate_bps'], 1000.0)
        self.assertEqual(drift_400['executable_return_status'], 'unavailable')
        self.assertEqual(drift_400['reason'], 'unverified_execution_receipts_and_friction')

    def test_executable_return_and_score_prohibition(self):
        """Verify live_scoring is False, buy_score is None, and executable returns remain unavailable."""
        engine = ShadowEngine()
        engine.transport_ledger.record_connect(100.0)

        f = StreamFrame(1, 110.0, int(110e9), 110.0, 100, 1, 'sig1', 'mint_safe', b'', {'kind': 'buy', 'curve_lamports': 1000, 'address': 'addr1'})
        engine.ingest_frame(f)

        dec = engine.evaluate_decision_snapshot('mint_safe', 100.0, 100.0, age=30)
        self.assertFalse(dec['live_scoring'], "Live scoring must be strictly False")
        self.assertIsNone(dec['buy_score'], "Buy score must never be emitted")
        self.assertEqual(dec['executable_return_status'], 'unavailable')
        self.assertEqual(dec['executable_return_reason'], 'execution_boundary_evidence_missing')

        drift = engine.evaluate_inclusion_drift('mint_safe', 130.0, (DEFAULT_VIRTUAL_SOL, DEFAULT_VIRTUAL_TOKENS), [f], lag_ms=400)
        self.assertEqual(drift['executable_return_status'], 'unavailable')
        self.assertEqual(drift['reason'], 'unverified_execution_receipts_and_friction')

    def test_cohort_invariants_and_database_isolation(self):
        """Verify Track 1 (N=103) and Track 2 (N=87) cohorts remain untouched and audit DB is isolated."""
        t1 = load_track1_launches()
        t2 = load_track2_launches()
        self.assertEqual(len(t1), 103, "Track 1 benchmark must contain exactly 103 launches")
        self.assertEqual(len(t2), 87, "Track 2 recovered active cohort must contain exactly 87 launches")

        # Test isolated shadow DB initialization
        test_db_path = Path('tests/test_shadow_audit.sqlite')
        if test_db_path.exists():
            test_db_path.unlink()

        conn = init_shadow_db(test_db_path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        self.assertIn('shadow_decisions', tables)
        self.assertIn('shadow_quote_drift', tables)
        self.assertIn('shadow_quarantined_frames', tables)
        self.assertIn('shadow_transport_events', tables)
        conn.close()

        if test_db_path.exists():
            test_db_path.unlink()


if __name__ == '__main__':
    unittest.main()
