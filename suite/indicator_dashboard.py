"""Indicator view rendered by the existing research dashboard."""
from contextlib import closing
import json

from .indicator_service import RUN_ID, registration, summary
from .indicator_store import DB_LIMIT, RAW_LIMIT, ROOT, STREAM_BYTES, Registry
from .store import ROOT as REPO


def data():
    pointer = ROOT/'current.json'
    demo = ROOT/'offline-demo.json'
    if not demo.is_file():
        demo = REPO/'docs/research/indicator-offline-demonstration.json'
    try:
        registered = registration()
    except FileNotFoundError:
        # A portable archive can be viewed without the original reconstruction input.
        registered = None
    result = dict(registration=registered,live=None,offline=json.loads(demo.read_text()) if demo.is_file() else None)
    if pointer.is_file():
        run_id = json.loads(pointer.read_text()).get('run_id','')
        if RUN_ID.fullmatch(run_id):
            directory = ROOT/run_id
            if (directory/'indicator.sqlite').is_file():
                with closing(Registry(directory/'indicator.sqlite',readonly=True)) as reg:
                    result['live'] = summary(reg,directory)|{'run_id':run_id}
    return result


def view(payload, *, controls=True):
    from .dashboard import e,page,table,utc
    from .indicator_controls import CONTROLS
    from .operator_status import lock_state
    from .store import STATE
    control = CONTROLS.status()
    live = payload['live']
    registration = payload['registration']
    active = bool(live and live['state']=='running')
    starting = control['starting'] and not active
    enrolled = live['enrolled'] if live else 0
    target = ((live or {}).get('registration') or registration or {}).get('target')
    quota = live['quota'] if live else {}
    verified_prices = sum(
        outcome is not None and outcome['price']['status'].startswith('verified')
        for decision in (live['decisions'] if live else [])
        for outcome in decision['outcomes'].values())
    interrupted = bool(live and live['state']=='interrupted')
    status = ('Collecting or checking outcomes' if active else 'Starting' if starting else
              'Needs attention · Last heartbeat expired' if interrupted else 'Stopped' if live else 'Idle')
    body = ('<div class="indicator-home"><div class="eyebrow">Prospective research</div>'
            '<h1>Experimental signals</h1><p class="lede">Review research rules and their evaluation. '
            'The experimental rule has no established predictive usefulness or achievable return.</p>'
            f'<section class="run-card" aria-labelledby="run-title"><h2 id="run-title">Indicator experiment</h2>'
            f'<p class="run-status">{e(status)}</p>')
    if live:
        body += (f'<p>Saved run <code>{e(live["run_id"])}</code>. Last heartbeat {utc(live["heartbeat"])}. '
                 f'Deadline {utc(live["deadline"])}.</p>')
    if interrupted:
        body += ('<p class="notice">The collector stopped reporting. Decisions or outcomes around the interruption '
                 'may be missing. Review the original run record before starting a new allocation.</p>')
    if registration:
        body += (f'<p>A new experiment uses up to <strong>{registration["credits"]:,} estimated credits</strong>, '
                 f'<strong>{registration["operations"]:,} operations</strong> and '
                 f'<strong>{registration["elapsed_seconds"]//60} minutes</strong> for up to '
                 f'{registration["target"]} qualifying launches. The collector stops at its registered limits or after a stop request. '
                 'A new experiment creates a separate allocation. Previous reservations stay with the saved run.</p>')
        body += (f'<p>Current experiment storage caps are {DB_LIMIT // 1_000_000} MB for its database and '
                 f'{RAW_LIMIT // 1_000_000} MB for its raw journal. '
                 f'The stream traffic cap is {STREAM_BYTES // 1_000_000} MB.</p>')
    if control['notice']:
        body += f'<p role="status">{e(control["notice"])}</p>'
    token = f'<input type="hidden" name="token" value="{e(control["token"])}">'
    if not controls:
        body += '<p>View only. Experiment controls are disabled on this dashboard.</p>'
    elif active or starting:
        body += (f'<form method="post" action="/indicator/stop">{token}'
                 '<button type="submit">Stop run</button></form>')
    elif lock_state(STATE / 'collector.lock') != 'free':
        body += '<p>A free collector lock could not be confirmed. Review collection status before starting a run.</p>'
    elif registration and not interrupted:
        body += (f'<form method="post" action="/indicator/start">{token}'
                 '<label class="run-confirm"><input type="checkbox" name="confirm" value="yes" required>'
                 ' I approve the limits shown above for one new indicator experiment. Its run ID is assigned at start.</label>'
                 '<button type="submit">Start indicator experiment</button></form>')
    elif not registration:
        body += '<p>The local registration inputs are missing. Ask the coordinator to restore the original runtime evidence before starting an experiment.</p>'
    body += ('</section><section aria-labelledby="progress-title"><h2 id="progress-title">Run progress</h2>'
             '<div class="indicator-metrics">'
             f'<div><span>Launches enrolled</span><strong>{enrolled} / {e(target) if target else "Unavailable"}</strong></div>'
             f'<div><span>Verified price outcomes</span><strong>{verified_prices}</strong></div>'
             f'<div><span>Estimated credits reserved</span><strong>{quota.get("reserved_credits",0):,}</strong></div>'
             '</div></section>')
    if not live:
        body += '<p>No live run results yet. The examples below use saved research data.</p>'
    else:
        body += '<h2>Latest observations</h2>'
        labels = {'paper_entry_candidate':'Paper candidate','insufficient_data':'Insufficient data',
                  'watch':'Watch','avoid':'Avoid'}
        names = {r['mint']:r['name'] or r['mint'] for r in live['launches']}
        body += table(['Token','Time after launch','Result','Why'], [
            (e(names.get(r['mint'],r['mint'])),f'{e(r["age"])} seconds',e(labels.get(r['signal'],'Pending')),
             e(', '.join(r.get('reasons',[])))) for r in live['decisions']],
             empty='Waiting for the first decision.')
        body += ('<details><summary>Technical run details and outcome comparisons</summary>'
                 f'<p>Run {e(live["run_id"])}. Last update {utc(live["heartbeat"])}. '
                 f'Stop reason {e(live["reason"])}.</p><p>Provider operations '
                 f'{quota["operations"]:,} / {quota["operation_cap"]:,}. '
                 f'Estimated credits consumed {quota["estimated_consumption"]:,}. '
                 'Actual provider billing is separate.</p>')
        body += table(['Discovery disposition','Count'],[(e(r['disposition']),e(r['n'])) for r in live['discovery_counts']])
        body += table(['Mint','Name','Registry state','Reason','Discovery receipt','Creation verified'],[
            (e(r['mint']),e(r['name']),e(r['state']),e(r['reason']),utc(r['receipt']),utc(r['verified_at']))
            for r in live['launches']])
        body += table(['Channel','Outage start','End','Reason'],[
            (e(r['channel']),utc(r['start']),utc(r['end']),e(r['reason'])) for r in live['outages']])
        body += table(['Mint','Generation','Subscribe sent','Acknowledged','End','Reason'],[
            (e(r['mint']),e(r['connection']),utc(r['sent']),utc(r['ack']),utc(r['ended']),e(r['reason']))
            for r in live['subscriptions']])
        body += table(['Checkpoint','Paper candidates','Enrolled'],[
            (e(age),e(r['count']),e(r['denominator'])) for age,r in live['alerts'].items()])
        body += '<h2>Prospective decisions</h2>'+table(
            ['Mint','Age','Availability','Signal','Reasons','Finalized input audit','Price +60 / +180','Paper +60 / +180'],[
            (e(r['mint']),e(r['age']),e(r['availability']),e(r['signal']),e(', '.join(r.get('reasons',[]))),
             e((r.get('reference_audit') or {}).get('input_coverage')),
             e(' / '.join((x or {}).get('price',{}).get('status','pending') for x in r['outcomes'].values())),
             e(' / '.join((x or {}).get('execution',{}).get('status','pending') for x in r['outcomes'].values())))
            for r in live['decisions']])
        body += '<h2>Candidate and baseline outcomes</h2>'+table(
            ['Age','Horizon','Group','Launches','Up / equal / down','Median price (bps)','Price missing','Paper returns','Median paper net'],[
            (e(r['age']),e(r['horizon']),e(r['group']),e(r['count']),
             e(' / '.join(str(r['directions'].get(key,0)) for key in ('up','equal','down'))),
             e(r['price_bps'].get('median')),e(sum(r['price_missing'].values())),
             e(r['shadow_return']['n']),e(r['shadow_return'].get('median')))
            for r in live['candidate_table']])
        body += '</details>'
    demo = payload['offline']
    if demo:
        body += ('<details><summary>Examples from saved research</summary><p>The archive contains six checkpoints across three launches. '
                 'The v1 assessment did not exist at those deadlines. Finalized behavior is shown separately.</p>')
        body += table(['Mint','Name','Age','Availability audit','Reason','Finalized replay only'],[
            (e(r['mint']),e(r['name']),e(r['age']),e(r['signal']),e(', '.join(r['reasons'])),
             e(r['retrospective']['signal'])) for r in demo['historical_decisions']])
        body += table(['Synthetic fixture','Rule output'],[
            (e(r['label']),e(r['signal'])) for r in demo['hypothetical_test_fixtures']])
        body += '</details>'
    body += ('<details><summary>Research background and open questions</summary><p>The frozen pilot contains 100 exploratory launches and five partial cases. '
             'At the original age-120 checkpoint, 78 and 74 launches have verified reconstructed prices at the two horizons. '
             'The expanded persistent-flow group had four gains, four unchanged prices and three declines. '
             'The earlier delivery validation and three-launch experiment remain inconclusive.</p>')
    if demo:
        body += table(['Partial pilot launch','Preserved coverage status'],[
            (e(r.get('name') or r['mint']),e(r.get('reason') or 'partial')) for r in demo['frozen_partial_cases']])
    body += table(['Future input','Required evidence'],[
        ('Holder distribution','Timed full account snapshots plus transfers, minting, burns and pool exclusions'),
        ('Related wallets and repeated behavior','Bounded funding lineage and cross-launch address history with explicit uncertainty'),
        ('Creator history','Verified creation identity, earlier launches, fee recipients and realized balance evidence'),
        ('Social context','Timestamped exact-contract posts and verified source relationships'),
        ('Post-migration execution','Verified pool identity, ordered swap/vault history and historical fees and permissions')])
    body += ('</details><p><a href="/api/indicator">Download data as JSON</a> · '
             '<a href="/reference/pump10">PUMP10 case study</a></p></div>')
    return page('Experimental signals',body + '<p><a href="/indicator">Refresh saved status</a> · '
                '<a href="/provisional">Connection history</a></p>', current='/indicator')
