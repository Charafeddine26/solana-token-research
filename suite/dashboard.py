"""Read-only HTML and JSON, bound to loopback; no provider credentials or external assets."""
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit
import hmac,json,secrets,sqlite3,subprocess,sys,time
from .decode import VERSION,valid,launch_info
from .records import source_url
from .replay import replay
from .store import ROOT,STATE,connect,dumps,overview

def e(x):
    return escape(str(x),quote=True) if x is not None else '—'

def utc(x):
    return datetime.fromtimestamp(x,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC') if x is not None else '—'

def iso_age(x, *, now=None):
    s=max(0,int((time.time() if now is None else now)-x))
    return f'{s//3600}h {(s//60)%60}m' if s>=3600 else f'{s//60}m {s%60}s'

def sol(v):
    return f'{Decimal(v)/1_000_000_000:,.9f}'.rstrip('0').rstrip('.') if v is not None else '—'

def table(headers,rows,empty='No records yet.'):
    body=''.join('<tr>'+''.join(f'<td>{v}</td>' for v in r)+'</tr>' for r in rows)
    if not body:
        body=f'<tr><td colspan="{len(headers)}">{e(empty)}</td></tr>'
    label = ', '.join(headers[:3])
    return (f'<div class="table" tabindex="0" role="region" aria-label="{e(label)} table">'
            '<table><thead><tr>'+''.join(f'<th scope="col">{e(h)}</th>' for h in headers)
            +'</tr></thead><tbody>'+body+'</tbody></table></div>')

def page(title,body,*,current=None):
    links=(('/', 'Home'),('/research-batches', 'Collection'),('/results', 'Results'),
           ('/contract-audit', 'Coin audit'),('/indicator', 'Experimental signals'),('/start-here', 'Start here'))
    navigation=''.join(f'<a href="{url}"'+(' aria-current="page"' if url==current else '')+f'>{label}</a>'
                       for url,label in links)
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{e(title)} · Solana research</title><link rel="stylesheet" href="/style.css">'
        '<a href="#main" class="skip">Skip to content</a><header><a class="brand" href="/">Solana Research</a>'
        f'<nav aria-label="Main navigation">{navigation}</nav></header>'
        f'<main id="main" tabindex="-1">{body}</main><footer><a href="/research">Original evidence browser</a> · '
        '<a href="/start-here#data">Data and backups</a></footer></html>')

def evidence(signature,external=False):
    if not valid(signature,64): return '—'
    return f'<a href="/tx/{signature}">Raw transaction</a>' + (
        f' · <a href="https://solscan.io/tx/{signature}" rel="noreferrer">Solscan</a>' if external else '')

def prospective_summary():
    status_path=STATE/'prospective-status.json'
    if not status_path.exists():
        return None
    data=json.loads(status_path.read_text())
    live_path=STATE/'prospective-live.json'
    data['capture']=json.loads(live_path.read_text()) if live_path.exists() else None
    return data


def prospective_panel(data):
    if data is None:
        return ''
    run=data.get('run_id')
    capture=data.get('capture') or {}
    ledger=data['ledger']
    reserved=sum(row['credits'] for row in ledger.values())
    operations=sum(row['operations'] for row in ledger.values())
    state=data['state']
    body=f'<h2>Integrated prospective experiment</h2><p>{e(run)} · {e(state)} · Updated {utc(data["updated_at"])}</p>'
    body+=f'<p>Enrolled {e(data["enrolled"])} / {e(data["target"])} · {data["observed_bytes"]:,} observed bytes · '
    body+=f'{reserved:,} / 5,228 estimated credits reserved · {operations} / 617 provider operations.</p>'
    body+=f'<p>Transport {e(capture.get("transport"))} · Acknowledgements {e(data["acknowledgements"])} · '
    body+=f'Decode failures {e(data["decode_failures"])} · Truncated notifications {e(data["truncated"])}.</p>'
    if state in ('connecting','capturing'):
        body+='<script>setTimeout(() => location.reload(), 5000)</script>'
    body+=table(['Mint','Subscription','Admission','Acknowledged (UTC)','Last trade (UTC)'],[
        (f'<code>{e(row["mint"])}</code>',e(row['subscription']),e(row['admission']),
         utc(row['acknowledged_at']),utc(row.get('last_trade_receipt'))) for row in capture.get('subscriptions',[])])
    if data.get('delivery'):
        d=data['delivery']
        body+=f'<p>Delivery {e(d["outcome"])} · {e(d["reference_transactions"])} reference transactions across {e(d["active_launches"])} active launches.</p>'
    if data.get('coverage'):
        body+=table(['Checkpoint age','Provisional availability','Finalized availability','Full inputs verified','Observed only'],[
            (e(age),e(row['provisional']),e(row['finalized']),e(row['full_inputs_verified']),e(row['observed_only']))
            for age,row in data['coverage'].items()])
    if data.get('candidate_table'):
        body+=table(['Decision age','Horizon','Group','Launches','Verified prices','Modeled exits'],[
            (e(row['decision']),e(row['horizon']),e(row['group'].replace('_',' ')),e(row['launches']),
             e(row['price_bps']['n']),e(row['shadow_net_return']['n'])) for row in data['candidate_table']])
    return body+'<p><a href="/api/prospective">Integrated experiment status JSON</a></p>'


def provisional_summary():
    path=STATE/'provisional-offline.json'
    live_path=STATE/'provisional-live.json'
    archived=json.loads(path.read_text()) if path.exists() else None
    live=json.loads(live_path.read_text()) if live_path.exists() else None
    if live and live['state']!='stopped' and time.time()-live['updated_at']>5:
        live['state']='status_writer_stale'
        live['transport']='unknown_status_snapshot_stale'
    return dict(archived=archived,live=live)


def provisional_view(data):
    body='<div class="eyebrow">Receipt and coverage diagnostics</div><h1>Provisional stream</h1>'
    body+='<p><a href="/indicator">Experimental indicator and research roadmap</a></p>'
    body+=prospective_panel(prospective_summary())
    summary=data['archived']
    live=data['live']
    if live:
        body+=f'<h2>Live probe</h2><p>{e(live["state"])} · Transport {e(live.get("transport"))} · Status updated {utc(live["updated_at"])} · {e(live["reason"])}</p>'
        body+=table(['Mint','Subscription','Admission','Last notification (UTC)','Last trade receipt (UTC)','Decode failures','Truncated'],[
            (f'<code>{e(row["mint"])}</code>',e(row['subscription']),e(row['admission']),utc(row['last_notification']),
             utc(row.get('last_trade_receipt')),e(row['decode_failures']),e(row['truncated'])) for row in live['subscriptions']])
        body+=table(['Stage','Reason','Original receipt (UTC)'],[
            (e(row['stage']),e(row['reason']),utc(row['received'])) for row in live['pipeline_failures']],
            empty='No pipeline failures recorded by this probe.')
    if summary is None:
        return page('Provisional stream',body+'<p>No offline replay has been saved.</p>')
    warm=summary['warmup_seconds']
    age=summary['freshness_seconds']
    n=summary['enrolled_launches']
    total=summary['planned_frames']
    body+=f'<p>Closed capture. The {warm}-second warm-up and {age}-second transport telemetry age are experimental settings. The archived socket has {summary["transport_heartbeats_recorded"]} recorded pongs. Recent traffic is observable evidence and heartbeat-confirmed availability is reported separately.</p>'
    body+=table(['Eligibility policy','Enrolled with features','Available / planned frames','Heartbeat-confirmed frames'],[
        (e(policy),f'{row["launches_with_features"]} / {n}',f'{row["available_frames"]} / {total}',e(row['healthy_frames']))
        for policy,row in summary['availability'].items()])
    body+=table(['Mint','Subscription','Acknowledged (UTC)','Finalized creation (UTC)','First provisional / finalized feature (UTC)',
                 'Reference coverage','Startup misses / same-second','Decode failures / all gaps'],[
        (f'<code>{e(row["mint"])}</code>',e(row['subscription']),utc(row['acknowledged_at']),utc(row['verified_at']),
         utc(row['availability']['provisional']['first_available_at'])+' / '+utc(row['availability']['finalized']['first_available_at']),
         e(row['reference_coverage']),f'{e(row["startup_misses"])} / {e(row["startup_ambiguous"])}',
         f'{row["decode_failures"]} / {row["pipeline_gaps"]}') for row in summary['launches']])
    body+='<h2>Pipeline diagnostics</h2>'+table(['Stage','Reason','Mint','Original receipt (UTC)'],[
        (e(row['stage']),e(row['reason']),e(row['mint']),utc(row['received'])) for row in summary['pipeline_failures']],
        empty='No decode, ingestion or persistence failures were observed in this archived replay.')
    body+='<p class="muted">On-chain failed notifications are tracked separately from parser failures.</p>'
    for row in summary['launches']:
        body+=f'<h2><code>{e(row["mint"])}</code></h2>'
        body+=table(['Receipt cutoff (UTC)','Transport','Subscription','Token activity','Coverage as of cutoff',
                     'Buys / sells','Feature eligibility','Score availability'],[
            (utc(f['as_of']),e(f['transport_health']),e(f['subscription_health']),e(f['token_activity']),e(f['verified_coverage']),
             f'{f["buy_count"]} / {f["sell_count"]}',
             e(', '.join(policy for policy,available in f['feature_available'].items() if available) or 'unavailable'),
             e(f['score_status'])) for f in row['frames']])
        body+='<h3>Finalized startup comparison</h3>'+table(['Block time (UTC)','Direction','Curve SOL','Signature'],[
            (utc(v['block_time']),e(v['kind']),sol(v['curve_lamports']),f'<a href="https://solscan.io/tx/{e(v["signature"])}" rel="noreferrer">Solscan</a>')
            for v in row['startup_finalized_only']])
    return page('Provisional stream',body+'<p><a href="/api/provisional">Offline metrics JSON</a></p>')


def dashboard(db):
    status=overview(db)
    cohorts=status['cohorts']
    stats=status['event_counts']
    count=sum(r['admitted'] for r in cohorts)
    discovered=sum(r['discovered'] for r in cohorts)
    unresolved=stats.get('unresolved',0)+stats.get('unsupported_pool_fill',0)
    decoded=sum(stats.values())-sum(stats.get(k,0) for k in ('other','unresolved','unsupported_pool_fill','failed'))
    rows=list(db.execute('''SELECT t.*,d.name,
      (SELECT count(*) FROM events x WHERE x.mint=t.mint AND x.version=? AND x.kind='buy') buys,
      (SELECT count(*) FROM events x WHERE x.mint=t.mint AND x.version=? AND x.kind='sell') sells
      FROM tokens t JOIN discoveries d USING(mint) ORDER BY d.received''',(VERSION,VERSION)))
    card=lambda title,value:f'<div class="card"><small>{e(title)}</small><strong>{e(value)}</strong></div>'
    body='<div class="eyebrow">Opening ten minutes</div><h1>Collection overview</h1>'
    body+='<p>Consecutive eligible launches from the free creation feed. Coverage is scoped to the verified Pump SOL curve. The archive is kept separate.</p>'
    body+='<div class="cards">'+''.join(card(k,v) for k,v in (
        ('Collector',status['state']),('Discovered',discovered),('Admitted',count),('Complete curve',sum(r['complete_curve'] for r in cohorts)),
        ('Partial / unknown',f"{sum(r['partial'] for r in cohorts)} / {sum(r['unknown'] for r in cohorts)}"),
        ('Decoded / unresolved',f'{decoded:,} / {unresolved:,}'),('Failed transactions',f"{stats.get('failed',0):,}"),
        ('Requests',f"{status['requests']:,} / {status['request_ceiling']:,}"),('Reserved credit estimate',f"{status['estimated_credits_reserved']:,} / 10,000")))+ '</div>'
    if status.get('reason'):
        body+=f'<p class="notice">{e(status["reason"].replace("_"," "))}</p>'
    body+='<p class="muted">Reserved credits include failed and interrupted attempts. This is an estimate, separate from Helius billing.</p>'
    body+='<h2>Cohorts</h2>'+table(['Cohort','Discovered','Admitted / target','Complete curve','Partial','Unknown'],[
      (e(r['name']),e(r['discovered']),f"{r['admitted']} / {r['target']}",e(r['complete_curve']),e(r['partial']),e(r['unknown'])) for r in cohorts])
    if status['partial_cases']:
        body+='<h2>Partial coverage cases</h2><p>These launches stay in the admitted population. Their observations carry explicit coverage limits.</p>'
        body+=table(['Cohort','Token and contract','Coverage detail'],[
            (e(row['cohort']),f'<a href="/token/{row["mint"]}">{e(row["name"] or "Unnamed")}</a><br><code>{e(row["mint"])}</code>',
             e(row['reason'])) for row in status['partial_cases']])
    body+='<h2>Token replay</h2>'+table(['Token and contract','Cohort / age','Variant','Coverage','Observed buys / sells','Evidence'],[
      (f'<a href="/token/{r["mint"]}">{e(r["name"] or "Unnamed")}</a><br><code>{e(r["mint"])}</code>',
       e(r['cohort'])+' · '+iso_age(r['chain_time']),e(r['variant']),f'<span class="pill {e(r["coverage"])}">{e(r["coverage"])}</span>',
       f'{r["buys"]} / {r["sells"]}',evidence(r['signature'])) for r in rows])
    body+='<h2>Collection lag and gaps</h2>'+table(['Cohort','Mean feed lag (s)','Mean finalized creation lag (s)','Mean final verification after +600s'],[
      tuple(e(r[k]) for k in ('cohort','mean_feed_lag_s','mean_creation_rpc_lag_s','mean_final_delay_s')) for r in status['lag']])
    body+='<p class="muted">Feed outages affect discovery. Each token’s replay shows the separate history coverage and any unresolved intervals.</p>'
    body+=table(['From','To','Reason'],[(utc(r['started']),utc(r['ended']),e(r['reason'])) for r in status['gaps']])
    body+='<h2>Discovery decisions</h2>'+table(['Cohort','Decision','Count'],[(e(r['cohort']),e(r['decision']),e(r['n'])) for r in status['discovery_decisions']])
    body+='<p class="actions"><a href="/indicator">Experimental indicator</a><a href="/provisional">Provisional stream diagnostics</a><a href="/api/status">Status JSON</a><a href="/api/tokens">Token registry JSON</a><a href="/reference/pump10">PUMP10 reference evidence</a><a href="/api/audit/smoke">Smoke audit JSON</a><a href="/api/audit/pilot">Pilot audit JSON</a></p>'
    return page('Collection',body)

def chart(frames):
    if not frames: return ''
    values=[(int(f['buy']['curve_lamports']),int(f['sell']['curve_lamports'])) for f in frames]
    biggest=max((max(pair) for pair in values),default=0)
    width=920
    dx=width/len(frames)
    bars=[]
    for i,(b,s) in enumerate(values):
        x=30+i*dx+dx*.12
        for amount,offset,color in ((b,0,'#82e2c8'),(s,dx*.39,'#ffd392')):
            h=amount*110/biggest if biggest else 0
            bars.append(f'<rect x="{x+offset:.2f}" y="{136-h:.2f}" width="{dx*.34:.2f}" height="{h:.2f}" fill="{color}"/>')
    return ('<svg class="chart" viewBox="0 0 980 170" role="img" aria-label="Observed buy and sell SOL by replay window">'
        '<line x1="30" y1="137" x2="950" y2="137" stroke="#718592"/>'+''.join(bars)+
        f'<text x="30" y="157" fill="#aebecb" font-size="13">Launch</text><text x="950" y="157" fill="#aebecb" text-anchor="end" font-size="13">+{frames[-1]["end_age"]}s</text></svg>'
        '<p class="muted"><span class="buy">Buy</span> / <span class="sell">Sell</span> · SOL moving through the curve before fees. A blank interval may have missing data.</p>')

def context_for(db,mint,result,chain_time):
    end=chain_time+result['as_of_age_seconds']
    cutoff=result['available_cutoff']
    rows=db.execute('SELECT * FROM context WHERE mint=? AND received<=? ORDER BY published,received',(mint,cutoff)).fetchall()
    seconds={'second':1,'minute':60,'day':86400}
    return [dict(r) for r in rows if r['published'] is not None and r['published']+seconds[r['precision']]<=end]

def token_view(db,t,result,query):
    mint=t['mint']
    now=result['calculated_at']
    mode,age=result['mode'],result['as_of_age_seconds']
    width=int(query.get('width','30'))
    body=f'<div class="eyebrow">{e(t["cohort"])} cohort</div><h1>{e(t["name"] or "Unnamed")}</h1><p><code>{mint}</code></p>'
    body+=f'<p class="muted">{e(t["variant"])} · Quote: {e(t["quote"])} · Chain creation: {utc(t["chain_time"])} · Creation received: {utc(t["created_received"])}</p>'
    body+=f'<div class="actions">{evidence(t["signature"],True)}<a href="https://solscan.io/token/{mint}" rel="noreferrer">Mint on Solscan</a><a href="/api/token/{mint}?{e(urlencode(query))}">Replay JSON</a><a href="/api/history/{mint}">Raw page index</a><a href="/api/discovery/{mint}">Creation feed evidence</a></div>'
    opts=lambda values,selected: ''.join(f'<option value="{e(k)}"'+(' selected' if k==selected else '')+f'>{e(v)}</option>' for k,v in values)
    body+=('<form method="get"><label>Replay clock<select name="mode">'+opts([('event','Historical event time'),('availability','Collector availability')],mode)+
        '</select></label><label>End age in seconds'+f'<input name="age" type="number" min="0" max="600" value="{age}"></label>'+
        '<label>Window<select name="width">'+opts([(x,f'{x} seconds') for x in (15,30,60)],width)+'</select></label>'+
        f'<label>Optional availability cutoff<input name="available" inputmode="decimal" placeholder="Unix seconds (UTC)" value="{e(query.get("available",""))}"></label><button>Replay</button></form>')
    current=result['coverage_as_of'].replace('_',' ')
    why=t['reason'] if mode=='event' else 'Only information received by the availability cutoff enters the replay. Features are recomputed on request.'
    body+=f'<p class="notice"><strong>{e(current.capitalize())}.</strong> {e(why)}<br><small>Received through {utc(result["available_cutoff"])} · Calculated {utc(now)}</small></p>'
    body+='<h2>Trade flow</h2>'+chart(result['frames'])
    body+=table(['Age','Quality','Buy SOL','Sell SOL','Trade txs','Buyers (new / returning)','Sellers','Buy / sell Δ SOL','Creator buy / sell','Early buyers selling'],[
      (f"{f['start_age']}–{f['end_age']}s",e(f['coverage'].replace('_',' ')),sol(f['buy']['curve_lamports']),sol(f['sell']['curve_lamports']),
       e(f['distinct_trade_transactions']),f"{f['buy']['addresses']} ({f['buy']['new_addresses']} / {f['buy']['returning_addresses']})",
       e(f['sell']['addresses']),sol(f['buy']['curve_lamports_change_from_prior'])+' / '+sol(f['sell']['curve_lamports_change_from_prior']),
       f"{f['observed_addresses']['creator_buys']} / {f['observed_addresses']['creator_sells']}",e(f['observed_addresses']['early_buyer_addresses_selling'])) for f in result['frames']],
      'No available frames for this cutoff.')
    body+='<details><summary>Curve reserves and observed price response</summary><p class="muted">Marginal curve price after the last decoded trade of each window. This is a reserve ratio before fees and price impact.</p>'+table(
      ['Age','Net curve flow (SOL)','Last trade price (SOL/token)','Price change (bps)','Real SOL reserves'],[
        (f'{f["start_age"]}–{f["end_age"]}s',sol(f['net_curve_flow_lamports']),
         e(f'{Decimal(f["last_trade_marginal_sol_per_token"]):.6E}') if f['last_trade_marginal_sol_per_token'] is not None else '—',
         e(f'{Decimal(f["last_trade_marginal_change_bps"]):.2f}') if f['last_trade_marginal_change_bps'] is not None else '—',
         sol((f['end_trade_reserves'] or {}).get('real_sol_lamports'))) for f in result['frames']])+'</details>'
    body+='<h2>Observed address balances</h2><p class="muted">'+e(result['balance_scope'])+'</p>'
    body+=table(['Age','Positive observed','Entered / exited','Top 5 share of observed','Creator raw balance','Creator raw change','Early buyer raw balance'],[
        (e(f['end_age']),e(a['positive_observed_addresses']),e(a['new_positive_observed_addresses'])+' / '+e(a['no_longer_positive_observed_addresses']),
         (f'{Decimal(a["top_5_share_of_observed_snapshot"])*100:.2f}%' if a['top_5_share_of_observed_snapshot'] is not None else '—'),
         e(a['creator_observed_balance_raw']),e(a['creator_observed_change_raw']),e(a['early_wallet_observed_balance_raw']))
        for f in result['frames'] for a in [f['observed_addresses']]])
    rows=result['timeline']
    evidence_rows=[r for r in rows if r['kind']!='failed']
    body+=f'<h2>Transaction evidence</h2><p class="muted">{len(evidence_rows):,} other event records · {sum(r["kind"]=="failed" for r in rows):,} failed transactions. The first 250 non-failed records appear here; replay JSON includes the full timeline.</p>'
    body+=table(['Age','Received (UTC)','Slot / order','Kind / instruction','Address or recipient','Curve SOL','Raw token units','Evidence'],[
        (e(r['chain_time']-t['chain_time']),utc(r['received']),f'{r["slot"]} / {e(r["tx_index"])}',e(r['kind'])+' · '+e(r['identity']),
        f'<code>{e(d.get("address") or d.get("recipient") or d.get("source_account"))}</code>',sol(d.get('curve_lamports')),e(d.get('token_raw')),
        evidence(r['signature'])) for r in evidence_rows[:250] for d in [r['detail']]])
    failures=[r for r in rows if r['kind']=='failed']
    if failures:
        body+='<details><summary>Failed transactions (first 25)</summary>'+table(
            ['Age','Slot / order','Error','Evidence'],[
                (e(r['chain_time']-t['chain_time']),f'{r["slot"]} / {e(r["tx_index"])}',
                 f'<code>{e(dumps(r["detail"].get("error")))}</code>',evidence(r['signature']))
                 for r in failures[:25]])+'</details>'
    if mode=='event':
        progress=json.loads(t['progress'] or '{}')
        scopes={'curve:first60':(0,60),'curve:window':(0,600),'mint:window':(0,600),'failed:curve':(0,600)}
        for k in progress:
            scopes.setdefault(k,(0,600))
        body+='<h2>Retrieval coverage</h2><p class="muted">A capped or interrupted scope leaves the requested interval unverified. Terminal describes provider pagination.</p>'
        body+=table(['Query scope','Age interval','Provider result','Rows before deduplication'],[
           (e(k),f'{lo}–{hi}s',e(progress.get(k,['pending'])[0]),e(progress.get(k,[None,None])[1]))
           for k,(lo,hi) in scopes.items()])
    relevant=context_for(db,mint,result,t['chain_time'])
    body+='<h2>Timestamped context</h2><p class="muted">External evidence is separate from chain features. This view only includes claims whose publication interval ends before the replay cutoff and whose receipt precedes the availability cutoff.</p>'
    body+=table(['Type','Publication / precision','Recorded','Claim and source','Confidence'],[
      (e(r['kind']),utc(r['published'])+' / '+e(r['precision']),utc(r['received']),
       f'{e(r["claim"])} <a rel="noreferrer" href="{e(source_url(r["url"]))}">Source</a>',e(r['confidence'])) for r in relevant])
    body+=f'<p><a href="/api/context/{mint}">All stored context (outside replay)</a></p>'
    body+='<h2>Paper outcomes</h2><p class="notice">Executable net outcomes are unavailable. This build does not reconstruct verified fills.</p>'
    body+=f'<p><a href="/api/paper/{mint}">Recorded paper decisions JSON</a></p>'
    return page(t['name'] or 'Replay',body)

def reference_view(r):
    body='<div class="eyebrow">Archived decoder validation</div><h1>PUMP10 opening</h1>'
    body+=f'<p><code>{e(r["mint"])}</code></p><p class="notice">{e(r["scope"])}</p>'
    body+=table(['Slot / order','Buyer','Curve SOL','SOL with protocol fees','Raw tokens','Evidence'],[
      (f'{x["slot"]} / {x["index"]}',f'<code>{e(x["address"])}</code>',sol(x['curve_lamports']),
       sol(x['quote_with_protocol_fees_lamports']),e(x['token_raw']),evidence(x['signature'],True))
      for x in r['buys']])
    body+='<p>The archived report lists 1.482201719 SOL for the creator buy. The saved transaction shows 1.466275660 SOL into the curve, plus 0.013929619 SOL in protocol fees and 0.004398827 SOL in creator fees, for 1.484604106 SOL. This excludes rent, network fees, and unrelated transfers.</p>'
    body+='<p>The outside buys total 13.219752744 SOL with protocol and creator fees. The archived <a href="https://x.com/p10perps/status/2117959138399682669" rel="noreferrer">exact-contract X post</a> has a minute timestamp after the opening buys. The transactions do not establish who controlled the outside addresses or how they obtained consecutive transaction indexes in the slot.</p>'
    body+=f'<p class="actions"><a href="/api/reference/pump10">Decoded reference JSON</a><a href="/api/context/{r["mint"]}">Archived context record</a></p>'
    return page('PUMP10 reference',body)

_BATCH_STOP_TOKEN = secrets.token_urlsafe(32)


class Handler(BaseHTTPRequestHandler):
    @property
    def fixture(self):
        return getattr(self.server, 'fixture', None)

    @property
    def controls(self):
        return self.fixture is None and getattr(self.server, 'controls_enabled', True)

    def log_message(self,*args):
        pass
    def respond(self,body,content_type,status=200):
        if self.fixture is not None and content_type == 'text/html':
            scenario, captured = self.fixture
            main = '<main id="main" tabindex="-1">'
            banner = (f'<aside class="fixture-banner"><strong>Practice workspace · {e(scenario)}</strong> '
                      f'Batch values are simulated and frozen at {utc(captured)}. '
                      'There is no live worker here. <a href="/walkthrough">Walkthrough and practice controls</a></aside>')
            body = body.replace(main, main + banner, 1)
        raw=body.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',content_type+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):
            self.respond('Loopback host required','text/plain',400)
            return
        try:
            value,ctype=self.route()
            self.respond(value,ctype)
        except LookupError:
            self.respond('Evidence or route not found','text/plain',404)
        except (ValueError,OverflowError):
            self.respond('Invalid replay parameters','text/plain',400)
        except (OSError, sqlite3.Error):
            self.respond(page('Saved evidence unavailable', '<h1>Saved evidence could not be opened</h1>'
                              '<p>The local file may be busy or unreadable. Refresh once. If the problem '
                              'continues, check the workspace and its permissions before taking action.</p>'),
                         'text/html',503)
        except (BrokenPipeError,ConnectionResetError):
            pass
    def do_POST(self):
        if self.path not in ('/indicator/start', '/indicator/stop', '/contract-audit/queue', '/contract-audit/run', '/contract-audit/run-live', '/research-batches/stop'):
            self.respond('Route not found', 'text/plain', 404)
            return
        if not self.controls:
            self.respond('Collection controls are disabled on this dashboard.', 'text/plain', 403)
            return
        host = self.headers.get('Host')
        if (host not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}')
                or self.headers.get('Origin') != f'http://{host}'):
            self.respond('Open the dashboard locally to use run controls.', 'text/plain', 403)
            return
        self.connection.settimeout(20 if self.path == '/contract-audit/run-live' else 3)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 1024 or self.headers.get_content_type() != 'application/x-www-form-urlencoded':
                raise ValueError()
            form = parse_qs(self.rfile.read(length).decode('ascii'), max_num_fields=8)
        except (ValueError, TimeoutError):
            self.respond('Invalid run request', 'text/plain', 400)
            return
        if self.path == '/research-batches/stop':
            self.batch_stop(form)
            return
        if self.path == '/contract-audit/queue':
            from .audit_jobs import queue
            from .live_coin_audit import normalize_mint_input
            mint = normalize_mint_input(form.get('mint',[''])[0].strip())
            try:
                status = queue(mint, form.get('token',[''])[0], form.get('confirm') == ['yes'])
            except (OSError, ValueError):
                self.respond('The evidence job could not be queued. Check the local research state.', 'text/plain', 503)
                return
            if status == 303:
                self.redirect('/contract-audit?' + urlencode({'mint':mint}))
            else:
                self.respond('Request declined. Refresh the contract audit page.', 'text/plain', status)
            return
        if self.path == '/contract-audit/run':
            from .audit_jobs import run_background
            from .live_coin_audit import normalize_mint_input
            mint = normalize_mint_input(form.get('mint',[''])[0].strip())
            try:
                status = run_background(
                    mint,
                    form.get('token',[''])[0],
                    form.get('confirm') == ['yes'],
                    form.get('authorize_provider') == ['yes'],
                )
            except (OSError, ValueError):
                self.respond('The live audit worker could not be started. Check the local research state.', 'text/plain', 503)
                return
            if status == 303:
                self.redirect('/contract-audit?' + urlencode({'mint':mint}))
            else:
                self.respond('Request declined. Refresh the contract audit page.', 'text/plain', status)
            return
        if self.path == '/contract-audit/run-live':
            from .audit_jobs import run_instant
            from .live_coin_audit import normalize_mint_input
            mint = normalize_mint_input(form.get('mint',[''])[0].strip())
            confirmed = form.get('confirm', ['yes']) == ['yes']
            refresh = form.get('refresh') in (['1'], ['yes'], ['true'])
            page_cap_raw = form.get('page_cap', ['4'])[0]
            try:
                page_cap = int(page_cap_raw)
            except (ValueError, TypeError):
                page_cap = 4
            try:
                status = run_instant(
                    mint,
                    form.get('token',[''])[0],
                    confirmed=confirmed,
                    refresh=refresh,
                    page_cap=page_cap,
                )
            except (OSError, ValueError):
                self.respond('The instant live audit could not be completed. Check the local research state.', 'text/plain', 503)
                return
            if status == 303:
                self.redirect('/contract-audit?' + urlencode({'mint':mint}))
            else:
                self.respond('Request declined. Refresh the contract audit page.', 'text/plain', status)
            return
        from .indicator_controls import CONTROLS
        from .indicator_dashboard import data
        try:
            status = CONTROLS.act(self.path.rsplit('/',1)[-1], form.get('token',[''])[0],
                                  form.get('confirm') == ['yes'], data()['live'])
        except OSError:
            self.respond('The collector could not be started or stopped. Return to the dashboard and check its status.',
                         'text/plain', 503)
            return
        if status == 303:
            self.redirect('/indicator')
        else:
            self.respond('Request declined. Refresh the dashboard to see the current run controls.', 'text/plain', status)

    def batch_stop(self, form):
        from .operator_status import stop_eligible
        from . import research_run

        if not hmac.compare_digest(form.get('token',[''])[0].encode(), _BATCH_STOP_TOKEN.encode()):
            self.respond('Refresh the batch page before requesting a stop.', 'text/plain', 403)
            return
        batch = form.get('batch',[''])[0]
        try:
            path = research_run.batch_path(batch, root=research_run.ROOT)
        except ValueError:
            self.respond('Invalid batch identifier.', 'text/plain', 400)
            return
        if form.get('confirm') != ['yes']:
            self.respond('Confirm the named batch to request a stop.', 'text/plain', 400)
            return
        if not stop_eligible(path):
            self.respond('No eligible supervisor was confirmed. Refresh the batch page. '
                         'For a direct Terminal run use the documented named stop command.', 'text/plain', 409)
            return
        try:
            subprocess.run([sys.executable, '-m', 'suite.research_run', 'stop', batch], cwd=ROOT,
                           check=True, timeout=5, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            self.respond('The stop could not be confirmed. Refresh the batch page and check its stop status.',
                         'text/plain', 503)
            return
        self.redirect('/research-batches?' + urlencode({'batch':batch}))

    def redirect(self, location):
        self.send_response(303)
        self.send_header('Location',location)
        self.send_header('Cache-Control','no-store')
        self.end_headers()

    def route(self):
        u=urlsplit(self.path)
        query={k:v[-1] for k,v in parse_qs(u.query).items()}
        path=u.path.strip('/').split('/')
        json_response=lambda obj:(dumps(obj),'application/json')
        if path in ([''], ['research-batches']):
            from . import operator_dashboard, operator_status
            payload = operator_status.snapshot(now=self.fixture[1] if self.fixture else None)
            view = (operator_dashboard.home(payload, controls=self.controls) if path == ['']
                    else operator_dashboard.batches(payload, query, controls=self.controls,
                                                    token=_BATCH_STOP_TOKEN))
            return view,'text/html'
        if path==['walkthrough'] and self.fixture is not None:
            from .operator_dashboard import walkthrough
            return walkthrough(),'text/html'
        if path==['api','research-batches']:
            from .research_run import list_batch_status
            return json_response(list_batch_status())
        if path==['start-here']:
            from .operator_dashboard import guide
            return guide(controls=self.controls),'text/html'
        if path==['results']:
            from .operator_results import view
            batch = None
            if self.fixture is None:
                from .operator_status import snapshot
                selected = query.get('batch') or query.get('view')
                if selected == 'cumulative':
                    batch = 'cumulative'
                elif selected:
                    batch = next((row for row in snapshot()['rows'] if row['batch'] == selected), None)
                else:
                    rows = [row for row in snapshot()['rows'] if row['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained')]
                    if rows:
                        batch = rows[0]
            return view(query, batch),'text/html'
        if path and path[0] == 'reports':
            if self.fixture is not None or len(path) != 2:
                raise LookupError()
            mapping = {
                'batch-100-01': 'batch-100-01-descriptive-report.md',
                'batch-100-01-reconciliation': 'batch-100-01-operator-reconciliation.md',
                'batch-100-02': 'batch-100-02-descriptive-report.md',
                'batch-100-02-reconciliation': 'batch-100-02-operator-reconciliation.md',
                'batch-100-03': 'batch-100-03-descriptive-report.md',
                'batch-100-03-reconciliation': 'batch-100-03-operator-reconciliation.md',
                'cross-batch-validation': 'research-cross-batch-validation.md',
                'batch-100-03-proposal': 'research-batch-100-03-proposal.md',
                'coverage-redesign': 'research-coverage-redesign-proposal.md',
                'partial-inventory': 'research-partial-launch-inventory.md',
                'track-2-recovery': 'research-track-2-recovery-report.md',
                'track-3-specification': 'research-track-3-specification.md',
                'cross-track-comparison': 'research-cross-track-comparison.md',
                'research-backlog': 'research-backlog.md',
            }
            if path[1] in mapping:
                return (ROOT/'docs'/'research'/mapping[path[1]]).read_text(),'text/plain'
            raise LookupError()
        if path in (['contract-audit'],['api','contract-audit']):
            from .audit_jobs import run_instant, token
            from .knowledge_dashboard import MINT_ALIASES, data, view
            from .live_coin_audit import normalize_mint_input
            raw_mint = query.get('mint','')
            norm_mint = normalize_mint_input(raw_mint, aliases=MINT_ALIASES)
            payload = data(raw_mint, bundled_pilot=query.get('archive') == 'pilot')
            if (path[0] != 'api' and self.controls and norm_mint and not payload.get('found')
                    and not payload.get('error') and query.get('auto_fetch') in ('1', 'yes', 'true')):
                try:
                    st = run_instant(norm_mint, query.get('token', ''), confirmed=True)
                    if st == 303:
                        payload = data(norm_mint, bundled_pilot=query.get('archive') == 'pilot')
                except (OSError, ValueError):
                    pass
            return json_response(payload) if path[0]=='api' else (
                view(payload, queue_token=token() if self.controls else None, controls=self.controls,
                     batch=query.get('batch', '')[:48]),'text/html')
        if path==['style.css']: return (ROOT/'web/style.css').read_text(),'text/css'
        if path in (['reference','pump10'],['api','reference','pump10']):
            from .reference import opening
            r=opening()
            return json_response(r) if path[0]=='api' else (reference_view(r),'text/html')
        if path in (['indicator'],['api','indicator']):
            from .indicator_dashboard import data,view
            payload=data()
            return json_response(payload) if path[0]=='api' else (view(payload, controls=self.controls),'text/html')
        if path==['provisional']: return provisional_view(provisional_summary()),'text/html'
        if path==['api','prospective']:
            return json_response(prospective_summary())
        if path==['api','provisional']:
            return json_response(provisional_summary())
        with closing(self.evidence_connection()) as db:
            return self.evidence_route(db,path,query,json_response)

    def evidence_connection(self):
        if self.controls:
            return connect()
        from .store import DB
        if DB.is_file():
            db = sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
        else:
            db = sqlite3.connect(':memory:')
            db.executescript((ROOT/'migrations/001.sql').read_text())
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON')
        return db

    def evidence_route(self,db,path,query,json_response):
        import math
        if path==['research']: return dashboard(db),'text/html'
        if path==['api','status']: return json_response(overview(db))
        if len(path)==3 and path[:2]==['api','audit'] and path[2] in ('smoke','pilot'):
            from .audit import report
            return json_response(report(db,path[2]))
        if len(path)==3 and path[:2]==['api','discovery'] and valid(path[2],32):
            x=db.execute('SELECT d.*,f.payload FROM discoveries d JOIN feed f ON d.feed=f.id WHERE d.mint=?',(path[2],)).fetchone()
            if not x: raise LookupError()
            tx=db.execute('SELECT payload FROM txs WHERE signature=?',(x['signature'],)).fetchone()
            variant=launch_info(json.loads(tx[0]),x['mint']) if tx else None
            return json_response(dict(x)|{'payload':json.loads(x['payload']),'finalized_variant':variant})
        if len(path)==3 and path[:2]==['api','labels'] and valid(path[2],32):
            return json_response([dict(r) for r in db.execute('SELECT * FROM wallet_labels WHERE address=? ORDER BY received',(path[2],))])
        if path==['api','tokens']:
            return json_response([dict(r) for r in db.execute('SELECT t.*,d.name FROM tokens t JOIN discoveries d USING(mint) ORDER BY d.received')])
        if len(path)==2 and path[0]=='tx' and valid(path[1],64):
            x=db.execute('SELECT * FROM txs WHERE signature=?',(path[1],)).fetchone()
            if not x:
                from .reference import raw
                tx=raw(path[1])
                if tx is None: raise LookupError()
                return json_response({'source':'archived PUMP10 fixture','payload':tx})
            return json_response(dict(x)|{'payload':json.loads(x['payload'])})
        if len(path)==3 and path[:2]==['api','page'] and len(path[2])==64:
            x=db.execute('SELECT method,params,received,result FROM cache WHERE key=?',(path[2],)).fetchone()
            if not x: raise LookupError()
            return json_response(dict(x)|{'params':json.loads(x['params']),'result':json.loads(x['result'])})
        if len(path)==3 and path[0]=='api' and path[1] in ('context','paper','history') and valid(path[2],32):
            if path[1]=='history':
                return json_response([dict(r)|{'raw_url':'/api/page/'+r['cache_key']} for r in db.execute('SELECT * FROM history WHERE mint=? ORDER BY scope,page',(path[2],))])
            return json_response([dict(r) for r in db.execute(f'SELECT * FROM {path[1]} WHERE mint=? ORDER BY id',(path[2],))])
        if (len(path)==2 and path[0]=='token') or (len(path)==3 and path[:2]==['api','token']):
            if not valid(path[-1],32): raise LookupError()
            t=db.execute('SELECT t.*,d.name FROM tokens t JOIN discoveries d USING(mint) WHERE mint=?',(path[-1],)).fetchone()
            if not t: raise LookupError()
            avail=float(query['available']) if 'available' in query else None
            if avail is not None and (not math.isfinite(avail) or avail<0): raise ValueError()
            result=replay(db,t,query.get('mode','event'),int(query.get('age',600)),int(query.get('width',30)),avail)
            if path[0]=='api':
                return json_response(result|{'context':context_for(db,path[-1],result,t['chain_time'])})
            return token_view(db,t,result,query),'text/html'
        raise LookupError()

def serve(port,seconds,*,controls=True,open_browser=False,fixture=None):
    with ThreadingHTTPServer(('127.0.0.1',port),Handler) as server:
        server.controls_enabled = controls
        server.fixture = fixture
        server.timeout=.5
        stop=time.monotonic()+seconds
        url=f'http://127.0.0.1:{server.server_port}/'
        print(f'{url} (dashboard closes after {seconds} seconds; Ctrl-C closes it now)',flush=True)
        if open_browser:
            import webbrowser
            webbrowser.open(url)
        try:
            while time.monotonic()<stop: server.handle_request()
        except KeyboardInterrupt:
            pass
