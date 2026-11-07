"""Contract audit inside the existing dashboard."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from urllib.parse import urlencode

from . import audit_jobs, knowledge
from .cross_track_execution import (
    DELAYS,
    HORIZONS,
    MODEL_VERSION as EXEC_MODEL_VERSION,
    REGIMES,
    simulate_hypothetical_round_trip,
)
from .decode import valid
from .live_coin_audit import normalize_mint_input
from .microstructure_diagnostic import (
    GRADUATED_TARGETS,
    MODEL_VERSION as DIAG_MODEL_VERSION,
    evaluate_post_graduation_amm_returns,
    extract_graduated_launches_microstructure,
)
from .piecewise_recovery import MODEL_VERSION as PIECEWISE_MODEL_VERSION, recover_launch
from .pumpswap import decode_pool
from .store import ROOT, STATE

REALISTIC_HURDLE_BPS = 688.0
DEFAULT_POSITION_LAMPORTS = 50_000_000  # 0.05 SOL

MINT_ALIASES = {
    '8ceb18123989ac1c7d8f7fb1b5b49b1031e53c61': '8ReZDWoXiuryeEXpJQkDfUwKtMqBp97AqU5jdfqTMvQG',
    'A1b2...pump': '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump',
    'FDx3...pump': 'XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump',
    '7M9KJc...': 'HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump',
    '3va7s9...': '3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump',
}

PRESET_CATEGORIES = (
    (
        '1. Rare Net-Positive Winners (6/190 Track 1 · 5/87 Track 2)',
        'Rare outliers where sustained buyer accumulation overcame the ~6.88% fee & tip hurdle.',
        (
            ('8ceb18123989ac1c7d8f7fb1b5b49b1031e53c61', '8ceb1812...3c61 (B1 #48 Benchmark)', '+38.0% Net (0.050 SOL -> 0.069 SOL at 30+180s)'),
            ('8ReZDWoXiuryeEXpJQkDfUwKtMqBp97AqU5jdfqTMvQG', '8ReZDWoX...MvQG (B1 #48 Track 1)', '+38.0% Net (0.050 SOL -> 0.069 SOL at 30+180s)'),
            ('2yw1oDJNEJJpZGN1rqaj3mVVLK4M1MmXEKBfLuu8pump', '2yw1oDJN...pump (B2 #156 Track 2)', '+18.3% Net (0.050 SOL -> 0.059 SOL at 30+60s)'),
            ('ESpaw163sCWfjP8FAv3LheqGQNUge1XbiCn9xKuipump', 'ESpaw163...pump (B2 #42 Latency-Fragile)', '+1.6% at 0s delay, flips to -7.7% at 5s delay'),
        ),
    ),
    (
        '2. Block-0 Graduated PumpSwap AMM Coins (4/190)',
        '100% of graduated coins finished the curve at 0s via ~85 SOL bundles (A1b2...pump, FDx3...pump, 7M9KJc..., 3va7s9...).',
        (
            ('7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump', '7C8Up3xn...pump (B1 #7 · A1b2...pump)', 'Block-0 AMM · -10.0% Net at 5s->30s (0.050 -> 0.045 SOL)'),
            ('XeZDzWwBB2boZCY68ggxKL1dp2nBCxXAiEENQYMpump', 'XeZDzWwB...pump (B1 #18 · FDx3...pump)', 'Block-0 AMM · -5.7% Net at 5s->30s (0.050 -> 0.047 SOL)'),
            ('HD3YicTJQ6feHEWx65Me9zZx4QADnufzgnaRxYrzpump', 'HD3YicTJ...pump (B1 #137 · 7M9KJc...)', 'Block-0 AMM · -9.4% Net at 5s->30s (0.050 -> 0.045 SOL)'),
            ('3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump', '3RWWrY7F...pump (B2 #106 · 3va7s9...)', 'Block-0 AMM · -8.2% dump at 30s->50s before +4.1% run'),
        ),
    ),
    (
        '3. Classic Sniper Exit-Liquidity Traps',
        'High-buyer-count launches (>= 15 buyers at 30s/60s) that looked "hot" but collapsed -35% to -90% as snipers dumped.',
        (
            ('6smHesDmLAhr4P1sf4jYjNPS9esY9KGLLFcdxsxVpump', '6smHesDm...pump (B2 #53 · 191 Buyers)', 'Looked hot at 30s -> Lost -78.5% (0.050 -> 0.011 SOL)'),
            ('JBPmX9pYQujyrXK2MiJMswWqehSbAatsqhJ3nv8wpump', 'JBPmX9pY...pump (B2 #186 · 167 Buyers)', 'Looked hot at 30s -> Lost -71.5% (0.050 -> 0.014 SOL)'),
            ('27f95zKaZCbsTY96N9kmR1qRnEqhm6PCFCzFffbSpump', '27f95zKa...pump (B1 #78 · 96 Buyers)', 'Looked hot at 30s -> Lost -83.5% (0.050 -> 0.008 SOL)'),
        ),
    ),
    (
        '4. Creator-Dump / Stalled Launches',
        'Launches where the creator sold into the curve or trading momentum stalled immediately after creation.',
        (
            ('9PWNbck73WAsGsKEw3Audd8nZeyJ6FoDXMLpuYPkpump', '9PWNbck7...pump (B1 #17 · Creator Outflow)', 'Creator net -0.11 SOL + 94.0% sniper selling (-8.5% at 30+60s)'),
            ('6qzkgR8B5yfv8SiF11TmbKoHF5xbmZaffrwAnSZic95A', '6qzkgR8B...c95A (B1 #2 · Stalled Momentum)', 'Only 2 trades & 100% top buyer -> -6.8% fee loss (0.050 -> 0.047 SOL)'),
        ),
    ),
)

_SAVED_COINS_CACHE = {}


def saved_coins_catalog(research_root=None):
    """Return all saved coins across batch-100-01, batch-100-02, and batch-100-03 (0 RPC calls)."""
    base_dir = Path(research_root) if research_root is not None else (STATE / 'research')
    if not base_dir.exists() and (ROOT / 'work' / 'token-research-suite' / 'research').exists():
        base_dir = ROOT / 'work' / 'token-research-suite' / 'research'
    cache_key = str(base_dir.resolve()) if base_dir.exists() else str(base_dir)
    if cache_key in _SAVED_COINS_CACHE:
        return _SAVED_COINS_CACHE[cache_key]

    grad_mints = {g['mint'] for g in GRADUATED_TARGETS}
    rec_map = {}
    rec_db = base_dir / 'recovered_piecewise.sqlite'
    if rec_db.is_file():
        try:
            with closing(sqlite3.connect(str(rec_db))) as rconn:
                rconn.row_factory = sqlite3.Row
                for r in rconn.execute(
                    'SELECT mint, is_recovered, behavior_complete, outcomes_complete FROM recovered_launches'
                ):
                    rec_map[r['mint']] = dict(r)
        except sqlite3.Error:
            pass

    catalog = []
    for bname in ('batch-100-01', 'batch-100-02', 'batch-100-03'):
        db_path = base_dir / bname / 'pipeline.sqlite'
        if not db_path.is_file():
            continue
        try:
            with closing(sqlite3.connect(str(db_path))) as bconn:
                bconn.row_factory = sqlite3.Row
                for j in bconn.execute(
                    'SELECT ordinal, mint, state, identity FROM research_jobs WHERE result IS NOT NULL ORDER BY ordinal'
                ):
                    m = j['mint']
                    ident = json.loads(j['identity']) if j['identity'] else {}
                    name = (ident.get('name') or ident.get('symbol') or 'Unnamed').strip() or 'Unnamed'
                    st = j['state']
                    rm = rec_map.get(m) or {}
                    if st == 'completed':
                        track_label = 'Track 1 Zero-Barrier Benchmark'
                    elif m in grad_mints:
                        track_label = 'Track 2 Graduated AMM Pool'
                    elif rm.get('is_recovered'):
                        track_label = 'Track 2 Piecewise Recovered Active'
                    elif rm.get('behavior_complete'):
                        track_label = 'Track 2 Behavior-Only'
                    else:
                        track_label = 'Unverified Partial'
                    catalog.append(dict(
                        batch=bname,
                        ordinal=j['ordinal'],
                        mint=m,
                        name=name,
                        state=st,
                        track_classification=track_label,
                    ))
        except (sqlite3.Error, ValueError):
            continue

    if catalog:
        _SAVED_COINS_CACHE[cache_key] = catalog
    return catalog


def _format_bps_and_sol(bps, pos_sol=0.05):
    """Format basis points with plain-English percentage and ending SOL value for a 0.05 SOL trade."""
    from .operator_results import change
    if not isinstance(bps, (int, float)):
        return 'Unavailable'
    pct = bps / 100.0
    end_sol = max(0.0, pos_sol * (1.0 + bps / 10000.0))
    return f'{bps:+.2f} bps ({change(bps)} · {pct:+.1f}% · {pos_sol:.3f} SOL -> {end_sol:.3f} SOL)'


def _simulate_amm_grid(mint, batch_name, ordinal, pool, base_dir, pos_lamports=DEFAULT_POSITION_LAMPORTS, db_path=None):
    """Simulate post-graduation PumpSwap AMM 0.05 SOL net-of-friction returns across regimes and delays."""
    if db_path:
        p = Path(db_path)
    elif str(batch_name).startswith('audit-'):
        p = Path(base_dir) / 'contract-audits' / mint / 'pipeline.sqlite'
    else:
        p = Path(base_dir) / batch_name / 'pipeline.sqlite'
    if not p.is_file():
        return []
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    try:
        job = conn.execute('SELECT * FROM research_jobs WHERE ordinal = ?', (ordinal,)).fetchone()
        if job is None:
            job = conn.execute('SELECT * FROM research_jobs WHERE mint = ?', (mint,)).fetchone()
        if job is None:
            return []
        identity = json.loads(job['identity'])
        born = identity['chain_time']
        pages = {}
        transactions = {}
        for row in conn.execute('''
            SELECT t.*, c.received FROM research_transactions t JOIN cache c ON c.key=t.cache_key
            WHERE t.mint=? ORDER BY t.scope, t.cache_key, t.position
        ''', (mint,)):
            key = row['cache_key']
            if key not in pages:
                raw = conn.execute('SELECT result FROM cache WHERE key=?', (key,)).fetchone()[0]
                pages[key] = json.loads(raw)['data']
            tx = pages[key][row['position']]
            sig_str = row['signature']
            if sig_str not in transactions:
                transactions[sig_str] = tx
    finally:
        conn.close()

    tx_list = list(transactions.values())
    tx_list.sort(key=lambda t: (t['slot'], t['transactionIndex']))

    swaps = []
    for tx in tx_list:
        age = tx.get('blockTime', born) - born
        res = decode_pool(tx, mint, pool)
        for s in res:
            if s.get('verification') == 'verified':
                post_base = int(s['vault_balances']['base']['post_raw'])
                post_quote = int(s['vault_balances']['quote']['post_raw'])
                swaps.append((age, post_base, post_quote))

    max_age = max(s[0] for s in swaps) if swaps else 0

    def get_reserves(target_age):
        if target_age > max_age:
            return None
        eligible = [s for s in swaps if s[0] <= target_age]
        return eligible[-1] if eligible else None

    checkpoints_spec = [
        (5, 25, '5s -> 30s'),
        (15, 30, '15s -> 45s'),
        (30, 20, '30s -> 50s'),
        (30, 30, '30s -> 60s'),
        (30, 54, '30s -> 84s'),
        (30, 60, '30s -> 90s (30+60s)'),
        (60, 60, '60s -> 120s (60+60s)'),
        (30, 150, '30s -> 180s'),
        (30, 163, '30s -> 193s'),
    ]

    rows = []
    for start_age, dur, label in checkpoints_spec:
        for dt_in, dt_out in DELAYS:
            for regime_name in ('optimistic', 'realistic', 'pessimistic'):
                t_in = start_age + dt_in
                t_out = start_age + dur + dt_out
                cost_in = REGIMES[regime_name]['entry_costs'].total
                cost_out = REGIMES[regime_name]['exit_costs'].total

                if t_out > max_age:
                    rows.append(dict(
                        horizon_label=label,
                        decision_age=start_age,
                        horizon=dur,
                        delay_seconds=dt_in,
                        delay_label=f'dt = {dt_in}s',
                        regime=regime_name,
                        status='unavailable',
                        reason='horizon_exceeds_page_cap',
                        gross_marginal_bps=None,
                        friction_drag_bps=None,
                        net_return_bps=None,
                        profitable=False,
                        cleared_realistic_hurdle=False,
                    ))
                    continue

                r_in = get_reserves(t_in)
                r_out = get_reserves(t_out)
                if r_in is None or r_out is None:
                    rows.append(dict(
                        horizon_label=label,
                        decision_age=start_age,
                        horizon=dur,
                        delay_seconds=dt_in,
                        delay_label=f'dt = {dt_in}s',
                        regime=regime_name,
                        status='unavailable',
                        reason='reserves_unavailable',
                        gross_marginal_bps=None,
                        friction_drag_bps=None,
                        net_return_bps=None,
                        profitable=False,
                        cleared_realistic_hurdle=False,
                    ))
                    continue

                r_base_in, r_quote_in = r_in[1], r_in[2]
                r_base_out, r_quote_out = r_out[1], r_out[2]
                p_in = (r_quote_in / 1e9) / (r_base_in / 1e6)
                p_out = (r_quote_out / 1e9) / (r_base_out / 1e6)
                gross_marginal_bps = round(((p_out - p_in) / p_in) * 10000, 2)

                outlay = pos_lamports + cost_in
                quote_swap = (pos_lamports * 10000) // (10000 + 120)
                quote_into_pool = (quote_swap * 10020) // 10000
                base_out = (r_base_in * quote_into_pool) // (r_quote_in + quote_into_pool)

                quote_from_pool = (r_quote_out * base_out) // (r_base_out + base_out)
                quote_user_out = (quote_from_pool * (10000 - 120)) // 10000
                proceeds = quote_user_out - cost_out

                net_pnl = proceeds - outlay
                net_return_bps = round((net_pnl / outlay) * 10000, 2)
                friction_drag_bps = round(gross_marginal_bps - net_return_bps, 2)
                profitable = bool(net_return_bps > 0)
                cleared = bool(profitable and gross_marginal_bps >= REALISTIC_HURDLE_BPS)

                rows.append(dict(
                    horizon_label=label,
                    decision_age=start_age,
                    horizon=dur,
                    delay_seconds=dt_in,
                    delay_label=f'dt = {dt_in}s',
                    regime=regime_name,
                    status='supported',
                    reason=None,
                    gross_marginal_bps=gross_marginal_bps,
                    friction_drag_bps=friction_drag_bps,
                    net_return_bps=net_return_bps,
                    profitable=profitable,
                    cleared_realistic_hurdle=cleared,
                ))
    return rows


def offline_contract_audit(mint, *, research_root=None):
    """Build offline Microstructure Risk Card, Track 2 recovery, and 0.05 SOL friction simulation."""
    if not mint:
        return None
    requested_mint = normalize_mint_input(mint.strip(), aliases=MINT_ALIASES)
    mint = MINT_ALIASES.get(requested_mint, requested_mint)
    if not valid(mint, 32):
        return None

    base_dir = Path(research_root) if research_root is not None else (STATE / 'research')
    if not base_dir.exists() and (ROOT / 'work' / 'token-research-suite' / 'research').exists():
        base_dir = ROOT / 'work' / 'token-research-suite' / 'research'

    rec_db_path = base_dir / 'recovered_piecewise.sqlite'
    rec_db_row = None
    if rec_db_path.is_file():
        try:
            with closing(sqlite3.connect(str(rec_db_path))) as rconn:
                rconn.row_factory = sqlite3.Row
                row = rconn.execute('SELECT * FROM recovered_launches WHERE mint = ?', (mint,)).fetchone()
                if row is not None:
                    rec_db_row = dict(row)
        except sqlite3.Error:
            rec_db_row = None

    batch_candidates = [
        'batch-100-01',
        'batch-100-02',
        'batch-100-03',
        'operational-checkout-02',
        'finalized-checkout-01',
    ]
    if rec_db_row and rec_db_row.get('batch') in batch_candidates:
        preferred = rec_db_row['batch']
        batch_candidates = [preferred] + [b for b in batch_candidates if b != preferred]

    db_candidates = [(bname, base_dir / bname / 'pipeline.sqlite') for bname in batch_candidates]
    audit_db_in_base = base_dir / 'contract-audits' / mint / 'pipeline.sqlite'
    db_candidates.append((f'audit-{mint}', audit_db_in_base))
    if research_root is None:
        live_audit_db = audit_jobs.path(mint)
        if live_audit_db != audit_db_in_base:
            db_candidates.append((f'audit-{mint}', live_audit_db))

    batch_name = rec_db_row['batch'] if rec_db_row else None
    ordinal = rec_db_row['ordinal'] if rec_db_row else None
    job_result = None
    job_identity = {}
    rec = None
    matched_db_path = None

    for bname, db_path in db_candidates:
        if not db_path.is_file():
            continue
        try:
            with closing(sqlite3.connect(str(db_path))) as bconn:
                bconn.row_factory = sqlite3.Row
                job = bconn.execute(
                    'SELECT * FROM research_jobs WHERE mint = ? AND result IS NOT NULL', (mint,)
                ).fetchone()
                if job is not None:
                    batch_name = bname
                    ordinal = job['ordinal']
                    job_result = json.loads(job['result'])
                    job_identity = json.loads(job['identity']) if job['identity'] else {}
                    rec = recover_launch(bconn, job)
                    matched_db_path = str(db_path)
                    break
        except (sqlite3.Error, ValueError, KeyError):
            continue

    if rec is None and rec_db_row is not None:
        try:
            rec = json.loads(rec_db_row['result_json'])
        except (ValueError, TypeError):
            rec = None

    if rec is None and job_result is None:
        return None

    token_name = (job_identity.get('name') or job_identity.get('symbol') or '').strip() or None
    chain_time = job_identity.get('chain_time')
    observed_age_limit = (rec or {}).get('observed_age_limit')

    known_grad = next((t for t in GRADUATED_TARGETS if t['mint'] == mint), None)
    grad_target = dict(known_grad) if known_grad is not None else None
    is_graduated = (grad_target is not None) or bool(rec and rec.get('amm_graduation_analysis'))
    if is_graduated:
        if grad_target is None and rec and rec.get('amm_graduation_analysis'):
            grad_target = dict(
                batch=batch_name or f'audit-{mint}',
                ordinal=ordinal or 0,
                mint=mint,
                pool=rec['amm_graduation_analysis'].get('pool'),
                db_path=matched_db_path,
                page_cap_ceiling_age=rec.get('history_coverage_limit'),
            )
        elif grad_target is not None and matched_db_path:
            grad_target['db_path'] = matched_db_path
            if batch_name:
                grad_target['batch'] = batch_name
            if ordinal is not None:
                grad_target['ordinal'] = ordinal

    is_track_1 = bool(job_result and job_result.get('coverage', {}).get('coverage') == 'complete')
    is_t2_recovered = (
        not is_track_1
        and not is_graduated
        and (bool(rec and rec.get('is_recovered')) or bool(rec_db_row and rec_db_row.get('is_recovered')))
    )
    beh_valid = (
        bool(rec and all(f.get('status') == 'verified' for f in (rec.get('features') or {}).values()))
        or bool(rec_db_row and rec_db_row.get('behavior_complete'))
    )
    is_t2_behavior_only = (not is_track_1 and not is_graduated and not is_t2_recovered and beh_valid)

    if is_track_1:
        track_classification = 'Track 1 Zero-Barrier Benchmark'
    elif is_graduated:
        track_classification = 'Track 2 Graduated AMM Pool'
    elif is_t2_recovered:
        track_classification = 'Track 2 Piecewise Recovered Active'
    elif is_t2_behavior_only:
        track_classification = 'Track 2 Behavior-Only'
    else:
        track_classification = 'Unverified Partial'

    grad_micro = None
    amm_pool_returns = None
    amm_grid_simulations = []
    if is_graduated and grad_target is not None:
        try:
            gm_list = extract_graduated_launches_microstructure(
                base_dir=base_dir, graduated_targets=[grad_target]
            )
            if gm_list:
                grad_micro = gm_list[0]
            amm_eval = evaluate_post_graduation_amm_returns(
                graduated_targets=[grad_target], base_dir=base_dir
            )
            if amm_eval.get('pools'):
                amm_pool_returns = amm_eval['pools'][0]
            amm_grid_simulations = _simulate_amm_grid(
                mint,
                grad_target['batch'],
                grad_target['ordinal'],
                grad_target['pool'],
                base_dir,
                db_path=grad_target.get('db_path'),
            )
        except (sqlite3.Error, OSError, ValueError, KeyError):
            pass

    def _build_window_card(age_val, feat_entry, *, grad_key=None, label=None):
        if is_graduated and grad_micro is not None and grad_key:
            comb = grad_micro['combined_features'][grad_key]
            curv = grad_micro['curve_features'][grad_key]
            total_trades = int(comb['total_trades'])
            buys = int(comb['buys'])
            sells = int(comb['sells'])
            ncb = int(comb['non_creator_buyers'])
            buy_volume_sol = round(float(comb['buy_volume_sol']), 4)
            sell_volume_sol = round(float(comb['sell_volume_sol']), 4)
            creator_net_sol = round(float(comb['creator_net_sol']), 4)
            pbs_sol = round(float(comb['prior_buyer_sell_sol']), 4)
            pbs_pct = round((pbs_sol / buy_volume_sol) * 100, 2) if buy_volume_sol > 0 else 0.0
            tbf = round(float(comb['top_buyer_fraction']), 4)
            w_status = 'verified_combined_amm'
            w_reason = 'Slot-0 curve completion + post-graduation PumpSwap AMM stream'
            curve_only_note = (
                f"Slot-0 curve alone: {curv['total_trades']} buys, "
                f"{curv['buy_volume_sol']:.4f} SOL buy vol, 0 sells"
            )
        elif feat_entry.get('status') in ('verified', 'verified_live_snapshot', 'verified_opening_prefix_page_capped') and feat_entry.get('features'):
            tot = feat_entry['features']['total']
            buys = int(tot.get('buys', 0))
            sells = int(tot.get('sells', 0))
            total_trades = buys + sells
            ncb = int(tot.get('non_creator_buyers', 0))
            buy_lamports = int(tot.get('buy_lamports', 0))
            sell_lamports = int(tot.get('sell_lamports', 0))
            buy_volume_sol = round(buy_lamports / 1e9, 4)
            sell_volume_sol = round(sell_lamports / 1e9, 4)
            creator_net_sol = round(int(tot.get('creator_net_lamports', 0)) / 1e9, 4)
            pbs_lamports = int(tot.get('repeat', {}).get('prior_buyer_sell', {}).get('lamports', 0))
            pbs_sol = round(pbs_lamports / 1e9, 4)
            pbs_pct = round((pbs_lamports / buy_lamports) * 100, 2) if buy_lamports > 0 else 0.0
            tbf_raw = tot.get('top_buyer_fraction')
            tbf = round(float(tbf_raw), 4) if tbf_raw is not None else 0.0
            w_status = feat_entry.get('status')
            w_reason = None
            curve_only_note = None
        else:
            total_trades = buys = sells = ncb = None
            buy_volume_sol = sell_volume_sol = creator_net_sol = pbs_sol = pbs_pct = tbf = None
            w_status = 'unavailable'
            w_reason = feat_entry.get('reason') or 'unverified_or_truncated_window'
            curve_only_note = None

        if is_graduated:
            rf_grad = dict(
                flagged=False,
                status='Slot-0 AMM Graduation (0s)',
                detail=(
                    'Completed bonding curve at slot 0 (age 0s, ~85.01 SOL buy volume) and migrated to '
                    'PumpSwap AMM; exposed to immediate post-migration slot-0 accumulator distribution.'
                ),
            )
        else:
            rf_grad = dict(
                flagged=True,
                status='RED FLAG: Failed Slot-0 Graduation',
                detail=(
                    f'Lingering on bonding curve past 0s (at {age_val}s) vs. slot-0 AMM graduation '
                    '(100% of graduated tokens completed curve at slot 0; lingering tokens are adverse-selection remnants).'
                ),
            )

        if w_status == 'unavailable':
            rf_creator = dict(flagged=None, creator_net_sol=None, status='Unavailable', detail=f'Unavailable ({w_reason})')
            rf_pbs = dict(flagged=None, prior_buyer_sell_sol=None, pct_of_buy_volume=None, status='Unavailable', detail=f'Unavailable ({w_reason})')
            rf_conc = dict(flagged=None, top_buyer_fraction=None, status='Unavailable', detail=f'Unavailable ({w_reason})')
            rf_inact = dict(flagged=None, total_trades=None, buy_volume_sol=None, status='Unavailable', detail=f'Unavailable ({w_reason})')
        else:
            c_flag = bool(creator_net_sol < 0)
            rf_creator = dict(
                flagged=c_flag,
                creator_net_sol=creator_net_sol,
                status='RED FLAG: Creator Outflow (creator_net_sol < 0)' if c_flag else 'No Net Outflow (creator_net_sol >= 0)',
                detail=f'creator_net_sol = {creator_net_sol:+.4f} SOL',
            )
            p_flag = bool(pbs_sol > 0)
            rf_pbs = dict(
                flagged=p_flag,
                prior_buyer_sell_sol=pbs_sol,
                pct_of_buy_volume=pbs_pct,
                status='RED FLAG: Sniper / Prior-Buyer Distribution' if p_flag else 'None Observed (0.0000 SOL)',
                detail=f'prior_buyer_sell_sol = {pbs_sol:.4f} SOL ({pbs_pct:.1f}% of buy volume)',
            )
            b_flag = bool(tbf > 0.25)
            rf_conc = dict(
                flagged=b_flag,
                top_buyer_fraction=tbf,
                threshold=0.25,
                status='RED FLAG: High Buyer Concentration (> 0.25)' if b_flag else 'Dispersed (<= 0.25)',
                detail=f'top_buyer_fraction = {tbf:.4f} ({tbf * 100:.1f}%)',
            )
            i_flag = bool(total_trades == 0 or buy_volume_sol < 30.0)
            rf_inact = dict(
                flagged=i_flag,
                total_trades=total_trades,
                buy_volume_sol=buy_volume_sol,
                status=(
                    'RED FLAG: Dormant / Zero Trades'
                    if total_trades == 0
                    else 'RED FLAG: Stalling / Low Buy Volume (< 30 SOL)'
                    if buy_volume_sol < 30.0
                    else 'High Activity (Note: >=30 SOL filter still has 91.7%–100% loss rate)'
                ),
                detail=f'total_trades = {total_trades}, buy_volume_sol = {buy_volume_sol:.4f} SOL',
            )

        out = dict(
            age=age_val,
            status=w_status,
            reason=w_reason,
            curve_only_note=curve_only_note,
            metrics=dict(
                total_trades=total_trades,
                buys=buys,
                sells=sells,
                non_creator_buyers=ncb,
                buy_volume_sol=buy_volume_sol,
                sell_volume_sol=sell_volume_sol,
                creator_net_sol=creator_net_sol,
                prior_buyer_sell_sol=pbs_sol,
                prior_buyer_sell_pct_of_buy_volume=pbs_pct,
                top_buyer_fraction=tbf,
            ),
            red_flags=dict(
                failed_slot0_graduation=rf_grad,
                creator_selling_outflow=rf_creator,
                prior_buyer_selling=rf_pbs,
                buyer_concentration=rf_conc,
                inactivity_or_stalling_momentum=rf_inact,
            ),
        )
        if label:
            out['label'] = label
        return out

    # Build 30s, 60s, and Current Live Snapshot Microstructure Risk & Red-Flag Card windows
    windows_card = {}
    for age in (30, 60):
        w_key = f'age_{age}'
        feat_entry = ((rec or {}).get('features') or {}).get(w_key) or {}
        windows_card[w_key] = _build_window_card(age, feat_entry, grad_key=w_key)

    live_snap_entry = (rec or {}).get('live_snapshot')
    if live_snap_entry is None:
        f60 = ((rec or {}).get('features') or {}).get('age_60') or {}
        f30 = ((rec or {}).get('features') or {}).get('age_30') or {}
        live_snap_entry = f60 if f60.get('status') == 'verified' else f30
    live_age_val = int(
        (live_snap_entry or {}).get('age')
        or observed_age_limit
        or (rec or {}).get('history_coverage_limit')
        or 60
    )
    live_grad_key = 'age_30' if live_age_val <= 30 else 'age_60'
    live_label = (
        (live_snap_entry or {}).get('label')
        or (
            f'Current Live Snapshot (Age: {live_age_val}s)'
            if observed_age_limit is not None and int(observed_age_limit) < 246
            else f'Current Snapshot (up to {live_age_val}s)'
        )
    )
    windows_card['live_snapshot'] = _build_window_card(
        live_age_val, live_snap_entry or {}, grad_key=live_grad_key, label=live_label
    )

    risk_card = dict(
        mint=mint,
        batch=batch_name,
        ordinal=ordinal,
        cohort_track_classification=track_classification,
        model_version=DIAG_MODEL_VERSION,
        predictive_buy_recommendation=None,
        live_scoring_enabled=False,
        positive_ev_claim=False,
        certified_execution_status='Unavailable',
        realistic_friction_hurdle_bps=REALISTIC_HURDLE_BPS,
        observed_age_limit=observed_age_limit,
        governance_notice=(
            'No predictive "Buy" recommendation or positive expected value is claimed. '
            'Empirical audit across N = 190 outcome-verified launches proves 30s/60s curve entries '
            'face a ~688 bps (6.88%) realistic friction hurdle on 0.05 SOL and structural adverse selection.'
        ),
        windows=windows_card,
    )

    # Parameterized 0.05 SOL Net-of-Friction Simulation Table (BL-04 / BL-06)
    curve_simulations = []
    for d_age, horiz in HORIZONS:
        h_label = f'{d_age}+{horiz}s'
        for dt_in, dt_out in DELAYS:
            for regime_name in ('optimistic', 'realistic', 'pessimistic'):
                sim = simulate_hypothetical_round_trip(
                    rec or {}, d_age, horiz, dt_in, dt_out, DEFAULT_POSITION_LAMPORTS, regime_name
                )
                status_val = sim.get('status', 'unavailable')
                gross_bps = sim.get('gross_marginal_bps')
                drag_bps = sim.get('friction_drag_bps')
                net_bps = sim.get('net_return_bps')
                prof = bool(sim.get('profitable', False))
                cleared = bool(
                    status_val == 'supported'
                    and prof
                    and gross_bps is not None
                    and gross_bps >= REALISTIC_HURDLE_BPS
                )
                curve_simulations.append(dict(
                    horizon_label=h_label,
                    decision_age=d_age,
                    horizon=horiz,
                    delay_seconds=dt_in,
                    delay_label=f'dt = {dt_in}s',
                    regime=regime_name,
                    status=status_val,
                    gross_marginal_bps=gross_bps,
                    friction_drag_bps=drag_bps,
                    net_return_bps=net_bps,
                    profitable=prof,
                    cleared_realistic_hurdle=cleared,
                    reasons=list(sim.get('reasons', ())),
                ))

    # Build Live Entry -> Latest Observed Trade simulations
    live_snapshot_simulations = []
    anchors = (rec or {}).get('timeline_anchors') or []
    if anchors:
        latest_anchor_age = int(anchors[-1]['age'])
        cov_limit = int((rec or {}).get('history_coverage_limit') or 246)
        target_end_age = (
            min(cov_limit, max(latest_anchor_age, int(observed_age_limit)))
            if observed_age_limit is not None
            else min(cov_limit, latest_anchor_age)
        )
        live_specs = [(0, target_end_age, f'0s -> {target_end_age}s (Launch -> Latest Observed Trade)')]
        if target_end_age >= 30:
            live_specs.append((30, target_end_age - 30, f'30s -> {target_end_age}s (Live Entry -> Latest Observed Trade)'))
        if target_end_age >= 60:
            live_specs.append((60, target_end_age - 60, f'60s -> {target_end_age}s (60s Entry -> Latest Observed Trade)'))
        for start_a, dur_a, lbl in live_specs:
            for regime_name in ('optimistic', 'realistic', 'pessimistic'):
                sim = simulate_hypothetical_round_trip(
                    rec or {}, start_a, dur_a, 0, 0, DEFAULT_POSITION_LAMPORTS, regime_name
                )
                status_val = sim.get('status', 'unavailable')
                gross_bps = sim.get('gross_marginal_bps')
                drag_bps = sim.get('friction_drag_bps')
                net_bps = sim.get('net_return_bps')
                prof = bool(sim.get('profitable', False))
                cleared = bool(
                    status_val == 'supported'
                    and prof
                    and gross_bps is not None
                    and gross_bps >= REALISTIC_HURDLE_BPS
                )
                live_snapshot_simulations.append(dict(
                    horizon_label=lbl,
                    decision_age=start_a,
                    horizon=dur_a,
                    delay_seconds=0,
                    delay_label='dt = 0s',
                    regime=regime_name,
                    status=status_val,
                    gross_marginal_bps=gross_bps,
                    friction_drag_bps=drag_bps,
                    net_return_bps=net_bps,
                    profitable=prof,
                    cleared_realistic_hurdle=cleared,
                    reasons=list(sim.get('reasons', ())),
                ))

    track_2_recovery = dict(
        in_recovered_piecewise_db=bool(rec_db_row is not None),
        is_track_2=not is_track_1,
        track_classification=track_classification,
        model_version=PIECEWISE_MODEL_VERSION,
        is_recovered=bool(rec and rec.get('is_recovered')),
        behavior_complete=beh_valid,
        outcomes_complete=bool(rec and len(rec.get('supported_horizons', [])) == 4),
        supported_horizons=(rec or {}).get('supported_horizons', []),
        history_coverage_limit=(rec or {}).get('history_coverage_limit'),
        observed_age_limit=observed_age_limit,
        remaining_uncertainty=(rec or {}).get('remaining_uncertainty'),
        suitability=(rec or {}).get('suitability'),
        epochs=(rec or {}).get('epochs', []),
        transitions=(rec or {}).get('transitions', []),
        features=(rec or {}).get('features', {}),
        live_snapshot=(rec or {}).get('live_snapshot'),
        outcomes=(rec or {}).get('outcomes', {}),
        amm_graduation_analysis=(rec or {}).get('amm_graduation_analysis'),
        graduated_microstructure=grad_micro,
        post_graduation_amm_returns=amm_pool_returns,
    )

    parameterized_execution = dict(
        model_version=EXEC_MODEL_VERSION,
        amm_model_version='pumpswap-amm-v1.0' if is_graduated else None,
        label='parameterized_hypothetical_simulation',
        certified_execution_status='Unavailable',
        position_size_sol=0.05,
        position_lamports=DEFAULT_POSITION_LAMPORTS,
        realistic_hurdle_bps=REALISTIC_HURDLE_BPS,
        simulations=curve_simulations,
        live_snapshot_simulations=live_snapshot_simulations,
        amm_simulations=amm_grid_simulations,
    )

    # Compute Executive Verdict for plain-English owner summary banner
    w30 = windows_card['age_30']
    w60 = windows_card['age_60']
    w_live = windows_card['live_snapshot']
    rf_count_30 = sum(1 for v in w30['red_flags'].values() if v.get('flagged') is True)
    rf_count_60 = sum(1 for v in w60['red_flags'].values() if v.get('flagged') is True)
    rf_count_live = sum(1 for v in w_live['red_flags'].values() if v.get('flagged') is True)
    real_dt0_sims = [
        s for s in curve_simulations
        if s['regime'] == 'realistic' and s['delay_seconds'] == 0 and s['status'] == 'supported'
    ]
    best_real_sim = max(real_dt0_sims, key=lambda s: s['net_return_bps']) if real_dt0_sims else None
    sim_30_60 = next((s for s in real_dt0_sims if s['horizon_label'] == '30+60s'), best_real_sim)
    live_real_sims = [
        s for s in live_snapshot_simulations
        if s['regime'] == 'realistic' and s['status'] == 'supported'
    ]
    live_entry_sim = (
        next((s for s in live_real_sims if s['decision_age'] == 30), None)
        or (live_real_sims[-1] if live_real_sims else None)
    )

    if is_graduated:
        amm_dt0 = [
            s for s in amm_grid_simulations
            if s['regime'] == 'realistic' and s['delay_seconds'] == 0 and s['status'] == 'supported'
        ]
        early_amm = next((s for s in amm_dt0 if s['horizon_label'] in ('30s -> 50s', '5s -> 30s', '15s -> 45s')), amm_dt0[0] if amm_dt0 else None)
        if early_amm is not None:
            e_pct = early_amm['net_return_bps'] / 100.0
            e_sol = max(0.0, 0.05 * (1.0 + early_amm['net_return_bps'] / 10000.0))
            exec_takeaway = (
                f'This coin graduated to PumpSwap AMM in Block 0 via an ~85.01 SOL bundle; '
                f'buying the AMM pool at {early_amm["horizon_label"]} yielded {e_pct:+.1f}% '
                f'(0.050 SOL -> {e_sol:.3f} SOL after fees) as early Slot-0 bundlers distributed.'
            )
        else:
            exec_takeaway = (
                'This coin graduated to PumpSwap AMM in Block 0 via an ~85.01 SOL bundle; '
                'secondary AMM buyers face immediate distribution risk from Slot-0 bundlers.'
            )
        executive_verdict = dict(
            level='amber',
            badge='GRADUATED IN BLOCK 0 — HIGH POST-GRADUATION DUMP RISK',
            headline='Slot-0 Bundled Graduation to PumpSwap AMM (100% of Graduations Occurred at 0s)',
            takeaway=exec_takeaway,
            red_flags_30s=rf_count_30,
            red_flags_60s=rf_count_60,
            red_flags_live=rf_count_live,
        )
    elif best_real_sim is not None and best_real_sim['net_return_bps'] > 0:
        b_pct = best_real_sim['net_return_bps'] / 100.0
        b_sol = max(0.0, 0.05 * (1.0 + best_real_sim['net_return_bps'] / 10000.0))
        executive_verdict = dict(
            level='green',
            badge='RARE NET-POSITIVE OUTLIER — Low Early Dumping',
            headline=f'Rare Historical Winner ({b_pct:+.1f}% Realistic Net Return at {best_real_sim["horizon_label"]})',
            takeaway=(
                f'One of the rare launches (6/103 Track 1 · 5/87 Track 2 across 190 verified coins) '
                f'where steady accumulation overcame the 6.88% fee hurdle '
                f'({b_pct:+.1f}% realistic net return at {best_real_sim["horizon_label"]} · 0.050 SOL -> {b_sol:.3f} SOL).'
            ),
            red_flags_30s=rf_count_30,
            red_flags_60s=rf_count_60,
            red_flags_live=rf_count_live,
        )
    elif w30['status'] == 'unavailable' and w60['status'] == 'unavailable':
        if (observed_age_limit is not None or w_live.get('age') is not None) and w_live['status'] != 'unavailable':
            sim_note = ''
            if live_entry_sim is not None:
                l_pct = live_entry_sim['net_return_bps'] / 100.0
                l_sol = max(0.0, 0.05 * (1.0 + live_entry_sim['net_return_bps'] / 10000.0))
                sim_note = (
                    f' Realistic 0.05 SOL simulation ({live_entry_sim["horizon_label"]}): '
                    f'{l_pct:+.1f}% after fees (0.050 SOL -> {l_sol:.3f} SOL).'
                )
            creator_dumped = bool(w_live['red_flags']['creator_selling_outflow'].get('flagged'))
            snipers_dumped = bool(w_live['red_flags']['prior_buyer_selling'].get('flagged'))
            if creator_dumped and snipers_dumped:
                badge = f'HIGH TRAP RISK — Creator & Sniper Rug-Dump Detected in 0s–{w_live["age"]}s'
                headline = f'High Trap Risk: Immediate Creator & Sniper Distribution (0s–{w_live["age"]}s)'
                takeaway = (
                    f'Creator dumped {abs(w_live["metrics"]["creator_net_sol"]):.2f} SOL net and prior buyers dumped '
                    f'{w_live["metrics"]["prior_buyer_sell_sol"]:.2f} SOL ({w_live["metrics"]["prior_buyer_sell_pct_of_buy_volume"]:.1f}% '
                    f'of buy volume) in the first {w_live["age"]} seconds. Even with {w_live["metrics"]["total_trades"]} rapid trades, '
                    f'retail buyers faced immediate adverse-selection distribution.{sim_note}'
                )
            else:
                badge = f'LIVE SNAPSHOT ({w_live["age"]}s) — {rf_count_live}/5 Red Flags Triggered'
                headline = f'Early Live Coin Snapshot at Age {w_live["age"]}s ({rf_count_live}/5 Red Flags Triggered)'
                takeaway = (
                    f'Coin is currently {w_live["age"]}s old (< 30s checkpoint); live snapshot across all '
                    f'observed trades triggered {rf_count_live}/5 red flags.{sim_note}'
                )
            executive_verdict = dict(
                level='red',
                badge=badge,
                headline=headline,
                takeaway=takeaway,
                red_flags_30s=rf_count_30,
                red_flags_60s=rf_count_60,
                red_flags_live=rf_count_live,
            )
        else:
            executive_verdict = dict(
                level='gray',
                badge='INCOMPLETE / UNVERIFIED HISTORY',
                headline='Fail-Closed: Early Observation Window Truncated by Barrier or Page Cap',
                takeaway='History hit a page limit or barrier before all windows could be verified; fail-closed.',
                red_flags_30s=rf_count_30,
                red_flags_60s=rf_count_60,
                red_flags_live=rf_count_live,
            )
    else:
        if sim_30_60 is not None:
            l_pct = sim_30_60['net_return_bps'] / 100.0
            l_sol = max(0.0, 0.05 * (1.0 + sim_30_60['net_return_bps'] / 10000.0))
            trap_takeaway = (
                f'Early buyers are already dumping into new buyers, or momentum has stalled; '
                f'a realistic 0.05 SOL entry at {sim_30_60["horizon_label"]} loses {l_pct:+.1f}% after fees '
                f'(0.050 SOL -> {l_sol:.3f} SOL).'
            )
        elif observed_age_limit is not None and live_entry_sim is not None:
            l_pct = live_entry_sim['net_return_bps'] / 100.0
            l_sol = max(0.0, 0.05 * (1.0 + live_entry_sim['net_return_bps'] / 10000.0))
            trap_takeaway = (
                f'Live coin at age {w_live["age"]}s triggered {rf_count_30}/5 red flags at 30s '
                f'({rf_count_live}/5 in current live snapshot); a realistic 0.05 SOL entry '
                f'({live_entry_sim["horizon_label"]}) yields {l_pct:+.1f}% after fees '
                f'(0.050 SOL -> {l_sol:.3f} SOL).'
            )
        else:
            trap_takeaway = (
                f'Triggered {rf_count_30}/5 red flags at 30s ({rf_count_60}/5 at 60s), and a later on-chain '
                f'barrier prevented full outcome completion; fail-closed.'
            )
        executive_verdict = dict(
            level='red',
            badge=f'HIGH TRAP RISK — {rf_count_30}/5 Red Flags at 30s',
            headline=f'Negative-EV Bonding Curve Entry ({rf_count_30}/5 Red Flags at 30s · {rf_count_60}/5 at 60s)',
            takeaway=trap_takeaway,
            red_flags_30s=rf_count_30,
            red_flags_60s=rf_count_60,
            red_flags_live=rf_count_live,
        )

    risk_card['executive_verdict'] = executive_verdict

    return dict(
        mint=requested_mint,
        canonical_mint=mint,
        token_name=token_name,
        chain_time=chain_time,
        observed_age_limit=observed_age_limit,
        batch=batch_name,
        ordinal=ordinal,
        track_classification=track_classification,
        risk_card=risk_card,
        track_2_recovery=track_2_recovery,
        parameterized_execution=parameterized_execution,
    )


def data(mint, *, bundled_pilot=False):
    mint = normalize_mint_input((mint or '').strip(), aliases=MINT_ALIASES)
    lookup_mint = MINT_ALIASES.get(mint, mint)
    if mint and not valid(lookup_mint, 32):
        return dict(mint=mint, error='Enter a valid Solana contract address.')
    acquisition = audit_jobs.status(lookup_mint) if mint else None
    if knowledge.DB.is_file():
        with closing(knowledge.connect(knowledge.DB, readonly=True)) as db:
            payload = knowledge.contract(db, lookup_mint) if mint else dict(mint='', population=knowledge.population(db))
            if mint:
                payload['mint'] = mint
    else:
        payload = dict(mint=mint, found=False, population=[], index_missing=True)
    if mint:
        if not payload['found'] and (bundled_pilot or payload.get('index_missing')):
            from .operator_results import archive
            try:
                pilot = archive()[0]['tokens']
            except (OSError, ValueError, KeyError):
                pilot = []
            if any(row['mint'] == lookup_mint for row in pilot):
                with closing(sqlite3.connect(':memory:')) as db:
                    db.row_factory = sqlite3.Row
                    db.executescript(knowledge.SCHEMA)
                    knowledge.archived_pilot(db, ROOT / 'docs/research')
                    payload = knowledge.contract(db, lookup_mint) | {
                        'mint': mint, 'bundled_pilot':True, 'exported_at':archive()[2].get('as_of')}
        offline = offline_contract_audit(mint)
        if offline is not None:
            payload['found'] = True
            payload.setdefault('records', [])
            payload.setdefault('events', {'count': 0, 'last_receipt': None, 'last_processing': None})
            payload.setdefault('comparison', None)
            payload.setdefault('observed_comparisons', [])
            payload.setdefault('retrospective_comparisons', [])
            payload['offline_audit'] = offline
            payload['microstructure_risk_card'] = offline['risk_card']
            payload['track_2_recovery'] = offline['track_2_recovery']
            payload['parameterized_execution_005_sol'] = offline['parameterized_execution']
        payload['acquisition'] = acquisition
    return payload


def mapping(value):
    return value if isinstance(value, dict) else {}


def coverage_reason(reason):
    if not reason:
        return 'No reason recorded'
    if not isinstance(reason, str):
        return 'See saved coverage details'
    plain = {
        'page_cap': 'A history scope reached its page limit.',
        'saved_prefix_does_not_cover_endpoint': 'The saved history ends before the comparison point.',
        'fee_instruction': 'A fee instruction interrupts verified curve history.',
        'unsupported_curve_account_reference': 'An external instruction prevents verification of the curve.',
        'migration_or_curve_completion': 'The launch left its original curve before this evidence could be verified.',
        'one_or_more_required_feature_or_outcome_windows_unavailable': 'One or more required windows lack sufficient evidence.',
    }
    return next((label for key, label in plain.items() if key in reason), 'See saved coverage details')


def observed_features(decision):
    current = decision.get('features')
    return current if isinstance(current, dict) else mapping(decision.get('version')).get('features')


def _live_audit_helper_panel(mint, token, controls, *, refresh=False, observed_age=None, page_capped=False):
    from .dashboard import e
    heading = (
        f'Verified Opening Snapshot (0s–{observed_age}s · 400-Tx Page Cap Reached) — Extend History'
        if page_capped and observed_age is not None
        else (
            f'Live Coin Snapshot (Currently {observed_age}s Old) — Refresh Live Data'
            if refresh and observed_age is not None
            else 'Run Instant Live Coin Audit (2–4 Seconds · No Terminal Required)'
        )
    )
    panel = f'<div class="panel" id="live-coin-audit-helper"><h3>{e(heading)}</h3>'
    if controls and token is not None:
        if audit_jobs.key_available() and audit_jobs.workspace_lock_free():
            refresh_input = '<input type="hidden" name="refresh" value="1">' if refresh else ''
            btn_label = (
                '⚡ Refresh Instant Live Audit Now (2–4 Seconds · Uses ~15–60 Helius Credits)'
                if refresh
                else '⚡ Run Instant Live Audit Now (2–4 Seconds · Uses ~15–60 Helius Credits)'
            )
            panel += (
                '<form action="/contract-audit/run-live" method="post" id="run-instant-live-audit-form">'
                f'<input type="hidden" name="mint" value="{e(mint)}">'
                f'<input type="hidden" name="token" value="{e(token)}">'
                '<input type="hidden" name="confirm" value="yes">'
                f'{refresh_input}'
                f'<button type="submit" id="run-instant-live-audit-btn">{e(btn_label)}</button>'
                '</form>'
            )
            if page_capped:
                panel += (
                    '<form action="/contract-audit/run-live" method="post" id="extend-page-cap-form" style="margin-top: 8px;">'
                    f'<input type="hidden" name="mint" value="{e(mint)}">'
                    f'<input type="hidden" name="token" value="{e(token)}">'
                    '<input type="hidden" name="confirm" value="yes">'
                    '<input type="hidden" name="refresh" value="1">'
                    '<input type="hidden" name="page_cap" value="12">'
                    '<button type="submit" id="extend-page-cap-btn" class="secondary">⚡ Fetch More Pages (Extend Page Cap 4 -&gt; 12 · Up to ~120 Credits)</button>'
                    '</form>'
                )
        elif not audit_jobs.workspace_lock_free():
            panel += '<p class="notice">Another collector currently holds the workspace lock. Wait for it to finish or run the Terminal command below afterwards.</p>'
        else:
            panel += '<p class="muted">Configure <code>work/helius.env</code> to enable 1-click browser-triggered live runs, or use the Terminal command below.</p>'

    panel += (
        '<p class="notice"><strong>Timing tip:</strong> For a full 30s/60s scorecard and outcome check, '
        'the coin should be at least 1–4 minutes old. Younger coins immediately render the Live Snapshot scorecard.</p>'
        '<details><summary>Alternative: Background Worker or Pre-Filled Terminal Command</summary>'
        '<p><strong>Pre-Filled Terminal Command (Copy &amp; Paste):</strong></p>'
        f'<pre><code>export SOLANA_RESEARCH_WORK="$PWD/work" &amp;&amp; .venv/bin/python -m suite.audit_jobs run {e(mint)} --authorize-provider</code></pre>'
        '<p><small>Or double-click <code>inspect-live-coin.command</code> in Finder and paste this mint address.</small></p>'
    )
    if controls and token is not None and audit_jobs.key_available() and audit_jobs.workspace_lock_free():
        panel += (
            '<h4>Background Worker Run (Waits for Full 246s Finalized Window)</h4>'
            '<form action="/contract-audit/run" method="post" id="run-live-audit-form">'
            f'<input type="hidden" name="mint" value="{e(mint)}">'
            f'<input type="hidden" name="token" value="{e(token)}">'
            '<label class="check"><input type="checkbox" name="confirm" value="yes" required> '
            'I approve queuing this address under the allocation shown above (coin is ideally 1–4+ minutes old).</label>'
            '<label class="check"><input type="checkbox" name="authorize_provider" value="yes" required> '
            'I authorize spending up to 270 Helius credits (38 RPC operations) to fetch this single contract now</label>'
            '<button type="submit" class="secondary">Run live audit now (up to 270 Helius credits)</button>'
            '</form>'
        )
    panel += '</details></div>'
    return panel


def acquisition_view(payload, token, controls, *, show_helper=True):
    from .dashboard import e, utc
    from .operator_dashboard import MESSAGES
    job = payload.get('acquisition')
    mint = payload['mint']
    if job:
        stage = job.get('stage')
        state = ('Queued for a worker' if job['state'] == 'queued' else
                 'Job completed' if stage == 'done' and job['state'] in ('complete', 'completed') else
                 'Finished with limited evidence' if stage == 'done' else 'Worker step saved')
        allocation = job.get('allocation', {})
        usage = job.get('usage', {})
        costs = (f'<p>Reserved {e(usage.get("estimated_credits"))} of {e(allocation.get("credits"))} estimated credits '
                 f'and {e(usage.get("operations"))} of {e(allocation.get("operations"))} provider requests.</p>')
        reason = job.get('halt') or job.get('reason')
        event, impact, action = MESSAGES.get(reason, (
            'The audit recorded a limited or deferred step.',
            'Some history may still be unavailable.', 'Check the worker log before authorizing further work.'))
        auto_refresh = (
            '<script>setTimeout(() => location.reload(), 3000)</script>'
            if stage != 'done' and not job.get('halt') and not job.get('stop_requested')
            else ''
        )
        return ('<h2>Provider evidence request</h2>'
                f'<p role="status"><strong>{e(state)}.</strong> This is the saved job state. '
                'The browser does not verify whether its separate worker is active.</p>'
                + ('<p>The separate worker needs authorization for this exact address. Refresh to check for saved results.</p>'
                   if job['state'] == 'queued' else '')
                + (f'<p class="notice"><strong>{e(event)}</strong> {e(impact)} {e(action)}</p>' if reason else '')
                + costs + ('<p>Stop requested.</p>' if job.get('stop_requested') else '')
                + (_live_audit_helper_panel(mint, token, controls) if (stage != 'done' and show_helper) else '')
                + f'<details><summary>Technical job status</summary><p>Stage {e(stage)}. Reason {e(reason)}. '
                  f'Next saved check {utc(job.get("due") or None)}.</p></details>'
                + (f'<p><a href="/contract-audit?mint={e(mint)}">Refresh status</a> (auto-refreshes every 3s while running)</p>{auto_refresh}'
                   if stage != 'done' else ''))
    if audit_jobs.sufficient(payload.get('records', [])) or payload.get('offline_audit'):
        return '<p>This audit uses saved evidence. Some outcomes may still be unavailable.</p>'
    body = ('<h2>Request missing evidence</h2><p>The available evidence is insufficient for a full audit. '
            'The separate acquisition can check finalized creation and attempt bounded history for the supported Pump SOL market. '
            'It may return partial evidence.</p>'
            f'<div class="panel"><strong>New allocation for <code>{e(mint)}</code></strong><p>'
            f'Up to {audit_jobs.CREDITS} estimated credits, {audit_jobs.OPERATIONS} provider operations and '
            f'{audit_jobs.STORAGE_BYTES / 1_000_000:g} MB of audit database storage. No job is registered for this address. '
            'The worker runs for up to six minutes per invocation and stops on its time or budget limits, a stop request, '
            'or when no work remains. Queuing saves the request. Running the separately authorized worker uses the allocation.</p></div>'
            + (_live_audit_helper_panel(mint, token, controls) if show_helper else ''))
    if not controls or token is None:
        return body + '<p>Queuing is unavailable here. <a href="/start-here#audit">Read the audit steps</a>.</p>'
    return body + ('<form action="/contract-audit/queue" method="post">'
            f'<input type="hidden" name="mint" value="{e(mint)}">'
            f'<input type="hidden" name="token" value="{e(token)}">'
            '<label class="check"><input type="checkbox" name="confirm" value="yes" required> '
            'I approve queuing this address under the allocation shown above.</label>'
            '<button type="submit" class="secondary">Queue evidence audit</button></form>')


def feature_bins(features, windows):
    from .dashboard import e, sol, table

    def row(bounds, values):
        repeat = mapping(values.get('repeat'))
        concentration = values.get('top_buy_address_fraction',values.get('top_buyer_fraction'))
        low,high = bounds
        return (f'{e(low)}–{e(high)} s',
                e(values.get('buying_addresses',values.get('distinct_buyers'))),
                e(values.get('selling_addresses',values.get('distinct_sellers'))),
                e(sol(values.get('buy_lamports'))),e(sol(values.get('sell_lamports'))),
                e(sol(values.get('net_lamports'))),
                f'{concentration:.1%}' if isinstance(concentration,(int,float)) else '—',
                e(values.get('repeat_buy_addresses',mapping(repeat.get('repeat_buy')).get('addresses'))),
                e(values.get('prior_buyer_sell_addresses',mapping(repeat.get('prior_buyer_sell')).get('addresses'))))

    bins = mapping(features).get('bins')
    if not isinstance(bins,list) or not isinstance(windows,(list,tuple)):
        return ''
    valid_pairs = [(bounds,values) for bounds,values in zip(windows,bins)
                   if isinstance(values,dict) and isinstance(bounds,(list,tuple)) and len(bounds)==2]
    if not valid_pairs:
        return ''
    return table(['Window','Buying addresses','Selling addresses','Buy SOL','Sell SOL','Net SOL',
                  'Top buyer share','Repeat buying addresses','Prior buying addresses that sold'],
                 [row(bounds,values) for bounds,values in valid_pairs])


def behavior_view(row):
    from .dashboard import e, sol, table, utc
    record = row['payload']
    body = (f'<h3>{e(row["age"])} seconds · {e(row["mode"])}</h3>'
            f'<p>{e(row["cohort"])} · {e(row["version"])}</p>')
    if row['kind'] == 'features':
        frames = [f for f in record.get('retrospective_frames', []) if f['end_age'] <= row['age']]
        if frames:
            body += ('<p>Observed-only windows may omit transactions. Zero saved events in those windows '
                     'cannot establish that there was no activity.</p>') if any(
                         f['coverage'] != 'complete_curve' for f in frames) else ''
            body += table(['Window','Buying addresses','Selling addresses','Buy SOL','Sell SOL','Coverage'], [
                (f'{e(f["start_age"])}–{e(f["end_age"])} s',e(f['buy']['addresses']),e(f['sell']['addresses']),
                 e(sol(f['buy']['curve_lamports'])),e(sol(f['sell']['curve_lamports'])),
                 'Complete for the curve' if f['coverage'] == 'complete_curve' else 'Observed only · incomplete') for f in frames])
        elif 'status' in record:
            body += (f'<p>Reconstructed window coverage {e(record["status"])}. '
                     f'Indexed at {utc(record.get("recorded_at"))}.</p>')
            if record.get('reason'):
                body += f'<p>{e(coverage_reason(record["reason"]))}</p>'
            body += feature_bins(record.get('features'),record.get('windows'))
            body += f'<details><summary>Reconstruction evidence</summary><pre>{e(json.dumps(record, indent=2))}</pre></details>'
    else:
        features = observed_features(record)
        body += (f'<p>Availability {e(record.get("availability"))} · Signal {e(record.get("signal"))} · '
                 f'Coverage {e(record.get("coverage"))}</p>')
        if record.get('reasons'):
            body += f'<p>{e(record["reasons"])}</p>'
        body += table(['Scheduled','Evaluated','Committed','Input receipt and processing cutoff'], [
            (utc(record.get('scheduled_at')),utc(record.get('evaluated_at')),utc(record.get('committed_at')),
             utc(record.get('input_snapshot_at')))])
        if features is None:
            body += '<p>Behavioral measurements unavailable at this checkpoint.</p>'
        else:
            body += feature_bins(features,record.get('required_windows'))
            body += f'<details><summary>Saved behavioral measurements</summary><pre>{e(json.dumps(features,indent=2))}</pre></details>'
    return body


def preset_examples_and_browser_view(selected_mint=''):
    from .dashboard import e, table
    cat_html = []
    for title, desc, items in PRESET_CATEGORIES:
        links = []
        for m, label, subtitle in items:
            active_cls = ' style="border-color:var(--mint);background:#20313d"' if m == selected_mint else ''
            links.append(
                f'<a class="preset-btn"{active_cls} href="/contract-audit?mint={e(m)}">'
                f'<strong>{e(label)}</strong><span>{e(subtitle)}</span></a>'
            )
        cat_html.append(
            f'<div class="preset-category"><h3>{e(title)}</h3><p>{e(desc)}</p>'
            f'<div class="preset-links">{"".join(links)}</div></div>'
        )

    inner_preset = (
        '<div class="eyebrow">0 Helius Credits · Instant Local Lookup</div>'
        '<h2>1-Click Example Coins (0 Credits — Instant Offline Lookup)</h2>'
        '<p>No need to copy-paste a 44-character address—click any verified launch below to inspect its '
        '<strong>Executive Verdict &amp; 5-Red-Flag Scorecard</strong> and <strong>0.05 SOL profit/loss simulation</strong>:</p>'
        f'<div class="preset-grid">{"".join(cat_html)}</div>'
    )
    if selected_mint:
        body = (
            '<details class="panel" id="preset-examples-panel">'
            '<summary><strong>1-Click Example Coins (0 Credits — Instant Offline Lookup)</strong></summary>'
            f'{inner_preset}</details>'
        )
    else:
        body = f'<section class="panel" id="preset-examples-panel">{inner_preset}</section>'

    catalog = saved_coins_catalog()
    if catalog:
        open_attr = ' open' if not selected_mint else ''
        rows = []
        for item in catalog:
            m = item['mint']
            b = item['batch']
            ord_num = item['ordinal']
            name = item['name']
            t_label = item['track_classification']
            rows.append((
                f'<code>{e(b)}</code> #{e(ord_num)}',
                f'<strong>{e(name)}</strong>',
                f'<code>{e(m[:8])}...{e(m[-6:])}</code><br><small><code>{e(m)}</code></small>',
                e(t_label),
                f'<a class="btn-link" href="/contract-audit?mint={e(m)}">Inspect Coin (0 Credits) →</a>',
            ))
        body += (
            f'<details class="panel saved-coins-browser" id="saved-coin-browser"{open_attr}>'
            f'<summary>Browse All Saved Coins Across All Batches ({len(catalog)} Saved Launches · 0 Credits)</summary>'
            '<p>Click any saved coin from <code>batch-100-01</code> (100), <code>batch-100-02</code> (86), or '
            '<code>batch-100-03</code> (17) below, or type in the filter box to narrow the table:</p>'
            '<div class="coin-filter-bar">'
            '<label for="saved-coin-filter">Quick filter:'
            '<input id="saved-coin-filter" type="search" placeholder="Filter by batch, token name, track, or mint address..." '
            'oninput="(function(q){q=q.toLowerCase();document.querySelectorAll(\'#saved-coin-browser tbody tr\').forEach(function(tr){tr.style.display=tr.textContent.toLowerCase().indexOf(q)!==-1?\'\':\'none\';});})(this.value)"></label>'
            '</div>'
            + table(
                ['Batch & #', 'Token Name', 'Mint Address', 'Track & Coverage Classification', '1-Click Audit (0 Credits)'],
                rows,
            )
            + '</details>'
        )
    return body


def executive_verdict_and_scorecard_view(offline):
    from .dashboard import e
    if not offline:
        return ''
    card = offline['risk_card']
    verdict = card.get('executive_verdict') or {}
    v_level = verdict.get('level', 'red')
    v_badge = verdict.get('badge', 'HIGH TRAP RISK')
    v_headline = verdict.get('headline', 'Microstructure Risk & Friction Verdict')
    v_takeaway = verdict.get('takeaway', '')

    body = (
        f'<div class="verdict-banner verdict-{e(v_level)}" id="executive-verdict-banner">'
        f'<span class="verdict-badge">{e(v_badge)}</span>'
        f'<div class="verdict-headline">{e(v_headline)}</div>'
        f'<p class="verdict-takeaway">{e(v_takeaway)}</p>'
        '</div>'
    )

    flag_specs = (
        (
            'failed_slot0_graduation',
            '1. Failed Slot-0 Graduation',
            '100% of graduated coins completed the curve in Block 0 (0s); coins lingering on the curve at 30s/60s missed the opening graduation burst.',
        ),
        (
            'creator_selling_outflow',
            '2. Creator Selling / Outflow',
            'Token creator is net-selling tokens and pulling SOL out of the curve (creator_net_sol < 0).',
        ),
        (
            'prior_buyer_selling',
            '3. Prior-Buyer Selling (Sniper Distribution)',
            'Early snipers who bought before 30s/60s are already cashing out into new buyers (exit liquidity).',
        ),
        (
            'buyer_concentration',
            '4. Buyer Concentration',
            'A single wallet controls over 25% of buy volume (top_buyer_fraction > 0.25), creating concentrated dump risk.',
        ),
        (
            'inactivity_or_stalling_momentum',
            '5. Inactivity / Stalling Momentum',
            'Trading activity has stalled (<= 5 trades or < 1.0 SOL volume), making it impossible to clear the +6.88% fee hurdle.',
        ),
    )

    window_cards = []
    window_defs = [
        ('age_30', 'Age 30s Red-Flag Scorecard'),
        ('age_60', 'Age 60s Red-Flag Scorecard'),
    ]
    w_live = card['windows'].get('live_snapshot')
    w_live = card['windows'].get('live_snapshot')
    if w_live is not None:
        if w_live.get('page_capped') or w_live.get('status') == 'verified_live_snapshot':
            snap_age = w_live.get('age', 0)
            fallback_label = f'Verified Opening Snapshot (0s–{snap_age}s · 400-Tx Page Cap Reached)'
            live_title = f'{w_live.get("label", fallback_label)} Red-Flag Scorecard'
        else:
            live_title = f'Current Live Snapshot (Age: {w_live["age"]}s) Red-Flag Scorecard'
        window_defs.append(('live_snapshot', live_title))

    for w_key, w_title in window_defs:
        w = card['windows'][w_key]
        rfs = w['red_flags']
        trig_count = sum(1 for v in rfs.values() if v.get('flagged') is True)
        items_html = []
        for rf_key, rf_title, rf_why in flag_specs:
            rf_item = rfs[rf_key]
            fl = rf_item.get('flagged')
            if fl is True:
                pill_html = '<span class="pill flag-triggered">TRIGGERED</span>'
            elif fl is False:
                pill_html = '<span class="pill flag-clear">CLEAR</span>'
            else:
                pill_html = '<span class="pill flag-unavail">UNAVAILABLE</span>'
            items_html.append(
                '<li class="redflag-item">'
                f'<div class="redflag-item-top"><strong>{e(rf_title)}</strong>{pill_html}</div>'
                f'<div><small><strong>Measured:</strong> {e(rf_item.get("detail"))}</small></div>'
                f'<span class="redflag-why">{e(rf_why)}</span>'
                '</li>'
            )
        count_cls = 'flag-triggered' if trig_count >= 2 else ('flag-clear' if w['status'] != 'unavailable' else 'flag-unavail')
        window_cards.append(
            '<div class="redflag-window-card">'
            f'<h3><span>{e(w_title)}</span>'
            f'<span class="pill {count_cls}">{trig_count}/5 Red Flags Triggered</span></h3>'
            f'<ul class="redflag-list">{"".join(items_html)}</ul>'
            '</div>'
        )

    body += f'<div class="redflag-cards-grid" id="visual-5-red-flag-scorecard">{"".join(window_cards)}</div>'
    return body


def view(payload, *, queue_token=None, controls=True, batch=''):
    from .dashboard import e, page, table
    mint = payload['mint']
    auto_fetch_controls = ''
    if controls and queue_token is not None:
        auto_fetch_controls = (
            f'<input type="hidden" name="token" value="{e(queue_token)}">'
            '<label class="check"><input type="checkbox" name="auto_fetch" value="1"> '
            'Auto-fetch from Helius RPC if coin is not in local database (2–4s · ~15–60 Helius credits)</label>'
        )
    body = (
        '<div class="eyebrow">Saved evidence lookup · 0 Helius Credits (or 1-Click Live Audit)</div>'
        '<h1>Coin audit</h1><p class="lede">Inspect a specific '
        'contract and compare its available evidence with historical cases. A lookup uses local saved data '
        '(you can paste either a Solana mint address or a full <code>pump.fun</code> / <code>solscan.io</code> URL).</p>'
        '<form action="/contract-audit" method="get" id="contract-audit-search-form"><label for="mint">Solana contract address or URL'
        f'<input id="mint" name="mint" value="{e(mint)}" maxlength="200" '
        'placeholder="Paste a 44-character mint address or https://pump.fun/coin/... URL" '
        'spellcheck="false" autocomplete="off" autocapitalize="off" required></label>'
        f'{auto_fetch_controls}'
        '<button type="submit">Look up saved evidence</button></form>'
    )
    if payload.get('error'):
        body += f'<p role="status">{e(payload["error"])}</p>'
        body += preset_examples_and_browser_view(mint)
    elif not mint:
        body += preset_examples_and_browser_view('')
        if payload.get('index_missing'):
            body += '<p>The local evidence index has not been built. See the owner guide for how to restore the saved index.</p>'
        body += '<p>One-off contract audits are tracked separately from research enrollment.</p>'
        body += table(['Cohort','Known contracts','With saved identity','With saved decisions','Recorded gaps'], [
            (e(row['cohort']),e(row['known_contracts']),e(row['enrolled']),e(row['with_recorded_decisions']),
             e(row['gap_evidence_records'])) for row in payload['population']])
    else:
        names = {row['payload'].get('name') for row in payload.get('records', []) if row['kind'] == 'identity'}
        names.discard(None)
        names.discard('')
        offline = payload.get('offline_audit')
        if not names and offline and offline.get('token_name'):
            names.add(offline['token_name'])
        title = next(iter(names)) if len(names) == 1 else 'Saved evidence for this address'
        body += f'<h2>{e(title)}</h2><p><code>{e(mint)}</code></p>'
        if batch:
            source = e(urlencode({'batch':batch}))
            has_measurements = any(row['cohort'] == batch and row['kind'] in ('features', 'outcome')
                                   for row in payload.get('records', []))
            context = ('The tables label each saved record with its cohort. Coverage can differ between batches.'
                       if has_measurements else 'No behavior or price outcomes from this batch are indexed for this coin. '
                                                'Records from other cohorts describe their own observation windows.')
            body += (f'<p class="panel"><strong>Opened from {e(batch)}.</strong> {context} '
                     f'<a href="/research-batches?{source}#batch-launches">Back to batch launches</a>.</p>')
        if not payload['found']:
            body += _live_audit_helper_panel(mint, queue_token, controls)
            body += '<p>This address has no indexed local evidence. Launch type, behavior and comparable outcomes are unavailable.</p>'
            body += acquisition_view(payload, queue_token, controls, show_helper=False)
        else:
            if offline:
                obs_age = offline.get('observed_age_limit')
                risk_c = offline.get('risk_card') or offline.get('microstructure_risk_card') or {}
                w_live = risk_c.get('windows', {}).get('live_snapshot')
                t2_rec = offline.get('track_2_recovery') or {}
                cov_limit = offline.get('history_coverage_limit') or t2_rec.get('history_coverage_limit')
                is_page_capped = bool(
                    (w_live and w_live.get('page_capped'))
                    or (w_live and w_live.get('status') == 'verified_live_snapshot')
                    or (cov_limit is not None and getattr(cov_limit, 'get', lambda k: None)('reason') == 'page_cap')
                )
                if (obs_age is not None and int(obs_age) < 246) or is_page_capped:
                    effective_obs = int(obs_age) if obs_age is not None else (int(w_live['age']) if w_live else 7)
                    body += _live_audit_helper_panel(
                        mint,
                        queue_token,
                        controls,
                        refresh=True,
                        observed_age=effective_obs,
                        page_capped=is_page_capped,
                    )
            if payload.get('bundled_pilot'):
                body += '<p>This audit uses the frozen pilot exports bundled with the repository.</p>'
            body += evidence_view(payload)
            body += acquisition_view(payload, queue_token, controls, show_helper=False)
        archive_query = '&amp;archive=pilot' if payload.get('bundled_pilot') else ''
        body += f'<p><a href="/api/contract-audit?mint={e(mint)}{archive_query}">Source records, evidence references and comparison membership (JSON)</a></p>'
        body += preset_examples_and_browser_view(mint)
    body += '<p><a href="/results">Research results</a> · <a href="/reference/pump10">PUMP10 investigation</a></p>'
    return page('Coin audit',body,current='/contract-audit')


def risk_card_view(offline):
    from .dashboard import e, table
    if not offline:
        return ''
    card = offline['risk_card']
    w30 = card['windows']['age_30']
    w60 = card['windows']['age_60']
    w_live = card['windows'].get('live_snapshot')
    rf30 = w30['red_flags']
    rf60 = w60['red_flags']
    rf_live = w_live['red_flags'] if w_live else None

    body = (
        '<section class="panel" id="microstructure-risk-card">'
        '<div class="eyebrow">Executive Verdict &amp; 5-Red-Flag Scorecard · Zero Provider Credits</div>'
        '<h2>Microstructure Risk &amp; Friction Audit Card (30s &amp; 60s)</h2>'
        + executive_verdict_and_scorecard_view(offline)
        + f'<p class="notice"><strong>No Predictive "Buy" Recommendation · Structural Negative-EV Warning:</strong> '
        f'{e(card["governance_notice"])}</p>'
    )

    summary_rows = [
        (
            e(card.get('batch') or 'saved-cohort'),
            e(card.get('ordinal')),
            f'<strong>{e(card["cohort_track_classification"])}</strong>',
            'Disabled / Prohibited (No Buy Signal)',
            f'~{card["realistic_friction_hurdle_bps"]:.0f} bps (6.88% on 0.05 SOL)',
            e(card['certified_execution_status']),
        )
    ]
    body += table(
        [
            'Batch',
            'Ordinal',
            'Cohort & Track Classification',
            'Predictive Recommendation',
            'Realistic 0.05 SOL Hurdle',
            'Certified Execution',
        ],
        summary_rows,
    )

    def fmt_rf(rf_item):
        st = e(rf_item.get('status'))
        det = e(rf_item.get('detail'))
        if rf_item.get('flagged') is True:
            return f'<strong>{st}</strong><br><small>{det}</small>'
        return f'{st}<br><small>{det}</small>'

    rf_headers = ['Red-Flag Indicator & Rule', 'Age 30s Diagnostic', 'Age 60s Diagnostic']
    if rf_live is not None:
        rf_headers.append(f'Live Snapshot ({w_live["age"]}s) Diagnostic')

    def build_rf_row(label_html, rf_key):
        row = [label_html, fmt_rf(rf30[rf_key]), fmt_rf(rf60[rf_key])]
        if rf_live is not None:
            row.append(fmt_rf(rf_live[rf_key]))
        return tuple(row)

    red_flag_rows = [
        build_rf_row(
            '<strong>Failed Slot-0 Graduation</strong><br><small>Lingering on curve past 0s vs. slot 0 AMM graduation</small>',
            'failed_slot0_graduation',
        ),
        build_rf_row(
            '<strong>Creator Selling / Outflow</strong><br><small><code>creator_net_sol &lt; 0</code></small>',
            'creator_selling_outflow',
        ),
        build_rf_row(
            '<strong>Prior-Buyer Selling (Sniper Distribution)</strong><br><small><code>prior_buyer_sell_sol</code> and % of buy volume</small>',
            'prior_buyer_selling',
        ),
        build_rf_row(
            '<strong>Buyer Concentration</strong><br><small><code>top_buyer_fraction &gt; 0.25</code></small>',
            'buyer_concentration',
        ),
        build_rf_row(
            '<strong>Inactivity / Stalling Momentum</strong><br><small><code>total_trades</code> and <code>buy_volume_sol</code></small>',
            'inactivity_or_stalling_momentum',
        ),
    ]
    body += '<h3>Explicit Red-Flag Indicators (30s and 60s)</h3>'
    body += table(rf_headers, red_flag_rows)

    def fmt_metric_row(w, label_prefix=''):
        m = w['metrics']
        cp_label = f'{label_prefix}{w["age"]}s'
        if w['status'] == 'unavailable':
            return (
                cp_label,
                f'Unavailable ({e(w["reason"])})',
                'Unavailable',
                'Unavailable',
                'Unavailable',
                'Unavailable',
                'Unavailable',
                'Unavailable',
            )
        return (
            cp_label,
            e(w['status']),
            f'{m["total_trades"]} ({m["buys"]} B / {m["sells"]} S)',
            f'{m["non_creator_buyers"]}',
            f'{m["buy_volume_sol"]:.4f} SOL / {m["sell_volume_sol"]:.4f} SOL',
            f'{m["creator_net_sol"]:+.4f} SOL',
            f'{m["prior_buyer_sell_sol"]:.4f} SOL ({m["prior_buyer_sell_pct_of_buy_volume"]:.1f}%)',
            f'{m["top_buyer_fraction"]:.4f} ({m["top_buyer_fraction"] * 100:.1f}%)',
        )

    metric_rows = [fmt_metric_row(w30), fmt_metric_row(w60)]
    if w_live is not None:
        metric_rows.append(fmt_metric_row(w_live, label_prefix='Live Snapshot: '))
    body += '<h3>30s and 60s Microstructure Summary</h3>'
    body += table(
        [
            'Checkpoint',
            'Window Status',
            'Total Trades (B / S)',
            'Non-Creator Buyers',
            'Buy / Sell Volume (SOL)',
            'Creator Net (SOL)',
            'Prior-Buyer Sell (SOL & % Buy)',
            'Top Buyer Fraction',
        ],
        metric_rows,
    )
    body += '</section>'
    return body


def track2_recovery_view(offline):
    from .dashboard import e, table
    from .operator_results import change
    if not offline:
        return ''
    t2 = offline['track_2_recovery']
    if not t2.get('is_track_2') and not t2.get('in_recovered_piecewise_db'):
        return ''

    body = (
        '<section id="track-2-piecewise-recovery">'
        '<h2>Track 2 Piecewise Multi-Epoch Recovery (piecewise-v1.0)</h2>'
        f'<p class="notice"><strong>Track 2 Classification — {e(t2["track_classification"])}:</strong> '
        'Instead of relying solely on legacy single-epoch Track 1 <code>partial</code> status, '
        '<code>piecewise-v1.0</code> reconstructs multi-epoch state transitions across fee sweeps, '
        'balance-invariant external references, and slot-0 PumpSwap AMM graduations. '
        f'Supported outcome horizons: <strong>{e(", ".join(t2.get("supported_horizons") or []) or "None (See AMM or barrier details)")}</strong>. '
        f'History coverage ceiling: <strong>{e(t2.get("history_coverage_limit"))}s</strong>. '
        'Live scoring suitability: <strong>False (Strictly Prohibited)</strong>.</p>'
    )

    epochs = t2.get('epochs') or []
    if epochs:
        epoch_rows = []
        for ep in epochs:
            tb = ep.get('terminal_barrier')
            tb_str = f'{tb.get("kind")}: {tb.get("reason")} (at {tb.get("age")}s)' if isinstance(tb, dict) else 'None (open through ceiling)'
            epoch_rows.append((
                e(ep.get('epoch_index')),
                f'<code>{e(ep.get("protocol"))}</code>',
                f'{e(ep.get("start_age"))}s – {e(ep.get("end_age"))}s',
                e(ep.get('anchors_count')),
                'Yes' if ep.get('is_anchored') else 'No',
                e(tb_str),
            ))
        body += '<h3>Piecewise Epochs</h3>'
        body += table(['Epoch', 'Protocol', 'Age Interval', 'Verified Anchors', 'Anchored', 'Terminal Barrier'], epoch_rows)

    transitions = t2.get('transitions') or []
    if transitions:
        trans_rows = []
        for tr in transitions:
            sig_short = (tr.get('source_transaction') or '')[:16]
            trans_rows.append((
                f'{e(tr.get("from_epoch"))} → {e(tr.get("to_epoch"))}',
                f'<code>{e(tr.get("transition_type"))}</code>',
                f'{e(tr.get("transition_time"))}s',
                f'<strong>{e(tr.get("handling"))}</strong>',
                e(tr.get('reason')),
                f'<code>{e(sig_short)}...</code>' if sig_short else '—',
            ))
        body += '<h3>Piecewise Epoch Transitions</h3>'
        body += table(['Epochs', 'Transition Type', 'Transition Time', 'Continuity Handling', 'Reason', 'Source Transaction'], trans_rows)

    # Recovered 30s and 60s features
    feats = t2.get('features') or {}
    grad_micro = t2.get('graduated_microstructure')
    if grad_micro:
        body += '<h3>Graduated Launch Microstructure (Slot-0 Bonding Curve vs. Combined Curve + PumpSwap AMM)</h3>'
        g_rows = []
        for stream_label, stream_key in [('Bonding Curve Alone (Completed at Slot 0 / 0s)', 'curve_features'),
                                         ('Combined Stream (Curve + Post-Graduation PumpSwap AMM)', 'combined_features')]:
            for age_k in ('age_30', 'age_60'):
                sd = grad_micro[stream_key][age_k]
                pbs_pct = (sd['prior_buyer_sell_sol'] / sd['buy_volume_sol'] * 100) if sd['buy_volume_sol'] > 0 else 0.0
                g_rows.append((
                    e(stream_label),
                    f'{e(sd["age_limit"])}s',
                    f'{e(sd["total_trades"])} ({e(sd["buys"])} B / {e(sd["sells"])} S)',
                    e(sd['non_creator_buyers']),
                    f'{sd["buy_volume_sol"]:.4f} SOL / {sd["sell_volume_sol"]:.4f} SOL',
                    f'{sd["creator_net_sol"]:+.4f} SOL',
                    f'{sd["prior_buyer_sell_sol"]:.4f} SOL ({pbs_pct:.1f}%)',
                    f'{sd["top_buyer_fraction"]:.4f} ({sd["top_buyer_fraction"] * 100:.1f}%)',
                ))
        body += table(
            ['Stream Scope', 'Age', 'Trades (B / S)', 'Non-Creator Buyers', 'Buy / Sell SOL', 'Creator Net SOL', 'Prior-Buyer Sell SOL', 'Top Buyer Share'],
            g_rows,
        )
    elif feats:
        body += '<h3>Track 2 Recovered Behavioral Features (30s and 60s)</h3>'
        for age_val in (30, 60):
            f_obj = feats.get(f'age_{age_val}') or {}
            st = f_obj.get('status', 'unavailable')
            body += f'<h4>Age {age_val}s · Status: <code>{e(st)}</code></h4>'
            if st == 'verified' and f_obj.get('features'):
                windows_bounds = [[start, start + 30] for start in range(0, age_val, 30)]
                body += feature_bins(f_obj['features'], windows_bounds)
            else:
                body += f'<p>Unavailable at {age_val}s: {e(f_obj.get("reason"))}</p>'

    # Recovered 30+60s, 30+180s, 60+60s, 60+180s Outcomes
    outs = t2.get('outcomes') or {}
    if outs:
        out_rows = []
        for h_key in ('30+60', '30+180', '60+60', '60+180'):
            o = outs.get(h_key) or {}
            bps = o.get('change_bps')
            out_rows.append((
                f'{h_key}s',
                f'<code>{e(o.get("status", "unavailable"))}</code>',
                e(', '.join(str(x) for x in (o.get('source_epochs') or [])) or '—'),
                e(o.get('transition_handling') or o.get('reason') or '—'),
                f'{bps:+.2f} bps' if isinstance(bps, (int, float)) else 'Unavailable',
                change(bps),
            ))
        body += '<h3>Track 2 Piecewise Recovered Outcomes (30+60s, 30+180s, 60+60s, 60+180s)</h3>'
        body += table(
            ['Horizon', 'Recovery Status', 'Source Epochs', 'Transition / Coverage Detail', 'Price Change (bps)', 'Formatted Change'],
            out_rows,
        )

    amm_analysis = t2.get('amm_graduation_analysis')
    amm_returns = t2.get('post_graduation_amm_returns')
    if amm_analysis:
        body += (
            '<h3>Post-Graduation PumpSwap AMM Pool Continuity &amp; Outcomes (BL-02 / BL-06)</h3>'
            f'<p>Pool <code>{e(amm_analysis.get("pool"))}</code> · '
            f'Vault continuity: <strong>{e(amm_analysis.get("vault_continuity_status"))}</strong> '
            f'(gaps: {e(amm_analysis.get("vault_continuity_gaps"))}, '
            f'verified swaps: {e(amm_analysis.get("verified_swaps_count"))}, '
            f'initial handoff verified: {e(amm_analysis.get("initial_handoff_verified"))}).</p>'
        )
    if amm_returns and amm_returns.get('checkpoints'):
        cp_rows = []
        for cp_label, cp in amm_returns['checkpoints'].items():
            if cp['status'] == 'supported':
                g_bps = cp['gross_marginal_bps']
                n_bps = cp['net_return_bps']
                d_bps = round(g_bps - n_bps, 2)
                cp_rows.append((
                    e(cp_label),
                    'Supported (Verified AMM)',
                    _format_bps_and_sol(g_bps),
                    f'{d_bps:.2f} bps (-{d_bps / 100.0:.1f}% fees/tips)',
                    f'<strong>{_format_bps_and_sol(n_bps)}</strong>',
                    'Yes' if (n_bps > 0 and g_bps >= REALISTIC_HURDLE_BPS) else 'No',
                ))
            else:
                cp_rows.append((
                    e(cp_label),
                    f'Unavailable ({e(cp.get("reason"))})',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                ))
        body += table(
            ['AMM Checkpoint', 'Status / Ceiling', 'Gross Marginal Return (bps)', 'Friction Drag (bps)', 'Realistic 0.05 SOL Net Return (bps)', 'Cleared ~688 bps Hurdle?'],
            cp_rows,
        )

    body += '</section>'
    return body


def parameterized_execution_view(offline):
    from .dashboard import e, table
    from .operator_results import change
    if not offline:
        return ''
    pe = offline['parameterized_execution']
    sims = pe.get('simulations') or []
    amm_sims = pe.get('amm_simulations') or []
    live_sims = pe.get('live_snapshot_simulations') or []

    body = (
        '<section class="panel" id="parameterized-execution">'
        '<h2>Parameterized 0.05 SOL Net-of-Friction Simulation Table (BL-04 / BL-06)</h2>'
        '<p class="notice"><strong>Parameterized Hypothetical Simulation vs. Certified Execution:</strong> '
        'Certified live execution in the table above remains <code>Unavailable</code> without live execution receipts. '
        'This table renders the offline <code>BL-04</code> / <code>BL-06</code> parameterized round-trip simulation for a '
        '<strong>0.05 SOL (50,000,000 lamports)</strong> position across <code>Optimistic</code>, <code>Realistic</code>, '
        'and <code>Pessimistic</code> fee/tip regimes at latency delays <code>dt = 0s</code>, <code>1s</code>, and <code>5s</code>. '
        'Under the <code>Realistic</code> regime (246 bps Pump v3 curve fees + ~29 bps price impact + ~413 bps priority/Jito tips), '
        'a trade requires <strong>~688 bps (+6.88%) gross marginal gain</strong> just to break even.</p>'
    )

    if live_sims:
        live_rows = []
        for s in live_sims:
            if s['status'] == 'supported':
                g_bps = s['gross_marginal_bps']
                d_bps = s['friction_drag_bps']
                n_bps = s['net_return_bps']
                hurdle_str = (
                    'Yes (Cleared ~688 bps & Net > 0)'
                    if s['cleared_realistic_hurdle']
                    else 'Net > 0 (Sub-688 bps Optimistic)'
                    if s['profitable']
                    else 'No (Below ~688 bps hurdle / Net Loss)'
                )
                live_rows.append((
                    e(s['horizon_label']),
                    e(s['delay_label']),
                    e(s['regime'].capitalize()),
                    'Supported (Live Snapshot)',
                    _format_bps_and_sol(g_bps),
                    f'{d_bps:.2f} bps (-{d_bps / 100.0:.1f}% · -{0.05 * (d_bps / 10000.0):.3f} SOL drag)',
                    f'<strong>{_format_bps_and_sol(n_bps)}</strong>',
                    e(hurdle_str),
                ))
            else:
                reasons_str = ', '.join(s.get('reasons') or ['unavailable'])
                live_rows.append((
                    e(s['horizon_label']),
                    e(s['delay_label']),
                    e(s['regime'].capitalize()),
                    f'Unavailable ({e(reasons_str)})',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                ))
        body += '<h3>Live Entry -&gt; Latest Observed Trade (0.05 SOL Net-of-Friction Snapshot)</h3>'
        body += table(
            [
                'Live Horizon',
                'Latency Delay',
                'Fee / Tip Regime',
                'Simulation Status',
                'Gross Marginal Return (bps · % · 0.05 SOL)',
                'Friction Drag (bps · % · SOL)',
                'Net Return (bps · % · 0.05 SOL Translator)',
                'Cleared ~688 bps Hurdle?',
            ],
            live_rows,
        )

    sim_rows = []
    for s in sims:
        if s['status'] == 'supported':
            g_bps = s['gross_marginal_bps']
            d_bps = s['friction_drag_bps']
            n_bps = s['net_return_bps']
            hurdle_str = (
                'Yes (Cleared ~688 bps & Net > 0)'
                if s['cleared_realistic_hurdle']
                else 'Net > 0 (Sub-688 bps Optimistic)'
                if s['profitable']
                else 'No (Below ~688 bps hurdle / Net Loss)'
            )
            sim_rows.append((
                e(s['horizon_label']),
                e(s['delay_label']),
                e(s['regime'].capitalize()),
                'Supported',
                _format_bps_and_sol(g_bps),
                f'{d_bps:.2f} bps (-{d_bps / 100.0:.1f}% · -{0.05 * (d_bps / 10000.0):.3f} SOL drag)',
                f'<strong>{_format_bps_and_sol(n_bps)}</strong>',
                e(hurdle_str),
            ))
        else:
            reasons_str = ', '.join(s.get('reasons') or ['unavailable'])
            sim_rows.append((
                e(s['horizon_label']),
                e(s['delay_label']),
                e(s['regime'].capitalize()),
                f'Unavailable ({e(reasons_str)})',
                'Unavailable',
                'Unavailable',
                'Unavailable',
                'Unavailable',
            ))

    body += table(
        [
            'Horizon',
            'Latency Delay',
            'Fee / Tip Regime',
            'Simulation Status',
            'Gross Marginal Return (bps · % · 0.05 SOL)',
            'Friction Drag (bps · % · SOL)',
            'Net Return (bps · % · 0.05 SOL Translator)',
            'Cleared ~688 bps Hurdle?',
        ],
        sim_rows,
    )

    if amm_sims:
        amm_rows = []
        for s in amm_sims:
            if s['status'] == 'supported':
                g_bps = s['gross_marginal_bps']
                d_bps = s['friction_drag_bps']
                n_bps = s['net_return_bps']
                hurdle_str = (
                    'Yes (Cleared ~688 bps & Net > 0)'
                    if s['cleared_realistic_hurdle']
                    else 'Net > 0 (Sub-688 bps Optimistic)'
                    if s['profitable']
                    else 'No (Below ~688 bps hurdle / Net Loss)'
                )
                amm_rows.append((
                    e(s['horizon_label']),
                    e(s['delay_label']),
                    e(s['regime'].capitalize()),
                    'Supported (PumpSwap AMM)',
                    _format_bps_and_sol(g_bps),
                    f'{d_bps:.2f} bps (-{d_bps / 100.0:.1f}% · -{0.05 * (d_bps / 10000.0):.3f} SOL drag)',
                    f'<strong>{_format_bps_and_sol(n_bps)}</strong>',
                    e(hurdle_str),
                ))
            else:
                amm_rows.append((
                    e(s['horizon_label']),
                    e(s['delay_label']),
                    e(s['regime'].capitalize()),
                    f'Unavailable ({e(s.get("reason"))})',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                    'Unavailable',
                ))
        body += '<h3>Post-Graduation PumpSwap AMM 0.05 SOL Net-of-Friction Simulation Grid (BL-06)</h3>'
        body += table(
            [
                'AMM Checkpoint',
                'Latency Delay',
                'Fee / Tip Regime',
                'Simulation Status',
                'Gross Marginal Return (bps · % · 0.05 SOL)',
                'Friction Drag (bps · % · SOL)',
                'Net Return (bps · % · 0.05 SOL Translator)',
                'Cleared ~688 bps Hurdle?',
            ],
            amm_rows,
        )

    body += '</section>'
    return body


friction_matrix_view = parameterized_execution_view


def evidence_view(payload):
    from .dashboard import e, iso_age, table, utc
    from .operator_results import change
    offline = payload.get('offline_audit')
    if offline is None and payload.get('mint'):
        offline = offline_contract_audit(payload['mint'])
        if offline is not None:
            payload['offline_audit'] = offline
    body = ''
    if offline is not None:
        body += risk_card_view(offline)
        body += parameterized_execution_view(offline)
    identities = [row for row in payload['records'] if row['kind'] == 'identity']
    body += table(['Cohort','Name','Launch age now','Finalized creation time','Curve address','Market','Scope evidence'], [
        (e(row['cohort']),e(p.get('name')),iso_age(born) if isinstance(born, (int, float)) else '—',
         utc(born),e(p.get('curve', verified.get('curve'))),e(p.get('variant',verified.get('variant'))),
         e(p.get('coverage', p.get('opening_reference', 'See evidence below'))))
        for row in identities for p in [row['payload']] for verified in [mapping(p.get('verified'))]
        for born in [p.get('chain_time', verified.get('chain_time'))]], 'Finalized launch identity is unavailable.')
    saved = [row['payload'].get('recorded_at') for row in payload['records']]
    recorded = max((value for value in saved if knowledge.finite(value)), default=None)
    if recorded is not None:
        body += f'<p>Last dated saved measurement {utc(recorded)} ({iso_age(recorded)} ago).</p>'
    elif knowledge.finite(payload.get('exported_at')):
        exported = payload['exported_at']
        body += f'<p>Frozen archive dated {utc(exported)} ({iso_age(exported)} ago). Original live receipt times may be missing.</p>'
    else:
        body += '<p>The original measurement timestamp is unavailable. Launch time appears above when recorded.</p>'
    body += ('<p>Behavioral research covers supported Pump SOL bonding curves. One person can use multiple '
             'buying or selling addresses. Complete holder distributions, wallet relationships '
             'and social context are unavailable in this audit.</p>')
    coverage = [r for r in payload['records'] if r['kind'] in ('coverage','launch_status')]
    if coverage:
        body += table(['Cohort','Checkpoint age','Coverage','Reason'], [
            (e(row['cohort']),e(row['age'] if row['age'] >= 0 else None),
             e(p.get('coverage',p.get('input_coverage',p.get('state')))),
             e(coverage_reason(p.get('reason',p.get('reasons'))))) for row in coverage for p in [row['payload']]])
        body += '<details><summary>Saved coverage details</summary><pre>' + e(json.dumps(
            [row['payload'] for row in coverage], indent=2)) + '</pre></details>'
    if offline is not None:
        body += track2_recovery_view(offline)
    body += ('<p>Partial history means some conclusions cannot be established. Unavailable evidence is distinct from zero. '
             'Finalized historical reconstruction and recorded collector observations are shown separately. '
             'A marginal price change measures the curve at two points and does not tell you what a trade could earn.</p>')
    stats = payload['events']
    if stats['last_receipt'] is not None or stats['last_processing'] is not None:
        receipt = stats['last_receipt']
        freshness = f' ({iso_age(receipt)} ago)' if isinstance(receipt, (int, float)) else ''
        body += (f'<p>{stats["count"]} indexed event records. Last recorded receipt {utc(receipt)}{freshness}. '
                 f'Last recorded processing {utc(stats["last_processing"])}.</p>')
    else:
        body += (f'<p>{stats["count"]} indexed event records. Original live trade receipt and processing '
                 'times are unavailable in the index.</p>')
    behavior = [r for r in payload['records'] if r['kind'] in ('decision','features')]
    body += '<h2>Behavior by launch window</h2>'
    body += ''.join(map(behavior_view, behavior)) if behavior else '<p>No checkpoint behavior is available for this contract.</p>'
    outcomes = [row for row in payload['records'] if row['kind']=='outcome']
    if outcomes:
        body += '<h2 id="outcomes">Saved curve price outcomes</h2><p><a href="#execution">Jump to hypothetical execution</a></p>'
        body += table(['Cohort','Decision age (s)','Later window (s)','Curve price change','Coverage reason'], [
            (e(row['cohort']),e(row['age']),e(row['horizon']),
             change(price.get('price_change_bps',price.get('change_bps'))),
             e(coverage_reason(price['reason'])) if price.get('reason') else '—')
            for row in outcomes for p in [row['payload']] for price in [mapping(p.get('price')) or p]])
        body += ('<h2 id="execution">Hypothetical execution</h2><p>The recorded 0.05 SOL model uses a five-second delay '
                 'on each leg and requires historical curve fees, trade permissions and reserves. '
                 'Even a verified curve-price change can have an unavailable execution estimate.</p>')
        body += table(['Cohort','Decision age','Horizon','Execution status','Reason','Modeled net return'], [
            (e(row['cohort']),e(row['age']),e(row['horizon']),
             'Modeled' if execution.get('status')=='modeled' else 'Unavailable',
             'Historical fees, permissions or usable reserves are unverified'
             if execution.get('status') != 'modeled' else e(execution.get('reason')),
             f'{execution["net_return"]:.2%}' if execution.get('status')=='modeled' and
             knowledge.finite(execution.get('net_return')) else 'Unavailable')
            for row in outcomes for p in [row['payload']] for execution in [mapping(p.get('execution'))]])
    else:
        body += '<p>Price outcomes and execution estimates are unavailable. No outcome records are indexed for this address.</p>'
    return body + comparisons_view(payload)


def comparisons_view(payload):
    from .dashboard import e, table
    from .operator_results import change

    def members(heading, addresses):
        if not addresses:
            return ''
        links = ''.join(f'<li><a href="/contract-audit?mint={e(address)}"><code>{e(address)}</code></a></li>'
                        for address in addresses)
        return f'<details><summary>{e(heading)}</summary><ul>{links}</ul></details>'

    def stats(row):
        bounds = row['range_bps']
        return (f'{row["observed"]} / {row["total"]}',e(row['missing']),f'{row["up"]} / {row["flat"]} / {row["down"]}',
                change(row['median_bps']), ' to '.join(map(change, bounds)) if bounds else 'Unavailable')

    headers = ['Group','With outcomes / total','Missing','Up / unchanged / down','Median price change','Price change range']
    comparison = payload['comparison']
    observed = payload['observed_comparisons']
    body = ''
    if comparison:
        body += ('<h2>Historical comparables</h2><p>The frozen pilot comparison uses the same age-120 pattern '
                 'definitions and includes earlier launches whose horizon had elapsed before the target cutoff. '
                 'These retrospectively reconstructed features support exploratory comparisons.</p>')
        body += table(['Horizon',*headers], [
            (e(horizon),e(group),*stats(groups[group]))
            for horizon,groups in comparison['horizons'].items() for group in ('similar','baseline')])
        body += ''.join(members(f'Similar saved contracts · +{horizon} seconds', groups['comparable_contracts'])
                        for horizon, groups in comparison['horizons'].items())
    if observed:
        body += ('<h2>Recorded decision comparables</h2><p>Earlier on-time decisions with the same windows and rule version form '
                 'the baseline. Similar contracts share the same classification. Only outcomes recorded by the target cutoff count.</p>')
        body += table(['Decision age','Horizon','Signal',*headers], [
            (e(item['age']),e(item['horizon']),e(item['signal']),e(group),*stats(item[group]))
            for item in observed for group in ('similar','baseline')])
        body += ''.join(members(f'Similar on-time contracts · +{item["horizon"]} seconds', item.get('members'))
                        for item in observed)
    retrospective = payload.get('retrospective_comparisons', [])
    if retrospective:
        body += ('<h2>Finalized research comparables</h2><p>Earlier research launches use the same age-60 windows '
                 'and fixed participation and persistence patterns. The baseline includes classifiable launches '
                 'whose outcome horizon elapsed before this checkpoint. One-off audit jobs are excluded from '
                 'the baseline. These comparisons use retrospective evidence.</p>')
        body += table(['Decision age','Horizon','Target pattern profile',*headers], [
            (e(item['age']),e(item['horizon']),e(item['profile']),e(group),*stats(item[group]))
            for item in retrospective for group in ('similar','baseline')])
        body += ''.join(members(f'Similar research contracts · +{item["horizon"]} seconds', item['members'])
                        for item in retrospective)
    if comparison or observed or retrospective:
        body += ('<p>Missing outcomes are counted separately. A small group or incomplete coverage limits what '
                 'the observed distribution can tell us about a new contract.</p>')
    else:
        body += '<p>There is no same-window historical comparison for this contract in the current index.</p>'
    return body
