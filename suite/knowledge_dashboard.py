"""Contract audit inside the existing dashboard."""
from contextlib import closing
import json

from . import audit_jobs, knowledge
from .decode import valid


def data(mint):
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
        payload['acquisition'] = acquisition
    return payload


def mapping(value):
    return value if isinstance(value, dict) else {}


def observed_features(decision):
    current = decision.get('features')
    return current if isinstance(current, dict) else mapping(decision.get('version')).get('features')


def acquisition_view(payload, token):
    from .dashboard import e
    job = payload.get('acquisition')
    mint = payload['mint']
    if job:
        state = job['state'] if job.get('stage') != 'publish' else 'running'
        allocation = job.get('allocation', {})
        usage = job.get('usage', {})
        costs = (f'<p>Reserved {e(usage.get("estimated_credits"))} of {e(allocation.get("credits"))} estimated credits '
                 f'and {e(usage.get("operations"))} of {e(allocation.get("operations"))} provider requests.</p>')
        return ('<h2>Evidence acquisition</h2>'
                f'<p role="status">Job {e(state)} · stage {e(job.get("stage"))}.</p>'
                f'<p>{e(job.get("reason") or job.get("halt"))}</p>'
                + costs + ('<p>Stop requested.</p>' if job.get('stop_requested') else '')
                + (f'<p><a href="/contract-audit?mint={e(mint)}">Refresh status</a></p>'
                   if state in ('queued', 'running') else ''))
    if token is None:
        return ''
    if audit_jobs.sufficient(payload.get('records', [])):
        return '<p>This audit uses cached behavioral evidence.</p>'
    return ('<h2>Request missing evidence</h2>'
            '<p>Queue a bounded historical audit for the supported Pump SOL market. '
            'A separately started worker processes the job. Opening this page uses local evidence.</p>'
            '<form action="/contract-audit/queue" method="post">'
            f'<input type="hidden" name="mint" value="{e(mint)}">'
            f'<input type="hidden" name="token" value="{e(token)}">'
            '<label><input type="checkbox" name="confirm" value="yes" required> '
            f'Authorize up to {audit_jobs.CREDITS} estimated credits, {audit_jobs.OPERATIONS} provider requests '
            f'and {audit_jobs.STORAGE_BYTES / 1_000_000:g} MB of audit database storage for this contract.</label> '
            '<button type="submit">Queue evidence audit</button></form>')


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
    from .dashboard import e, table, utc
    record = row['payload']
    body = (f'<h3>{e(row["age"])} seconds · {e(row["mode"])}</h3>'
            f'<p>{e(row["cohort"])} · {e(row["version"])}</p>')
    if row['kind'] == 'features':
        frames = [f for f in record.get('retrospective_frames', []) if f['end_age'] <= row['age']]
        if frames:
            body += table(['Window','Buying addresses','Selling addresses','Buy lamports','Sell lamports','Coverage'], [
                (f'{e(f["start_age"])}–{e(f["end_age"])} s',e(f['buy']['addresses']),e(f['sell']['addresses']),
                 e(f['buy']['curve_lamports']),e(f['sell']['curve_lamports']),e(f['coverage'])) for f in frames])
        elif 'status' in record:
            body += (f'<p>Reconstructed window coverage {e(record["status"])}. '
                     f'Indexed at {utc(record.get("recorded_at"))}.</p>')
            if record.get('reason'):
                body += f'<p>{e(record["reason"])}</p>'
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


def view(payload, *, queue_token=None):
    from .dashboard import e, iso_age, page, table, utc
    mint = payload['mint']
    body = ('<h1>Contract audit</h1><p>Look up a token by its exact contract address. '
            'The lookup uses evidence already saved in the local research index.</p>'
            '<form action="/contract-audit" method="get"><label for="mint">Contract address</label> '
            f'<input id="mint" name="mint" value="{e(mint)}" maxlength="64" required> '
            '<button type="submit">Audit contract</button></form>')
    if payload.get('error'):
        body += f'<p role="status">{e(payload["error"])}</p>'
    elif not mint:
        if payload.get('index_missing'):
            body += '<p>The local evidence index has not been built. You can still queue an audit for a contract address.</p>'
        body += '<p>One-off contract audits are tracked separately from research enrollment.</p>'
        body += table(['Cohort','Known contracts','Enrolled','With saved decisions','Recorded gaps'], [
            (e(row['cohort']),e(row['known_contracts']),e(row['enrolled']),e(row['with_recorded_decisions']),
             e(row['gap_evidence_records'])) for row in payload['population']])
    else:
        body += f'<h2><code>{e(mint)}</code></h2>'
        if not payload['found']:
            body += '<p>This address has no indexed local evidence. Launch type, behavior and comparable outcomes are unavailable.</p>'
        else:
            body += evidence_view(payload)
        body += acquisition_view(payload, queue_token)
        body += f'<p><a href="/api/contract-audit?mint={e(mint)}">Source records, evidence references and comparison membership (JSON)</a></p>'
    body += '<p><a href="/">Launch Watch</a> · <a href="/research">Research archive</a> · <a href="/reference/pump10">PUMP10 investigation</a></p>'
    return page('Contract audit',body)


def evidence_view(payload):
    from .dashboard import e, iso_age, table, utc
    identities = [row for row in payload['records'] if row['kind'] == 'identity']
    body = table(['Cohort','Name','Launch age now','Finalized creation time','Curve address','Market','Scope evidence'], [
        (e(row['cohort']),e(p.get('name')),iso_age(born) if isinstance(born, (int, float)) else '—',
         utc(born),e(p.get('curve', verified.get('curve'))),e(p.get('variant',verified.get('variant'))),
         e(p.get('coverage', p.get('opening_reference', 'See evidence below'))))
        for row in identities for p in [row['payload']] for verified in [mapping(p.get('verified'))]
        for born in [p.get('chain_time', verified.get('chain_time'))]], 'Finalized launch identity is unavailable.')
    body += ('<p>Behavioral research covers supported Pump SOL bonding curves. Buying and selling '
             'addresses represent observed participants. Complete holder distributions, wallet relationships '
             'and social context are unavailable in this audit.</p>')
    coverage = [r for r in payload['records'] if r['kind'] in ('coverage','launch_status')]
    if coverage:
        body += table(['Cohort','Checkpoint age','Coverage','Reason'], [
            (e(row['cohort']),e(row['age'] if row['age'] >= 0 else None),
             e(p.get('coverage',p.get('input_coverage',p.get('state')))),
             e(p.get('reason',p.get('reasons')))) for row in coverage for p in [row['payload']]])
    body += ('<p>Finalized historical reconstruction and recorded collector observations are shown separately. '
             'Marginal price outcomes measure changes in curve state.</p>')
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
    body += ''.join(map(behavior_view, behavior)) if behavior else '<p>No checkpoint behavior is available for this contract.</p>'
    outcomes = [row for row in payload['records'] if row['kind']=='outcome']
    if outcomes:
        body += '<h2>Verified curve price outcomes</h2>'
        body += table(['Cohort','Decision age','Horizon','Marginal change (bps)','Price state','Coverage reason'], [
            (e(row['cohort']),e(row['age']),e(row['horizon']),e(price.get('price_change_bps',price.get('change_bps'))),
             e(price.get('state_status',price.get('status'))),e(price.get('reason')))
            for row in outcomes for p in [row['payload']] for price in [mapping(p.get('price')) or p]])
        body += ('<h2>Hypothetical execution</h2><p>The recorded 0.05 SOL model uses a five-second delay '
                 'on each leg and requires historical curve fees, trade permissions and reserves. '
                 'Missing model inputs leave execution unavailable.</p>')
        body += table(['Cohort','Decision age','Horizon','Execution status','Reason','Modeled net return'], [
            (e(row['cohort']),e(row['age']),e(row['horizon']),
             e(p.get('executable_exit',execution.get('status'))),e(execution.get('reason')),
             f'{execution["net_return"]:.2%}' if execution.get('status')=='modeled' and
             isinstance(execution.get('net_return'),(int,float)) else '—')
            for row in outcomes for p in [row['payload']] for execution in [mapping(p.get('execution'))]])
    else:
        body += '<p>No verified outcome attempts are indexed for this address.</p>'
    return body + comparisons_view(payload)


def comparisons_view(payload):
    from .dashboard import e, table

    def stats(row):
        return (f'{row["observed"]} / {row["total"]}',e(row['missing']),f'{row["up"]} / {row["flat"]} / {row["down"]}',
                e(row['median_bps']),e(row['range_bps']))

    headers = ['Group','With outcomes / total','Missing','Up / flat / down','Median (bps)','Range (bps)']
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
    if observed:
        body += ('<h2>Recorded decision comparables</h2><p>Earlier on-time decisions with the same windows and rule version form '
                 'the baseline. Similar contracts share the same classification. Only outcomes recorded by the target cutoff count.</p>')
        body += table(['Decision age','Horizon','Signal',*headers], [
            (e(item['age']),e(item['horizon']),e(item['signal']),e(group),*stats(item[group]))
            for item in observed for group in ('similar','baseline')])
    retrospective = payload.get('retrospective_comparisons', [])
    if retrospective:
        body += ('<h2>Finalized research comparables</h2><p>Earlier research launches use the same age-60 windows '
                 'and fixed participation and persistence patterns. The baseline includes classifiable launches '
                 'whose outcome horizon elapsed before this checkpoint. One-off audit jobs are excluded from '
                 'the baseline. These comparisons use retrospective evidence.</p>')
        body += table(['Decision age','Horizon','Target pattern profile',*headers], [
            (e(item['age']),e(item['horizon']),e(item['profile']),e(group),*stats(item[group]))
            for item in retrospective for group in ('similar','baseline')])
    if comparison or observed or retrospective:
        body += ('<p>Missing outcomes are counted separately. A small group or incomplete coverage limits what '
                 'the observed distribution can tell us about a new contract.</p>')
    else:
        body += '<p>There is no same-window historical comparison for this contract in the current index.</p>'
    return body
