"""Render saved batch coverage and the frozen pilot exports."""
from functools import lru_cache
import json
import math

from .dashboard import e, page, table, utc
from .store import ROOT

PATTERNS = {
    'participation': 'At least five non-creator buying addresses in the first minute',
    'persistence': 'Net buying in both 30-second windows of the first minute',
    'early_selling': 'A first-minute non-creator buyer sells in the second minute',
}
OUTCOME_KINDS = (
    ('up', 'Up', '#82e2c8'), ('unchanged', 'Unchanged', '#91adbf'),
    ('down', 'Down', '#ffd392'), ('missing', 'Unavailable', '#879399'),
)


@lru_cache(maxsize=1)
def archive():
    root = ROOT / 'docs/research'
    with (root / 'pilot-reconstructed-outcomes.json').open() as handle:
        report = json.load(handle)
    with (root / 'pilot-exploratory-metrics.json').open() as handle:
        features = json.load(handle)
    with (root / 'pilot-audit.json').open() as handle:
        audit = json.load(handle)
    return report, features, audit


def change(bps):
    if type(bps) not in (int, float) or not math.isfinite(bps):
        return 'Unavailable'
    if not bps:
        return '0.00%'
    if abs(bps) < 1:
        return 'Up less than 0.01%' if bps > 0 else 'Down less than 0.01%'
    return f'{bps / 100:+.2f}%'


def chart(strata, horizon):
    # Adjust the display axis to the saved group size. The source supplies every count.
    width = 355
    offset = 32
    step = max(1, (strata['cohort'] + 5) // 6)
    scale = 6 * step
    marks = []
    for tick in range(0, scale + 1, step):
        x = offset + tick * width / scale
        marks.append(f'<line x1="{x}" x2="{x}" y1="23" y2="130" stroke="#344550"/>'
                     f'<text x="{x}" y="148" text-anchor="middle">{tick}</text>')
    for index, (key, label, color) in enumerate(OUTCOME_KINDS):
        value = strata[key]
        y = 27 + index * 26
        marks.append(f'<rect x="{offset}" y="{y}" width="{value * width / scale}" height="15" fill="{color}"/>'
                     f'<text x="{offset + value * width / scale + 7}" y="{y + 12}">{value} {label.lower()}</text>')
    return (f'<figure class="panel result-figure"><figcaption><strong>When buying persisted · +{e(horizon)} seconds</strong>'
            f'<br>All {e(strata["cohort"])} launches with the pattern. {e(strata["missing"])} outcomes unavailable.</figcaption>'
            '<svg viewBox="0 0 480 174" role="img" aria-labelledby="pattern-chart-title">'
            f'<title id="pattern-chart-title">{e(strata["up"])} up, {e(strata["unchanged"])} unchanged, '
            f'{e(strata["down"])} down, {e(strata["missing"])} unavailable. Counts of launches.</title>'
            + ''.join(marks) +
            '<text x="232" y="167" text-anchor="middle">Launches (count)</text></svg></figure>')


def launch_link(mint, name):
    return f'<a href="/contract-audit?mint={e(mint)}&amp;archive=pilot">{e(name or "Unnamed launch")}</a><br><code>{e(mint)}</code>'


def launches(report, features, query):
    search = query.get('q', '').strip()[:100]
    coverage = query.get('coverage', '')
    outcome = query.get('outcome', '')
    behavior = {row['mint']: row for row in features['tokens']}
    options = lambda items, selected: ''.join(
        f'<option value="{e(value)}"{" selected" if selected == value else ""}>{e(label)}</option>'
        for value, label in items)
    body = ('<h2 id="launches">Individual launches</h2>'
            '<p>Open any coin to inspect its behavior, comparisons and coverage.</p>'
            '<form action="/results#launches" method="get">'
            '<label>Coin name or contract<input type="search" name="q" maxlength="100" '
            f'value="{e(search)}"></label>'
            '<label>Saved curve history<select name="coverage">' +
            options([('', 'All coverage'), ('complete', 'Complete'), ('partial', 'Partial')], coverage) +
            '</select></label><label>Price outcome<select name="outcome">' +
            options([('', 'Any outcome'), ('missing', 'One or both unavailable'), ('both', 'Both available')], outcome) +
            '</select></label><button type="submit">Filter launches</button><a href="/results#launches">Clear filters</a></form>')
    rows = []
    for row in report['tokens']:
        mint, name = row['mint'], row['name']
        if search and search.casefold() not in f'{name} {mint}'.casefold():
            continue
        if coverage in ('partial', 'complete') and row['coverage'] != coverage:
            continue
        values = [row['new_outcomes'][key]['price_change_bps'] for key in ('60', '180')]
        both = all(value is not None for value in values)
        if (outcome == 'both' and not both) or (outcome == 'missing' and both):
            continue
        coverage_text = 'Complete scoped window' if row['coverage'] == 'complete' else 'Partial history'
        flags = behavior.get(mint, {}).get('retrospective_patterns', {})
        patterns = ', '.join(key.replace('_', ' ') for key in PATTERNS if flags.get(key) is True)
        rows.append((launch_link(mint, name), e(coverage_text), e(patterns or (
            'None of the three' if all(type(flags.get(key)) is bool for key in PATTERNS) else 'Unavailable')),
            *(change(value) for value in values)))
    body += f'<p role="status">{len(rows)} of {e(report["enrolled"])} launches shown.</p>'
    return body + table(['Coin', 'Saved history', 'Patterns present', '+60 s price change', '+180 s price change'],
                        rows, 'No launches match these filters.')


def load_comparable_launches():
    from . import research_run
    import sqlite3
    launches = []
    for bname in ('batch-100-01', 'batch-100-02', 'batch-100-03'):
        db_path = research_run.batch_path(bname, root=research_run.ROOT) / 'pipeline.sqlite'
        if not db_path.is_file():
            continue
        try:
            con = sqlite3.connect(db_path)
            cur = con.cursor()
            cur.execute('''
                SELECT j.ordinal, j.mint, json_extract(j.identity, '$.name') name, j.state,
                       json_extract(j.result, '$.coverage.behavior_complete') behavior,
                       json_extract(j.result, '$.coverage.outcomes_complete') outcomes,
                       j.result
                FROM research_jobs j
                WHERE j.history_attempted = 1
                ORDER BY j.ordinal
            ''')
            for ord_num, mint, name, state, b_comp, o_comp, res_text in cur.fetchall():
                if state == 'completed' and b_comp and o_comp:
                    res = json.loads(res_text)
                    feats = res.get('features', [])
                    if len(feats) > 1 and feats[1].get('features'):
                        b0 = feats[1]['features']['bins'][0]
                        b1 = feats[1]['features']['bins'][1]
                        tot = feats[1]['features']['total']
                        outs = {f"{o['age']}+{o['horizon']}": o for o in res.get('outcomes', [])}
                        launches.append({
                            'batch': bname,
                            'ordinal': ord_num,
                            'mint': mint,
                            'name': name or f"{mint[:4]}...{mint[-4:]}",
                            'trades': tot.get('buys', 0) + tot.get('sells', 0),
                            'persistent': (b0.get('net_lamports', 0) > 0 and b1.get('net_lamports', 0) > 0),
                            'pbs': (tot.get('repeat', {}).get('prior_buyer_sell', {}).get('instructions', 0) > 0 or tot.get('sell_lamports', 0) > 0),
                            'ch60': outs.get('60+60', {}).get('change_bps'),
                            'ch180': outs.get('60+180', {}).get('change_bps'),
                        })
            con.close()
        except (sqlite3.Error, OSError, ValueError):
            continue
    return launches


def cumulative_view(query):
    body = ('<div class="eyebrow">Cumulative research evidence</div>'
            '<h1>Research results · Cumulative & Cross-Batch Comparison</h1>'
            '<p class="lede">Cross-batch evaluation across saved finalized transaction histories. '
            'Feature-versus-outcome evaluations are restricted exclusively to comparable zero-barrier launches (N = 103 across 3 cohorts).</p>'
            '<p><a href="#summary-table">Cross-batch accounting</a> · '
            '<a href="#feature-outcomes">Feature versus outcome evaluation</a> · '
            '<a href="#comparable-launches">Browse Track 1 benchmark (N = 103)</a> · '
            '<a href="#track-2-recovery">Track 2 Recovered Cohort (N = 87)</a> · '
            '<a href="#cross-track-comparison">Track 1 vs Track 2 empirical comparison</a> · '
            '<a href="/reports/cross-track-comparison">Read cross-track comparison report</a> · '
            '<a href="/reports/research-backlog">View research backlog</a> · '
            '<a href="/reports/cross-batch-validation">Read cross-batch report</a> · '
            '<a href="/reports/coverage-redesign">Read redesign proposal</a> · '
            '<a href="/reports/partial-inventory">Partial inventory</a> · '
            '<a href="/reports/track-2-recovery">Track 2 recovery report</a> · '
            '<a href="/reports/track-3-specification">Track 3 spec</a></p>')

    from .operator_status import snapshot
    completed_batches = [r['batch'] for r in snapshot()['rows'] if r['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained')]
    body += '<p class="actions">Switch view: ' + ' · '.join(
        f'<a href="/results?batch={e(b)}">{e(b)}</a>' for b in completed_batches
    ) + ' · <strong>Cumulative & Comparable</strong> · <a href="/results?cohort=pilot">Frozen pilot</a></p>'

    summary_headers = ['Population & Accounting Metric', 'batch-100-01 (13:39 UTC)', 'batch-100-02 (14:30 UTC)', 'batch-100-03 (Interrupted feed)', 'Combined / Comparable']
    summary_rows = [
        ('Candidates evaluated', '182', '200 (candidate cap reached)', '38 (connection cap dropped)', '420 candidates'),
        ('Discovery rejections', '72 (39.56%)', '114 (57.00%)', '21 (55.26%)', '207 rejections (49.29%)'),
        ('Eligible launches', '110 (60.44%)', '86 (43.00%)', '17 (44.74%)', '213 eligible (50.71%)'),
        ('Detailed-history attempted', '100', '86 (intake drained cleanly)', '17 (interrupted intake)', '203 attempts'),
        ('Completed zero-barrier (both)', '72 (72.00%)', '24 (27.91%)', '7 (41.18%)', '103 comparable (50.74%)'),
        ('Partial histories preserved', '28 (28.00%)', '62 (72.09%)', '10 (58.82%)', '100 partials preserved'),
        ('Behavior-covered (t >= 60s)', '75 (75.00%)', '28 (32.56%)', '8 (47.06%)', '111 behavior launches'),
        ('Outcomes-covered (all 4 horizons)', '78 (78.00%)', '41 (47.67%)', '8 (47.06%)', '127 outcome launches'),
        ('Comparable zero-barrier cohort', '72 launches', '24 launches', '7 launches', '103 launches (100% complete)'),
        ('Early-barrier outcomes-only', '6 launches', '17 launches', '1 launch (Ordinal 12)', '24 launches (excluded from tests)'),
        ('Zero-trade inactivity rate', '54.67% (41 of 75)', '0.00% (0 of 28)', '12.50% (1 of 8)', '37.84% (42 of 111)'),
        ('Persistent flow count (N_pers)', '4 (5.56% of comp)', '5 (20.83% of comp)', '1 (14.29% of comp)', '10 (9.71% of comp)'),
        ('Prior-buyer selling prevalence', '22 (30.56% of comp)', '14 (58.33% of comp)', '5 (71.43% of comp)', '41 (39.81% of comp)'),
        ('Estimated provider credits', '7,482 / 50,000 (14.96%)', '8,134 / 18,000 (45.19%)', '1,732 / 50,300 (3.44%)', '17,348 credits consumed'),
        ('Counted operations', '1,092 / 6,800 (16.06%)', '1,150 / 2,464 (46.67%)', '238 / 7,100 (3.35%)', '2,480 ops (0 errors, 0 restarts)'),
    ]
    body += '<h2 id="summary-table">Cross-batch population and accounting comparison</h2>'
    body += table(summary_headers, summary_rows, 'No summary data available.')

    body += ('<h2 id="feature-outcomes">Feature versus outcome evaluation: directional conflict</h2>'
             '<p class="notice"><strong>No Stable Predictive Pattern / Live Buying Score Disabled:</strong> In Batch 1, '
             'persistent flow yielded an average price drop of <strong>-1,157.69 bps</strong> at age 60s +60s. '
             'In Batch 2, persistent flow yielded an average price gain of <strong>+2,423.65 bps</strong>. '
             'In Batch 3, persistent flow yielded a flat return of <strong>0.00 bps</strong> across its single comparable persistent launch (N=1). '
             'Across all three cohorts, returns decay by +180s (-1,552.55 bps in Batch 1; -435.66 bps in Batch 2; -57.37 bps in Batch 3). '
             'Because effect directions conflict across cohorts, batches must not be pooled into a single claimed signal. '
             'Batch 3 is classified as an <strong>interrupted, low-intake cohort</strong> (38 candidates, 17 attempts) due to repeated '
             'external WebSocket drops; its N=1 persistent cell is inconclusive for validating cross-batch interaction or decay patterns. '
             'No live buying score or automated rule is enabled.</p>')

    outcome_headers = ['Horizon / Metric', 'Batch 1 Persistent (N=4)', 'Batch 1 Baseline (N=68)', 'Batch 2 Persistent (N=5)', 'Batch 2 Baseline (N=19)', 'Batch 3 Persistent (N=1)', 'Batch 3 Baseline (N=6)', 'Stability Status']
    outcome_rows = [
        ('Age 30s +60s Horizon', '+690.43 bps (+760.57 med)', '-13.68 bps (0.00 med)', '+4,241.70 bps (+3,041.09 med)', '-119.96 bps (0.00 med)', '+6.50 bps (+6.50 med)', '-3,892.42 bps (-4,861.77 med)', 'Mixed magnitude'),
        ('Age 30s +180s Horizon', '-1,016.86 bps (-174.53 med)', '-25.02 bps (0.00 med)', '+2,334.59 bps (+41.34 med)', '-182.83 bps (0.00 med)', '-50.91 bps (-50.91 med)', '-3,901.99 bps (-4,861.77 med)', 'Directional conflict (- vs +)'),
        ('Age 60s +60s Horizon', '-1,157.69 bps (-598.22 med)', '-76.42 bps (0.00 med)', '+2,423.65 bps (+2,454.82 med)', '-22.64 bps (0.00 med)', '0.00 bps (0.00 med)', '-0.00 bps (0.00 med)', 'Directional conflict (- vs + vs 0)'),
        ('Age 60s +180s Horizon', '-1,552.55 bps (-594.52 med)', '-20.02 bps (0.00 med)', '-435.66 bps (-112.73 med)', '-94.89 bps (0.00 med)', '-57.37 bps (-57.37 med)', '-21.91 bps (0.00 med)', 'All negative at +180s'),
    ]
    body += table(outcome_headers, outcome_rows, 'No outcome comparisons available.')

    launches = load_comparable_launches()
    q = query.get('q', '').strip()[:100]
    batch_filter = query.get('batch_filter', 'all')
    pattern = query.get('pattern', 'all')

    filtered = launches
    if q:
        filtered = [l for l in filtered if q.casefold() in f"{l['name']} {l['mint']}".casefold()]
    if batch_filter in ('batch-100-01', 'batch-100-02', 'batch-100-03'):
        filtered = [l for l in filtered if l['batch'] == batch_filter]
    if pattern == 'persistent':
        filtered = [l for l in filtered if l['persistent']]
    elif pattern == 'non_persistent':
        filtered = [l for l in filtered if not l['persistent']]
    elif pattern == 'pbs':
        filtered = [l for l in filtered if l['pbs']]

    body += '<h2 id="comparable-launches">Browse comparable-complete launches (N = 103)</h2>'
    body += f'<p>Showing {len(filtered)} of {len(launches)} launches with full zero-barrier behavior and outcomes.</p>'

    b_all = ' selected' if batch_filter == 'all' else ''
    b_b1 = ' selected' if batch_filter == 'batch-100-01' else ''
    b_b2 = ' selected' if batch_filter == 'batch-100-02' else ''
    b_b3 = ' selected' if batch_filter == 'batch-100-03' else ''
    p_all = ' selected' if pattern == 'all' else ''
    p_pers = ' selected' if pattern == 'persistent' else ''
    p_nonpers = ' selected' if pattern == 'non_persistent' else ''
    p_pbs = ' selected' if pattern == 'pbs' else ''

    body += (f'<form class="controls" method="get" action="/results">'
             f'<input type="hidden" name="batch" value="cumulative">'
             f'<label>Search: <input type="text" name="q" value="{e(q)}" placeholder="Search name or mint"></label> '
             f'<label>Batch: <select name="batch_filter">'
             f'<option value="all"{b_all}>All batches</option>'
             f'<option value="batch-100-01"{b_b1}>batch-100-01 (N=72)</option>'
             f'<option value="batch-100-02"{b_b2}>batch-100-02 (N=24)</option>'
             f'<option value="batch-100-03"{b_b3}>batch-100-03 (N=7)</option>'
             f'</select></label> '
             f'<label>Pattern: <select name="pattern">'
             f'<option value="all"{p_all}>All patterns</option>'
             f'<option value="persistent"{p_pers}>Persistent flow only (N=10)</option>'
             f'<option value="non_persistent"{p_nonpers}>Non-persistent baseline (N=93)</option>'
             f'<option value="pbs"{p_pbs}>With prior-buyer selling (N=41)</option>'
             f'</select></label> '
             f'<button type="submit">Filter</button> '
             f'<a href="/results?batch=cumulative">Clear</a></form>')

    launch_rows = []
    for l in filtered:
        coin = f'<a href="/contract-audit?mint={e(l["mint"])}">{e(l["name"])}</a><br><code>{e(l["mint"][:4])}...{e(l["mint"][-4:])}</code>'
        pers_badge = '<strong>Yes</strong>' if l['persistent'] else 'No'
        pbs_badge = 'Yes' if l['pbs'] else 'No'
        launch_rows.append((coin, e(l['batch']), str(l['trades']), pers_badge, pbs_badge, change(l['ch60']), change(l['ch180'])))

    launch_headers = ['Coin', 'Batch', 'Trades (0..60s)', 'Persistent inflow', 'Prior-buyer sell', '+60 s price change', '+180 s price change']
    body += table(launch_headers, launch_rows, 'No comparable launches match these filters.')

    # Track 2 Recovered Cohort Section
    body += ('<h2 id="track-2-recovery">Track 2: Recovered Active & Multi-Epoch Cohort (piecewise-v1.0)</h2>'
             '<p class="notice"><strong>Track Isolation Guarantee:</strong> Track 1 (N = 103 standard benchmark) and Track 2 (N = 87 recovered active cohort) are decoupled and strictly separated. '
             'Recovered multi-epoch cases are not pooled with the clean standard-Pump benchmark until a predefined cross-track comparison design is approved. '
             'Live scoring is strictly prohibited for both tracks.</p>')

    t2_headers = ['Population & Recovery Metric', 'batch-100-01', 'batch-100-02', 'batch-100-03', 'Track 2 Total']
    t2_rows = [
        ('Partial launches evaluated', '28 partials', '62 partials', '10 partials', '100 partials (100% audited)'),
        ('Fully recovered (behavior + 4 outcomes)', '23 (82.14%)', '56 (90.32%)', '8 (80.00%)', '<strong>87 recovered (87.00%)</strong>'),
        ('Behavior-verified launches (age 30 & 60)', '24 (85.71%)', '59 (95.16%)', '10 (100.00%)', '93 verified (93.00%)'),
        ('Outcome-verified launches (all 4 horizons)', '23 (82.14%)', '56 (90.32%)', '8 (80.00%)', '87 verified (87.00%)'),
        ('Remaining partial / unrecovered cases', '5 (3 migrations, 1 cap, 1 barrier)', '6 (1 migration, 4 caps, 1 barrier)', '2 (2 caps)', '13 remaining (4 migrations, 7 caps, 2 barriers)'),
        ('Recovery model version', 'piecewise-v1.0', 'piecewise-v1.0', 'piecewise-v1.0', 'piecewise-v1.0'),
        ('Retrospective suitability', '23 suitable', '56 suitable', '8 suitable', '87 suitable with documented uncertainty'),
        ('Live scoring suitability', '0 (Prohibited)', '0 (Prohibited)', '0 (Prohibited)', '<strong>STRICTLY PROHIBITED (0%)</strong>'),
    ]
    body += table(t2_headers, t2_rows, 'No Track 2 recovery data available.')
    body += ('<p><a href="/reports/partial-inventory">View comprehensive 100-launch inventory</a> · '
             '<a href="/reports/track-2-recovery">View Track 2 recovery report</a> · '
             '<a href="/reports/track-3-specification">View Track 3 specification</a></p>')

    # Cross-Track Empirical Comparison Section
    body += ('<h2 id="cross-track-comparison">Cross-Track Comparison: Selection Bias & Signal Reversal</h2>'
             '<p class="notice"><strong>Empirical Comparison Finding — Negative Association with Persistent Flow in Active Cohort:</strong> '
             'Restricting evaluation to standard single-curve launches (Track 1, N=103) resulted in an intake composition '
             'weighted toward dormant launches (39.81% zero trades, 1.0 median trades). In the recovered active cohort (Track 2, N=87), '
             'launches exhibit elevated creator net selling (66.67%) and widespread prior-buyer selling (98.85%), '
             'with persistent flow associated with negative average returns (mean <strong>-4,306.95 bps</strong>, median <strong>-5,888.15 bps</strong> at 60+180s). '
             'Across all three batches in Track 2, persistent flow returns are negative at both +60s and +180s. '
             'Live buying scores remain strictly prohibited.</p>')

    comp_feat_headers = ['Microstructure Metric', 'Track 1 Benchmark (N=103)', 'Track 2 Recovered (N=87)', "Cliff's Delta / Test", 'Microstructure Finding']
    comp_feat_rows = [
        ('Trades at Age 30s', 'Median: 1.0 (mean: 3.57, max: 74)', 'Median: 59.0 (mean: 86.36, max: 396)', '+0.817 (p < 1e-20)', 'Track 2 volume 59x higher median'),
        ('Trades at Age 60s', 'Median: 1.0 (mean: 4.96, max: 108)', 'Median: 64.0 (mean: 130.92, max: 691)', '+0.801 (p < 1e-20)', 'Substantial trade count disparity'),
        ('Inactivity Rate (0 trades)', '39.81% (41 of 103)', '<strong>0.00% (0 of 87)</strong>', 'chi2 = 44.52 (p < 1e-10)', 'Track 1 selected dormant tokens'),
        ('Non-Creator Buyers (60s)', 'Median: 0.0 (mean: 2.41, max: 67)', 'Median: 19.0 (mean: 55.30, max: 332)', '+0.699 (p < 1e-15)', 'Track 2 has broad non-creator participation'),
        ('Top Buyer Fraction', 'Median: 0.897 (mean: 0.778)', 'Median: 0.263 (mean: 0.391)', '-0.605 (p < 1e-9)', 'Track 1 volume concentrated in single buyer'),
        ('Creator Selling Rate (sells > 0)', '9.71% (10 of 103)', '<strong>66.67% (58 of 87)</strong>', 'chi2 = 68.61 (p < 1e-15)', 'Higher creator selling rate in Track 2'),
        ('Creator Net Lamports', 'Mean: +0.117 SOL (median: 0.000)', 'Mean: -0.960 SOL (median: -0.389)', '-0.566 (p < 1e-10)', 'Net lamport extraction by creators'),
        ('Prior-Buyer Selling (PBS Rate)', '40.78% (42 of 103)', '<strong>98.85% (86 of 87)</strong>', 'chi2 = 74.84 (p < 1e-16)', 'PBS present in nearly all active launches'),
        ('Prior-Buyer Selling Proceeds (SOL)', 'Median: 0.00 SOL (mean: 0.97 SOL)', 'Median: 11.20 SOL (mean: 15.89 SOL)', '+0.802 (p < 1e-20)', 'Proceeds specifically from prior buyers'),
        ('Gross Secondary Sell Volume (SOL)', 'Median: 0.00 SOL (mean: 0.97 SOL)', 'Median: 20.25 SOL (mean: 23.25 SOL)', '+0.818 (p < 1e-20)', 'Total secondary sell volume across all sellers'),
        ('Gross Buy Volume (SOL)', 'Median: 0.03 SOL (mean: 1.71 SOL)', 'Median: 21.30 SOL (mean: 27.86 SOL)', '+0.753 (p < 1e-18)', 'Higher buy volume in Track 2'),
        ('Persistent Inflow Rate', '9.71% (10 of 103)', '<strong>18.39% (16 of 87)</strong>', 'OR = 2.10 (p = 0.089)', 'Persistent flow prevalence in cohort'),
    ]
    body += table(comp_feat_headers, comp_feat_rows, 'No feature comparison data available.')

    comp_out_headers = ['Horizon / Subgroup', 'Track 1 Benchmark (N=103)', 'Track 2 Recovered (N=87)', 'Directional Contrast / Outcome Finding']
    comp_out_rows = [
        ('Age 30s +60s (All)', 'Mean: -5.14 bps (med: 0.00 bps)', 'Mean: -1,439.48 bps (med: 0.00 bps)', 'T1: 64.1% Flat vs T2: 48.3% Down (Cliff delta -0.219)'),
        ('Age 30s +180s (All)', 'Mean: -184.94 bps (med: 0.00 bps)', 'Mean: -1,788.16 bps (med: -30.95 bps)', 'T1: 61.2% Flat vs T2: 63.2% Down (Cliff delta -0.395)'),
        ('Age 60s +60s (All)', 'Mean: +18.06 bps (med: 0.00 bps)', 'Mean: -811.49 bps (med: 0.00 bps)', 'T1: 75.7% Flat vs T2: 39.1% Down (Cliff delta -0.226)'),
        ('Age 60s +60s (Persistent)', 'Mean: +748.75 bps (med: +8.43 bps, N=10)', 'Mean: <strong>-3,351.80 bps</strong> (med: -1,128.40 bps, N=16)', 'Negative average return in active persistent tokens'),
        ('Age 60s +60s (Baseline)', 'Mean: -60.50 bps (med: 0.00 bps, N=93)', 'Mean: -239.03 bps (med: 0.00 bps, N=71)', 'Baseline non-persistent tokens show modest decline'),
        ('Age 60s +180s (All)', 'Mean: -114.00 bps (med: 0.00 bps)', 'Mean: -1,020.34 bps (med: -12.79 bps)', 'T1: 71.8% Flat vs T2: 50.6% Down (Cliff delta -0.363)'),
        ('Age 60s +180s (Persistent)', 'Mean: -844.59 bps (med: -130.12 bps, N=10)', 'Mean: <strong>-4,306.95 bps</strong> (med: <strong>-5,888.15 bps</strong>, N=16)', 'Persistent tokens show -58.88% median return at +180s'),
        ('Age 60s +180s (Baseline)', 'Mean: -35.44 bps (med: 0.00 bps, N=93)', 'Mean: -279.70 bps (med: 0.00 bps, N=71)', 'Baseline tokens decay less steeply than persistent'),
    ]
    body += table(comp_out_headers, comp_out_rows, 'No outcome comparison data available.')

    body += ('<p class="actions"><a href="/reports/cross-track-comparison">Read full cross-track comparison report</a> · '
             '<a href="/reports/research-backlog">View formal research backlog</a> · '
             '<a href="/reports/track-2-recovery">Read Track 2 recovery report</a></p>')

    return page('Research results · Cumulative & Comparable', body, current='/results')


def view(query, batch=None):
    if batch == 'cumulative' or query.get('batch') == 'cumulative' or query.get('view') == 'cumulative':
        return cumulative_view(query)
    if batch is not None and query.get('cohort') != 'pilot':
        from .operator_dashboard import batch_launches, number, opening_activity, population, saved_count
        name = batch['batch']
        body = (f'<div class="eyebrow">Completed batch evidence</div><h1>Research results · {e(name)}</h1>'
                '<p class="lede">Results reconstructed from the saved finalized transaction histories. '
                'The coverage figures refer to the attempted cohort.</p>'
                f'<p><a href="#batch-launches">Find an attempted launch</a> · '
                f'<a href="/research-batches?batch={e(name)}#evidence-timing">Recorded timing and limits</a> · '
                '<a href="/results?cohort=pilot">Open the separate frozen pilot</a></p>')
        from .operator_status import snapshot
        completed_batches = [r['batch'] for r in snapshot()['rows'] if r['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained')]
        if len(completed_batches) > 1:
            body += '<p class="actions">Switch batch: ' + ' · '.join(
                f'<a href="/results?batch={e(b)}"><strong>{e(b)}</strong></a>' if b == name else f'<a href="/results?batch={e(b)}">{e(b)}</a>'
                for b in completed_batches
            ) + ' · <a href="/results?batch=cumulative">Cumulative & Comparable</a></p>'
        body += population(batch) + opening_activity(batch)
        both = saved_count(batch, 'both_covered')
        outcomes_only = saved_count(batch, 'outcome_covered') - both
        behavior_only = saved_count(batch, 'behavior_covered') - both
        body += (f'<p>Of the attempted launches, {number(both)} have both types of coverage. '
                 f'{number(outcomes_only)} have all four price outcomes with incomplete behavior coverage. '
                 f'{number(behavior_only)} have verified behavior with fewer than four available outcomes. '
                 'These are marginal curve-price changes. Execution estimates require additional historical evidence.</p>'
                 f'<p><a href="/reports/{e(name)}">Archived descriptive report</a> · '
                 f'<a href="/reports/{e(name)}-reconciliation">Coverage, timing and accounting notes</a></p>')
        body += batch_launches(batch['batch'], query, results=True)
        return page(f'Batch results · {e(name)}', body, current='/results')
    body = ('<div class="eyebrow">Saved research</div><h1>Research results</h1>'
            '<p class="lede">Compare early behavior with later changes in the curve price. '
            'These results are exploratory and cannot establish achievable profit.</p>')
    try:
        report, features, audit = archive()
    except (OSError, ValueError):
        return page('Research results', body +
                    '<p class="notice">The saved pilot exports could not be opened. Restore the original files in '
                    '<code>docs/research</code> from the matching repository revision.</p>', current='/results')
    born = [row['chain_time'] for row in audit['tokens'] if row['chain_time'] is not None]
    body += (f'<h2>Frozen pilot · {e(report["enrolled"])} launches</h2>'
             f'<p>Launches observed from {e(utc(min(born))) if born else "unavailable"} to '
             f'{e(utc(max(born))) if born else "unavailable"}. The pilot studied the opening ten minutes. '
             f'{e(features["complete_curve"])} launches had complete coverage for the scoped curve window. '
             'Some partial histories still support earlier observations.</p>'
             '<p><strong>Retrospective.</strong> The patterns were reconstructed at age 120 seconds from saved evidence. '
             'The collector did not have all of those inputs live by that age.</p>'
             '<p><a href="#launches">Find a launch</a> · <a href="#patterns">See the pattern comparisons</a></p>')
    body += table(['Outcome measured after age 120', 'With verified prices', 'Unsupported or migrated', 'Insufficient history'], [
        (f'+{e(horizon)} seconds', f'{e(item["after"])} / {e(report["enrolled"])}',
         e(item['states']['migration_or_unsupported_transition']), e(item['states']['insufficient_history']))
        for horizon, item in report['coverage'].items()])
    patterns = report['retrospective_pattern_comparisons']
    body += ('<h2 id="patterns">What the patterns showed</h2>'
             '<p>Each pattern is compared with launches where it was absent, within the same complete-curve pilot group. '
             'Buying addresses can belong to the same person. Unavailable outcomes are counted separately from verified zero changes.</p>')
    for key, name in PATTERNS.items():
        strata = patterns[key]['strata']
        body += f'<h3>{e(name)}</h3>'
        if key == 'persistence':
            body += chart(strata['present']['60']['after'], '60')
        body += table(['Pattern', 'Later window', 'Verified / cases', 'Up / unchanged / down', 'Unavailable', 'Median price change'], [
            (e(label), f'+{e(horizon)} s', f'{e(item["verified"])} / {e(item["cohort"])}',
             f'{e(item["up"])} / {e(item["unchanged"])} / {e(item["down"])}',
             e(item['missing']), change(item['median_bps']))
            for horizon in ('60', '180') for label in ('present', 'absent') for item in [strata[label][horizon]['after']]])
    persistence = patterns['persistence']['strata']['present']['60']['after']
    body += (f'<p class="notice"><strong>Counterexamples.</strong> Even when net buying persisted, '
             f'{e(persistence["down"])} launches fell and {e(persistence["unchanged"])} were unchanged by +60 seconds. '
             'A partial history can also leave the price outcome unavailable when the evidence ends before that point.</p>')
    body += launches(report, features, query)
    body += '<h2>Other research batches</h2><p>'
    if batch is not None:
        body += '<a href="/results">Latest completed batch results</a> · '
    body += ('<a href="/research-batches">Batch records</a>.</p>'
             '<p class="muted">Source versions: frozen pilot opening measurements and reconstructed outcomes '
             '(<code>pilot-opening-v1</code>, <code>pilot-reconstructed-v1</code>).</p>')
    return page('Research results', body, current='/results')
