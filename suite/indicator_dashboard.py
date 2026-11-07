"""Indicator view rendered by the existing research dashboard."""
from contextlib import closing
import json

from .indicator_service import RUN_ID, registration, summary
from .indicator_store import DB_LIMIT, RAW_LIMIT, ROOT, STREAM_BYTES, Registry
from .store import ROOT as REPO

FALSIFICATION_CLOSURE = {
    'status': 'permanently_closed',
    'gate_decision': 'NO-GO',
    'gates_closed': ['Gate 3', 'Gate 4'],
    'live_start_controls_disabled': True,
    'credits_saved_batch_100_04': 50_300,
    'total_launches_audited': 203,
    'outcome_verified_launches': 190,
    'realistic_friction_hurdle_bps': 688.0,
    'bl04_findings': {
        'model_version': 'cross-track-execution-friction/0.1.0',
        'rule_evaluated': 'indicator-v1.0.0 paper_entry_candidate (persistent positive net flow in both 0-30s and 30-60s windows)',
        'track_2_persistent_flow_count': 16,
        'track_2_net_win_rate_pct': 0.0,
        'median_net_return_60_60_bps': -1753.14,
        'median_net_return_60_180_bps': -6285.99,
        'explanation': (
            'In Track 2 (N = 87 recovered active launches), indicator-v1.0.0 paper_entry_candidate (N = 16) '
            'achieved a 0.00% net win rate at 0.05 SOL Realistic due to the ~688 bps round-trip friction hurdle '
            '(246 bps curve fees + ~29 bps impact + ~413 bps priority/Jito tips) and co-occurring sniper/creator dumping.'
        ),
    },
    'bl05_findings': {
        'model_version': 'bl-05-microstructure-diagnostic/1.0.0',
        'filter_thresholds': 'non_creator_buyers >= 80, top_buyer_fraction <= 0.15, buy_volume_sol >= 30.0 SOL',
        'loss_rate_30_60_pct': 91.67,
        'loss_rate_30_180_pct': 100.0,
        'loss_rate_60_60_pct': 94.74,
        'loss_rate_60_180_pct': 100.0,
        'loss_rate_range': '91.7%–100%',
        'graduation_paradox': '100% of graduated tokens (4/4) completed the curve in slot 0 (age 0s); 30s/60s curve tokens are adverse-selection remnants.',
        'latency_flip_rate_pct': 66.7,
    },
    'bl06_findings': {
        'model_version': 'pumpswap-amm-v1.0',
        'graduated_pools_evaluated': 4,
        'early_checkpoint_loss_rate_pct': 100.0,
        'explanation': (
            'Post-graduation PumpSwap AMM 0.05 SOL simulations suffered 100.0% loss rates across available pools '
            'at 15s->45s (4/4), 30s->50s (4/4), and 30s->60s (3/3) due to slot-0 accumulator distribution.'
        ),
    },
    'summary': (
        'Gate 3 / Gate 4 Empirical Falsification & Program Closure (STRICT NO-GO): '
        'Offline audits BL-04, BL-05, and BL-06 across N = 190 outcome-verified launches and 4 graduated AMM pools '
        'conclusively falsified positive-EV 30s/60s entry hypotheses. indicator-v1.0.0 paper_entry_candidate achieved '
        'a 0.00% net win rate in Track 2, high-breadth/high-volume filters suffered a 91.7%–100% loss rate, '
        'and live indicator experiments are permanently closed with UI start controls disabled by default.'
    ),
}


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
    result = dict(
        registration=registered,
        live=None,
        offline=json.loads(demo.read_text()) if demo.is_file() else None,
        falsification_closure=FALSIFICATION_CLOSURE,
    )
    if pointer.is_file():
        run_id = json.loads(pointer.read_text()).get('run_id','')
        if RUN_ID.fullmatch(run_id):
            directory = ROOT/run_id
            if (directory/'indicator.sqlite').is_file():
                with closing(Registry(directory/'indicator.sqlite',readonly=True)) as reg:
                    result['live'] = summary(reg,directory)|{'run_id':run_id}
    return result


def falsification_banner_view(closure):
    from .dashboard import e, table
    c = closure or FALSIFICATION_CLOSURE
    body = (
        '<section class="panel" id="gate-falsification-closure-banner" role="region" '
        'aria-labelledby="closure-banner-title">'
        '<div class="eyebrow">Gate 3 / Gate 4 Governance Decision · STRICT NO-GO</div>'
        '<h2 id="closure-banner-title">Gate 3 / Gate 4 Empirical Falsification &amp; Program Closure Banner</h2>'
        f'<p class="notice"><strong>PERMANENTLY CLOSED AT GATE 3 NO-GO DECISION (Zero Credits Authorized):</strong> '
        f'{e(c["summary"])}</p>'
    )
    rows = [
        (
            '<strong>BL-04 · Execution Friction &amp; <code>indicator-v1.0.0</code> Falsification</strong>',
            '<code>0.00%</code> Net Win Rate in Track 2 (<code>0 / 16</code>)',
            (
                'Realistic <code>0.05 SOL</code> execution imposes a <strong>~688 bps (6.88%)</strong> round-trip hurdle '
                '(246 bps curve fees + ~29 bps impact + ~413 bps priority/Jito tips). In Track 2 (<code>N = 87</code>), '
                '<code>indicator-v1.0.0</code> <code>paper_entry_candidate</code> (<code>N = 16</code> persistent-flow launches) '
                'had a <strong>0.00% net win rate</strong> with median net returns of <strong>-1,753.14 bps (-17.53%)</strong> '
                'at <code>60+60s</code> and <strong>-6,285.99 bps (-62.86%)</strong> at <code>60+180s</code>.'
            ),
        ),
        (
            '<strong>BL-05 · High-Breadth / High-Volume Filter Falsification &amp; Slot-0 Graduation Paradox</strong>',
            '<code>91.7%–100%</code> Loss Rate (<code>91.67%</code> to <code>100.0%</code>)',
            (
                '100% of graduated tokens (<code>4 / 4</code>) completed the bonding curve at <strong>slot 0 (age 0s)</strong>; '
                'tokens lingering on the curve at 30s/60s are adverse-selection remnants. Filtering Track 2 for high breadth '
                'and volume (<code>non_creator_buyers &gt;= 80</code>, <code>top_buyer_fraction &lt;= 0.15</code>, '
                '<code>buy_volume_sol &gt;= 30.0 SOL</code>) produced a <strong>91.67% loss rate (11/12) at 30+60s</strong> '
                '(<strong>100.0% at 30+180s</strong>) and a <strong>94.74% loss rate (18/19) at 60+60s</strong> '
                '(<strong>100.0% at 60+180s</strong>).'
            ),
        ),
        (
            '<strong>BL-06 · Post-Graduation PumpSwap AMM Net-Return Check &amp; Closure</strong>',
            '<code>100.0%</code> Early AMM Loss Rate · Program Closed',
            (
                'Post-graduation PumpSwap AMM <code>0.05 SOL</code> simulations across all 4 graduated pools suffered '
                '<strong>100.0% loss rates</strong> at <code>15s -&gt; 45s</code> (4/4), <code>30s -&gt; 50s</code> (4/4), '
                'and <code>30s -&gt; 60s</code> (3/3) due to immediate distribution from slot-0 curve accumulators. '
                'Live indicator experiments and the 50,300-credit <code>batch-100-04</code> allocation are permanently closed.'
            ),
        ),
    ]
    body += table(['Workstream & Model', 'Key Empirical Outcome', 'Falsification Evidence & Closure Rationale'], rows)
    body += '</section>'
    return body


def view(payload, *, controls=True, allow_live_start=False):
    from .dashboard import e,page,table,utc
    from .indicator_controls import CONTROLS
    from .operator_status import lock_state
    from .store import STATE
    control = CONTROLS.status()
    live = payload['live']
    registration = payload['registration']
    closure = payload.get('falsification_closure') or FALSIFICATION_CLOSURE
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
              'Needs attention · Last heartbeat expired' if interrupted else
              'Stopped · Permanently Closed (Gate 3 NO-GO)' if live else
              'Permanently Closed · Gate 3 / Gate 4 NO-GO (Empirical Falsification)')
    body = ('<div class="indicator-home"><div class="eyebrow">Prospective research</div>'
            '<h1>Experimental signals</h1><p class="lede">Review research rules and their evaluation. '
            'The experimental rule has no established predictive usefulness or achievable return.</p>'
            + falsification_banner_view(closure)
            + f'<section class="run-card" aria-labelledby="run-title"><h2 id="run-title">Indicator experiment</h2>'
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
    if active or starting:
        if controls:
            body += (f'<form method="post" action="/indicator/stop">{token}'
                     '<button type="submit">Stop run</button></form>')
        else:
            body += '<p>View only. Experiment controls are disabled on this dashboard.</p>'
    elif not allow_live_start:
        body += (
            '<p class="notice"><strong>Live Start Controls Disabled by Default (Gate 3 NO-GO):</strong> '
            'Starting new live indicator experiments is permanently disabled following the BL-04/BL-05/BL-06 '
            'empirical falsification so Helius credits cannot be accidentally spent from the UI.</p>'
            '<form method="post" action="/indicator/start">'
            '<fieldset disabled>'
            '<label class="run-confirm"><input type="checkbox" name="confirm" value="yes" disabled>'
            ' I approve the limits shown above for one new indicator experiment. Its run ID is assigned at start.</label>'
            '<button type="submit" disabled>Start indicator experiment</button>'
            '</fieldset></form>'
        )
    elif not controls:
        body += '<p>View only. Experiment controls are disabled on this dashboard.</p>'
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
