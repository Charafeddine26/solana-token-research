"""Track 3: Prospective Real-Time Shadow Evaluation Engine (BL-01).

Implements deterministic prospective stream ingestion, decision-time snapshot
isolation, zero-lookahead quarantining, transport-gap fail-closed gating,
arrival latency/jitter emulation, quote freshness and inclusion drift accounting,
and isolated shadow audit logging without live trading or buy scoring.

Conforms strictly to docs/research/research-track-3-specification.md:
- Monotonic sequence tracking and monotonic receipt clock (t_recv).
- Strict cutoff isolation: frames with t_recv > t_cutoff are quarantined as late.
- Transport-gap and disconnect fail-closed gating: missing data is never zero.
- Quote drift and theoretical curve price impact evaluated across inclusion lags (400ms, 800ms).
- Executable net returns remain gated ('unavailable') and live scoring disabled (False).
- Shadow audit outputs stored in isolated SQLite database (shadow_audit.sqlite).
"""

from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
import random
import sqlite3
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from .decode import SOL, decode, sig
from .prospective import features

MODEL_VERSION = 'shadow-v1.0'

# Standard Pump bonding curve initial reserves
DEFAULT_VIRTUAL_SOL = 30_000_000_000  # 30 SOL in lamports
DEFAULT_VIRTUAL_TOKENS = 1_073_000_000_000_000  # 1.073B tokens with 6 decimals

# Standard inclusion lags
STANDARD_INCLUSION_LAGS_MS = (400, 800)

# Standard decision checkpoints
STANDARD_AGES = (30, 60)

# Microstructure friction constants (Solana congestion & MEV hurdles)
BASE_SIGNATURE_FEE_LAMPORTS = 5_000  # 0.000005 SOL
TYPICAL_PRIORITY_FEE_LAMPORTS = 2_000_000  # 0.002 SOL
TYPICAL_JITO_TIP_LAMPORTS = 5_000_000  # 0.005 SOL
SIMULATED_POSITION_LAMPORTS = 50_000_000  # 0.05 SOL


@dataclass
class TransportEvent:
    seq_id: int
    recv_time: float
    recv_ns: int
    event_type: str  # 'connect', 'pong', 'disconnect', 'reconnect', 'dropped_frames', 'subscribe_ack'
    latency_ms: Optional[float] = None
    dropped_count: int = 0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StreamFrame:
    seq_id: int
    recv_time: float
    recv_ns: int
    block_time: float
    slot: int
    tx_index: int
    signature: str
    mint: str
    raw_payload: bytes
    parsed: Dict[str, Any]  # trade details: kind, address, curve_lamports, token_raw, reserves
    is_quarantined: bool = False
    quarantine_reason: Optional[str] = None


@dataclass
class JitterProfile:
    name: str
    min_jitter_ms: float = 0.0
    max_jitter_ms: float = 0.0
    reorder_probability: float = 0.0
    socket_drop_probability: float = 0.0
    seed: int = 42


class TransportLedger:
    """Tracks transport connection health, sequence continuity, and heartbeats."""

    def __init__(self):
        self.events: List[TransportEvent] = []
        self.is_connected: bool = False
        self.last_seq_id: Optional[int] = None
        self.sequence_gaps: List[Tuple[float, int, int]] = []  # (time, expected, actual)
        self.disconnections: List[Tuple[float, Optional[float]]] = []  # (disconnect_time, reconnect_time)
        self.dropped_frame_intervals: List[Tuple[float, int]] = []  # (time, count)
        self.subscriptions: Dict[str, Tuple[float, bool]] = {}  # mint -> (subscribe_time, is_acknowledged)

    def record_event(self, event: TransportEvent):
        self.events.append(event)
        if self.last_seq_id is not None and event.seq_id > self.last_seq_id + 1:
            self.sequence_gaps.append((event.recv_time, self.last_seq_id + 1, event.seq_id))
        self.last_seq_id = event.seq_id

        if event.event_type == 'connect':
            self.is_connected = True
        elif event.event_type == 'disconnect':
            self.is_connected = False
            self.disconnections.append((event.recv_time, None))
        elif event.event_type == 'reconnect':
            self.is_connected = True
            if self.disconnections and self.disconnections[-1][1] is None:
                disc_time = self.disconnections[-1][0]
                self.disconnections[-1] = (disc_time, event.recv_time)
        elif event.event_type == 'dropped_frames':
            self.dropped_frame_intervals.append((event.recv_time, event.dropped_count))
        elif event.event_type == 'subscribe_ack':
            mint = event.details.get('mint')
            if mint:
                sub_time = self.subscriptions.get(mint, (event.recv_time, False))[0]
                self.subscriptions[mint] = (sub_time, True)

    def record_connect(self, recv_time: float, recv_ns: int = 0, seq_id: int = 0):
        self.record_event(TransportEvent(seq_id, recv_time, recv_ns or int(recv_time * 1e9), 'connect'))

    def record_disconnect(self, recv_time: float, recv_ns: int = 0, seq_id: int = 0, reason: str = 'transport_closed'):
        self.record_event(TransportEvent(seq_id, recv_time, recv_ns or int(recv_time * 1e9), 'disconnect', details={'reason': reason}))

    def record_reconnect(self, recv_time: float, recv_ns: int = 0, seq_id: int = 0):
        self.record_event(TransportEvent(seq_id, recv_time, recv_ns or int(recv_time * 1e9), 'reconnect'))

    def record_dropped(self, recv_time: float, count: int = 1, recv_ns: int = 0, seq_id: int = 0):
        self.record_event(TransportEvent(seq_id, recv_time, recv_ns or int(recv_time * 1e9), 'dropped_frames', dropped_count=count))

    def record_pong(self, recv_time: float, latency_ms: float = 10.0, recv_ns: int = 0, seq_id: int = 0):
        self.record_event(TransportEvent(seq_id, recv_time, recv_ns or int(recv_time * 1e9), 'pong', latency_ms=latency_ms))

    def record_subscribe_attempt(self, mint: str, recv_time: float, ack: bool = False):
        self.subscriptions[mint] = (recv_time, ack)

    def check_window_health(self, start_time: float, end_time: float, mint: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        """Evaluate whether [start_time, end_time] was free of transport defects."""
        # 1. Check for disconnects overlapping window
        for disc_start, disc_end in self.disconnections:
            eff_end = disc_end if disc_end is not None else float('inf')
            # Check overlap between [disc_start, eff_end] and [start_time, end_time]
            if max(disc_start, start_time) <= min(eff_end, end_time):
                return False, 'transport_gap_or_disconnect_in_window'

        # 2. Check for sequence gaps during window
        for gap_time, _, _ in self.sequence_gaps:
            if start_time <= gap_time <= end_time:
                return False, 'transport_gap_or_disconnect_in_window'

        # 3. Check for dropped frame reports during window
        for drop_time, count in self.dropped_frame_intervals:
            if start_time <= drop_time <= end_time and count > 0:
                return False, 'transport_gap_or_disconnect_in_window'

        # 4. Check subscription acknowledgement if mint specified
        if mint is not None:
            sub = self.subscriptions.get(mint)
            if sub is not None:
                sub_time, ack = sub
                if sub_time <= end_time and not ack:
                    return False, 'unacknowledged_subscription'

        return True, None


class StreamSimulator:
    """Generates synthetic or replayed prospective stream frames under configurable jitter."""

    def __init__(self, jitter_profile: Optional[JitterProfile] = None):
        self.profile = jitter_profile or JitterProfile(name='zero_jitter', min_jitter_ms=0, max_jitter_ms=0)
        self.rng = random.Random(self.profile.seed)

    def simulate_frames(self, raw_events: List[Dict[str, Any]], launch_block: float, launch_recv: float) -> List[StreamFrame]:
        """Convert raw events to jittered prospective stream frames."""
        frames = []
        for idx, event in enumerate(raw_events, 1):
            block_time = float(event.get('block_time', event.get('chain_time', launch_block)))
            rel_block = block_time - launch_block
            base_arrival = launch_recv + rel_block

            jitter_ms = 0.0
            if self.profile.max_jitter_ms > 0:
                jitter_ms = self.rng.uniform(self.profile.min_jitter_ms, self.profile.max_jitter_ms)
            recv_time = base_arrival + (jitter_ms / 1000.0)

            # Reordering simulation
            if self.profile.reorder_probability > 0 and self.rng.random() < self.profile.reorder_probability:
                recv_time += (self.rng.uniform(-100, 100) / 1000.0)

            recv_ns = int(recv_time * 1e9)
            slot = int(event.get('slot', 0))
            tx_index = int(event.get('tx_index', 0))
            signature = event.get('signature', f'sim_sig_{idx}')
            mint = event.get('mint', '')
            raw_payload = json.dumps(event).encode('utf-8')

            parsed = dict(event)
            parsed.update({
                'kind': event.get('kind', 'buy'),
                'address': event.get('address', ''),
                'curve_lamports': int(event.get('curve_lamports', 0)),
                'token_raw': str(event.get('token_raw', '0')),
                'virtual_sol_lamports': event.get('virtual_sol_lamports'),
                'virtual_token_raw': event.get('virtual_token_raw'),
                'real_sol_lamports': event.get('real_sol_lamports'),
                'real_token_raw': event.get('real_token_raw'),
                'slot': slot,
                'tx_index': tx_index,
                'signature': signature,
                'block_time': block_time,
                'instruction_path': event.get('instruction_path', event.get('instruction', '')),
                'event_ordinal': event.get('event_ordinal', event.get('ordinal', idx))
            })

            frames.append(StreamFrame(
                seq_id=0,  # Will be assigned after arrival sorting
                recv_time=recv_time,
                recv_ns=recv_ns,
                block_time=block_time,
                slot=slot,
                tx_index=tx_index,
                signature=signature,
                mint=mint,
                raw_payload=raw_payload,
                parsed=parsed
            ))

        # Sort by actual arrival time to assign monotonic seq_id
        frames.sort(key=lambda f: f.recv_time)
        for seq, f in enumerate(frames, 1):
            f.seq_id = seq

        return frames


class ShadowEngine:
    """Offline Shadow Evaluation Engine for Track 3 Prospective Data."""

    def __init__(self, db_path: Optional[Path] = None):
        self.transport_ledger = TransportLedger()
        self.frames_by_mint: Dict[str, List[StreamFrame]] = {}
        self.quarantined_frames: List[StreamFrame] = []
        self.evaluated_decisions: List[Dict[str, Any]] = []
        self.evaluated_quote_drifts: List[Dict[str, Any]] = []
        self.db_path = db_path
        if db_path:
            init_shadow_db(db_path)

    def ingest_transport_event(self, event: TransportEvent):
        """Record transport layer event (connect, disconnect, pong, etc.)."""
        self.transport_ledger.record_event(event)

    def ingest_frame(self, frame: StreamFrame):
        """Ingest a single prospective stream frame."""
        if frame.mint not in self.frames_by_mint:
            self.frames_by_mint[frame.mint] = []
        self.frames_by_mint[frame.mint].append(frame)

    def ingest_frames(self, frames: List[StreamFrame]):
        """Ingest a sequence of prospective stream frames."""
        for f in frames:
            self.ingest_frame(f)

    def ingest_raw_journal(self, journal_path: Path):
        """Ingest saved prospective receipt journal (e.g., receipt-journal.jsonl)."""
        seq_counter = 1
        with open(journal_path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                d = json.loads(line)
                kind = d.get('kind')
                recv_time = float(d.get('received', 0.0))
                recv_ns = int(recv_time * 1e9)

                if kind == 'transport':
                    state = d.get('state')
                    if state == 'connected':
                        self.ingest_transport_event(TransportEvent(seq_counter, recv_time, recv_ns, 'connect'))
                    elif state == 'pong':
                        self.ingest_transport_event(TransportEvent(seq_counter, recv_time, recv_ns, 'pong', latency_ms=10.0))
                    elif state in ('disconnected', 'disconnect'):
                        self.ingest_transport_event(TransportEvent(seq_counter, recv_time, recv_ns, 'disconnect'))
                    seq_counter += 1
                elif kind == 'capture_ended':
                    reason = d.get('reason', '')
                    if 'Timeout' in reason or 'disconnect' in reason:
                        self.ingest_transport_event(TransportEvent(seq_counter, recv_time, recv_ns, 'disconnect', details=d))
                        seq_counter += 1
                elif kind == 'subscribe_attempt':
                    mint = d.get('mint')
                    if mint:
                        self.transport_ledger.record_subscribe_attempt(mint, recv_time, ack=False)
                elif kind == 'stream_message':
                    payload = d.get('payload', {})
                    if 'result' in payload and isinstance(payload['result'], int):
                        # Subscription ack
                        pass
                elif kind == 'provisional_event':
                    mint = d.get('mint')
                    if mint:
                        self.transport_ledger.record_subscribe_attempt(mint, recv_time, ack=True)
                        b_time = float(d.get('event_timestamp', recv_time))
                        parsed = {
                            'kind': d.get('kind_trade', 'buy'),
                            'address': d.get('address', ''),
                            'curve_lamports': int(d.get('curve_lamports', 0)),
                            'token_raw': str(d.get('token_raw', '0')),
                            'slot': int(d.get('slot', 0)),
                            'tx_index': int(d.get('ordinal', 0)),
                            'signature': d.get('signature', f'prov_{seq_counter}'),
                            'block_time': b_time
                        }
                        self.ingest_frame(StreamFrame(
                            seq_id=seq_counter,
                            recv_time=recv_time,
                            recv_ns=recv_ns,
                            block_time=b_time,
                            slot=int(d.get('slot', 0)),
                            tx_index=int(d.get('ordinal', 0)),
                            signature=d.get('signature', f'prov_{seq_counter}'),
                            mint=mint,
                            raw_payload=line.encode('utf-8'),
                            parsed=parsed
                        ))
                        seq_counter += 1

    def evaluate_decision_snapshot(
        self,
        mint: str,
        launch_recv: float,
        launch_block: float,
        age: int = 30,
        creator: Optional[str] = None,
        retrospective_trades: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Evaluate decision-time features under strict cutoff isolation and fail-closed transport gating."""
        cutoff_time = launch_recv + age
        all_frames = self.frames_by_mint.get(mint, [])

        # Strict Decision-Time Snapshot Isolation
        snapshot_frames: List[StreamFrame] = []
        late_quarantined_frames: List[StreamFrame] = []

        for f in all_frames:
            if f.recv_time <= cutoff_time:
                snapshot_frames.append(f)
            else:
                # Arrived after cutoff
                if f.block_time < launch_block + age:
                    f.is_quarantined = True
                    f.quarantine_reason = 'arrived_after_decision_cutoff'
                    late_quarantined_frames.append(f)
                    self.quarantined_frames.append(f)

        # Transport Gap & Disconnect Fail-Closed Gating
        is_healthy, failure_reason = self.transport_ledger.check_window_health(launch_recv, cutoff_time, mint)

        decision_record = {
            'mint': mint,
            'age': age,
            'launch_recv': launch_recv,
            'launch_block': launch_block,
            'cutoff_time': cutoff_time,
            'decision_time': cutoff_time,
            'status': 'verified' if is_healthy else 'unavailable',
            'reason': failure_reason,
            'quarantined_late_count': len(late_quarantined_frames),
            'live_scoring': False,
            'buy_score': None,
            'rule_signal': 'insufficient_data' if not is_healthy else 'watch',
            'executable_return_status': 'unavailable',
            'executable_return_reason': 'execution_boundary_evidence_missing'
        }

        if not is_healthy:
            decision_record['features'] = None
            decision_record['trade_count'] = 0
            decision_record['net_lamports'] = 0
            decision_record['discrepancy'] = None
            self.evaluated_decisions.append(decision_record)
            return decision_record

        # Healthy transport: Deduplicate snapshot frames and sort deterministically
        unique_trades = {}
        for f in snapshot_frames:
            instr_key = f.parsed.get('instruction_path', f.parsed.get('instruction', ''))
            ord_key = f.parsed.get('event_ordinal', f.parsed.get('ordinal', 0))
            trade_k = (f.signature, f.slot, instr_key, ord_key)
            if trade_k not in unique_trades:
                trade_dict = dict(f.parsed)
                trade_dict['recv_time'] = f.recv_time
                trade_dict['signature'] = f.signature
                trade_dict['slot'] = f.slot
                trade_dict['tx_index'] = f.tx_index
                unique_trades[trade_k] = (f.slot, f.tx_index, trade_dict)

        # Deterministic ordering by (slot, tx_index, signature)
        sorted_trades = [t[2] for t in sorted(unique_trades.values(), key=lambda x: (x[0], x[1], x[2].get('signature', '')))]

        # Compute prospective decision-time features
        feat = features(sorted_trades, launch_recv, age, creator, 'recv_time')
        decision_record['features'] = feat
        decision_record['trade_count'] = feat['total']['buys'] + feat['total']['sells']
        decision_record['net_lamports'] = feat['total']['net_lamports']

        # Feature Discrepancy Rate Measurement against retrospective finalized features
        if retrospective_trades is not None:
            retro_feat = features(retrospective_trades, launch_block, age, creator, 'block_time')
            retro_trades_count = retro_feat['total']['buys'] + retro_feat['total']['sells']
            retro_net = retro_feat['total']['net_lamports']

            diff_count = abs(decision_record['trade_count'] - retro_trades_count)
            diff_net = abs(decision_record['net_lamports'] - retro_net)
            has_disc = (diff_count > 0 or diff_net > 0)

            disc_reasons = []
            if diff_count > 0:
                disc_reasons.append(f'trade_count_mismatch({diff_count})')
            if diff_net > 0:
                disc_reasons.append(f'net_flow_mismatch({diff_net}_lamports)')
            if len(late_quarantined_frames) > 0:
                disc_reasons.append(f'late_frames_quarantined({len(late_quarantined_frames)})')

            decision_record['discrepancy'] = {
                'retrospective_trade_count': retro_trades_count,
                'retrospective_net_lamports': retro_net,
                'trade_count_difference': diff_count,
                'net_lamports_difference': diff_net,
                'has_discrepancy': has_disc,
                'reasons': disc_reasons
            }
        else:
            decision_record['discrepancy'] = None

        self.evaluated_decisions.append(decision_record)
        return decision_record

    def evaluate_inclusion_drift(
        self,
        mint: str,
        decision_time: float,
        decision_reserves: Tuple[int, int],
        stream_frames: List[StreamFrame],
        lag_ms: int = 400,
        trade_size_lamports: int = SIMULATED_POSITION_LAMPORTS
    ) -> Dict[str, Any]:
        """Compute quote freshness and marginal curve price drift over simulated inclusion delay."""
        s_obs, t_obs = decision_reserves
        if s_obs <= 0 or t_obs <= 0:
            s_obs, t_obs = DEFAULT_VIRTUAL_SOL, DEFAULT_VIRTUAL_TOKENS

        p_decision = (s_obs * 1e6) / (t_obs * 1e9)
        lag_seconds = lag_ms / 1000.0
        inclusion_time = decision_time + lag_seconds

        # Find trades occurring within (decision_time, inclusion_time]
        trades_in_lag = [
            f for f in stream_frames
            if f.mint == mint and decision_time < f.recv_time <= inclusion_time
        ]

        # Deterministically apply trades in lag to update reserves
        s_curr = s_obs
        t_curr = t_obs
        for f in trades_in_lag:
            p_trade = f.parsed
            lamports = int(p_trade.get('curve_lamports', 0))
            if p_trade.get('kind') == 'buy':
                s_next = s_curr + lamports
                t_next = (s_curr * t_curr) // s_next
                s_curr = s_next
                t_curr = t_next
            elif p_trade.get('kind') == 'sell':
                token_amt = int(p_trade.get('token_raw', 0))
                if token_amt > 0:
                    t_next = t_curr + token_amt
                    s_next = (s_curr * t_curr) // t_next
                    s_curr = s_next
                    t_curr = t_next

        p_inclusion = (s_curr * 1e6) / (t_curr * 1e9)
        drift_bps = round(((p_inclusion - p_decision) / p_decision) * 10000, 2) if p_decision > 0 else 0.0

        # Simulate price impact of small position (trade_size_lamports) at inclusion time
        s_final = s_curr + trade_size_lamports
        t_final = (s_curr * t_curr) // s_final
        tokens_received = t_curr - t_final
        p_exec = (trade_size_lamports * 1e6) / (tokens_received * 1e9) if tokens_received > 0 else p_inclusion
        impact_bps = round(((p_exec - p_inclusion) / p_inclusion) * 10000, 2) if p_inclusion > 0 else 0.0

        # Microstructure friction hurdle rate calculation
        fixed_friction_lamports = BASE_SIGNATURE_FEE_LAMPORTS + TYPICAL_PRIORITY_FEE_LAMPORTS + TYPICAL_JITO_TIP_LAMPORTS
        hurdle_bps = round((fixed_friction_lamports / trade_size_lamports) * 10000, 2)

        record = {
            'mint': mint,
            'decision_time': decision_time,
            'inclusion_time': inclusion_time,
            'lag_ms': lag_ms,
            'quote_decision_sol': p_decision,
            'quote_inclusion_sol': p_inclusion,
            'drift_bps': drift_bps,
            'trades_in_lag': len(trades_in_lag),
            'simulated_trade_sol': trade_size_lamports / 1e9,
            'impact_bps': impact_bps,
            'fixed_friction_sol': fixed_friction_lamports / 1e9,
            'hurdle_rate_bps': hurdle_bps,
            'executable_return_status': 'unavailable',
            'reason': 'unverified_execution_receipts_and_friction'
        }
        self.evaluated_quote_drifts.append(record)
        return record

    def persist_shadow_audit(self, db_conn: sqlite3.Connection):
        """Persist shadow audit logs in isolated shadow database."""
        with db_conn:
            # 1. Transport events
            for ev in self.transport_ledger.events:
                db_conn.execute('''
                    INSERT INTO shadow_transport_events (seq_id, recv_time, event_type, latency_ms, dropped_count, details_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (ev.seq_id, ev.recv_time, ev.event_type, ev.latency_ms, ev.dropped_count, json.dumps(ev.details)))

            # 2. Quarantined frames
            for qf in self.quarantined_frames:
                db_conn.execute('''
                    INSERT INTO shadow_quarantined_frames (seq_id, mint, signature, block_time, recv_time, cutoff_time, lateness_seconds, reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (qf.seq_id, qf.mint, qf.signature, qf.block_time, qf.recv_time, qf.recv_time, qf.recv_time - qf.block_time, qf.quarantine_reason))

            # 3. Decisions
            for d in self.evaluated_decisions:
                disc = d.get('discrepancy') or {}
                db_conn.execute('''
                    INSERT INTO shadow_decisions (
                        mint, age, cutoff_time, decision_time, status, reason, trade_count, net_lamports,
                        retrospective_trade_count, retrospective_net_lamports, trade_count_diff, net_lamports_diff,
                        has_discrepancy, quote_decision_sol, live_scoring, buy_score, executable_return_status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    d['mint'], d['age'], d['cutoff_time'], d['decision_time'], d['status'], d['reason'],
                    d.get('trade_count', 0), d.get('net_lamports', 0),
                    disc.get('retrospective_trade_count'), disc.get('retrospective_net_lamports'),
                    disc.get('trade_count_difference'), disc.get('net_lamports_difference'),
                    int(disc.get('has_discrepancy', False)), None, 0, None,
                    d.get('executable_return_status'), time.time()
                ))

            # 4. Quote drift
            for qd in self.evaluated_quote_drifts:
                db_conn.execute('''
                    INSERT INTO shadow_quote_drift (
                        mint, lag_ms, quote_decision_sol, quote_inclusion_sol, drift_bps,
                        trades_in_lag, simulated_trade_sol, impact_bps, fixed_friction_sol, hurdle_rate_bps,
                        executable_return_status, reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    qd['mint'], qd['lag_ms'], qd['quote_decision_sol'], qd['quote_inclusion_sol'],
                    qd['drift_bps'], qd['trades_in_lag'], qd['simulated_trade_sol'], qd['impact_bps'],
                    qd['fixed_friction_sol'], qd['hurdle_rate_bps'], qd['executable_return_status'], qd['reason']
                ))


def init_shadow_db(db_path: Path) -> sqlite3.Connection:
    """Initialize isolated SQLite schema for shadow audit outputs."""
    conn = sqlite3.connect(str(db_path))
    with conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shadow_transport_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seq_id INTEGER NOT NULL,
                recv_time REAL NOT NULL,
                event_type TEXT NOT NULL,
                latency_ms REAL,
                dropped_count INTEGER DEFAULT 0,
                details_json TEXT
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shadow_quarantined_frames (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seq_id INTEGER NOT NULL,
                mint TEXT NOT NULL,
                signature TEXT NOT NULL,
                block_time REAL NOT NULL,
                recv_time REAL NOT NULL,
                cutoff_time REAL NOT NULL,
                lateness_seconds REAL NOT NULL,
                reason TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shadow_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mint TEXT NOT NULL,
                age INTEGER NOT NULL,
                cutoff_time REAL NOT NULL,
                decision_time REAL NOT NULL,
                status TEXT NOT NULL,
                reason TEXT,
                trade_count INTEGER NOT NULL,
                net_lamports INTEGER NOT NULL,
                retrospective_trade_count INTEGER,
                retrospective_net_lamports INTEGER,
                trade_count_diff INTEGER,
                net_lamports_diff INTEGER,
                has_discrepancy INTEGER NOT NULL,
                quote_decision_sol REAL,
                live_scoring INTEGER NOT NULL DEFAULT 0,
                buy_score TEXT,
                executable_return_status TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS shadow_quote_drift (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mint TEXT NOT NULL,
                lag_ms INTEGER NOT NULL,
                quote_decision_sol REAL NOT NULL,
                quote_inclusion_sol REAL NOT NULL,
                drift_bps REAL NOT NULL,
                trades_in_lag INTEGER NOT NULL,
                simulated_trade_sol REAL NOT NULL,
                impact_bps REAL NOT NULL,
                fixed_friction_sol REAL NOT NULL,
                hurdle_rate_bps REAL NOT NULL,
                executable_return_status TEXT NOT NULL,
                reason TEXT NOT NULL
            )
        ''')
    return conn
