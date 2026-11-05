"""Contract audit inside the existing dashboard."""
from contextlib import closing
import json
import sqlite3
from urllib.parse import urlencode

from . import audit_jobs, knowledge
from .decode import valid
from .store import ROOT


def data(mint, *, bundled_pilot=False):
    mint = mint.strip()
    if mint and not valid(mint, 32):
        return dict(mint=mint, error='Enter a valid Solana contract address.')
    acquisition = audit_jobs.status(mint) if mint else None
    if knowledge.DB.is_file():
        with closing(knowledge.connect(knowledge.DB, readonly=True)) as db:
            payload = knowledge.contract(db, mint) if mint else dict(mint='', population=knowledge.population(db))
    else:
        payload = dict(mint=mint, found=False, population=[], index_missing=True)
    if mint:
        if not payload['found'] and (bundled_pilot or payload.get('index_missing')):
            from .operator_results import archive
            try:
                pilot = archive()[0]['tokens']
            except (OSError, ValueError, KeyError):
                pilot = []
            if any(row['mint'] == mint for row in pilot):
                with closing(sqlite3.connect(':memory:')) as db:
                    db.row_factory = sqlite3.Row
                    db.executescript(knowledge.SCHEMA)
                    knowledge.archived_pilot(db, ROOT / 'docs/research')
                    payload = knowledge.contract(db, mint) | {
                        'bundled_pilot':True, 'exported_at':archive()[2].get('as_of')}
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


def acquisition_view(payload, token, controls):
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
        return ('<h2>Provider evidence request</h2>'
                f'<p role="status"><strong>{e(state)}.</strong> This is the saved job state. '
                'The browser does not verify whether its separate worker is active.</p>'
                + ('<p>The separate worker needs authorization for this exact address. Refresh to check for saved results.</p>'
                   if job['state'] == 'queued' else '')
                + (f'<p class="notice"><strong>{e(event)}</strong> {e(impact)} {e(action)}</p>' if reason else '')
                + costs + ('<p>Stop requested.</p>' if job.get('stop_requested') else '')
                + f'<details><summary>Technical job status</summary><p>Stage {e(stage)}. Reason {e(reason)}. '
                  f'Next saved check {utc(job.get("due") or None)}.</p></details>'
                + (f'<p><a href="/contract-audit?mint={e(mint)}">Refresh status</a></p>'
                   if stage != 'done' else ''))
    if audit_jobs.sufficient(payload.get('records', [])):
        return '<p>This audit uses saved evidence. Some outcomes may still be unavailable.</p>'
    body = ('<h2>Request missing evidence</h2><p>The available evidence is insufficient for a full audit. '
            'The separate acquisition can check finalized creation and attempt bounded history for the supported Pump SOL market. '
            'It may return partial evidence.</p>'
            f'<div class="panel"><strong>New allocation for <code>{e(mint)}</code></strong><p>'
            f'Up to {audit_jobs.CREDITS} estimated credits, {audit_jobs.OPERATIONS} provider operations and '
            f'{audit_jobs.STORAGE_BYTES / 1_000_000:g} MB of audit database storage. No job is registered for this address. '
            'The worker runs for up to six minutes per invocation and stops on its time or budget limits, a stop request, '
            'or when no work remains. Queuing saves the request. Running the separately authorized worker uses the allocation.</p></div>')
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


def view(payload, *, queue_token=None, controls=True, batch=''):
    from .dashboard import e, page, table
    mint = payload['mint']
    body = ('<div class="eyebrow">Saved evidence lookup</div><h1>Coin audit</h1><p class="lede">Inspect a specific '
            'contract and compare its available evidence with historical cases. A lookup uses local saved data.</p>'
            '<form action="/contract-audit" method="get"><label for="mint">Solana contract address'
            f'<input id="mint" name="mint" value="{e(mint)}" maxlength="64" '
            'spellcheck="false" autocomplete="off" autocapitalize="off" required></label>'
            '<button type="submit">Look up saved evidence</button></form>')
    if payload.get('error'):
        body += f'<p role="status">{e(payload["error"])}</p>'
    elif not mint:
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
            body += '<p>This address has no indexed local evidence. Launch type, behavior and comparable outcomes are unavailable.</p>'
        else:
            if payload.get('bundled_pilot'):
                body += '<p>This audit uses the frozen pilot exports bundled with the repository.</p>'
            body += evidence_view(payload)
        body += acquisition_view(payload, queue_token, controls)
        archive_query = '&amp;archive=pilot' if payload.get('bundled_pilot') else ''
        body += f'<p><a href="/api/contract-audit?mint={e(mint)}{archive_query}">Source records, evidence references and comparison membership (JSON)</a></p>'
    body += '<p><a href="/results">Research results</a> · <a href="/reference/pump10">PUMP10 investigation</a></p>'
    return page('Coin audit',body,current='/contract-audit')


def evidence_view(payload):
    from .dashboard import e, iso_age, table, utc
    from .operator_results import change
    identities = [row for row in payload['records'] if row['kind'] == 'identity']
    body = table(['Cohort','Name','Launch age now','Finalized creation time','Curve address','Market','Scope evidence'], [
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
