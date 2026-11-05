"""One-shot prospective capture and reconciliation with independent phase caps."""
import asyncio
from collections import Counter, defaultdict
from contextlib import closing, suppress
from dataclasses import asdict
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import time

from .audit import write_report
from .decode import VERSION, sig, success, valid
from .probe import (Experiment, ProbePlan, JournalWriteError, FEED, identity, percentile,
                    reconcile, validation_statistics, websocket, reject_json_constant)
from .provisional_health import subscription_health, transport_health
from .rpc import RPC, Halt, RequestFailed, read_key
from .store import STATE, atomic, connect, dumps

PLAN = ProbePlan(24, 72, 8, 1200, 60_000_000, 1300, 12)
PHASES = {'stream': (1300, 1), 'control': (0, 144), 'creation': (72, 72),
          'delivery': (1920, 192), 'diagnostic': (8, 8), 'outcome': (1920, 192),
          'watermark': (8, 8)}
CREDITS, OPERATIONS = map(sum, zip(*PHASES.values()))
LIVE = STATE/'prospective-live.json'
CHECKPOINTS = (30, 60)
HORIZONS = (60, 180)
PAGE_CAP = 12
OUTCOME_END = 246
WARMUP = 5
FRESHNESS = 10


class PhaseLedger:
    def __init__(self, db):
        self.db = db
        db.execute('CREATE TABLE IF NOT EXISTS prospective_phase ('
                   'id INTEGER PRIMARY KEY REFERENCES usage(id), phase TEXT NOT NULL)')

    def totals(self):
        rows = {row[0]: (row[1], row[2]) for row in self.db.execute(
            'SELECT phase, SUM(credits), COUNT(*) FROM prospective_phase JOIN usage USING(id) GROUP BY phase')}
        return {phase: dict(credits=rows.get(phase, (0, 0))[0], operations=rows.get(phase, (0, 0))[1],
                           credit_cap=cap[0], operation_cap=cap[1]) for phase, cap in PHASES.items()}

    def reserve(self, phase, method, key, credits):
        if not self.db.in_transaction:
            with atomic(self.db):
                return self.reserve(phase, method, key, credits)
        cap_c, cap_n = PHASES[phase]
        c, n = self.db.execute(
            'SELECT COALESCE(SUM(credits),0), COUNT(*) FROM prospective_phase JOIN usage USING(id) WHERE phase=?',
            (phase,)).fetchone()
        all_c, all_n = self.db.execute('SELECT COALESCE(SUM(credits),0),COUNT(*) FROM usage').fetchone()
        if n >= cap_n or c+credits > cap_c or all_n >= OPERATIONS or all_c+credits > CREDITS:
            raise Halt('prospective_'+phase+'_cap')
        row = self.db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                              (method,key,time.time(),credits,'reserved')).lastrowid
        self.db.execute('INSERT INTO prospective_phase VALUES(?,?)',(row,phase))
        return row


def trade_key(event):
    return event['signature'], event['slot'], *identity(event)


def features(events, born, decision, creator, timestamp):
    ordered = [row for row in events if born <= row[timestamp] < born+decision]
    previously_bought = set()
    buckets = defaultdict(list)
    for row in ordered:
        address = row['address']
        role = ('repeat_buy' if row['kind']=='buy' else 'prior_buyer_sell') if address in previously_bought else None
        if row['kind']=='buy':
            previously_bought.add(address)
        buckets[(row[timestamp]-born)//30].append((row,role))

    def summarize(entries):
        buys, sells = Counter(), Counter()
        roles = defaultdict(Counter)
        counts = Counter()
        for row,role in entries:
            amount = int(row['curve_lamports'])
            (buys if row['kind']=='buy' else sells)[row['address']] += amount
            counts[row['kind']] += 1
            if role:
                counts[role] += 1
                roles[role][row['address']] += amount
        gross = sum(buys.values())
        return dict(buys=counts['buy'], sells=counts['sell'], distinct_buyers=len(buys),
                    non_creator_buyers=(sum(a!=creator for a in buys) if creator else None),
                    distinct_sellers=len(sells), buy_lamports=gross, sell_lamports=sum(sells.values()),
                    net_lamports=gross-sum(sells.values()),
                    top_buyer_fraction=max(buys.values())/gross if gross else None,
                    repeat={role: dict(instructions=counts[role],addresses=len(roles[role]),
                                       lamports=sum(roles[role].values()))
                            for role in ('repeat_buy','prior_buyer_sell')})
    return dict(bins=[summarize(buckets[i]) for i in range(decision//30)],
                total=summarize([entry for i in range(decision//30) for entry in buckets[i]]))


class Prospective(Experiment):
    def __init__(self, db, key, journal, ledger, live=LIVE):
        super().__init__(db,key,journal,live_status=live,config=PLAN)
        self.ledger = ledger
        self.phase = 'creation'
        self.rpc = RPC(db,key,attempts=1,reserve=lambda method,k,c:ledger.reserve(self.phase,method,k,c))
        self.versions = defaultdict(list)
        self.feed_counts = Counter()
        self.extra = {}
        self.clock_offset = time.time()-time.monotonic()

    async def send(self, socket, payload):
        if self.stream_stop.is_set():
            return
        usage = self.ledger.reserve('control',payload['method'],str(payload['id']),0)
        self.messages_sent += 1
        await socket.send(dumps(payload))
        self.db.execute("UPDATE usage SET status='sent' WHERE id=?",(usage,))

    async def publish_status(self, state):
        await super().publish_status(state)
        if self.live_status is None or self.status_write_failed:
            return
        summary = dict(state=state, updated_at=time.time(), capture_stop=self.stop_reason,
                       enrolled=len(self.eligible), target=PLAN.target, observed_bytes=self.bytes,
                       acknowledgements=self.acks, decode_failures=sum(self.invalid.values()),
                       truncated=sum(self.truncated.values()), ledger=self.ledger.totals(), **self.extra)
        try:
            await asyncio.to_thread(write_report,self.live_status.with_name('prospective-status.json'),summary)
        except OSError:
            self.status_write_failed = True

    async def discover(self, stream):
        try:
            async with websocket(FEED,open_timeout=7,close_timeout=1,max_size=65536) as feed:
                self.record('discovery_open',received=time.time(),cursor=None)
                await feed.send(dumps({'method':'subscribeNewToken'}))
                while not self.stream_stop.is_set():
                    raw = await feed.recv()
                    received = time.time()
                    try:
                        data = json.loads(raw,parse_constant=reject_json_constant)
                    except (ValueError,UnicodeError):
                        self.failure('discovery','invalid_json',received)
                        continue
                    if not isinstance(data,dict) or data.get('txType')!='create':
                        continue
                    mint,curve,signature = (data.get(k) for k in ('mint','bondingCurveKey','signature'))
                    reason = None
                    if data.get('pool')!='pump' or data.get('is_mayhem_mode') is not False:
                        reason = 'feed_variant_excluded'
                    elif not all((valid(mint,32),valid(curve,32),valid(signature,64))):
                        reason = 'invalid_hint'
                    elif any(x['mint']==mint for x in self.candidates):
                        reason = 'duplicate_hint'
                    if reason:
                        self.feed_counts[reason] += 1
                        self.record('excluded_hint',received=received,mint=mint,signature=signature,reason=reason)
                        continue
                    if len(self.eligible)>=PLAN.target:
                        self.enrollment_stop = 'cohort_target'
                    elif len(self.candidates)>=PLAN.candidates:
                        self.enrollment_stop = 'candidate_limit'
                    elif sum(x['state']=='unverified' for x in self.candidates)>=PLAN.pending_limit:
                        self.enrollment_stop = 'pending_subscription_limit'
                    if self.enrollment_stop:
                        self.record('enrollment_cutoff',received=received,reason=self.enrollment_stop,next_mint=mint)
                        break
                    creator = data.get('traderPublicKey')
                    item = dict(mint=mint,curve=curve,signature=signature,feed_received=received,
                                provisional_born=int(received),hint_creator=creator if valid(creator,32) else None,
                                name=data.get('name') if isinstance(data.get('name'),str) else None,
                                request=len(self.candidates)+1,state='unverified')
                    self.candidates.append(item)
                    self.record('creation_hint',received=received,**item)
                    self.materialize(item)
                    self.pending.put_nowait(item)
                    item['subscribe_sent'] = time.time()
                    self.record('subscribe_attempt',received=item['subscribe_sent'],mint=mint,request=item['request'])
                    await self.send(stream,{'jsonrpc':'2.0','id':item['request'],'method':'logsSubscribe',
                                            'params':[{'mentions':[curve]},{'commitment':'processed'}]})
        except JournalWriteError:
            return
        except Exception as exc:
            if not self.stream_stop.is_set():
                self.stop_reason = 'discovery_'+type(exc).__name__
                self.stream_stop.set()
        finally:
            self.feed_ended = True
            self.pending.put_nowait(None)

    async def receive(self, socket):
        try:
            while not self.stream_stop.is_set():
                raw = await socket.recv(decode=False)
                received, monotonic = time.time(), time.monotonic()
                self.bytes += len(raw)
                if monotonic >= self.deadline or self.bytes > PLAN.byte_limit:
                    self.stop_reason = 'byte_limit' if self.bytes > PLAN.byte_limit else 'time_limit'
                    self.record('overflow_frame',received=received,monotonic=monotonic,frame_bytes=len(raw))
                    self.stream_stop.set()
                    break
                raw = raw.replace(self.key.encode(),b'[REDACTED]')
                try:
                    msg = json.loads(raw,parse_constant=reject_json_constant)
                except (ValueError,UnicodeError):
                    self.record('malformed_stream_frame',received=received,monotonic=monotonic,
                                raw_base64=base64.b64encode(raw).decode())
                    self.failure('ingestion','invalid_json',received)
                else:
                    self.record('stream_message',received=received,monotonic=monotonic,payload=msg)
                    item = self.ingest(msg,received)
                    if item is not None and item.get('subscription_error'):
                        self.stop_reason = 'subscription_rejected'
                        self.stream_stop.set()
                    elif item is not None and item.get('state')=='unsupported':
                        await self.unsubscribe(socket,item)
                    elif item is not None:
                        self.materialize(item)
                if self.bytes>=PLAN.byte_limit:
                    self.stop_reason='byte_limit'
                    self.stream_stop.set()
        except JournalWriteError:
            return
        except Exception as exc:
            if not self.stream_stop.is_set():
                self.stop_reason = 'stream_'+type(exc).__name__
                self.stream_stop.set()
                self.transport_event('disconnected')

    def record(self, record_type, **data):
        super().record(record_type,**data)
        if record_type=='verified_launch':
            item = self.eligible[-1]
            self.materialize(item)

    def event_persisted(self, item, event):
        self.record('processing_clock',mint=item['mint'],signature=event['signature'],
                    ordinal=event['ordinal'],received=event['received'],decoded_at=event['decoded_at'],
                    persisted_at=event['persisted_at'])
        self.materialize(item)

    def materialize(self, item):
        mint = item['mint']
        born = item.get('chain_time',item['provisional_born'])
        creator = item.get('creator',item['hint_creator'])
        ack = item.get('ack')
        events = [row for row in self.provisional_events[mint]
                  if ack is not None and row['received']>=ack+WARMUP
                  and not row['truncated'] and not row['malformed']]
        for decision in CHECKPOINTS:
            if time.time()>max(born,item['provisional_born'])+decision+65:
                continue
            f = features(events,born,decision,creator,'event_timestamp')
            version = dict(mint=mint,decision=decision,born=born,creator=creator,
                           eligibility=item['state'],features=f,event_prefix=len(self.provisional_events[mint]),
                           materialized_at=time.time())
            self.record('feature_version',**version)
            version['ready_at'] = time.time()
            self.record('feature_commit',mint=mint,decision=decision,ready_at=version['ready_at'],
                        materialized_at=version['materialized_at'])
            self.versions[(mint,decision)].append(version)


class History:
    def __init__(self, item, scope, low, high):
        self.item, self.scope = item, scope
        self.low, self.high = low, high
        self.txs = {}
        self.cursor = None
        self.cursors = set()
        self.keys = []
        self.attempts = 0
        self.last_order = None
        self.last_age = low
        self.status = 'pending'

    @property
    def end(self):
        if self.status=='terminal':
            return self.high
        if self.status in ('page_cap','outcome_budget','request_error'):
            return self.last_age
        return self.low

    async def page(self, experiment):
        item = self.item
        born = item['chain_time']
        options = dict(transactionDetails='full',sortOrder='asc',limit=100,commitment='finalized',
            encoding='jsonParsed',maxSupportedTransactionVersion=1,
            filters=dict(blockTime=dict(gte=born+self.low,lt=born+self.high),slot=dict(gte=item['slot']),
                         status='succeeded',tokenAccounts='none'))
        if self.cursor:
            options['paginationToken'] = self.cursor
        self.attempts += 1
        try:
            result,received,key = await experiment.rpc.call('getTransactionsForAddress',[item[self.scope],options])
        except (Halt,RequestFailed) as exc:
            self.status = 'outcome_budget' if str(exc)=='prospective_outcome_cap' else 'request_error'
            return
        self.keys.append(key)
        experiment.record('outcome_page',mint=item['mint'],scope=self.scope,received=received,
                          cache_key=key,count=len(result['data']),cursor=self.cursor)
        try:
            for tx in result['data']:
                signature = sig(tx)
                order = tx['slot'],tx['transactionIndex']
                age = tx['blockTime']-born
                if (not valid(signature,64) or not success(tx) or not self.low<=age<self.high
                    or not all(type(part) is int for part in order) or order[0]<item['slot']):
                    raise ValueError('invalid_row')
                if signature in self.txs:
                    if self.txs[signature]!=tx:
                        raise ValueError('conflicting_row')
                    continue
                if (self.last_order and order<=self.last_order) or age<self.last_age:
                    raise ValueError('invalid_order')
                self.txs[signature] = tx
                self.last_order, self.last_age = order, age
            next_cursor = result.get('paginationToken')
            if not next_cursor:
                self.status = 'terminal'
            elif not isinstance(next_cursor,str) or next_cursor in self.cursors or not result['data']:
                self.status = 'invalid_cursor'
            else:
                self.cursors.add(next_cursor)
                self.cursor = next_cursor
                if self.attempts>=PAGE_CAP:
                    self.status = 'page_cap'
        except (KeyError,ValueError,IndexError,TypeError):
            self.status = 'invalid_page'

    def evidence(self):
        return dict(status=self.status,requested=self.attempts,retrieved=len(self.keys),
                    verified_prefix_end=self.end,cache_keys=self.keys)


async def watermark(exp):
    if not exp.eligible:
        return dict(status='no_enrollment')
    required = max(row['chain_time'] for row in exp.eligible)+OUTCOME_END
    await asyncio.sleep(max(0,required+45-time.time()))
    exp.phase = 'watermark'
    tries = []
    for attempt in range(4):
        try:
            slot,_,_ = await exp.rpc.call('getSlot',[{'commitment':'finalized'}],unique=attempt)
            stamp,at,_ = await exp.rpc.call('getBlockTime',[slot],unique=attempt)
            tries.append(dict(slot=slot,block_time=stamp,received=at))
            if stamp>=required:
                return dict(status='past_boundary',required=required,tries=tries)
        except Halt as exc:
            tries.append(dict(error=str(exc)))
            break
        except RequestFailed as exc:
            tries.append(dict(error=str(exc)))
        if attempt<3:
            await asyncio.sleep(15)
    return dict(status='unproven',required=required,tries=tries)


async def diagnostics(exp, comparisons):
    exp.phase = 'diagnostic'
    unresolved = sorted((u for row in comparisons for u in row['updates'] if u['state']=='unresolved_absence'),
                        key=lambda u:u['provisional']['received'])
    by_mint = {item['mint']:item for item in exp.eligible}
    tried = set()
    for update in unresolved:
        event = update['provisional']
        signature = event['signature']
        if len(tried)>=8 and signature not in tried:
            continue
        tried.add(signature)
        try:
            tx,received,key = await exp.rpc.call('getTransaction',[signature,
                {'commitment':'finalized','encoding':'jsonParsed','maxSupportedTransactionVersion':1}],nullable=True)
        except (Halt,RequestFailed) as exc:
            update['diagnostic'] = dict(reason=str(exc))
            continue
        update['diagnostic'] = dict(received=received,cache_key=key)
        if tx and sig(tx)==signature and type(tx.get('blockTime')) is int:
            born = by_mint[event['mint']]['chain_time']
            age = tx['blockTime']-born
            update['diagnostic'].update(age=age,slot=tx.get('slot'))
            if not success(tx):
                update['state'] = 'finalized_failed'
            elif not 0<=age<60:
                update['state'] = 'outside_reference_window_verified'


async def reconcile_all(exp):
    comparison, references = [], {}
    exp.phase = 'delivery'
    for item in exp.eligible:
        mint = item['mint']
        if exp.fatal == 'journal_write_failure':
            status,txs,events = 'journal_unavailable',{},[]
        else:
            status,txs,events = await exp.reference(item)
        result,_ = reconcile(item,status,txs,events,exp.provisional_events[mint],exp.closed_at)
        result.update(acknowledged_at=item.get('ack'),truncated_notifications=exp.truncated[mint],
                      invalid_notifications=exp.invalid[mint])
        comparison.append(result)
        references[mint] = status,txs,events
        exp.extra['delivery_reconciled'] = len(comparison)
        await exp.publish_status('delivery_reconciliation')
    if exp.fatal == 'journal_write_failure':
        return comparison,references,{item['mint']:(History(item,'curve',60,OUTCOME_END),
            History(item,'mint',0,OUTCOME_END)) for item in exp.eligible},dict(status='journal_unavailable')
    await diagnostics(exp,comparison)
    for result in comparison:
        for update in result['updates']:
            exp.record('reconciliation',observed_at=time.time(),mint=result['mint'],**update)
    exp.extra['stage'] = 'finality_watermark'
    await exp.publish_status('waiting_for_finality')
    verified_watermark = await watermark(exp)
    exp.phase = 'outcome'
    histories = {item['mint']:(History(item,'curve',60,OUTCOME_END), History(item,'mint',0,OUTCOME_END))
                 for item in exp.eligible}
    pending = [history for pair in histories.values() for history in pair]
    if verified_watermark['status']!='past_boundary':
        for history in pending:
            history.status = 'finality_unproven'
        pending = []
    while pending:
        for history in pending:
            if exp.ledger.totals()['outcome']['operations']>=PHASES['outcome'][1]:
                history.status = 'outcome_budget'
            else:
                await history.page(exp)
        pending = [history for history in pending if history.status=='pending']
        exp.extra.update(stage='outcome_history',pending_history_scopes=len(pending))
        await exp.publish_status('outcome_reconciliation')
    return comparison,references,histories,verified_watermark


def coverage(item, exp, decision, comparison, warmup=WARMUP, freshness=FRESHNESS):
    born = item['chain_time']
    mint = item['mint']
    cutoff = born+decision
    ack = item.get('ack')
    versions = exp.versions[(mint,decision)]
    clean = [v for v in versions if v['ready_at']<=min(cutoff,v['born']+decision)]
    version = clean[-1] if clean else None
    markers = exp.transport_markers
    transport = transport_health(markers,exp.transport_traffic,cutoff,freshness)
    subscription = subscription_health(ack,item.get('unsubscribe_sent'),item.get('rejected_at'),markers,cutoff)
    pipeline_gap = any(f.get('mint') in (None,mint) and
                       (f.get('received') is None or (ack or born)<=f['received']<cutoff)
                       and f['stage'] not in ('status','discovery') for f in exp.failures)
    observed = []
    if version:
        observed = [row for row in exp.provisional_events[mint][:version['event_prefix']]
                    if ack is not None and row['received']>=ack+WARMUP and not row['truncated']
                    and not row['malformed'] and born<=row['event_timestamp']<cutoff
                    and row['persisted_at']<=version['ready_at']]
    final = [u['finalized'] for u in comparison.get('updates',[]) if 'finalized' in u and
             born<=u['finalized']['block_time']<cutoff]
    same_order = [trade_key(x) for x in observed]==[trade_key(x) for x in final]
    reference_complete = comparison.get('status')=='terminal'
    all_inputs_verified = bool(reference_complete and version and version['born']==born
                               and version['creator']==item['creator'] and same_order)
    startup = ack is None or ack+warmup>born
    uninterrupted = (ack is not None and transport=='healthy' and subscription=='acknowledged'
                     and not pipeline_gap and exp.closed_at>=cutoff
                     and not any(ack<=m['received']<=cutoff and m['state'] in ('closed','disconnected')
                                 for m in markers))
    f = version['features'] if version else None
    bins = f['bins'] if f else []
    usable = bool(f and uninterrupted and ack+warmup<born+30 and
                  all(b['buys']+b['sells'] or not startup or i>0 for i,b in enumerate(bins)))
    # A retrospectively verified quiet opening remains censored in the actual frame.
    strict = bool(usable and all_inputs_verified)
    patterns = {}
    if decision==60:
        for key,value in (
            ('participation',None if not f or f['total']['non_creator_buyers'] is None
                             else f['total']['non_creator_buyers']>=5),
            ('persistence',all(b['net_lamports']>0 for b in bins) if f else None),
        ):
            patterns[key] = dict(status=('present' if value else 'absent') if strict and value is not None else 'unavailable',
                                 observed=('present' if value else 'absent') if usable and value is not None else 'unavailable')
    eligibility = {}
    for policy in ('provisional','finalized'):
        versions_for_policy = [v for v in versions if policy=='provisional' or v['eligibility']=='eligible']
        ready = version and (policy=='provisional' or version['eligibility']=='eligible')
        late = next((v['ready_at'] for v in versions_for_policy if v['ready_at']>cutoff
                     and (v['features']['total']['buys']+v['features']['total']['sells'])),None)
        eligibility[policy] = dict(status='on_time' if usable and ready else ('late' if late else 'unavailable'),
                                   delay_seconds=round(late-cutoff,4) if late and not (usable and ready) else None)
    return dict(decision=decision,finalized_cutoff=cutoff,version=version,transport=transport,
                subscription=subscription,pipeline_gap=pipeline_gap,opening_startup_censored=startup,
                activity=('trades_observed' if observed else
                          'quiet_verified_retrospectively' if reference_complete and not final else 'unknown'),
                observed_ids=[trade_key(x)+(x['ordinal'],) for x in observed],
                reference_complete=reference_complete,full_inputs_verified=strict,
                observed_only=usable and not strict,eligibility=eligibility,patterns=patterns,
                retrospective=features(final,born,decision,item['creator'],'block_time') if reference_complete else None)


def sensitivity(exp, comparisons):
    # A separate receipt/readiness audit. The registered five-second frames stay frozen.
    grid = []
    for warmup in (0,5,10):
        for freshness in (5,10,20):
            matched = reference = transactions = active = healthy_frames = 0
            for item,row in zip(exp.eligible,comparisons):
                ack = item.get('ack')
                if ack is None:
                    continue
                warm = ack+warmup
                healthy_frames += sum(warm<item['chain_time']+age<=exp.closed_at and
                    transport_health(exp.transport_markers,exp.transport_traffic,item['chain_time']+age,freshness)=='healthy' and
                    subscription_health(ack,item.get('unsubscribe_sent'),item.get('rejected_at'),
                                        exp.transport_markers,item['chain_time']+age)=='acknowledged'
                    for age in CHECKPOINTS)
                if row['status']!='terminal':
                    continue
                expected = [u for u in row['updates'] if u.get('finalized',{}).get('block_time',0)>=warm]
                signatures = {u['finalized']['signature'] for u in expected}
                reference += len(expected)
                transactions += len(signatures)
                active += bool(signatures)
                matched += sum(u['state']=='promoted' and u['provisional']['received']>=warm and
                               not u['provisional']['truncated'] and not u['provisional']['malformed'] for u in expected)
            grid.append(dict(warmup=warmup,telemetry_age=freshness,planned_frames=2*len(exp.eligible),
                             healthy_post_warmup_frames=healthy_frames,active_launches=active,
                             reference_transactions=transactions,reference_events=reference,matched_events=matched))
    return grid


def price_interval(timeline, end, start, finish, migration):
    from fractions import Fraction
    if migration is not None and migration<finish:
        return dict(status='migration_or_curve_completion',reason='recorded_transition',age=migration)
    if end<finish:
        return dict(status='insufficient_history',reason='verified_prefix_short')
    prior = [row for row in timeline if row['age']<start]
    interval = [row for row in timeline if start<=row['age']<finish]
    baseline = prior[-1] if prior else None
    invalid = next((r for r in interval if 'barrier' in r),None)
    if invalid is None and baseline and 'barrier' in baseline:
        invalid = baseline
    if invalid:
        kind,reason = invalid['barrier']
        return dict(status='unsupported_transition_or_configuration' if kind=='transition' else 'insufficient_history',
                    reason=reason,age=invalid['age'],signature=invalid['signature'])
    if not baseline:
        return dict(status='insufficient_history',reason='no_verified_anchor')
    endpoint = interval[-1] if interval else baseline
    change = Fraction(*endpoint['reserves'])/Fraction(*baseline['reserves'])-1
    return dict(status='verified_unchanged_state' if baseline['reserves']==endpoint['reserves'] else 'verified_changed_state',
                change_bps=float(change*10_000),price_direction='up' if change>0 else 'down' if change<0 else 'equal',
                baseline=baseline,endpoint=endpoint)


EXECUTION = dict(position_lamports=50_000_000,entry_delay_seconds=5,exit_delay_seconds=5,
                 base_fee_lamports_per_leg=5_000,priority_fee_lamports=0,tip_lamports=0,
                 include_pump_fees_in_entry_spend=True,requires_existing_compatible_token_account=True,
                 route='same supported curve',historical_global_fee_config_scan=False)
BASELINE = dict(price='all enrolled eligible launches at the same checkpoint and horizon',
                companion='same-checkpoint classifiable baseline and separate absent and unavailable strata',
                shadow='same schedule and position across comparable on-time opportunities',
                retrospective='separate descriptive reconstruction only')


def hypothetical(delayed_state, historical_fees=None, real_reserves=None):
    """Quote a finite position only if both legs' historical fee and reserve inputs are proven."""
    if not delayed_state['status'].startswith('verified'):
        return dict(status='unavailable',reason=delayed_state['status'])
    if historical_fees is None:
        return dict(status='unavailable',reason='historical_fee_schedule_and_permissions_unverified')
    if real_reserves is None:
        return dict(status='unavailable',reason='historical_real_reserves_unverified')

    def fees(amount, rates):
        return sum((amount*rate+9_999)//10_000 for rate in rates)
    buy_fees,sell_fees = historical_fees
    spend = EXECUTION['position_lamports']
    net = spend*10_000//(10_000+sum(buy_fees))
    net -= max(0,net+fees(net,buy_fees)-spend)
    if net<=1:
        return dict(status='unavailable',reason='entry_budget_too_small')
    sol,tokens = delayed_state['baseline']['reserves']
    bought = (net-1)*tokens//(sol+net-1)
    if bought<=0 or bought>real_reserves[0]:
        return dict(status='unavailable',reason='insufficient_real_token_reserves')
    sol,tokens = delayed_state['endpoint']['reserves']
    gross = bought*sol//(tokens+bought)
    if gross<=0 or gross>real_reserves[1]:
        return dict(status='unavailable',reason='insufficient_real_sol_reserves')
    cost = net+fees(net,buy_fees)+EXECUTION['base_fee_lamports_per_leg']
    exit_sol = gross-fees(gross,sell_fees)-EXECUTION['base_fee_lamports_per_leg']
    return dict(status='modeled',entry_lamports=cost,exit_lamports=exit_sol,
                net_lamports=exit_sol-cost,net_return=(exit_sol-cost)/cost)


def reconstruction(item, reference, histories):
    import sys
    from .decode import decode
    # These are the fingerprinted exploratory reserve verification functions.
    sys.path.insert(0,str(STATE))
    from pilot_state_reconstruction import classify, reconstruct
    status,opening,_ = reference
    tail,mint = histories
    curve = opening | tail.txs
    end = min(tail.end,mint.end) if status=='terminal' else 0
    if item['signature'] not in opening or item['signature'] not in mint.txs:
        end = 0
    work = []
    migration = None
    born = item['chain_time']
    first = opening.get(item['signature'])
    anchor_order = (first['slot'],first['transactionIndex']) if first else (item['slot'],0)
    for signature,tx in sorted((mint.txs|curve).items(),key=lambda row:(row[1]['slot'],row[1]['transactionIndex'])):
        age = tx['blockTime']-born
        if (tx['slot'],tx['transactionIndex'])<anchor_order:
            continue
        try:
            events = decode(tx,item)
            if any(e[2] in ('migration','migration_instruction','curve_complete') for e in events):
                migration = age if migration is None else min(age,migration)
            if age>=end:
                continue
            if signature in mint.txs and signature in curve and mint.txs[signature]!=curve[signature]:
                anchors,barrier = [],('insufficient','conflicting_cross_scope_transaction')
            else:
                anchors,barrier = classify(item,tx,signature in curve)
        except (KeyError,ValueError,TypeError,IndexError,AttributeError):
            if age>=end:
                continue
            anchors,barrier = [],('insufficient','unverifiable_instruction_or_reserves')
        work.append((age,signature,anchors,barrier))
    return reconstruct(work),end,migration


def distribution(values):
    if not values:
        return dict(n=0)
    import statistics
    quartiles = statistics.quantiles(values,n=4,method='inclusive') if len(values)>1 else values*3
    return dict(n=len(values),minimum=min(values),q1=quartiles[0],median=quartiles[1],q3=quartiles[2],maximum=max(values))


def result_table(launches):
    table = []
    for decision in CHECKPOINTS:
        frames = [launch['checkpoints'][str(decision)] for launch in launches]
        cohorts = {'eligible_baseline': frames}
        if decision==60:
            for pattern in ('participation','persistence'):
                cohorts[pattern+'_classifiable_baseline'] = [f for f in frames if f['patterns'][pattern]['status']!='unavailable']
                for status in ('present','absent','unavailable'):
                    cohorts[pattern+'_'+status] = [f for f in frames if f['patterns'][pattern]['status']==status]
                for status in ('present','absent'):
                    cohorts[pattern+'_observed_only_'+status] = [f for f in frames if f['observed_only'] and
                                                                 f['patterns'][pattern]['observed']==status]
        for horizon in HORIZONS:
            for group,items in cohorts.items():
                outcomes = [f['outcomes'][str(horizon)] for f in items]
                prices = [o['price'] for o in outcomes]
                price_moves = [p['change_bps'] for p in prices if 'change_bps' in p]
                models = [o['execution'] for o in outcomes]
                table.append(dict(decision=decision,horizon=horizon,group=group,launches=len(items),
                    price_status=dict(Counter(p['status'] for p in prices)),
                    price_missing_reasons=dict(Counter(p['reason'] for p in prices if 'reason' in p)),
                    directions=dict(Counter(p['price_direction'] for p in prices if 'price_direction' in p)),
                    price_bps=distribution(price_moves),price_missing_rate=(1-len(price_moves)/len(items)) if items else None,
                    shadow_net_return=distribution([m['net_return'] for m in models if m['status']=='modeled']),
                    shadow_missing_reasons=dict(Counter(m['reason'] for m in models if 'reason' in m))))
    return table


def summarize(exp, comparisons, references, histories):
    launches = []
    for item,result in zip(exp.eligible,comparisons):
        mint = item['mint']
        scopes = histories[mint]
        timeline,end,migration = reconstruction(item,references[mint],scopes)
        frames = {}
        for decision in CHECKPOINTS:
            frame = coverage(item,exp,decision,result)
            frame['outcomes'] = {}
            for horizon in HORIZONS:
                price = price_interval(timeline,end,decision,decision+horizon,migration)
                delayed = price_interval(timeline,end,decision+5,decision+horizon+5,migration)
                execution = hypothetical(delayed) if frame['eligibility']['provisional']['status']=='on_time' else dict(
                    status='unavailable',reason='no_on_time_feature')
                frame['outcomes'][str(horizon)] = dict(price=price,execution=execution)
            frames[str(decision)] = frame
        launches.append(dict(mint=mint,name=item['name'],receipt=item['feed_received'],ack=item.get('ack'),
            finalized_creation_at=item['verified_received'],opening_reference=result['status'],
            startup_misses=result['startup_misses'],startup_ambiguous_misses=result['startup_ambiguous_misses'],
            truncated=result['truncated_notifications'],decode_failures=result['invalid_notifications'],
            tail=scopes[0].evidence(),mint_history=scopes[1].evidence(),
            verified_prefix_age=end,migration_age=migration,checkpoints=frames))
    return launches,result_table(launches)


def report_md(data):
    from datetime import datetime, timezone
    delivery = data['delivery']
    count = data['enrolled']
    reserve = data['credits_reserved']
    operations = data['operations_reserved']
    timing = delivery['delivery_seconds']
    percent = lambda value: '—' if value is None else f'{100*value:.2f}%'
    delay = lambda value: '—' if value is None else f'{value:.3f}'
    lines = ['# Integrated prospective launch experiment','',
             f"Run {data['run_id']} · {datetime.fromtimestamp(data['finished_at'],timezone.utc).isoformat(timespec='seconds')}",'',
             f"**Enrollment {count}/24. Delivery {delivery['outcome'].replace('_',' ')}.** "
             f"Capture stop was `{data['capture_stop']}`. The isolated ledger reserved **{reserve:,}/5,228 credits** "
             f"and **{operations}/617 operations**. Observed streaming payload was {data['observed_bytes']:,} bytes.",'',
             '## Delivery validation','',
             f"{delivery['reference_transactions']} finalized post-warm-up trade transactions across "
             f"{delivery['active_launches']} active launches met the reference filters. "
             f"The registered floors were 120 trades and 12 active launches. "
             f"{delivery['matched_events']}/{delivery['reference_events']} reference events matched "
             f"({percent(delivery['operational_recall'])}). Median/p95 receipt delay was "
             f"{delay(timing['median'])}/{delay(timing['p95'])} s.",'',
             f"Startup misses {data['startup_misses']} · same-second ambiguous misses {data['startup_ambiguous_misses']} "
             f"· truncated notifications {data['truncated']} · failed notifications {data['failed_notifications']}. "
             f"Finalized comparison states were {data['delivery_comparison_status']}. "
             f"Correction states were {data['corrections']}.",'',
             '## Collector availability and candidate outcomes','',
             'The groups below use actual receipt and processing clocks. Startup-censored observed-only groups are separate. '
             'The all-eligible baseline includes missing outcomes. Median and quartiles use verified price outcomes only.','',
             '| Age | Horizon | Group | Launches | Up / equal / down | Missing | Price median (bps) | Modeled exits |',
             '|---:|---:|---|---:|---|---:|---:|---:|']
    for row in data['candidate_table']:
        moves,dirs = row['price_bps'],row['directions']
        lines.append(f"| {row['decision']} | +{row['horizon']} | {row['group'].replace('_',' ')} "
                     f"| {row['launches']} | {dirs.get('up',0)} / {dirs.get('equal',0)} / {dirs.get('down',0)} "
                     f"| {row['launches']-moves['n']} | {delay(moves.get('median'))} | {row['shadow_net_return']['n']} |")
    lines += ['', 'The machine-readable report includes quartiles, ranges, missingness reasons and every enrolled checkpoint.',
              '', '| Checkpoint | Provisional on time / late / unavailable | Finalized on time / late / unavailable | Full inputs verified | Observed only |',
              '|---:|---|---|---:|---:|']
    for age,row in data['coverage'].items():
        counts = lambda policy:' / '.join(str(row[policy].get(k,0)) for k in ('on_time','late','unavailable'))
        lines.append(f"| {age} | {counts('provisional')} | {counts('finalized')} | {row['full_inputs_verified']} | {row['observed_only']} |")
    lines += ['', '## Hypothetical execution','',
              'The registered model spends 0.05 SOL including curve buy fees and adds a 5,000-lamport network fee on each leg. '
              'Entry and exit are each delayed five seconds. The model assumes a compatible token account and zero priority fee or tip. '
              'It requires historical fee, permissions, and liquidity evidence at both legs.']
    reasons = Counter(o['execution']['reason'] for launch in data['launches'] for f in launch['checkpoints'].values()
                      for o in f['outcomes'].values() if o['execution']['status']=='unavailable')
    n_modes = sum(o['execution']['status']=='modeled' for launch in data['launches'] for f in launch['checkpoints'].values()
                  for o in f['outcomes'].values())
    lines += ['',f"Modeled net return was available for {n_modes}/{4*count} launch/checkpoint/horizon paths. "
              f"Unavailable reasons were {dict(reasons)}.",'',
              'The untouched cohort is separate from the 100 archived exploratory launches and their five partial cases. '
              'This experiment measures delivery and candidate evidence separately. It submits zero trades and produces no score.','']
    if data.get('error'):
        lines.extend([f"Run error `{data['error']}`. Available capture and ledger evidence is preserved.",''])
    return '\n'.join(lines)


async def collect_run(exp):
    await exp.capture()
    return await reconcile_all(exp)


def run(directory, results, credits, operations):
    if (credits,operations)!=(CREDITS,OPERATIONS):
        raise SystemExit('Expected the separate 5,228-credit and 617-operation allocation')
    from . import decode, probe, rpc
    directory = directory.resolve()
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    run_id = directory.name
    config = dict(run_id=run_id,recorded_at=time.time(),decoder=VERSION,stream=asdict(PLAN),phases=PHASES,
                  credits=CREDITS,operations=OPERATIONS,execution=EXECUTION,baseline=BASELINE,
                  outcomes={'30':[90,210],'60':[120,240]},checkpoints=CHECKPOINTS,
                  opening_windows={'30':[[0,30]],'60':[[0,30],[30,60]]},
                  launch_clock='discovery receipt rounded down as a provisional proxy until finalized creation is available',
                  definitions={'participation':'>=5 distinct non-creator buyers in [0,60)',
                               'persistence':'net pre-fee curve SOL strictly positive in [0,30) and [30,60)'},
                  delivery=dict(min_trades=120,min_active_launches=12,min_recall=.95,max_p95=5,
                                unaccounted_false_positives=0,warmup=WARMUP,telemetry_age=FRESHNESS,
                                warmup_grid=[0,5,10],telemetry_age_grid=[5,10,20]),
                  fingerprints={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                                [Path(__file__),Path(decode.__file__),Path(probe.__file__),Path(rpc.__file__),
                                 STATE/'pilot_state_reconstruction.py']})
    write_report(results.with_name('integrated-prospective-registration.json'),config)
    with (STATE/'collector.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('A collector already holds the workspace lock') from None
        with closing(connect(directory/'experiment.sqlite')) as db:
            ledger = PhaseLedger(db)
            key = read_key()
            raw = directory/'receipt-journal.jsonl'
            with raw.open('x',encoding='utf-8',buffering=1) as journal:
                stream_id = ledger.reserve('stream','prospectiveWebSocket',run_id,PLAN.stream_credits)
                exp = Prospective(db,key,journal,ledger)
                exp.extra['run_id'] = run_id
                comparisons,launches,table = [],[],[]
                watermark_status = dict(status='not_completed')
                error = None
                try:
                    comparisons,references,histories,watermark_status = asyncio.run(collect_run(exp))
                    launches,table = summarize(exp,comparisons,references,histories)
                except Exception as exc:
                    error = type(exc).__name__
                    import traceback
                    print('Experiment error:',error,flush=True)
                    for frame in traceback.extract_tb(exc.__traceback__):
                        print(f'{Path(frame.filename).name}:{frame.lineno} {frame.name}',flush=True)
                finally:
                    journal.flush()
                    os.fsync(journal.fileno())
                    db.execute('UPDATE usage SET status=? WHERE id=?',
                               ('stream_acknowledged' if exp.acks else 'stream_unverified',stream_id))
                delivery = validation_statistics(comparisons,len(exp.eligible))
                if error or exp.fatal:
                    delivery['outcome'] = 'inconclusive'
                phases = ledger.totals()
                counters = {str(age):{policy:dict(Counter(row['checkpoints'][str(age)]['eligibility'][policy]['status']
                                    for row in launches)) for policy in ('provisional','finalized')} for age in CHECKPOINTS}
                for age in counters:
                    counters[age].update(full_inputs_verified=sum(row['checkpoints'][age]['full_inputs_verified'] for row in launches),
                                         observed_only=sum(row['checkpoints'][age]['observed_only'] for row in launches))
                try:
                    partial = json.loads(results.with_name('pilot-exploratory-freeze.json').read_text())['partial_pilot_cases']
                except (OSError,KeyError,ValueError):
                    partial = []
                data = dict(run_id=run_id,registration=config,finished_at=time.time(),error=error or exp.fatal,
                            enrolled=len(exp.eligible),capture_stop=exp.stop_reason,enrollment_stop=exp.enrollment_stop,
                            observed_bytes=exp.bytes,credits_reserved=sum(x['credits'] for x in phases.values()),
                            operations_reserved=sum(x['operations'] for x in phases.values()),ledger=phases,
                            delivery=delivery,delivery_sensitivity=sensitivity(exp,comparisons),candidates=exp.candidates,excluded_hint_counts=dict(exp.feed_counts),
                            pipeline_failures=exp.failures,processing_ms={k:percentile(v) for k,v in exp.timings.items()},
                            startup_misses=sum(r['startup_misses'] for r in comparisons),
                            startup_ambiguous_misses=sum(r['startup_ambiguous_misses'] for r in comparisons),
                            truncated=sum(exp.truncated.values()),failed_notifications=exp.failed_messages,
                            corrections=dict(Counter(u['state'] for r in comparisons for u in r['updates'])),
                            delivery_comparison_status=dict(Counter(r['status'] for r in comparisons)),
                            comparisons=comparisons,watermark=watermark_status,launches=launches,coverage=counters,
                            candidate_table=table,raw_evidence=str(raw),ledger_database=str(directory/'experiment.sqlite'),
                            historical_pilot_partial_cases=partial)
                write_report(results,data)
                results.with_suffix('.md').write_text(report_md(data))
                exp.extra.update(delivery=delivery,coverage=counters,candidate_table=table,
                                 verified_prefixes=[dict(mint=r['mint'],age=r['verified_prefix_age']) for r in launches])
                asyncio.run(exp.publish_status('complete'))
                print(json.dumps(dict(enrolled=len(exp.eligible),delivery=delivery,ledger=phases,
                                      capture_stop=exp.stop_reason,error=data['error'])),flush=True)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--results',type=Path,required=True)
    parser.add_argument('--credits',type=int,required=True)
    parser.add_argument('--operations',type=int,required=True)
    args = parser.parse_args()
    run(args.directory,args.results,args.credits,args.operations)
