"""Replay saved receipts and finalized evidence without provider access."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from .audit import write_report
from .indicator import DEFINITION, WINDOWS, assess, behavior, comparison
from .indicator_store import ROOT
from .knowledge import resolve_evidence_path


def replay(result_path):
    original = json.loads(result_path.read_text())
    close = None
    ready = defaultdict(list)
    for line in resolve_evidence_path(original['raw_evidence']).open():
        row = json.loads(line)
        if row['kind']=='capture_ended':
            close = row['received']
        elif row['kind']=='processing_clock':
            ready[(row['signature'],row['ordinal'])].append(row)
    if close is None:
        raise ValueError('archive has no durable capture cutoff')
    by_mint = {r['mint']:r for r in original['comparisons']}
    enrolled = {c['mint']:c for c in original['candidates'] if c['state']=='eligible'}
    outcomes = {}
    rows = []
    for launch in original['launches']:
        mint = launch['mint']
        candidate = enrolled[mint]
        compare = by_mint[mint]
        born = candidate['chain_time']
        for age,windows in WINDOWS.items():
            deadline = born+age
            assessment_at = deadline-.5
            late_processing = 0
            observed = []
            final = []
            for update in compare['updates']:
                event = update.get('provisional')
                canonical = update.get('finalized')
                if canonical:
                    final.append(dict(canonical,event_timestamp=canonical['block_time']))
                if event and any(lo<=event['event_timestamp']-born<hi for lo,hi in windows):
                    records = ready[(event['signature'],event['ordinal'])]
                    clock = next((x for x in records if x['received']==event['received']),None)
                    if clock and clock['persisted_at']<=assessment_at and not event['malformed'] and not event['truncated']:
                        observed.append(event)
                    else:
                        late_processing += 1
            old = launch['checkpoints'][str(age)]
            blockers = ['v1 did not exist at the recorded deadline']
            if close<assessment_at:
                blockers.append('transport stopped before scheduled assessment')
            if candidate['verified_received']>assessment_at:
                blockers.append('verified creation arrived after assessment time')
            if candidate.get('ack') is None or candidate['ack']+5>born+windows[0][0]:
                blockers.append('required window startup-censored')
            if late_processing:
                blockers.append('some events lacked on-time processing evidence')
            retro = behavior(final,candidate['creator'],born,windows) if compare['status']=='terminal' else None
            signal,reasons = assess(age,retro,[] if retro else ['finalized history unavailable'])
            row = dict(mint=mint,name=launch['name'],age=age,availability='offline_availability_audit',
                       signal='insufficient_data',reasons=blockers,opening_startup_censored=old['opening_startup_censored'],
                       scheduled_at=deadline,actual_archived_capture_end=close,
                       observed_events_with_original_processing_evidence=len(observed),
                       retrospective=dict(label='finalized replay',features=retro,signal=signal,reasons=reasons),
                       outcomes=old['outcomes'])
            rows.append(row)
            for horizon,outcome in old['outcomes'].items():
                outcomes[mint,age,int(horizon)] = outcome
    fixtures = []
    birth = 100
    for label,events,blocks in (
        ('quiet covered window',[],[]),
        ('positive flow and five buyers',[
            dict(kind='buy',address=str(i),curve_lamports=100,event_timestamp=birth+(32 if i<3 else 46))
            for i in range(5)],[]),
        ('two negative windows',[
            dict(kind='sell',address='x',curve_lamports=100,event_timestamp=birth+age) for age in (32,46)],[]),
        ('startup gap',[],['required window startup-censored']),
    ):
        f = behavior(events,'creator',birth,WINDOWS[60]) if not blocks else None
        signal,reasons = assess(60,f,blocks)
        fixtures.append(dict(label=label,signal=signal,reasons=reasons,features=f))
    return dict(source=str(result_path),source_capture_stop=original['capture_stop'],definitions=DEFINITION,
                enrolled=len(enrolled),historical_decisions=rows,
                frozen_partial_cases=original['historical_pilot_partial_cases'],
                hypothetical_test_fixtures=fixtures,
                comparison=comparison(enrolled,{},outcomes),
                classifications=dict(Counter(r['signal'] for r in rows)),
                note='Archive audit and synthetic rule examples only. No v1 decisions existed at the time.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--dashboard',action='store_true')
    args = parser.parse_args()
    result = replay(args.archive)
    write_report(args.output,result)
    if args.dashboard:
        write_report(ROOT/'offline-demo.json',result)
    print(json.dumps(dict(enrolled=result['enrolled'],classifications=result['classifications'])))
