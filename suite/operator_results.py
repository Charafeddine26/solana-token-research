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


def view(query, batch=None):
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
        completed_batches = [r['batch'] for r in snapshot()['rows'] if r['reason'] in ('target_drained', 'candidate_cap_drained')]
        if len(completed_batches) > 1:
            body += '<p class="actions">Switch batch: ' + ' · '.join(
                f'<a href="/results?batch={e(b)}"><strong>{e(b)}</strong></a>' if b == name else f'<a href="/results?batch={e(b)}">{e(b)}</a>'
                for b in completed_batches
            ) + '</p>'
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
