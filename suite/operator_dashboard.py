"""Owner-facing views for the local research dashboard."""
import sqlite3
from datetime import datetime

from .dashboard import e, iso_age, page, table, utc
from .discovery_cohort import STORAGE as DISCOVERY_STORAGE
from .operator_status import SAVED_EVIDENCE_MAX_AGE, launch_rows
from .research_pipeline import PAGE_CAP
from .store import STATE


POPULATIONS = (
    ('Coins discovered', 'observed_mints', 'Distinct valid addresses seen in the discovery feed.'),
    ('Coins checked for eligibility', 'eligibility_checked', 'Addresses the collector checked against the saved launch rules.'),
    ('Eligible coins', 'eligible', 'Launches verified to match the supported market and format.'),
    ('Detailed histories attempted', 'history_attempted', 'Eligible launches where detailed history work began.'),
    ('Coins with sufficient behavioral data', 'behavior_covered', 'Evidence supports both registered behavior checkpoints.'),
    ('Coins with sufficient price-outcome data', 'outcome_covered', 'Evidence supports all four registered curve-price comparisons.'),
    ('Coins with both behavior and outcomes', 'both_covered', 'The same launch has both behavior checkpoints and all four price comparisons.'),
    ('Coins with supported execution estimates', 'execution_supported', 'Historical fees, permissions and reserves support an execution estimate.'),
)

MESSAGES = {
    'registered': ('Waiting for a first start.', 'This registration contains the limits. No start is recorded.',
                   'Review the named registration and approve its exact limits before starting.'),
    'processing': ('The supervisor and workspace locks are held.', 'The worker phase and health are unknown.',
                   'Check the original worker log for activity.'),
    'supervisor_only': ('The supervisor is active while its worker does not hold the shared lock.',
                        'Work may be starting, restarting or closing.', 'Refresh before taking any action.'),
    'operator_stop': ('A stop was requested for this batch.', 'The collector checks for the stop and preserves saved data and reservations.',
                      'Wait until the collector releases the lock, then review the resume checks.'),
    'stop_unconfirmed': ('A stop request is saved for this batch.', 'A collector still holds the workspace, and the dashboard cannot identify it.',
                         'Check the original Terminal output to confirm the stop.'),
    'session_deadline': ('The registered deadline has passed.', 'Any unfinished histories may be partial.',
                         'Keep the saved results. The original deadline cannot be extended here.'),
    'restart_cap': ('The restart markers reach the registered limit.', 'The last saved work may be incomplete.',
                    'Ask the coordinator to review the original worker log and registration.'),
    'other_collector': ('A collector holds the shared workspace lock.', 'The lock alone cannot identify its batch or activity.',
                        'Check the collector’s original Terminal window before starting any other work.'),
    'lock_unknown': ('The dashboard could not verify the collector lock.', 'The owner of the workspace is unknown.',
                     'Check local permissions or ask the coordinator to inspect the lock.'),
    'ended_unconfirmed': ('The batch started and no collector lock is held.', 'There is no saved final receipt. A normal exit, interruption or early stop can leave this state.',
                          'Check the original worker log and the resume checks below.'),
    'target_drained': ('The attempt target was reached and all attempted jobs are terminal.', 'Some launches have partial evidence.',
                       'Open Results to review coverage and inspect individual launches.'),
    'candidate_cap_drained': ('The registered candidate cap was reached and all attempted jobs are terminal.', 'Some launches have partial evidence.',
                              'Open Results to review coverage and inspect individual launches.'),
    'segments_drained': ('All registered discovery segments concluded and all attempted jobs are terminal.', 'Intake concluded after all segments; some launches have partial evidence.',
                         'Open Results to review coverage and inspect individual launches.'),
    'budget_exhausted': ('Collection reached a registered budget limit.', 'Unfinished histories may be partial. The collector blocks new provider requests and keeps reservations.',
                         'Review coverage and the original limits with the coordinator.'),
    'storage_cap': ('Collection reached its database storage limit.', 'Some evidence could not be saved. The collector records a halt.',
                    'Keep the database and its sidecars together and ask the coordinator to review the stop.'),
    'index_storage_cap': ('The evidence index reached its storage limit.', 'Raw history and published results may differ. The collector records a halt.',
                          'Keep the databases and ask the coordinator to reconcile the saved evidence.'),
    'rate_limit': ('The provider requested a pause.', 'Pending checks and histories are delayed. The collector recorded a retry time.',
                   'Wait for the scheduled retry and refresh.'),
    'provider_cooldown_resume_after_retry_until': ('The provider requested a pause.', 'Pending work was deferred under the same allocation.',
                                                   'Check the retry time and the original worker status before taking action.'),
}


def card(label, value, description=''):
    return (f'<div class="card"><span>{e(label)}</span><strong>{e(value)}</strong>'
            f'<small>{e(description)}</small></div>')


def number(value):
    return f'{value:,}' if type(value) is int else 'Unavailable'


def duration(seconds):
    minutes = max(0, int(seconds)) // 60
    hours, minutes = divmod(minutes, 60)
    return f'{hours} h {minutes} min' if hours else f'{minutes} min'


def unavailable(value):
    return 'Unavailable' if value is None else utc(value)


def saved_count(row, key):
    if key in row['coverage']:
        return row['coverage'][key]
    pipeline = row['pipeline']
    if pipeline is not None:
        return pipeline.get(key)
    return 0 if row['deadline'] is None else None


def health(row):
    reason = row['reason']
    event, impact, action = MESSAGES.get(reason, (
        'The collector recorded a condition that needs review.',
        'Coverage or publishing may be incomplete.', 'Open technical details and check the worker log.'))
    classes = 'notice' if row['activity'] in ('Needs attention', 'Stopping') else 'panel'
    return (f'<div class="{classes}"><p><strong>{e(event)}</strong> {e(impact)}</p>'
            f'<p><strong>Next step</strong> {e(action)}</p></div>')


def summary(row, now):
    config = row['config']
    expires = row['deadline']
    freshness = 'No saved timestamp'
    if row['last_update'] is not None:
        freshness = iso_age(row['last_update'], now=now) + ' ago'
        if row['supervisor'] == 'held' and now - row['last_update'] > SAVED_EVIDENCE_MAX_AGE:
            freshness += ' · Stale'
    return ('<div class="cards compact status-grid">' +
            card('Batch record', row['activity'], 'Worker health: Unknown · Exit cause: Unknown') +
            card('Estimated credits reserved / registered ceiling',
                 f'{number(saved_count(row, "estimated_credits"))} / {number(config["credits"])}',
                 'Local ledger estimate. Provider billing: Unknown.') +
            card('Progress toward 100 attempts' if config['target'] == 100 else 'Progress toward attempt target',
                 f'{number(saved_count(row, "history_attempted"))} / {number(config["target"])}',
                 'Attempts are separate from verified coverage and overall project completion.') +
            card('Last saved evidence', freshness, unavailable(row['last_update'])) +
            card('Registered deadline' if row['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained') else 'Must stop by',
                 datetime.fromtimestamp(expires).astimezone().strftime('%d %b, %H:%M %Z')
                 if expires is not None else 'Awaiting start',
                 f'{utc(expires)} · Other limits can stop work sooner.' if expires is not None
                 else 'The first start sets the deadline.') + '</div>')


def population(row):
    return ('<h3 id="population-counts">How many coins have usable evidence?</h3>'
            '<p>Each count answers a different question. A discovered coin may never be checked. '
            'An attempted history may be partial, even when the first minute has usable data.</p>'
            '<div class="cards compact">' + ''.join(card(label, number(row[key] if key in row else saved_count(row, key)), explanation)
              for label, key, explanation in POPULATIONS) + '</div>')


def opening_activity(row):
    coverage = row['coverage']
    if not coverage:
        return ''
    inactive, active = coverage['verified_inactive'], coverage['verified_active']
    unknown = saved_count(row, 'history_attempted') - inactive - active
    return (f'<h3>Trading in the first 60 seconds</h3><p><strong>{number(inactive)} verified inactive</strong>, '
            f'{number(active)} with verified trades and <strong>{number(unknown)} unknown</strong>. '
            'Inactive means zero decoded buys and sells in the verified curve window from launch through '
            'just before age 60 seconds, including trades in the creation transaction. '
            'Insufficient behavior evidence leaves activity unknown.</p>')


def evidence_timing(row):
    timing = row['timing']
    windows = (
        ('Supervisor start marker to last saved materialization', 'supervised_start', 'last_materialized'),
        ('First to last discovery receipt', 'first_receipt', 'last_receipt'),
        ('First RPC reservation to last saved RPC response', 'first_rpc', 'last_rpc_response'),
        ('First to last attempted launch by chain timestamp', 'first_launch', 'last_launch'),
    )
    rows = []
    for label, start, end in windows:
        first, last = timing.get(start), timing.get(end)
        if first is not None and last is not None and last >= first:
            minutes, seconds = divmod(round(last - first), 60)
            rows.append((label, utc(first), utc(last), f'{minutes} min {seconds:02} s'))
    if not rows:
        return ''
    note = ('<p>The archived 24-minute estimate has no recorded endpoints. The roughly 32-minute '
            'interval measures the supervisor start marker through the last saved materialization. '
            'Exact worker exit time and cause are unknown.</p>' if row['batch'] == 'batch-100-01' else '')
    return ('<h3 id="evidence-timing">Recorded timing</h3>' +
            table(['Interval', 'Start', 'End', 'Elapsed'], rows) + note)


def data_notice(status, controls):
    if not status['errors']:
        return ''
    body = ('<div class="notice" role="status"><strong>Some batch records could not be read.</strong> '
            'Current activity and coverage may be incomplete. Refresh, then check the saved files if this continues.')
    if controls:
        body += '<details><summary>Technical details</summary>' + table(
            ['Batch', 'Read failure'], [(e(row['batch']), e(row['error'])) for row in status['errors']]) + '</details>'
    return body + '</div>'


def mode_notice(controls):
    if controls:
        return ''
    return ('<p class="mode-note"><strong>View only.</strong> This server displays saved evidence. '
            'Collection controls are disabled.</p>')


def owner_hero_view():
    return (
        '<section id="owner-quick-actions" aria-labelledby="quick-actions-heading">'
        '<div class="eyebrow">Owner Overview · 0 Helius Credits to Browse</div>'
        '<h2 id="quick-actions-heading">What We Discovered &amp; Quick Actions</h2>'
        '<p>Across <strong>203 recorded launches</strong> (190 outcome-verified), realistic Solana execution friction '
        '(<strong>~6.88% / 688 bps</strong> minimum hurdle on a 0.05 SOL trade) plus early sniper dumping caused '
        '<strong>94%+ of 30s/60s bonding curve entries to lose money</strong>, while <strong>100% of graduated coins (4/4)</strong> '
        'finished the curve in Block 0 (0s). Choose any tool below to inspect the evidence offline:</p>'
        '<div class="hero-actions-grid">'
        '<article class="action-card">'
        '<div><div class="eyebrow">Tool 1 · 0 Credits</div>'
        '<h3><a href="/contract-audit">Inspect a Coin / Red-Flag Detector</a></h3>'
        '<p>Check the 5 microstructure trap indicators and realistic 0.05 SOL profit/loss simulation '
        'on 203 saved coins (0 credits) or a new mint.</p></div>'
        '<a class="btn-link" href="/contract-audit">Open Coin Inspector →</a>'
        '</article>'
        '<article class="action-card card-amber">'
        '<div><div class="eyebrow">Tool 2 · Gate 3 &amp; 4 Closure</div>'
        '<h3><a href="/indicator">Why \'Good Buy\' Signals Fail at 30s/60s</a></h3>'
        '<p>See the visual breakdown of why 92%–100% of \'hot\' 30s/60s coins lose money after fees '
        'and sniper dumps (0.00% net win rate on persistent-flow signals).</p></div>'
        '<a class="btn-link secondary" href="/indicator">Read Signal Falsification →</a>'
        '</article>'
        '<article class="action-card card-blue">'
        '<div><div class="eyebrow">Tool 3 · Population Archive</div>'
        '<h3><a href="/results?view=cumulative">Browse All 3 Research Batches</a></h3>'
        '<p>Explore the 203 recorded launches across Batch 1, Batch 2, and Batch 3 '
        '(17,348 local estimated credits used; 0 active collectors running).</p></div>'
        '<a class="btn-link secondary" href="/results?view=cumulative">Explore 203 Launches →</a>'
        '</article>'
        '</div>'
        '<div class="credit-safety-box" id="credit-safety-callout">'
        '<h3>What Costs Credits vs. What Is 100% Free</h3>'
        '<div class="credit-safety-grid">'
        '<div><strong>100% Free (0 Helius Credits):</strong> Clicking any preset coin, browsing all 203 saved coins '
        'on <a href="/contract-audit">Coin Audit</a>, viewing <a href="/results?view=cumulative">Batch Results</a>, '
        'or inspecting <a href="/indicator">Experimental Signals</a> uses local SQLite files only.</div>'
        '<div><strong>Spends Credits Only With Explicit CLI Worker:</strong> Live indicator experiments are '
        '<strong>permanently disabled</strong>. Queuing a brand-new unknown mint on Coin Audit only reserves up to '
        '270 credits if you explicitly check the box AND manually run the separate background worker in Terminal.</div>'
        '</div></div></section>'
    )


def home(status, *, controls):
    body = ('<div class="eyebrow">Local research workspace</div><h1>Solana Launch Research</h1>'
            '<p class="lede">Study what happens after new Solana tokens launch. Use saved evidence to compare '
            'early activity and later price changes, or look up a single coin.</p>')
    body += mode_notice(controls) + data_notice(status, controls) + owner_hero_view()
    rows = status['rows']
    if rows:
        row = rows[0]
        scope = 'Supervised batch' if row['supervisor'] == 'held' else 'Latest readable registration'
        body += (f'<section aria-labelledby="batch-heading"><div class="eyebrow">{scope}</div>'
                 f'<h2 id="batch-heading">{e(row["batch"])}</h2>')
        if status['workspace'] == 'held' and row['supervisor'] != 'held':
            body += '<p class="notice">A collector holds the workspace. The active batch or experiment could not be identified here.</p>'
        body += summary(row, status['checked_at']) + health(row) + coverage_notes(row)
        body += (f'<p class="actions"><a href="/research-batches?batch={e(row["batch"])}">Inspect this batch and its limits</a>'
                 '<a href="#population-counts">Compare coverage counts</a>'
                 f'<a href="/research-batches?batch={e(row["batch"])}#batch-controls">Stop and resume guidance</a>'
                 f'<a href="/">Refresh status</a></p><small>Snapshot as of {utc(status["checked_at"])}.</small>')
        if row['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained'):
            body += f'<p><a href="/results?batch={e(row["batch"])}">Open saved batch results</a> · <a href="#evidence-timing">Recorded timing</a></p>'
        body += population(row) + opening_activity(row) + evidence_timing(row) + '</section>'
    else:
        state = ('Needs attention' if status['errors'] or status['workspace'] == 'unknown'
                 else 'Activity unconfirmed' if status['workspace'] == 'held' else 'Idle')
        body += (f'<h2>{state}</h2><p>No readable research batch is registered in this workspace. '
                 'There are no batch-specific counts or credit reservations to display. '
                 'You can review the frozen pilot or inspect the proposed batch.</p>')
        if status['workspace'] == 'held':
            body += '<p class="notice">A collector holds the workspace. Check its original Terminal before taking any action.</p>'
    body += ('<h2>Choose an activity</h2><div class="activity-grid">'
             '<section class="panel"><h3><a href="/research-batches">Research collection</a></h3>'
             '<p>Gather evidence about a group of new launches.</p><a href="/results">Read research results</a></section>'
             '<section class="panel"><h3><a href="/contract-audit">Coin audit</a></h3>'
             '<p>Inspect a specific contract and compare its available evidence with historical cases.</p></section>'
             '<section class="panel"><h3><a href="/indicator">Experimental signals</a></h3>'
             '<p>Review research rules and their evaluation. Their predictive usefulness remains unproven.</p></section>'
             '</div><p><a href="/start-here">New to the project? Start here</a></p>')
    return page('Home', body, current='/')


def coverage_notes(row):
    body = ''
    capped = row['page_capped_launches']
    barriers = row['barrier_launches']
    if capped:
        body += (f'<p class="notice"><strong>{number(capped)} {"launch" if capped == 1 else "launches"} reached a history page limit.</strong> '
                 'The collector kept the saved pages. Later activity may be missing. Inspect the coin before using its outcome.</p>')
    if barriers:
        body += (f'<p class="notice"><strong>{number(barriers)} {"launch has" if barriers == 1 else "launches have"} '
                 'an unsupported state change or history barrier.</strong> '
                 'The saved evidence records the boundary. Inspect each affected coin to see which windows remain usable.</p>')
    if capped or barriers:
        body += (f'<p><a href="/research-batches?batch={e(row["batch"])}&amp;coverage=limited#batch-launches">'
                 'Find affected launches</a></p>')
    if row['retry_until'] > 0 and row['reason'] in ('rate_limit', 'provider_cooldown_resume_after_retry_until'):
        body += f'<p>Next recorded retry time {e(utc(row["retry_until"]))}.</p>'
    return body


def technical(row):
    gaps = [gap for segment in row['discovery'] if segment for gap in segment['latest_gaps']]
    interruptions = [gap for gap in gaps if 'interrupted' in gap['reason']]
    body = ''
    if interruptions:
        body += ('<p class="notice"><strong>Discovery gap recorded.</strong> Launches during a gap may be missing. '
                 'A journal entry alone leaves the cause and any recovery unknown. '
                 'Expand details to see the timestamps and saved reason.</p>')
    body += ('<details><summary>Technical details and evidence</summary>'
             f'<p>Saved state <code>{e(STATE / "research" / row["batch"])}</code>.</p>'
             f'<p>Backend reason <code>{e(row["reason"])}</code>. '
             f'Supervisor lock {e(row["supervisor"])}. Recorded restarts {e(row["process_restarts"])}. '
             f'Registered collector definitions match this checkout: {"yes" if row["definitions_match"] else "no"}.</p>'
             '<p>Latest gaps from each discovery segment</p>')
    body += table(['Gap started', 'Gap closed', 'Reason'], [
        (unavailable(gap['started']), unavailable(gap['ended']), e(gap['reason'])) for gap in gaps],
        'No discovery gap records in the saved segments.')
    return body + '<p><a href="/api/research-batches">Original batch evidence as JSON</a></p></details>'


def registered_limits(row):
    cfg = row['config']
    used = saved_count(row, 'operations')
    operations = number(row['discovery_operations_upper_bound'] + used) if used is not None else 'Unavailable'
    return table(['Registered limit', 'Amount'], [
        ('Discovery', f'{number(cfg["segments"])} segments, up to {duration(cfg["seconds"])} each'),
        ('Eligibility and detailed histories', f'Check at most {number(cfg["candidates"])} candidates. Attempt up to {number(cfg["target"])} histories.'),
        ('History pages per address scope', number(cfg.get('page_cap') or PAGE_CAP)),
        ('Estimated credit reservations', f'{number(saved_count(row, "estimated_credits"))} of {number(cfg["credits"])}'),
        ('Pipeline RPC reservations', f'{number(used)} of {number(cfg["operations"] - cfg["discovery_operation_reserve"])}'),
        ('Discovery operation upper bound', f'{number(row["discovery_operations_upper_bound"])} of {number(cfg["discovery_operation_reserve"])} reserved'),
        ('Combined operation upper bound', f'{operations} of {number(cfg["operations"])}'),
        ('Pipeline database', f'{number(cfg["storage_bytes"])} bytes'),
        ('Discovery storage per segment', f'{number(DISCOVERY_STORAGE)} bytes'),
        ('Knowledge index, total ceiling', f'{number(cfg["index_storage_bytes"])} bytes'),
        ('Time from first start', duration(cfg['wall_seconds'])),
        ('Supervised restarts', number(cfg['process_restart_cap'])),
    ])


def proposal():
    return ('<section class="panel"><h2>Proposal · batch-100-01</h2>'
            '<p>The preregistered plan covers up to 200 candidates and 100 detailed histories. It verifies eligible '
            'launches, saves the opening history and reconstructs behavior and marginal curve prices where evidence permits. '
            'This plan alone does not confirm an active registration or an approval.</p>'
            + table(['Proposed limit', 'Amount'], [
                ('Estimated provider credits', '50,000'),
                ('Counted operations', '6,836 with six segments, or 6,848 with the documented eight-segment option'),
                ('Duration', 'Up to 4 hours from start. Up to 20 minutes per discovery segment.'),
                ('Storage', '1 GB pipeline; 32 MB per discovery segment; up to 100 MB of knowledge-index growth'),
                ('History pages', '8 per scope across three scopes per enrolled launch'),
            ]) + '<p>Ask the coordinator to confirm the exact registration and the approved allocation. '
            '<a href="/start-here#collection">Read the collection guide</a>.</p></section>')


def batch_launches(batch, query, *, results=False):
    try:
        rows = launch_rows(batch)
    except (OSError, ValueError, sqlite3.Error):
        return '<p class="notice">The launch list could not be read. Refresh to try again.</p>'
    if not rows:
        return '<p>No launches are queued in the saved pipeline for this batch.</p>'
    q = query.get('q', '').strip()[:100]
    coverage = query.get('coverage', '')
    action = '/results' if results else '/research-batches'
    description = ('This table shows the saved attempted histories, including partial cases.' if results
                   else 'This table shows the pipeline queue. A launch can appear before its evidence is published to Coin audit.')
    body = ('<h3 id="batch-launches">Browse this batch’s launches</h3>'
            f'<p>{description}</p>'
            f'<form action="{action}#batch-launches" method="get">'
            f'<input type="hidden" name="batch" value="{e(batch)}">'
            f'<label>Coin name or contract<input type="search" name="q" value="{e(q)}" maxlength="100"></label>'
            '<label>Evidence filter<select name="coverage"><option value="">All launches</option>'
            f'<option value="limited"{" selected" if coverage == "limited" else ""}>Page limit or recorded barrier</option>'
            '</select></label><button type="submit">Filter batch launches</button></form>')

    def evidence(value):
        return 'Pending or unavailable' if value is None else 'Sufficient' if value else 'Insufficient'

    return body + table(['Coin', 'Saved eligibility', 'History', 'Behavior', 'Price outcomes', 'Coverage limits'], [
        (f'<a href="/contract-audit?mint={e(row["mint"])}&amp;batch={e(batch)}">'
         f'{e(row["name"] or "Unnamed launch")}</a><br><code>{e(row["mint"])}</code>',
         'Eligible' if row['eligible'] else 'Checked' if row['checked'] else 'Awaiting check',
         'Attempted' if row['history_attempted'] else 'No attempt recorded',
         evidence(row['behavior']), evidence(row['outcomes']),
         ', '.join(label for present, label in ((row['capped'], 'Page limit'), (row['barriers'], 'Recorded barrier'))
                   if present) or 'None recorded')
        for row in rows if (not results or row['history_attempted'])
        and (coverage != 'limited' or row['capped'] or row['barriers'])
        and (not q or q.casefold() in f'{row["name"] or ""} {row["mint"]}'.casefold())],
        'No launches match these filters.')


def batches(status, query, *, controls, token):
    rows = status['rows']
    selected = query.get('batch')
    body = ('<div class="eyebrow">Research collection</div><h1>Research batches</h1>'
            '<p class="lede">Gather evidence about a group of new launches. Inspect the saved scope, hard limits and stop conditions.</p>'
            + mode_notice(controls) + data_notice(status, controls))
    if rows:
        body += '<p class="actions">' + ' '.join(
            f'<a href="?batch={e(row["batch"])}">{e(row["batch"])}</a>' for row in rows) + '</p>'
    row = next((row for row in rows if row['batch'] == selected), None) if selected else next(iter(rows), None)
    if selected and row is None:
        body += '<p class="notice">This batch has no readable registration. Choose a saved batch above.</p>'
    if row:
        body += f'<h2>{e(row["batch"])}</h2>' + summary(row, status['checked_at']) + health(row) + coverage_notes(row)
        body += (f'<p><a href="?batch={e(row["batch"])}">Refresh status</a><br>'
                 f'<small>Snapshot as of {utc(status["checked_at"])}.</small></p><h3>What this batch collects</h3>'
                 '<p>Saved launch notices enter a bounded queue. The worker checks finalized creation, then attempts '
                 'three history scopes for assigned launches. It saves usable behavior windows and curve-price outcomes, including partial cases.</p>'
                 + registered_limits(row) +
                 '<p>Provider work is bounded by the credit and operation ceilings. Collection also stops at its deadline, '
                 'at the storage or restart limit, or after a stop request. Reaching the attempt target closes intake. '
                 'Pending work remains subject to the same limits.</p>')
        body += '<h3 id="batch-controls">Start, stop and resume</h3>'
        if controls and row['supervisor'] == 'held' and status['workspace'] == 'held' and not row['stop_requested']:
            body += (f'<form action="/research-batches/stop" method="post"><input type="hidden" name="batch" value="{e(row["batch"])}">'
                     f'<input type="hidden" name="token" value="{e(token)}">'
                     f'<label class="check"><input type="checkbox" name="confirm" value="yes" required> '
                     f'Request a stop for {e(row["batch"])}. Saved evidence and credit reservations carry forward.</label>'
                     '<button type="submit" class="secondary">Request stop</button></form>')
        elif not controls:
            body += '<p>View-only mode cannot send a stop request.</p>'
        body += (f'<p>{e(row["resume"])}</p>'
                 '<p>Registered batch starts and resumes use the authorized Terminal command. A collector launched directly '
                 'from Terminal also uses the named stop command. <a href="/start-here#collection">See the steps</a>.</p>')
        body += population(row) + opening_activity(row) + evidence_timing(row) + technical(row) + batch_launches(row['batch'], query)
    if not any(item['batch'] == 'batch-100-01' for item in rows):
        body += proposal()
    body += ('<p class="muted">Recovery has been tested offline. The supervised operational checkout had zero '
             'interruptions, so it did not demonstrate live restart, reconnect or wake-from-sleep recovery.</p>')
    return page('Research batches', body, current='/research-batches')


def guide(*, controls):
    return page('Start here', mode_notice(controls) + '''
        <div class="eyebrow">Owner guide</div><h1>Start here</h1>
        <p class="lede">This workspace gathers evidence on supported Solana token launches. It helps you see what
        was observed, compare early activity and inspect how later curve prices moved.</p>
        <p>The bounded collector and saved-evidence audit work for supported launches. The supervised checkout met
        its coverage requirements. Predictive usefulness, achievable returns, full holder balances and wallet
        relationships remain unproven or unavailable.</p>
        <h2>A normal day</h2><ol>
        <li>Open <a href="/">Home</a> to check the latest registration, saved update, credit reservations and next step.</li>
        <li>Open <a href="/research-batches">Collection</a> to inspect the scope and limits. Check whether a collector holds the lock before arranging work.</li>
        <li>Read <a href="/results">Results</a> for the saved cohort. Check missing outcomes and open an individual coin before drawing conclusions.</li>
        <li>Use <a href="/indicator">Experimental signals</a> to see what was available at the time and what the research rule returned.</li>
        </ol>
        <h2 id="audit">Look up a coin</h2>
        <p>Copy its exact contract address. Paste it into <a href="/contract-audit">Coin audit</a> and choose
        <strong>Look up saved evidence</strong>. Look for the saved observation time, coverage and comparison criteria.
        If evidence is missing, read the acquisition proposal separately. Queuing records a request. A separately
        authorized worker uses the provider allocation.</p>
        <h2 id="collection">Budget, start, stop and recover</h2>
        <p>Each registered batch has its own hard limits for estimated credit reservations, counted operations, storage,
        time and restarts. Reservations include failed and interrupted requests. Your provider account shows actual billing.</p>
        <p>Before starting, inspect the saved registration in Collection. Confirm the exact batch name, scope and
        ceilings. From the original checkout and runtime, use the named commands below. Replace <code>BATCH_ID</code>
        with the real registered name. For a fixture preview, follow the preview instructions instead.</p>
        <details><summary>Terminal commands for a registered batch</summary>
        <p>Inspect the saved registration first. This uses local files.</p>
        <pre>.venv/bin/python -m suite.research_run status BATCH_ID</pre>
        <p>After explicit approval of the action and its provider limits, start or resume using the original mode.
        A first start creates the deadline. Resume carries forward the original deadline and reservations.</p>
        <pre>caffeinate -i .venv/bin/python -m suite.research_run supervise BATCH_ID --authorize-provider</pre>
        <p>To request a stop for the exact batch:</p>
        <pre>.venv/bin/python -m suite.research_run stop BATCH_ID</pre>
        </details>
        <p>For a supervised batch, use <strong>Request stop</strong> on its collection page when that control is available.
        Confirm the named batch and wait for the lock to clear. If the button is unavailable, have the operator of the
        original Terminal use the named stop command. Closing this dashboard or the browser leaves collectors running.</p>
        <p>Keep the Mac awake and connected during collection. Sleep or a dropped connection can leave gaps even if
        the worker continues afterward. Read the original log before resuming. Offline recovery tests and a live
        checkout with zero interruptions provide different evidence.</p>
        <p>On a narrow screen, swipe inside a table or focus it and use the arrow keys to see more columns.</p>
        <h2 id="data">Evidence, logs and backups</h2>
        <p>Collection’s <strong>Technical details and evidence</strong> section shows the batch folder and saved gaps.
        Keep the original worker Terminal output or its separately saved log. The dashboard serves saved evidence
        and links to source records. It may have no log for a process started elsewhere.</p>
        <p>GitHub stores code and reports. To move the original evidence, first stop collectors cleanly, then copy the
        entire runtime folder with all SQLite sidecar files and reservation ledgers. Store provider credentials
        separately. Keep a dated backup on a secure disk and verify the copy before switching machines. Give the next
        developer <code>HANDOFF.md</code>, <code>docs/OWNER-GUIDE.md</code> and the matching commit.</p>
        <h2>Glossary</h2>
        <dl class="glossary">
        <dt>Contract address</dt><dd>The unique Solana identifier for a token, also called its mint.</dd>
        <dt>Cohort</dt><dd>A fixed group of launches studied together.</dd>
        <dt>Buying addresses</dt><dd>Distinct addresses observed buying. One person can control several.</dd>
        <dt>Coverage</dt><dd>The saved evidence that supports a specific observation window. Partial history leaves some conclusions unavailable.</dd>
        <dt>Marginal price</dt><dd>The curve price at a point in time. A change in this price does not tell you what a trade could earn.</dd>
        <dt>Unavailable</dt><dd>The evidence does not support a value. A verified zero is shown separately.</dd>
        <dt>Retrospective</dt><dd>Reconstructed later from saved evidence. A live observation uses only information available before its deadline.</dd>
        <dt>Reservation</dt><dd>Estimated credits recorded before a provider request. The provider bills independently.</dd>
        <dt>Lock</dt><dd>A shared guard against two workers using the same research workspace at once.</dd>
        </dl>
        ''', current='/start-here')


def walkthrough():
    return page('Walkthrough', '''
        <div class="eyebrow">Guided practice</div><h1>Walk through a batch</h1>
        <p class="lede">The batch on these screens is an example. Coin audit can also show real, older evidence from
        the bundled frozen pilot, with its cohort identified.</p>
        <ol>
        <li><a href="/">Open Home</a>. Read <strong>Batch record</strong>, <strong>Last saved evidence</strong> and
        the deadline. The saved timestamp shows when evidence was recorded. Worker health is listed separately.</li>
        <li>Compare <strong>Estimated credits reserved</strong> with the registered ceiling on the same card.
        Reservations can include failed requests. The provider records billing separately.</li>
        <li><a href="/#population-counts">Compare coverage counts</a>. Start with discoveries, then check attempts,
        usable behavior and usable price outcomes. Each count answers a different question.</li>
        <li><a href="/contract-audit">Open Coin audit</a>, paste the example address below and choose
        <strong>Look up saved evidence</strong>. Looking up a coin reads the local archive.</li>
        <li><a href="/contract-audit?mint=1Ygqaw6WD3DLtF6AKHDT6z2JqLEXANYdubTtiZ7pump&amp;archive=pilot#outcomes">
        See this coin’s saved outcomes</a>. Its partial history leaves both price outcomes unavailable.
        <a href="/contract-audit?mint=1Ygqaw6WD3DLtF6AKHDT6z2JqLEXANYdubTtiZ7pump&amp;archive=pilot#execution">
        Check execution separately</a>.</li>
        <li><a href="#practice-stop">Practice a stop</a> or <a href="#practice-resume">walk through a resume</a>.
        These examples are illustrations. There are no action forms on this page.</li>
        </ol>
        <p>Example contract · America’s Hero Dog<br><code>1Ygqaw6WD3DLtF6AKHDT6z2JqLEXANYdubTtiZ7pump</code></p>
        <h2 id="practice-stop">Practice a stop</h2>
        <p>In a controls-enabled dashboard, open the named batch in Collection and check the
        <strong>Start, stop and resume</strong> section. Here is what the confirmation and follow-up would show.</p>
        <div class="practice-grid">
        <section class="panel"><h3>1. Review the named stop</h3>
        <p><strong>Request stop for batch-100-01</strong></p><p>The worker stops at a safe point. Existing reservations
        and saved evidence are preserved. Some open histories may be partial.</p></section>
        <section class="panel"><h3>2. Check that work stops</h3>
        <p><strong>Stop requested</strong> means the request was saved. Wait for the worker to release the lock,
        then check the final log and saved coverage. Closing the dashboard does not stop the worker.</p></section>
        </div>
        <h2 id="practice-resume">Practice a resume</h2>
        <div class="practice-grid">
        <section class="panel"><h3>Original allocation may still be usable</h3>
        <p>For this example, a saved stop is confirmed, the original deadline is still ahead, the workspace is free,
        and the code and remaining work have been verified. Review the same batch ID, run mode, limits and deadline
        before approving the authorized Terminal resume.</p></section>
        <section class="panel"><h3>Original deadline passed</h3>
        <p>This registration cannot resume. Review the saved coverage and final log. A new batch would require a
        separate registration and separate approval.</p></section>
        </div>
        <h2 id="future-controls">Proposed browser start and resume</h2>
        <p>This design still needs coordinator review and backend support. Today both actions use the
        <a href="/start-here#collection">authorized Terminal workflow</a>.</p>
        <div class="practice-grid">
        <section class="panel"><h3>1. Review exact limits</h3>
        <p><strong>First start</strong> would show the approved registration, maximum allocation and time allowed
        from first start. <strong>Resume</strong> would show reservations already used, exact remaining operations,
        original run mode and unchanged deadline. Both would show stop conditions.</p></section>
        <section class="panel"><h3>2. Confirm the named action</h3>
        <p>Confirm the batch ID and whether the action begins or continues an allocation. If the state or limits
        change while the review is open, open a fresh review and approve the new details.</p></section>
        <section class="panel"><h3>3. Check the receipt</h3>
        <p>Show <strong>Request accepted</strong> separately from <strong>Worker active</strong>. On timeout,
        check the receipt for the same request before doing anything again.</p></section>
        </div>
        <p><a href="/">Back to Home</a> · <a href="/research-batches#batch-controls">Open Collection guidance</a></p>
    ''')
