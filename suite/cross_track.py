"""Cross-track empirical comparison engine.

Compares the Track 1 Standard-Pump Benchmark Cohort (N = 103 comparable zero-barrier
launches) with the Track 2 Recovered Active Cohort (N = 87 recovered launches from 100 partials).
Strictly offline: evaluates local immutable evidence only.
"""
from collections import Counter
import json
import math
from pathlib import Path
import sqlite3

from .store import ROOT


def stats(vals):
    """Compute non-parametric and parametric descriptive statistics."""
    if not vals:
        return {
            'n': 0, 'mean': 0.0, 'median': 0.0, 'q25': 0.0, 'q75': 0.0,
            'iqr': 0.0, 'std': 0.0, 'min': 0.0, 'max': 0.0
        }
    s = sorted(vals)
    n = len(s)
    mean = sum(s) / n

    def perc(p):
        k = (n - 1) * p
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return float(s[int(k)])
        return float(s[f] * (c - k) + s[c] * (k - f))

    median = perc(0.5)
    q25 = perc(0.25)
    q75 = perc(0.75)
    iqr = q75 - q25
    variance = sum((x - mean) ** 2 for x in s) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(variance)
    return {
        'n': n,
        'mean': mean,
        'median': median,
        'q25': q25,
        'q75': q75,
        'iqr': iqr,
        'std': std,
        'min': float(s[0]),
        'max': float(s[-1]),
    }


def cliffs_delta(x, y):
    """Calculate Cliff's delta non-parametric effect size between two groups.
    
    delta = (sum(x > y) - sum(x < y)) / (nx * ny)
    Ranges from -1.0 to +1.0.
    """
    nx, ny = len(x), len(y)
    if nx == 0 or ny == 0:
        return 0.0
    gt = sum(1 for a in x for b in y if a > b)
    lt = sum(1 for a in x for b in y if a < b)
    return (gt - lt) / (nx * ny)


def mann_whitney_u(x, y):
    """Compute Mann-Whitney U test with tie-corrected normal approximation.
    
    Returns (ux, uy, z_score, two_tailed_p_value).
    """
    nx, ny = len(x), len(y)
    if nx == 0 or ny == 0:
        return 0.0, 0.0, 0.0, 1.0
    combined = [(v, 'x') for v in x] + [(v, 'y') for v in y]
    combined.sort(key=lambda item: item[0])
    ranks = [0.0] * len(combined)
    i = 0
    while i < len(combined):
        j = i
        while j < len(combined) and combined[j][0] == combined[i][0]:
            j += 1
        rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[k] = rank
        i = j
    rx = sum(ranks[k] for k in range(len(combined)) if combined[k][1] == 'x')
    ux = rx - (nx * (nx + 1)) / 2.0
    uy = nx * ny - ux
    mu = (nx * ny) / 2.0
    counts = Counter(v for v, _ in combined)
    tie_term = (sum(t**3 - t for t in counts.values()) /
                (12.0 * len(combined) * (len(combined) - 1))) if len(combined) > 1 else 0.0
    denom = (nx * ny / 12.0) * ((nx + ny + 1) - tie_term * 12.0 / (nx + ny))
    sigma = math.sqrt(denom) if denom > 0 else 1.0
    z = (ux - mu) / sigma if sigma > 0 else 0.0
    p = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0))))
    return ux, uy, z, p


def load_track1_launches(root_dir=None):
    """Load all 103 comparable zero-barrier benchmark launches across Batches 1, 2, and 3."""
    base = Path(root_dir) if root_dir else ROOT / 'work/token-research-suite/research'
    launches = []
    for b in ['batch-100-01', 'batch-100-02', 'batch-100-03']:
        db_path = base / b / 'pipeline.sqlite'
        if not db_path.is_file():
            continue
        con = sqlite3.connect(db_path)
        cur = con.cursor()
        cur.execute('''
            SELECT j.ordinal, j.mint, json_extract(j.identity, '$.name'), j.result
            FROM research_jobs j
            WHERE j.state = 'completed'
              AND json_extract(j.result, '$.coverage.behavior_complete') = 1
              AND json_extract(j.result, '$.coverage.outcomes_complete') = 1
            ORDER BY j.ordinal
        ''')
        for ord_num, mint, name, res_text in cur.fetchall():
            res = json.loads(res_text)
            f30 = res['features'][0]['features']
            f60 = res['features'][1]['features']
            outs = {f"{o['age']}+{o['horizon']}": o['change_bps'] for o in res.get('outcomes', [])}
            launches.append({
                'track': 'Track 1',
                'batch': b,
                'ordinal': ord_num,
                'mint': mint,
                'name': name or f'{mint[:4]}...{mint[-4:]}',
                'f30': f30,
                'f60': f60,
                'outcomes': outs,
            })
        con.close()
    return launches


def load_track2_launches(root_dir=None):
    """Load fully recovered piecewise launches (is_recovered = 1) from recovered_piecewise.sqlite."""
    base = Path(root_dir) if root_dir else ROOT / 'work/token-research-suite/research'
    db_path = base / 'recovered_piecewise.sqlite'
    launches = []
    if not db_path.is_file():
        return launches
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute('''
        SELECT batch, ordinal, mint, result_json
        FROM recovered_launches
        WHERE is_recovered = 1
        ORDER BY batch, ordinal
    ''')
    for b, ord_num, mint, res_text in cur.fetchall():
        res = json.loads(res_text)
        f30 = res['features']['age_30']['features']
        f60 = res['features']['age_60']['features']
        outs = {k: v['change_bps'] for k, v in res.get('outcomes', {}).items()}
        launches.append({
            'track': 'Track 2',
            'batch': b,
            'ordinal': ord_num,
            'mint': mint,
            'name': f'{mint[:4]}...{mint[-4:]}',
            'f30': f30,
            'f60': f60,
            'outcomes': outs,
        })
    con.close()
    return launches


def is_persistent(launch, age_feat='f60'):
    """Check whether launch satisfies persistent flow criterion: net positive in both 30s bins."""
    bins = launch[age_feat].get('bins', [])
    if len(bins) < 2:
        return False
    return bins[0].get('net_lamports', 0) > 0 and bins[1].get('net_lamports', 0) > 0


def has_prior_buyer_selling(launch, age_feat='f60'):
    """Check whether launch exhibits prior-buyer selling (PBS) specifically.
    
    Uses repeat.prior_buyer_sell metrics exclusively (distinct from any gross secondary sells).
    """
    tot = launch[age_feat].get('total', {})
    rep = tot.get('repeat') or launch[age_feat].get('repeat', {})
    pbs = rep.get('prior_buyer_sell', {})
    return pbs.get('instructions', 0) > 0 or pbs.get('lamports', 0) > 0


def has_secondary_selling(launch, age_feat='f60'):
    """Check whether launch exhibits any secondary selling (gross sells > 0)."""
    tot = launch[age_feat].get('total', {})
    return tot.get('sells', 0) > 0 or tot.get('sell_lamports', 0) > 0


def get_pbs_proceeds_sol(launch, age_feat='f60'):
    """Get gross SOL proceeds extracted by prior buyers specifically."""
    tot = launch[age_feat].get('total', {})
    rep = tot.get('repeat') or launch[age_feat].get('repeat', {})
    pbs = rep.get('prior_buyer_sell', {})
    return pbs.get('lamports', 0) / 1e9


def get_total_sell_proceeds_sol(launch, age_feat='f60'):
    """Get total gross sell proceeds (SOL) from all sellers."""
    tot = launch[age_feat].get('total', {})
    return tot.get('sell_lamports', 0) / 1e9


def compute_cross_track_metrics(root_dir=None):
    """Compute complete cross-track comparison metrics between Track 1 and Track 2."""
    t1 = load_track1_launches(root_dir)
    t2 = load_track2_launches(root_dir)

    # 1. Trading Activity (trades at age 30 and 60)
    t1_tr30 = [x['f30']['total']['buys'] + x['f30']['total']['sells'] for x in t1]
    t2_tr30 = [x['f30']['total']['buys'] + x['f30']['total']['sells'] for x in t2]
    t1_tr60 = [x['f60']['total']['buys'] + x['f60']['total']['sells'] for x in t1]
    t2_tr60 = [x['f60']['total']['buys'] + x['f60']['total']['sells'] for x in t2]

    # Inactivity rate
    t1_inact60 = sum(1 for t in t1_tr60 if t == 0)
    t2_inact60 = sum(1 for t in t2_tr60 if t == 0)

    # 2. Non-creator buyers
    t1_ncb60 = [x['f60']['total']['non_creator_buyers'] for x in t1]
    t2_ncb60 = [x['f60']['total']['non_creator_buyers'] for x in t2]

    # 3. Buyer concentration (top buyer fraction)
    t1_tbf = [x['f60']['total']['top_buyer_fraction'] for x in t1 if x['f60']['total']['top_buyer_fraction'] is not None]
    t2_tbf = [x['f60']['total']['top_buyer_fraction'] for x in t2 if x['f60']['total']['top_buyer_fraction'] is not None]

    # 4. Creator net flows (SOL) and creator selling
    t1_cr_sol = [x['f60']['total']['creator_net_lamports'] / 1e9 for x in t1]
    t2_cr_sol = [x['f60']['total']['creator_net_lamports'] / 1e9 for x in t2]
    t1_cr_dump = sum(1 for v in t1_cr_sol if v < 0)
    t2_cr_dump = sum(1 for v in t2_cr_sol if v < 0)

    # 5. Prior-buyer selling (PBS) vs Total Gross Selling
    t1_pbs_count = sum(1 for x in t1 if has_prior_buyer_selling(x, 'f60'))
    t2_pbs_count = sum(1 for x in t2 if has_prior_buyer_selling(x, 'f60'))
    t1_pbs_sol = [get_pbs_proceeds_sol(x, 'f60') for x in t1]
    t2_pbs_sol = [get_pbs_proceeds_sol(x, 'f60') for x in t2]

    t1_total_sells_count = sum(1 for x in t1 if has_secondary_selling(x, 'f60'))
    t2_total_sells_count = sum(1 for x in t2 if has_secondary_selling(x, 'f60'))
    t1_total_sell_sol = [get_total_sell_proceeds_sol(x, 'f60') for x in t1]
    t2_total_sell_sol = [get_total_sell_proceeds_sol(x, 'f60') for x in t2]

    # 6. Gross Buy volume (SOL)
    t1_buy_sol = [x['f60']['total']['buy_lamports'] / 1e9 for x in t1]
    t2_buy_sol = [x['f60']['total']['buy_lamports'] / 1e9 for x in t2]

    # 7. Persistent flow counts
    t1_pers = [x for x in t1 if is_persistent(x, 'f60')]
    t2_pers = [x for x in t2 if is_persistent(x, 'f60')]
    t1_base = [x for x in t1 if not is_persistent(x, 'f60')]
    t2_base = [x for x in t2 if not is_persistent(x, 'f60')]

    # 8. Outcomes across horizons
    horizons = ['30+60', '30+180', '60+60', '60+180']
    outcome_comparisons = {}
    for h in horizons:
        o1 = [x['outcomes'][h] for x in t1 if x['outcomes'].get(h) is not None]
        o2 = [x['outcomes'][h] for x in t2 if x['outcomes'].get(h) is not None]
        s1 = stats(o1)
        s2 = stats(o2)
        ux, uy, z, p = mann_whitney_u(o1, o2)
        delta = cliffs_delta(o2, o1)

        # Persistent vs Baseline
        p1 = [x['outcomes'][h] for x in t1_pers if x['outcomes'].get(h) is not None]
        b1 = [x['outcomes'][h] for x in t1_base if x['outcomes'].get(h) is not None]
        p2 = [x['outcomes'][h] for x in t2_pers if x['outcomes'].get(h) is not None]
        b2 = [x['outcomes'][h] for x in t2_base if x['outcomes'].get(h) is not None]

        outcome_comparisons[h] = {
            't1_all': s1,
            't2_all': s2,
            'diff_median': s2['median'] - s1['median'],
            'cliff_delta': delta,
            'mw_z': z,
            'mw_p': p,
            't1_pers': stats(p1),
            't1_base': stats(b1),
            't2_pers': stats(p2),
            't2_base': stats(b2),
            't1_dir': {
                'up': sum(1 for v in o1 if v > 0),
                'flat': sum(1 for v in o1 if v == 0),
                'down': sum(1 for v in o1 if v < 0),
            },
            't2_dir': {
                'up': sum(1 for v in o2 if v > 0),
                'flat': sum(1 for v in o2 if v == 0),
                'down': sum(1 for v in o2 if v < 0),
            },
        }

    # Statistical tests for features
    feat_tests = {
        'trades_30': {
            't1': stats(t1_tr30), 't2': stats(t2_tr30),
            'cliff_delta': cliffs_delta(t2_tr30, t1_tr30),
            'mw_p': mann_whitney_u(t1_tr30, t2_tr30)[3],
        },
        'trades_60': {
            't1': stats(t1_tr60), 't2': stats(t2_tr60),
            'cliff_delta': cliffs_delta(t2_tr60, t1_tr60),
            'mw_p': mann_whitney_u(t1_tr60, t2_tr60)[3],
        },
        'ncb_60': {
            't1': stats(t1_ncb60), 't2': stats(t2_ncb60),
            'cliff_delta': cliffs_delta(t2_ncb60, t1_ncb60),
            'mw_p': mann_whitney_u(t1_ncb60, t2_ncb60)[3],
        },
        'top_buyer_fraction': {
            't1': stats(t1_tbf), 't2': stats(t2_tbf),
            'cliff_delta': cliffs_delta(t2_tbf, t1_tbf),
            'mw_p': mann_whitney_u(t1_tbf, t2_tbf)[3],
        },
        'creator_sol': {
            't1': stats(t1_cr_sol), 't2': stats(t2_cr_sol),
            'cliff_delta': cliffs_delta(t2_cr_sol, t1_cr_sol),
            'mw_p': mann_whitney_u(t1_cr_sol, t2_cr_sol)[3],
        },
        'pbs_proceeds_sol': {
            't1': stats(t1_pbs_sol), 't2': stats(t2_pbs_sol),
            'cliff_delta': cliffs_delta(t2_pbs_sol, t1_pbs_sol),
            'mw_p': mann_whitney_u(t1_pbs_sol, t2_pbs_sol)[3],
        },
        'total_sell_proceeds_sol': {
            't1': stats(t1_total_sell_sol), 't2': stats(t2_total_sell_sol),
            'cliff_delta': cliffs_delta(t2_total_sell_sol, t1_total_sell_sol),
            'mw_p': mann_whitney_u(t1_total_sell_sol, t2_total_sell_sol)[3],
        },
        'buy_volume_sol': {
            't1': stats(t1_buy_sol), 't2': stats(t2_buy_sol),
            'cliff_delta': cliffs_delta(t2_buy_sol, t1_buy_sol),
            'mw_p': mann_whitney_u(t1_buy_sol, t2_buy_sol)[3],
        },
    }

    # Stratified batch breakdowns for both tracks
    stratified_batches = {}
    for b in ['batch-100-01', 'batch-100-02', 'batch-100-03']:
        t1_b = [x for x in t1 if x['batch'] == b]
        t2_b = [x for x in t2 if x['batch'] == b]
        p1_b = [x for x in t1_b if is_persistent(x, 'f60')]
        p2_b = [x for x in t2_b if is_persistent(x, 'f60')]
        b1_b = [x for x in t1_b if not is_persistent(x, 'f60')]
        b2_b = [x for x in t2_b if not is_persistent(x, 'f60')]

        stratified_batches[b] = {
            't1_total': len(t1_b),
            't2_total': len(t2_b),
            't1_inactivity_60': sum(1 for x in t1_b if x['f60']['total']['buys'] + x['f60']['total']['sells'] == 0),
            't2_inactivity_60': sum(1 for x in t2_b if x['f60']['total']['buys'] + x['f60']['total']['sells'] == 0),
            't1_trades_60': stats([x['f60']['total']['buys'] + x['f60']['total']['sells'] for x in t1_b]),
            't2_trades_60': stats([x['f60']['total']['buys'] + x['f60']['total']['sells'] for x in t2_b]),
            't1_pbs_count': sum(1 for x in t1_b if has_prior_buyer_selling(x, 'f60')),
            't2_pbs_count': sum(1 for x in t2_b if has_prior_buyer_selling(x, 'f60')),
            't1_pbs_sol': stats([get_pbs_proceeds_sol(x, 'f60') for x in t1_b]),
            't2_pbs_sol': stats([get_pbs_proceeds_sol(x, 'f60') for x in t2_b]),
            't1_total_sell_sol': stats([get_total_sell_proceeds_sol(x, 'f60') for x in t1_b]),
            't2_total_sell_sol': stats([get_total_sell_proceeds_sol(x, 'f60') for x in t2_b]),
            't1_pers_count': len(p1_b),
            't2_pers_count': len(p2_b),
            't1_60+60_pers': stats([x['outcomes']['60+60'] for x in p1_b if x['outcomes'].get('60+60') is not None]),
            't2_60+60_pers': stats([x['outcomes']['60+60'] for x in p2_b if x['outcomes'].get('60+60') is not None]),
            't1_60+180_pers': stats([x['outcomes']['60+180'] for x in p1_b if x['outcomes'].get('60+180') is not None]),
            't2_60+180_pers': stats([x['outcomes']['60+180'] for x in p2_b if x['outcomes'].get('60+180') is not None]),
            't1_60+180_base': stats([x['outcomes']['60+180'] for x in b1_b if x['outcomes'].get('60+180') is not None]),
            't2_60+180_base': stats([x['outcomes']['60+180'] for x in b2_b if x['outcomes'].get('60+180') is not None]),
        }

    return {
        'n_track1': len(t1),
        'n_track2': len(t2),
        'inactivity_60': {
            't1_count': t1_inact60, 't1_pct': t1_inact60 / len(t1) if t1 else 0.0,
            't2_count': t2_inact60, 't2_pct': t2_inact60 / len(t2) if t2 else 0.0,
        },
        'creator_dump': {
            't1_count': t1_cr_dump, 't1_pct': t1_cr_dump / len(t1) if t1 else 0.0,
            't2_count': t2_cr_dump, 't2_pct': t2_cr_dump / len(t2) if t2 else 0.0,
        },
        'pbs': {
            't1_count': t1_pbs_count, 't1_pct': t1_pbs_count / len(t1) if t1 else 0.0,
            't2_count': t2_pbs_count, 't2_pct': t2_pbs_count / len(t2) if t2 else 0.0,
        },
        'total_sells': {
            't1_count': t1_total_sells_count, 't1_pct': t1_total_sells_count / len(t1) if t1 else 0.0,
            't2_count': t2_total_sells_count, 't2_pct': t2_total_sells_count / len(t2) if t2 else 0.0,
        },
        'persistent': {
            't1_count': len(t1_pers), 't1_pct': len(t1_pers) / len(t1) if t1 else 0.0,
            't2_count': len(t2_pers), 't2_pct': len(t2_pers) / len(t2) if t2 else 0.0,
        },
        'features': feat_tests,
        'outcomes': outcome_comparisons,
        'stratified_batches': stratified_batches,
        't2_batches': {b: {'60+180_pers': stratified_batches[b]['t2_60+180_pers']} for b in stratified_batches},
    }
