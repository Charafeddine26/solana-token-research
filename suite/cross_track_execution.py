"""Offline Parameterized Execution Friction & Net-Return Feasibility Evaluation.

Reconciles execution friction and net returns across:
- Track 1 Standard Benchmark Cohort (N = 103 across Batches 1, 2, and 3)
- Track 2 Piecewise Recovered Active Cohort (N = 87 across Batches 1, 2, and 3)
- Track 2 Opening Persistent-Flow Subset (N = 16)

Evaluates:
- Entry delays: Δt_entry in {0s, 1s, 5s}
- Exit delays: Δt_exit in {0s, 1s, 5s}
- Position sizes: 0.01, 0.05, 0.10 SOL (10M, 50M, 100M lamports)
- Four decision checkpoints & horizons: (30+60s, 30+180s, 60+60s, 60+180s)
- Pump v3 curve fees: 95 bps protocol fee + 30 bps creator fee (125 bps per leg)
- Priority fee + Jito tip regimes: Optimistic, Realistic, Pessimistic/Adversarial

Strict Population Disjointness:
Track 1 and Track 2 populations, denominators, and distributions are evaluated separately
and never pooled. Certified executable returns remain gated as 'unavailable' where historical
live execution boundary evidence is absent; outputs are explicitly labeled as
'parameterized_hypothetical_simulation'.
"""

from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import statistics

from .execution_model import (
    LegCosts, Reserves, _buy_amounts, _fee_amounts, _sell_gross
)
from .piecewise_recovery import recover_launch

MODEL_VERSION = 'cross-track-execution-friction/0.1.0'
PUMP_V3_RATES = (95, 30, 5000)  # protocol=95 bps, creator=30 bps, buyback=5000 bps

POSITION_SIZES = {
    '0.01_sol': 10_000_000,
    '0.05_sol': 50_000_000,
    '0.10_sol': 100_000_000
}

HORIZONS = ((30, 60), (30, 180), (60, 60), (60, 180))
DELAYS = ((0, 0), (1, 1), (5, 5))

# Fee and Tip Regimes
REGIMES = {
    'optimistic': {
        'entry_costs': LegCosts(base=5000, priority=10_000, tip=0, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'exit_costs': LegCosts(base=5000, priority=10_000, tip=0, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'round_trip_fixed_lamports': 30_000,
        'description': 'Low network congestion, zero Jito tip, baseline priority fee'
    },
    'realistic': {
        'entry_costs': LegCosts(base=5000, priority=50_000, tip=1_000_000, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'exit_costs': LegCosts(base=5000, priority=50_000, tip=1_000_000, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'round_trip_fixed_lamports': 2_110_000,
        'description': 'Normal competitive launch congestion, 0.001 SOL Jito tip per leg'
    },
    'pessimistic': {
        'entry_costs': LegCosts(base=5000, priority=200_000, tip=5_000_000, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'exit_costs': LegCosts(base=5000, priority=200_000, tip=5_000_000, token_account_deposit=0, other_account_deposit=0, setup_fee=0),
        'round_trip_fixed_lamports': 10_410_000,
        'description': 'High congestion / bidding war, 0.005 SOL Jito tip per leg, aggressive priority fee'
    }
}


def get_reserves_at_age(timeline_anchors, epochs, target_age, history_coverage_limit=246):
    """Safely look up verified Pump curve reserves at target_age.

    Fails closed (returns None) if target_age exceeds history_coverage_limit,
    if no anchor exists prior to target_age, or if target_age falls outside
    a verified, non-terminated pump_curve epoch.
    """
    if target_age > history_coverage_limit:
        return None
    eligible = [a for a in timeline_anchors if a['age'] <= target_age]
    if not eligible:
        return None
    anc = eligible[-1]
    ep_idx = anc.get('epoch', 0)
    if ep_idx < len(epochs):
        ep = epochs[ep_idx]
        if ep.get('terminal_barrier') and ep['terminal_barrier']['age'] < target_age:
            return None
        if ep.get('protocol') != 'pump_curve' or not ep.get('is_anchored', False):
            return None
    res = anc['reserves']
    return Reserves(virtual_sol=res[0], virtual_tokens=res[1], real_sol=0, real_tokens=0)


def simulate_hypothetical_round_trip(launch_dict, decision_age, horizon, dt_in, dt_out,
                                     pos_lamports, regime_name='realistic'):
    """Simulate a parameterized round-trip trade against verified reserve state.

    Returns a detailed result dictionary with gross marginal return, net return,
    and granular friction decomposition.
    """
    regime = REGIMES[regime_name]
    cost_in = regime['entry_costs'].total
    cost_out = regime['exit_costs'].total
    t_in = decision_age + dt_in
    t_out = decision_age + horizon + dt_out

    anchors = launch_dict.get('timeline_anchors', [])
    epochs = launch_dict.get('epochs', [])
    limit = launch_dict.get('history_coverage_limit', 246)

    r_in = get_reserves_at_age(anchors, epochs, t_in, limit)
    r_out = get_reserves_at_age(anchors, epochs, t_out, limit)

    if r_in is None or r_out is None:
        reasons = []
        if r_in is None:
            reasons.append('entry_reserves_unavailable_or_barrier')
        if r_out is None:
            reasons.append('exit_reserves_unavailable_or_barrier')
        return dict(
            status='unavailable',
            reasons=tuple(reasons),
            executable_return_status='unavailable',
            label='parameterized_hypothetical_simulation',
            simulation_note='Certified execution evidence absent; reserve state unavailable at scheduled leg boundary.'
        )

    # 1. Buy Leg Execution
    gross_b, tok_b, fees_b = _buy_amounts(r_in, pos_lamports, PUMP_V3_RATES)
    if tok_b <= 0:
        return dict(
            status='unavailable',
            reasons=('insufficient_tokens_for_budget',),
            executable_return_status='unavailable',
            label='parameterized_hypothetical_simulation'
        )
    trade_sol_b = gross_b + fees_b['protocol'] + fees_b['creator']
    outlay_lamports = trade_sol_b + cost_in

    # 2. Sell Leg Execution
    gross_s = _sell_gross(r_out, tok_b)
    fees_s = _fee_amounts(gross_s, *PUMP_V3_RATES)
    net_sell_lamports = gross_s - fees_s['protocol'] - fees_s['creator']
    proceeds_lamports = net_sell_lamports - cost_out

    # 3. PnL and Returns
    net_pnl = proceeds_lamports - outlay_lamports
    net_return = net_pnl / outlay_lamports
    net_return_bps = round(net_return * 10000, 2)

    # Gross Marginal Return (baseline reference)
    p_in = r_in.virtual_sol / r_in.virtual_tokens
    p_out = r_out.virtual_sol / r_out.virtual_tokens
    gross_marginal_return = (p_out - p_in) / p_in
    gross_marginal_bps = round(gross_marginal_return * 10000, 2)

    # Friction Drag
    total_drag_bps = round(gross_marginal_bps - net_return_bps, 2)

    # Component Breakdown
    curve_fees_total = (fees_b['protocol'] + fees_b['creator']) + (fees_s['protocol'] + fees_s['creator'])
    curve_fees_bps = round((curve_fees_total / outlay_lamports) * 10000, 2)

    fixed_hurdle_total = cost_in + cost_out
    fixed_hurdle_bps = round((fixed_hurdle_total / outlay_lamports) * 10000, 2)

    # Price impact drag
    eff_p_in = gross_b / tok_b
    eff_p_out = gross_s / tok_b
    buy_impact = (eff_p_in - p_in) / p_in
    sell_impact = (p_out - eff_p_out) / p_out if p_out > 0 else 0
    price_impact_bps = round((buy_impact + sell_impact) * 10000, 2)

    return dict(
        status='supported',
        reasons=(),
        executable_return_status='unavailable',
        label='parameterized_hypothetical_simulation',
        model_version=MODEL_VERSION,
        mint=launch_dict.get('mint'),
        ordinal=launch_dict.get('ordinal'),
        decision_age=decision_age,
        horizon=horizon,
        entry_delay=dt_in,
        exit_delay=dt_out,
        position_lamports=pos_lamports,
        regime=regime_name,
        gross_marginal_bps=gross_marginal_bps,
        net_return_bps=net_return_bps,
        net_pnl_lamports=net_pnl,
        profitable=bool(net_return_bps > 0),
        friction_drag_bps=total_drag_bps,
        drag_components=dict(
            curve_fees_bps=curve_fees_bps,
            fixed_hurdle_bps=fixed_hurdle_bps,
            price_impact_bps=price_impact_bps
        ),
        costs=dict(
            entry_costs_lamports=cost_in,
            exit_costs_lamports=cost_out,
            total_fixed_costs_lamports=fixed_hurdle_total,
            trade_outlay_lamports=trade_sol_b,
            total_outlay_lamports=outlay_lamports,
            net_proceeds_lamports=proceeds_lamports
        ),
        simulation_note='Certified live execution evidence absent; modeled as parameterized hypothetical execution.'
    )


def extract_dual_track_launches(base_dir=None, batches=None):
    """Load and recover launches across saved batch databases, partitioning into disjoint tracks."""
    if base_dir is None:
        base_dir = Path('work/token-research-suite/research')
    else:
        base_dir = Path(base_dir)

    if batches is None:
        batches = ['batch-100-01', 'batch-100-02', 'batch-100-03']

    track_1_launches = []
    track_2_recovered = []
    track_2_persistent = []

    for bname in batches:
        db_path = base_dir / bname / 'pipeline.sqlite'
        if not db_path.exists():
            continue
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        try:
            jobs = conn.execute(
                'SELECT * FROM research_jobs WHERE result IS NOT NULL ORDER BY ordinal'
            ).fetchall()
            for job in jobs:
                res = json.loads(job['result'])
                cov = res.get('coverage', {})
                rec = recover_launch(conn, job)
                rec['batch'] = bname

                if cov.get('coverage') == 'complete':
                    track_1_launches.append(rec)
                elif rec['is_recovered']:
                    track_2_recovered.append(rec)
                    f60 = rec['features'].get('age_60', {})
                    pat = f60.get('candidate_patterns') or {}
                    if pat.get('positive_flow_in_both_30_second_windows'):
                        track_2_persistent.append(rec)
        finally:
            conn.close()

    # Enforce strict disjointness invariant
    t1_mints = {l['mint'] for l in track_1_launches}
    t2_mints = {l['mint'] for l in track_2_recovered}
    assert t1_mints.isdisjoint(t2_mints), 'Invariant violation: Track 1 and Track 2 mints overlap!'

    return dict(
        track_1=track_1_launches,
        track_2=track_2_recovered,
        track_2_persistent=track_2_persistent
    )


def evaluate_cohort_friction(launches, cohort_label, scenarios=None):
    """Evaluate a cohort of launches across the scenario matrix and return aggregate statistics."""
    if scenarios is None:
        # Default parameter grid
        scenarios = []
        for h_start, h_dur in HORIZONS:
            for dt_in, dt_out in DELAYS:
                for pos_name, pos_val in POSITION_SIZES.items():
                    for reg_name in ('optimistic', 'realistic', 'pessimistic'):
                        scenarios.append(dict(
                            horizon_label=f'{h_start}+{h_dur}',
                            decision_age=h_start,
                            horizon=h_dur,
                            dt_in=dt_in,
                            dt_out=dt_out,
                            delay_label=f'dt={dt_in}s',
                            pos_name=pos_name,
                            pos_lamports=pos_val,
                            regime=reg_name
                        ))

    results_by_scenario = {}
    for sc in scenarios:
        key = (sc['horizon_label'], sc['delay_label'], sc['pos_name'], sc['regime'])
        sims = [
            simulate_hypothetical_round_trip(
                l, sc['decision_age'], sc['horizon'], sc['dt_in'], sc['dt_out'],
                sc['pos_lamports'], sc['regime']
            )
            for l in launches
        ]
        supported = [s for s in sims if s.get('status') == 'supported']
        if not supported:
            continue

        gross_vals = [s['gross_marginal_bps'] for s in supported]
        net_vals = [s['net_return_bps'] for s in supported]
        drag_vals = [s['friction_drag_bps'] for s in supported]
        wins = [s['profitable'] for s in supported]

        results_by_scenario[key] = dict(
            horizon=sc['horizon_label'],
            delay=sc['delay_label'],
            position_size=sc['pos_name'],
            regime=sc['regime'],
            total_evaluated=len(launches),
            supported_count=len(supported),
            median_gross_bps=round(statistics.median(gross_vals), 2),
            mean_gross_bps=round(statistics.mean(gross_vals), 2),
            median_net_bps=round(statistics.median(net_vals), 2),
            mean_net_bps=round(statistics.mean(net_vals), 2),
            median_drag_bps=round(statistics.median(drag_vals), 2),
            mean_drag_bps=round(statistics.mean(drag_vals), 2),
            win_rate_pct=round((sum(wins) / len(supported)) * 100, 2),
            sample_simulations=supported[:2]  # Keep a couple for verification
        )

    return dict(
        cohort=cohort_label,
        count=len(launches),
        scenarios=results_by_scenario
    )


def run_cross_track_execution_reconciliation(base_dir=None, batches=None):
    """Run full cross-track execution friction evaluation and produce structured results."""
    cohorts = extract_dual_track_launches(base_dir, batches)

    t1 = evaluate_cohort_friction(cohorts['track_1'], 'Track 1 Benchmark Cohort (N = 103)')
    t2 = evaluate_cohort_friction(cohorts['track_2'], 'Track 2 Piecewise Recovered Cohort (N = 87)')
    t2_pers = evaluate_cohort_friction(cohorts['track_2_persistent'], 'Track 2 Persistent-Flow Subset (N = 16)')

    return dict(
        model_version=MODEL_VERSION,
        pooling_prohibited=True,
        denominators=dict(
            track_1_count=len(cohorts['track_1']),
            track_2_count=len(cohorts['track_2']),
            track_2_persistent_count=len(cohorts['track_2_persistent'])
        ),
        track_1=t1,
        track_2=t2,
        track_2_persistent_flow=t2_pers
    )
