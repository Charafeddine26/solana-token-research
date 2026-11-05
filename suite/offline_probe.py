"""Replay the saved stream and report receipt-time availability for every enrollee."""
import argparse
import asyncio
import collections
import json
import os
import tempfile
import time
from pathlib import Path

from .audit import write_report
from .probe import Experiment, identity, percentile
from .provisional_health import subscription_health, transport_health
from .store import STATE

SUMMARY = STATE/'provisional-offline.json'
WARMUP_SECONDS = 5
FRAME_SECONDS = 5
FRESH_SECONDS = 10
POLICIES = ('provisional','finalized')


def features(events, notifications, failures, start, end, evidence, telemetry_age=FRESH_SECONDS):
    """Compute descriptive features from the provisional receipt clock only."""
    selected = [event for event in events if start <= event['received'] < end]
    recent = [stamp for stamp in notifications if stamp < end]
    ack = evidence.get('ack')
    markers = evidence.get('transport_markers',[])
    transport = transport_health(markers,evidence.get('transport_traffic',[]),end,telemetry_age)
    subscription = subscription_health(ack,evidence.get('unsubscribe_sent'),evidence.get('rejected_at'),markers,end)
    gap_start = ack if ack is not None else start
    gaps = [row for row in failures if row.get('received') is None or gap_start<=row['received']<end]
    blockers = []
    if end>evidence['capture_cutoff']:
        blockers.append('outside_observed_capture')
    if transport not in ('healthy','recent_traffic'):
        blockers.append('transport_'+transport)
    if subscription!='acknowledged':
        blockers.append('subscription_'+subscription)
    elif ack>start:
        blockers.append('subscription_not_active_for_full_frame')
    if gaps:
        blockers.append('pipeline_gap')
    provisional_at = evidence.get('feed_received')
    finalized_at = evidence.get('verified_received')
    provisional = provisional_at is not None and provisional_at<=end
    finalized = finalized_at is not None and finalized_at<=end
    reference_at = evidence.get('reference_verified_at')
    verified_coverage = 'verified' if reference_at is not None and reference_at<=end else 'unverified_as_of'
    buys = [row for row in selected if row['trade_kind']=='buy']
    sells = [row for row in selected if row['trade_kind']=='sell']
    activity = 'trades_observed' if selected else ('quiet_observed' if not blockers else 'unknown')
    return dict(start=start, as_of=end, buy_count=len(buys), sell_count=len(sells),
                buy_curve_lamports=str(sum(int(x['curve_lamports']) for x in buys)),
                sell_curve_lamports=str(sum(int(x['curve_lamports']) for x in sells)),
                distinct_buyers=len({x['address'] for x in buys}),
                last_notification_age_s=end-max(recent) if recent else None,
                transport_health=transport,subscription_health=subscription,token_activity=activity,
                verified_coverage=verified_coverage,provisional_eligible=provisional,finalized_eligible=finalized,
                feature_available=dict(provisional=provisional and not blockers,finalized=finalized and not blockers),
                healthy_feature_available=dict(provisional=provisional and not blockers and transport=='healthy',
                                               finalized=finalized and not blockers and transport=='healthy'),
                coverage_blockers=blockers,score=None,
                score_status='suppressed_coverage' if blockers or not finalized or verified_coverage!='verified' else 'unconfigured')


def availability(frames, born):
    output={}
    for policy in POLICIES:
        eligible = [frame for frame in frames if frame[policy+'_eligible']]
        available = [frame for frame in frames if frame['feature_available'][policy]]
        healthy = [frame for frame in frames if frame['healthy_feature_available'][policy]]
        first = available[0]['as_of'] if available else None
        output[policy]=dict(eligible_frames=len(eligible),available_frames=len(available),
            healthy_frames=len(healthy),first_available_at=first,
            first_available_age_s=round(first-born,3) if first is not None and born is not None else None)
    return output


def evaluate(source, prior, journal, experiment, warmup=WARMUP_SECONDS, telemetry_age=FRESH_SECONDS):
    persisted = collections.defaultdict(list)
    notifications = experiment.notification_receipts
    errors = collections.defaultdict(list)
    for line in journal.read_text().splitlines():
        row = json.loads(line)
        if row['kind']=='provisional_event':
            persisted[row['mint']].append(row)
        elif row['kind']=='pipeline_error':
            errors[row.get('mint')].append(row)
    comparisons = {item['mint']:item for item in prior['results']}
    enrolled = prior.get('enrolled_mints')
    if enrolled is None:
        enrolled = [row['mint'] for row in prior['candidates'] if row['state']=='eligible']
    enrolled = list(dict.fromkeys(enrolled))
    captured = {item['mint']:item for item in experiment.candidates}
    prior_candidates = {item['mint']:item for item in prior['candidates']}
    launches=[]
    for mint in enrolled:
        item = captured.get(mint,{})
        earlier = prior_candidates.get(mint,{})
        ack = item.get('ack')
        comparison = comparisons.get(mint,{})
        mint_events = persisted[mint]
        relevant_errors = errors[mint]+errors[None]
        views = []
        born = earlier.get('chain_time')
        feed_received = item.get('feed_received',earlier.get('feed_received'))
        start_clock = ack if ack is not None else feed_received
        warm = None if ack is None else ack+warmup
        planned_end = born+60 if born is not None else (feed_received+60 if feed_received is not None else None)
        cutoff = min(experiment.closed_at,planned_end) if planned_end is not None else None
        evidence=dict(ack=ack,feed_received=feed_received,verified_received=earlier.get('verified_received'),
            rejected_at=item.get('rejected_at'),unsubscribe_sent=item.get('unsubscribe_sent'),
            transport_markers=experiment.transport_markers,transport_traffic=experiment.transport_traffic,
            capture_cutoff=experiment.closed_at,
            reference_verified_at=prior.get('as_of') if comparison.get('status')=='terminal' else None)
        if start_clock is not None and planned_end is not None:
            point = start_clock+warmup
            while point+FRAME_SECONDS<=planned_end:
                started = time.perf_counter_ns()
                views.append(features(mint_events,notifications[mint],relevant_errors,point,point+FRAME_SECONDS,evidence,telemetry_age))
                views[-1]['computed_at']=time.time()
                experiment.timings['feature_frame'].append((time.perf_counter_ns()-started)/1e6)
                point += FRAME_SECONDS
        final = [u['finalized'] for u in comparison.get('updates',[]) if 'finalized' in u]
        reference = [row for row in final if warm is not None and cutoff is not None and row['block_time']>=warm and row['block_time']+1<=cutoff]
        observed = collections.Counter((e['signature'],e['slot'],identity(dict(e,kind=e['trade_kind']))) for e in mint_events
            if warm is not None and cutoff is not None and warm<=e['received']<cutoff and not e['truncated'] and not e['malformed'])
        expected = collections.Counter((e['signature'],e['slot'],identity(e)) for e in reference)
        launches.append(dict(mint=mint,subscription='acknowledged_archived' if ack is not None else 'unacknowledged',
            acknowledged_at=ack,provisional_eligible_at=feed_received,verified_at=earlier.get('verified_received'),warmup_end=warm,
            comparison_cutoff=cutoff, planned_frames=len(views), availability=availability(views,born),
            reference_coverage=comparison.get('status','missing'),last_notification=experiment.last_notification.get(mint),
            last_successful_notification=experiment.last_success.get(mint),
            last_trade_receipt=max((e['received'] for e in mint_events),default=None),
            decode_failures=sum(x['stage']=='decoding' for x in relevant_errors),pipeline_gaps=len(relevant_errors),
            startup_misses=comparison.get('startup_misses'),startup_ambiguous=comparison.get('startup_ambiguous_misses'),
            startup_finalized_only=[u['finalized'] for u in comparison.get('updates',[]) if u['state']=='finalized_only'
                and (ack is None or u['finalized']['block_time']<ack)],
            provisional_events=len(mint_events),warm_reference_events=len(reference),
            warm_matched_events=sum((observed&expected).values()),frames=views))
    return dict(mode='archived_receipt_replay',source=str(source),persisted_journal=str(journal),generated_at=time.time(),
        capture_cutoff=experiment.closed_at,warmup_seconds=warmup,frame_seconds=FRAME_SECONDS,
        freshness_seconds=telemetry_age,parameters_experimental=True,
        transport_heartbeats_recorded=sum(row['state']=='pong' for row in experiment.transport_markers),
        ingest_frames=len(experiment.timings['ingestion']),notifications_failed_on_chain=experiment.failed_messages,
        subscriptions_acknowledged=experiment.acks,persisted_provisional_events=sum(map(len,persisted.values())),
        pipeline_failures=experiment.failures,processing_ms={k:percentile(v) for k,v in experiment.timings.items()},
        enrolled_launches=len(enrolled),planned_frames=sum(row['planned_frames'] for row in launches),
        frame_activity=dict(collections.Counter(frame['token_activity'] for row in launches for frame in row['frames'])),
        reference_coverage=dict(collections.Counter(row['reference_coverage'] for row in launches)),
        availability={policy:dict(launches_with_features=sum(row['availability'][policy]['available_frames']>0 for row in launches),
                                  available_frames=sum(row['availability'][policy]['available_frames'] for row in launches),
                                  healthy_frames=sum(row['availability'][policy]['healthy_frames'] for row in launches))
                      for policy in POLICIES},launches=launches)


def run(source, comparison, output=None, warmup=WARMUP_SECONDS, telemetry_age=FRESH_SECONDS):
    source = source.resolve()
    prior = json.loads(comparison.read_text())
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=STATE,prefix='offline-provisional-',suffix='.jsonl',delete=False) as writer:
        journal = Path(writer.name)
        experiment = Experiment(None,None,writer)
        asyncio.run(experiment.restore(source,prior,verify_saved=False))
        started = time.perf_counter_ns()
        os.fsync(writer.fileno())
        experiment.timings['journal_final_fsync'].append((time.perf_counter_ns()-started)/1e6)
    result = evaluate(source,prior,journal,experiment,warmup,telemetry_age)
    write_report(SUMMARY,result)
    if output is not None:
        write_report(output,result)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('comparison',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--warmup-seconds',type=int,default=WARMUP_SECONDS,choices=range(0,31),metavar='0..30')
    parser.add_argument('--telemetry-age-seconds',type=int,default=FRESH_SECONDS,choices=range(1,61),metavar='1..60')
    args = parser.parse_args()
    result = run(args.source,args.comparison,args.output,args.warmup_seconds,args.telemetry_age_seconds)
    print(json.dumps({k:v for k,v in result.items() if k!='launches'},indent=2))
