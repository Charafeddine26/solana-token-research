"""One bounded processed-log experiment against finalized opening curve history."""
import asyncio
import base64
import collections
import fcntl
import json
import re
import statistics
import time
from contextlib import closing, suppress
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

from websockets.asyncio.client import connect as websocket

from .audit import write_report
from .collect import FEED
from .decode import CPI, PUMP, SOL, ZERO, creation, decode, event_data, sig, success, valid
from .rpc import COST, Halt, RPC, RequestFailed, read_key
from .provisional_health import subscription_health, transport_health
from .store import MAX_CREDITS, MAX_REQUESTS, STATE, atomic, connect, dumps, partial_cases, setting

@dataclass(frozen=True)
class ProbePlan:
    target: int
    candidates: int
    pages: int
    seconds: int
    byte_limit: int
    stream_credits: int
    pending_limit: int

    @property
    def credits(self):
        return self.stream_credits+self.candidates+self.target*self.pages*COST['getTransactionsForAddress']

    @property
    def operations(self):
        return 1+3*self.candidates+self.target*self.pages


PILOT_PROBE=ProbePlan(3,15,10,180,2_000_000,100,15)
VALIDATION=ProbePlan(24,72,8,1200,20_000_000,450,12)
VALIDATION_DB=STATE/'provisional-validation.sqlite'
LIVE_STATUS = STATE/'provisional-live.json'
INVOKE = re.compile(r'Program (\S+) invoke \[(\d+)\]')
RETURN = re.compile(r'Program (\S+) (?:success|failed:.*)')

def parse_logs(logs, mint):
    stack = []
    events = []
    truncated = False
    malformed = False
    for ordinal, line in enumerate(logs):
        if line.lower().startswith('log truncated'):
            truncated = True
        match = INVOKE.fullmatch(line)
        if match:
            if int(match[2]) != len(stack) + 1:
                malformed = True
                break
            stack.append(match[1])
            continue
        match = RETURN.fullmatch(line)
        if match:
            if not stack or stack.pop() != match[1]:
                malformed = True
                break
            continue
        if not line.startswith('Program data: ') or not stack or stack[-1] != PUMP:
            continue
        try:
            name, event = event_data(CPI + base64.b64decode(line[14:], validate=True))
        except (ValueError, KeyError):
            malformed = True
            continue
        if (name == 'TradeEvent' and event.get('mint') == mint
            and event.get('quote_mint') in (SOL, ZERO) and event.get('mayhem_mode') is False
            and event.get('quote_amount') == event.get('sol_amount')):
            events.append(dict(ordinal=ordinal, kind='buy' if event['is_buy'] else 'sell', address=event['user'],
                token_raw=str(event['token_amount']), curve_lamports=str(event['quote_amount']),
                event_timestamp=event['timestamp']))
    return events, truncated, malformed or (bool(stack) and not truncated)

def budget(db, config=PILOT_PROBE):
    requests, credits = db.execute('SELECT count(*),coalesce(sum(credits),0) FROM usage').fetchone()
    return dict(required_credits=config.credits, stream_reservation=config.stream_credits, candidate_reservation=config.candidates,
                history_reservation=config.target * config.pages * 10, remaining_credits=MAX_CREDITS-credits,
                additional_credits_required=max(0, config.credits-(MAX_CREDITS-credits)),
                maximum_counted_requests=config.operations, remaining_requests=MAX_REQUESTS-requests)

def reject_json_constant(value):
    raise ValueError('Nonfinite JSON number')


class JournalWriteError(RuntimeError):
    pass


class Experiment:
    def __init__(self, db, key, journal, live_status=None, config=PILOT_PROBE):
        self.db = db
        self.config = config
        self.enrollment_stop = None
        self.rpc = RPC(db, key, attempts=1)
        self.key = key
        self.journal = journal
        self.live_status = live_status
        self.status_write_failed = False
        self.candidates = []
        self.eligible = []
        self.pending = asyncio.Queue()
        self.subscriptions = {}
        self.decode_queue = asyncio.Queue()
        self.provisional_events = collections.defaultdict(list)
        self.truncated = collections.Counter()
        self.invalid = collections.Counter()
        self.bytes = 0
        self.failed_messages = 0
        self.acks = 0
        self.messages_sent = 0
        self.feed_ended = False
        self.stream_stop = asyncio.Event()
        self.stop_reason = 'time_limit'
        self.fatal = None
        self.failures = []
        self.timings = collections.defaultdict(list)
        self.last_notification = {}
        self.notification_receipts = collections.defaultdict(list)
        self.last_success = {}
        self.transport_markers = []
        self.transport_traffic = []

    def record(self, record_type, **data):
        if 'kind' in data:
            data['trade_kind'] = data.pop('kind')
        line = dumps(dict(kind=record_type, **data)) + '\n'
        start = time.perf_counter_ns()
        try:
            written = self.journal.write(line)
            if written != len(line):
                raise OSError('Short journal write')
            self.journal.flush()
        except (OSError, ValueError) as exc:
            self.fatal = 'journal_write_failure'
            self.stop_reason = self.fatal
            self.failures.append(dict(stage='persistence', reason=type(exc).__name__,
                                      received=data.get('received'), mint=data.get('mint'),
                                      observed_at=time.time(), record_type=record_type))
            self.stream_stop.set()
            raise JournalWriteError(self.fatal) from exc
        self.timings['persist_'+record_type].append((time.perf_counter_ns()-start)/1e6)

    def failure(self, stage, reason, received, mint=None):
        entry = dict(stage=stage, reason=reason, received=received, mint=mint, observed_at=time.time())
        self.failures.append(entry)
        self.record('pipeline_error', **entry)

    def ingest(self, msg, received):
        """Validate and route one persisted frame. Invalid frames do not end capture."""
        start = time.perf_counter_ns()
        try:
            if not isinstance(msg, dict):
                self.failure('ingestion','non_object_message',received)
                return
            request_id = msg.get('id')
            if type(request_id) is int and 1 <= request_id <= len(self.candidates):
                item = self.candidates[request_id-1]
                if type(msg.get('result')) is int:
                    sub = msg['result']
                    if item.get('subscription') is None:
                        self.acks += 1
                        self.transport_traffic.append(received)
                        item.update(ack=received, subscription=sub)
                        self.subscriptions[sub] = item
                    return item
                if 'error' in msg:
                    item['subscription_error'] = True
                    item['rejected_at'] = received
                    self.failure('subscription','subscription_rejected',received,item['mint'])
                    return item
                self.failure('subscription','malformed_ack',received,item['mint'])
                return
            if msg.get('method') != 'logsNotification':
                return
            params = msg.get('params')
            if not isinstance(params, dict) or type(params.get('subscription')) is not int:
                self.failure('ingestion','malformed_notification_params',received)
                return
            item = self.subscriptions.get(params['subscription'])
            if item is None:
                self.failure('ingestion','unknown_subscription',received)
                return
            mint = item['mint']
            result = params.get('result')
            if not isinstance(result,dict) or not isinstance(result.get('value'),dict):
                self.failure('ingestion','malformed_notification_result',received,mint)
                return
            value = result['value']
            context = result.get('context')
            if (not isinstance(context,dict) or type(context.get('slot')) is not int
                or 'err' not in value or not valid(value.get('signature'),64)):
                self.failure('ingestion','malformed_notification_identity',received,mint)
                return
            self.transport_traffic.append(received)
            self.last_notification[mint] = received
            self.notification_receipts[mint].append(received)
            if value['err'] is not None:
                self.failed_messages += 1
                return
            self.last_success[mint] = received
            self.decode_queue.put_nowait((item,received,result))
        finally:
            self.timings['ingestion'].append((time.perf_counter_ns()-start)/1e6)

    def transport_event(self, state):
        marker=dict(state=state, received=time.time())
        self.transport_markers.append(marker)
        if self.fatal!='journal_write_failure':
            self.record('transport',**marker)

    async def heartbeat(self, socket):
        while not self.stream_stop.is_set():
            try:
                waiter=await socket.ping()
                await asyncio.wait_for(waiter,timeout=4)
            except Exception as exc:
                self.stop_reason='transport_heartbeat_'+type(exc).__name__
                self.stream_stop.set()
                self.transport_event('disconnected')
                return
            self.transport_event('pong')
            await asyncio.sleep(2)

    async def publish_status(self, state):
        if self.live_status is None or self.status_write_failed:
            return
        now=time.time()
        rows=[]
        for item in self.candidates:
            mint=item['mint']
            trade_receipt=max((row['received'] for row in self.provisional_events[mint]),default=None)
            rows.append(dict(mint=mint, subscription=subscription_health(item.get('ack'),item.get('unsubscribe_sent'),
                    item.get('rejected_at'),self.transport_markers,now),
                acknowledged_at=item.get('ack'),feed_received=item['feed_received'],admission=item['state'],
                last_notification=self.last_notification.get(mint),last_trade_receipt=trade_receipt,
                decode_failures=self.invalid[mint],truncated=self.truncated[mint]))
        data = dict(state=state, updated_at=now, reason=self.stop_reason if state=='stopped' else None,
                    transport=transport_health(self.transport_markers,self.transport_traffic,now,10),
                    observed_bytes=self.bytes, subscriptions=rows, pipeline_failures=self.failures.copy())
        try:
            await asyncio.to_thread(write_report,self.live_status,data)
        except OSError as exc:
            self.status_write_failed = True
            try:
                self.failure('status',type(exc).__name__,time.time())
            except JournalWriteError:
                pass

    async def send(self, socket, payload):
        if self.stream_stop.is_set():
            return
        self.messages_sent += 1
        self.db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
            ('probeWebSocketControl',str(payload['id']),time.time(),0,'sent'))
        await socket.send(dumps(payload))

    async def discover(self, stream):
        try:
            async with websocket(FEED, open_timeout=7, close_timeout=1, max_size=65536) as feed:
                await feed.send(dumps({'method':'subscribeNewToken'}))
                while not self.stream_stop.is_set() and len(self.candidates)<self.config.candidates and len(self.eligible)<self.config.target:
                    raw = await feed.recv()
                    received = time.time()
                    try:
                        data = json.loads(raw,parse_constant=reject_json_constant)
                    except (ValueError,UnicodeError):
                        self.failure('discovery','invalid_json',received)
                        continue
                    if not isinstance(data, dict) or data.get('txType')!='create':
                        continue
                    mint, curve, signature = (data.get(k) for k in ('mint','bondingCurveKey','signature'))
                    if (data.get('pool')!='pump' or data.get('is_mayhem_mode') is not False
                        or not valid(mint,32) or not valid(curve,32) or not valid(signature,64)
                        or any(x['mint']==mint for x in self.candidates)):
                        continue
                    if sum(x['state']=='unverified' for x in self.candidates)>=self.config.pending_limit:
                        self.enrollment_stop='pending_subscription_limit'
                        self.record('enrollment_cutoff',received=received,reason=self.enrollment_stop,next_mint=mint)
                        break
                    item = dict(mint=mint, curve=curve, signature=signature, feed_received=received,
                                request=len(self.candidates)+1, state='unverified')
                    self.candidates.append(item)
                    self.record('creation_hint', received=received, mint=mint, curve=curve, signature=signature)
                    self.pending.put_nowait(item)
                    item['subscribe_sent'] = time.time()
                    await self.send(stream, {'jsonrpc':'2.0','id':item['request'],'method':'logsSubscribe',
                        'params':[{'mentions':[curve]}, {'commitment':'processed'}]})
        except JournalWriteError:
            return
        except Exception as e:
            self.stop_reason = 'discovery_'+type(e).__name__
            self.stream_stop.set()
        finally:
            self.feed_ended = True
            self.pending.put_nowait(None)

    async def receive(self, socket):
        try:
            while not self.stream_stop.is_set() and self.bytes<self.config.byte_limit:
                raw = await socket.recv(decode=False)
                received = time.time()
                self.bytes += len(raw)
                if time.monotonic()>=self.deadline:
                    break
                if self.bytes>self.config.byte_limit:
                    self.stop_reason = 'byte_limit'
                    self.record('overflow_frame', received=received, frame_bytes=len(raw))
                    self.stream_stop.set()
                    break
                try:
                    msg = json.loads(raw.replace(self.key.encode(), b'[REDACTED]'),parse_constant=reject_json_constant)
                except (ValueError,UnicodeError):
                    self.failure('ingestion','invalid_json',received)
                    continue
                self.record('stream_message', received=received, payload=msg)
                item = self.ingest(msg,received)
                if item is not None and item.get('subscription_error'):
                    self.stop_reason = 'subscription_rejected'
                    self.stream_stop.set()
                elif item is not None and item.get('state')=='unsupported':
                    await self.unsubscribe(socket,item)
                if self.bytes>=self.config.byte_limit:
                    self.stop_reason='byte_limit'
                    self.stream_stop.set()
        except JournalWriteError:
            return
        except Exception as e:
            self.stop_reason = 'stream_'+type(e).__name__
            self.stream_stop.set()
            self.transport_event('disconnected')

    async def unsubscribe(self,socket,item):
        if not self.stream_stop.is_set() and item.get('subscription') is not None and not item.get('unsubscribe_sent'):
            item['unsubscribe_sent'] = time.time()
            self.record('subscription_end',received=item['unsubscribe_sent'],mint=item['mint'])
            await self.send(socket,{'jsonrpc':'2.0','id':100+item['request'],'method':'logsUnsubscribe',
                                    'params':[item['subscription']]})

    async def verify(self,socket):
        while len(self.eligible)<self.config.target:
            item = await self.pending.get()
            if item is None:
                return
            await asyncio.sleep(max(0,item['feed_received']+32-time.time()))
            try:
                tx,received,_ = await self.rpc.call('getTransaction',[item['signature'],
                    {'encoding':'jsonParsed','commitment':'finalized','maxSupportedTransactionVersion':1}])
                if sig(tx)!=item['signature']:
                    raise ValueError('Creation signature mismatch')
            except Halt as e:
                self.fatal = str(e)
                self.stop_reason = 'verification_halted'
                self.stream_stop.set()
                return
            except (RequestFailed, KeyError, IndexError, TypeError, ValueError):
                item['state']='verification_indeterminate'
                self.stop_reason='verification_indeterminate'
                self.stream_stop.set()
                return
            try:
                verified = creation(tx,item['mint'],item['curve'])
            except (ValueError, KeyError, TypeError, IndexError):
                item['state']='unsupported'
                with suppress(Exception):
                    await self.unsubscribe(socket,item)
                continue
            item.update(verified, state='eligible', verified_received=received)
            self.eligible.append(item)
            self.record('verified_launch', received=received, mint=item['mint'], chain_time=item['chain_time'])
        for item in self.candidates:
            if item not in self.eligible:
                with suppress(Exception):
                    await self.unsubscribe(socket,item)

    async def capture(self):
        began = time.monotonic()
        self.deadline = began+self.config.seconds
        verify = None
        decoder = asyncio.create_task(self.decode_live())
        await self.publish_status('connecting')
        try:
            async with websocket('wss://mainnet.helius-rpc.com/?'+urlencode({'api-key':self.key}),
                                 open_timeout=7, close_timeout=1, max_size=65536, max_queue=1, compression=None, ping_interval=None) as socket:
                self.transport_event('connected')
                pulse = asyncio.create_task(self.heartbeat(socket))
                reader = asyncio.create_task(self.receive(socket))
                discover = asyncio.create_task(self.discover(socket))
                verify = asyncio.create_task(self.verify(socket))
                try:
                    next_status = 0
                    while not self.stream_stop.is_set() and time.monotonic()<self.deadline:
                        if time.monotonic()>=next_status:
                            await self.publish_status('capturing')
                            next_status = time.monotonic()+1
                        if len(self.eligible)==self.config.target and time.time()>=max(x['chain_time']+65 for x in self.eligible):
                            self.stop_reason='opening_windows_elapsed'
                            break
                        if self.config.target==VALIDATION.target:
                            for item in self.eligible:
                                if time.time()>=item['chain_time']+65:
                                    await self.unsubscribe(socket,item)
                        if self.feed_ended and verify.done() and len(self.eligible)<self.config.target:
                            if not self.eligible or time.time()>=max(x['chain_time']+65 for x in self.eligible):
                                self.stop_reason=self.enrollment_stop or 'candidate_limit'
                                break
                        await asyncio.sleep(.1)
                finally:
                    self.closed_at=time.time()
                    self.stream_stop.set()
                    for task in (discover,reader,pulse):
                        task.cancel()
                    await asyncio.gather(discover,reader,pulse,return_exceptions=True)
                    if not self.transport_markers or self.transport_markers[-1]['state']!='disconnected':
                        self.transport_event('closed')
        except Exception as e:
            if not self.fatal:
                self.stop_reason='connection_'+type(e).__name__
            self.stream_stop.set()
        self.closed_at=getattr(self,'closed_at',time.time())
        await self.publish_status('stopped')
        if self.fatal != 'journal_write_failure':
            self.record('capture_ended', received=self.closed_at, reason=self.stop_reason, observed_bytes=self.bytes)
        self.decode_queue.put_nowait(None)
        await decoder
        await self.publish_status('stopped')
        if verify is not None:
            if self.fatal:
                verify.cancel()
                await asyncio.gather(verify,return_exceptions=True)
            else:
                await verify

    async def restore(self,path,prior,verify_saved=True):
        """Replay the saved receipt journal without connecting to either feed."""
        self.stream_stop.set()
        self.stop_reason='restored_capture'
        self.bytes=prior.get('observed_uncompressed_bytes',0)
        self.closed_at=0
        for line in path.read_text().splitlines():
            row=json.loads(line)
            kind=row['kind']
            received=row.get('received',0)
            if kind in ('stream_message','overflow_frame','capture_ended','transport'):
                self.closed_at=max(self.closed_at,received)
            if kind=='creation_hint':
                item={k:row[k] for k in ('mint','curve','signature')}
                item.update(feed_received=received,request=len(self.candidates)+1,state='unverified')
                self.candidates.append(item)
                self.pending.put_nowait(item)
            elif kind=='subscription_end':
                item=next((candidate for candidate in self.candidates if candidate['mint']==row['mint']),None)
                if item is not None:
                    item['unsubscribe_sent']=received
            elif kind=='transport':
                self.transport_markers.append(dict(state=row['state'],received=received))
            elif kind=='overflow_frame':
                self.stop_reason='byte_limit'
            elif kind=='capture_ended':
                self.stop_reason=row['reason']
                self.bytes=row['observed_bytes']
            elif kind=='stream_message':
                if not verify_saved:
                    self.record('stream_message',received=received,payload=row['payload'])
                self.ingest(row['payload'],received)
        self.pending.put_nowait(None)
        self.decode_queue.put_nowait(None)
        await self.decode_live()
        if verify_saved:
            await self.verify(None)

    async def reference(self,item):
        mint = item['mint']
        start = item['chain_time']
        await asyncio.sleep(max(0,start+105-time.time()))
        options={'transactionDetails':'full','sortOrder':'asc','limit':100,'commitment':'finalized',
                 'encoding':'jsonParsed','maxSupportedTransactionVersion':1,
                 'filters':{'blockTime':{'gte':start,'lt':start+60},'slot':{'gte':item['slot']},
                            'status':'succeeded','tokenAccounts':'none'}}
        seen = set()
        txs = {}
        last_order = None
        status = 'page_cap'
        for _ in range(self.config.pages):
            try:
                result,received,key = await self.rpc.call('getTransactionsForAddress',[item['curve'],options])
            except (Halt,RequestFailed) as e:
                status = str(e)
                break
            self.record('reference_page', mint=mint, received=received, cache_key=key, count=len(result['data']))
            try:
                for tx in result['data']:
                    signature = sig(tx)
                    order = (tx['slot'],tx['transactionIndex'])
                    if (not valid(signature,64) or not success(tx) or not start<=tx['blockTime']<start+60
                        or not all(type(x) is int for x in order) or order[0]<item['slot']):
                        raise ValueError()
                    if signature in txs:
                        continue
                    if last_order is not None and order<=last_order:
                        raise ValueError()
                    txs[signature]=tx
                    last_order=order
            except (ValueError,TypeError,KeyError,IndexError):
                status='invalid_reference'
                break
            cursor = result.get('paginationToken')
            if not result['data'] or not cursor:
                status='terminal'
                break
            if not isinstance(cursor,str) or cursor in seen:
                status='invalid_cursor'
                break
            seen.add(cursor)
            options['paginationToken']=cursor
        anchor = txs.get(item['signature'])
        if not anchor:
            return 'missing_creation_anchor/'+status,{},[]
        reference = []
        for signature, tx in txs.items():
            if (tx['slot'],tx['transactionIndex']) < (anchor['slot'],anchor['transactionIndex']):
                continue
            try:
                events = decode(tx,item)
            except (ValueError,TypeError,KeyError,IndexError):
                status='decoder_gap/'+status
                continue
            for identity,_,kind,detail in events:
                if kind in ('buy','sell'):
                    reference.append(dict(detail,kind=kind,signature=signature,slot=tx['slot'],
                                          block_time=tx['blockTime'],identity=identity))
                elif kind in ('unresolved','unsupported_pool_fill','curve_complete','migration','migration_instruction'):
                    if not status.startswith('decoder_gap/'):
                        status='decoder_gap/'+status
        return status,txs,reference

    async def decode_live(self):
        seen = set()
        while True:
            frame = await self.decode_queue.get()
            if frame is None:
                return
            item, received, msg = frame
            mint = item['mint']
            value = msg['value']
            slot = msg['context'].get('slot')
            signature = value.get('signature')
            if type(slot) is not int or 'err' not in value or value['err'] is not None or not valid(signature,64):
                continue
            if (mint,slot,signature) in seen:
                continue
            seen.add((mint,slot,signature))
            logs = value.get('logs')
            start = time.perf_counter_ns()
            try:
                if not isinstance(logs,list) or not all(isinstance(line,str) for line in logs):
                    raise ValueError('invalid_logs')
                trades, cut, bad = await asyncio.to_thread(parse_logs,logs,mint)
            except Exception as exc:
                self.invalid[mint]+=1
                try:
                    self.failure('decoding',type(exc).__name__,received,mint)
                except JournalWriteError:
                    return
                continue
            finally:
                self.timings['decode'].append((time.perf_counter_ns()-start)/1e6)
            self.truncated[mint]+=int(cut)
            self.invalid[mint]+=int(bad)
            try:
                if cut or bad:
                    self.failure('decoding','truncated_logs' if cut else 'malformed_logs',received,mint)
                for trade in trades:
                    event=dict(trade,mint=mint,signature=signature,slot=slot,received=received,
                               decoded_at=time.time(),truncated=cut,malformed=bad,
                               eligibility=item['state'])
                    self.record('provisional_event',**event)
                    event['persisted_at'] = time.time()
                    self.provisional_events[mint].append(event)
                    self.event_persisted(item,event)
            except JournalWriteError:
                return


    def event_persisted(self, item, event):
        pass

def identity(event):
    return tuple(event[k] for k in ('kind','address','token_raw','curve_lamports'))


def percentile(samples):
    if not samples:
        return dict(n=0,median=None,p95=None)
    p95 = statistics.quantiles(samples,n=100,method='inclusive')[94] if len(samples)>1 else samples[0]
    return dict(n=len(samples),median=round(statistics.median(samples),4),p95=round(p95,4))


def reconcile(item, status, txs, reference, observed, closed_at):
    candidates = collections.defaultdict(list)
    for index, event in enumerate(observed):
        candidates[(event['signature'],event['slot'],identity(event))].append(index)
    matches = set()
    updates = []
    delays = {}
    ack = item.get('ack')
    start, end = item['chain_time'], item['chain_time']+60
    after_ack = 0
    matched_after_ack = 0
    startup_misses = 0
    startup_ambiguous_misses = 0
    pre_capture_slots = set()
    for event in reference:
        # Block time has one-second precision. Exclude the acknowledgement and close seconds.
        after = ack is not None and event['block_time']>=ack and event['block_time']+1<=closed_at
        before = ack is not None and event['block_time']+1<=ack
        if after:
            after_ack += 1
            pre_capture_slots.add(event['signature'])
        queue = candidates[(event['signature'],event['slot'],identity(event))]
        if queue:
            index = queue.pop(0)
            matches.add(index)
            if after:
                matched_after_ack += 1
            delay = observed[index]['received']-event['block_time']
            delays[event['signature']] = min(delay,delays.get(event['signature'],delay))
            updates.append(dict(state='promoted', provisional=observed[index], finalized=event))
        else:
            if before:
                startup_misses += 1
            if ack is not None and event['block_time']<ack<event['block_time']+1:
                startup_ambiguous_misses += 1
            updates.append(dict(state='finalized_only', finalized=event))
    for index,event in enumerate(observed):
        if index in matches:
            continue
        canonical = txs.get(event['signature'])
        if canonical:
            state = 'slot_corrected' if canonical['slot']!=event['slot'] else 'event_corrected'
        elif start<=event['event_timestamp']<end:
            state = 'unresolved_absence'
        else:
            state = 'outside_reference_window'
        updates.append(dict(state=state,provisional=event,canonical_slot=canonical['slot'] if canonical else None))
    eligible_refs = len({e['signature'] for e in reference})
    return dict(mint=item['mint'],status=status,reference_transactions=eligible_refs,
        reference_events=len(reference),matched_events=len(matches),startup_misses=startup_misses,
        startup_ambiguous_misses=startup_ambiguous_misses,observable_reference_transactions=len(pre_capture_slots),
        observable_reference_events=after_ack,matched_observable_events=matched_after_ack,
        opening_event_recall=len(matches)/len(reference) if reference else None,
        observable_event_recall=matched_after_ack/after_ack if after_ack else None,
        delivery_seconds=percentile(list(delays.values())),updates=updates),list(delays.values())


async def execute(experiment, saved=None, prior=None):
    if saved is None:
        await experiment.capture()
    else:
        await experiment.restore(saved,prior)
    provisional=experiment.provisional_events
    results=[]
    delays=[]
    for item in experiment.eligible:
        if experiment.fatal:
            break
        status,txs,reference=await experiment.reference(item)
        result,samples=reconcile(item,status,txs,reference,provisional[item['mint']],experiment.closed_at)
        result.update(acknowledged_at=item.get('ack'),truncated_notifications=experiment.truncated[item['mint']],invalid_notifications=experiment.invalid[item['mint']])
        results.append(result)
        delays.extend(samples)
        for update in result['updates']:
            experiment.record('reconciliation', observed_at=time.time(), mint=item['mint'], **update)
    total=lambda key:sum(x[key] for x in results)
    complete = len(results)==experiment.config.target and all(x['status']=='terminal' for x in results)
    all_acknowledged = all(x.get('ack') is not None for x in experiment.eligible)
    reference_count = total('reference_transactions')
    observable_count = total('observable_reference_transactions')
    timing = percentile(delays)
    observable = total('observable_reference_events')
    recall = total('matched_observable_events')/observable if observable else None
    changes=collections.Counter(y['state'] for x in results for y in x['updates'])
    unresolved=changes['unresolved_absence']
    outcome='inconclusive'
    if experiment.config==PILOT_PROBE and complete and reference_count>=30 and observable_count>=30 and all_acknowledged:
        outcome='met_targets' if timing['p95'] is not None and timing['p95']<=5 and recall>=.95 and not unresolved else 'missed_targets'
    return dict(outcome=outcome, capture_stop=experiment.stop_reason, observed_uncompressed_bytes=experiment.bytes,
                successful_subscriptions=experiment.acks, failed_notifications=experiment.failed_messages,
                candidates=experiment.candidates, eligible_launches=len(experiment.eligible),
                complete_comparison=complete, reference_transactions=reference_count,
                observable_reference_transactions=observable_count, reference_events=total('reference_events'),
                matched_events=total('matched_events'), observable_event_recall=recall,
                startup_misses=total('startup_misses'), startup_ambiguous_misses=total('startup_ambiguous_misses'),
                truncated_notifications=total('truncated_notifications'), delivery_seconds=timing,
                corrections=dict(changes), results=results, pipeline_failures=experiment.failures,
                processing_ms={k:percentile(v) for k,v in experiment.timings.items()})


def validation_statistics(results, enrolled_launches):
    """Terminal references define sufficiency, irrespective of observed capture gaps."""
    transactions=0
    active_launches=0
    reference_events=0
    matches=0
    delays={}
    for row in results:
        ack=row['acknowledged_at']
        if ack is None or row['status']!='terminal':
            continue
        signatures=set()
        for update in row['updates']:
            final=update.get('finalized')
            if not final or final['block_time']<ack+5:
                continue
            signature=final['signature']
            signatures.add(signature)
            reference_events+=1
            event=update.get('provisional')
            if (update['state']=='promoted' and event['received']>=ack+5
                and not event.get('truncated') and not event.get('malformed')):
                matches+=1
                delay=event['received']-final['block_time']
                key=(row['mint'],signature)
                delays[key]=min(delays.get(key,delay),delay)
        transactions+=len(signatures)
        active_launches+=bool(signatures)
    timing=percentile(list(delays.values()))
    recall=matches/reference_events if reference_events else None
    enough=transactions>=120 and active_launches>=12
    unresolved=sum(u['state']=='unresolved_absence' for row in results for u in row['updates'])
    outcome='inconclusive'
    if enough:
        outcome='met_targets' if recall>=.95 and timing['p95'] is not None and timing['p95']<=5 and not unresolved else 'missed_targets'
    return dict(enrollment_target=VALIDATION.target,enrolled_launches=enrolled_launches,
                reference_transactions=transactions,active_launches=active_launches,reference_events=reference_events,
                matched_events=matches,operational_recall=recall,delivery_seconds=timing,outcome=outcome)


def run_validation(report_path, plan_only=False, credits=None, operations=None):
    with closing(connect()) as pilot:
        current=budget(pilot,VALIDATION)
        partials=[row for row in partial_cases(pilot) if row['cohort']=='pilot']
    plan=dict(current,enrollment_target=24,minimum_finalized_trades=120,minimum_active_launches=12,
              separate_credits_required=VALIDATION.credits,separate_operations_required=VALIDATION.operations)
    if plan_only:
        print(json.dumps(plan,indent=2))
        return
    if (credits,operations)!=(VALIDATION.credits,VALIDATION.operations):
        raise SystemExit('Validation requires a separate authorization for 2442 credits and 409 operations')
    if current['remaining_credits']<0:
        raise SystemExit('Pilot ledger already exceeded its authorized cap')
    with (STATE/'collector.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('A collector already holds the workspace lock') from None
        with closing(connect(VALIDATION_DB)) as db:
            if db.execute('SELECT 1 FROM usage LIMIT 1').fetchone():
                raise SystemExit('The one-run validation allocation already contains reservations')
            key=read_key()
            now=time.time()
            raw=STATE/f'validation-{int(now)}.jsonl'
            with raw.open('x',encoding='utf-8',buffering=1) as journal:
                stream=db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                    ('validationWebSocket','validation',now,VALIDATION.stream_credits,'reserved')).lastrowid
                experiment=Experiment(db,key,journal,live_status=LIVE_STATUS,config=VALIDATION)
                try:
                    data=asyncio.run(execute(experiment))
                except Exception as exc:
                    data=dict(outcome='inconclusive',error=type(exc).__name__,results=[],
                              candidates=experiment.candidates,eligible_launches=len(experiment.eligible),
                              pipeline_failures=experiment.failures,capture_stop=experiment.stop_reason)
                db.execute('UPDATE usage SET status=? WHERE id=?',
                    ('stream_acknowledged' if experiment.acks else 'stream_unverified',stream))
                tally=db.execute('SELECT count(*),sum(credits) FROM usage').fetchone()
            stats=validation_statistics(data['results'],len(experiment.eligible))
            if data.get('error') or experiment.fatal:
                stats['outcome']='inconclusive'
            data.update(validation=stats,outcome=stats['outcome'],enrolled_mints=[x['mint'] for x in experiment.eligible],
                        enrollment_stop=experiment.enrollment_stop,plan=plan,ledger_entries=tally[0],
                        reserved_credits=tally[1],raw_evidence=str(raw),as_of=time.time(),pilot_partial_cases=partials)
            write_report(report_path,data)
            from .offline_probe import run as replay_offline
            replay_offline(raw,report_path,report_path.with_name(report_path.stem+'-availability.json'))
            print(json.dumps(stats,indent=2))


def run(report_path, plan_only=False, reconcile_only=False):
    db=connect()
    if plan_only:
        print(json.dumps(budget(db),indent=2))
        return
    with (STATE/'collector.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('A collector already holds the workspace lock') from None
        plan=budget(db)
        stream=db.execute("SELECT id,started FROM usage WHERE method='probeWebSocket'").fetchone()
        saved=None
        prior=None
        if reconcile_only:
            prior=json.loads(report_path.read_text())
            if not stream or prior.get('error') is None or prior.get('recovered_from_saved_capture'):
                raise SystemExit('Recovery requires an interrupted probe report')
            saved=STATE/f'provisional-{int(stream["started"])}.jsonl'
            if len([line for line in saved.read_text().splitlines() if json.loads(line)['kind']=='creation_hint'])>PILOT_PROBE.candidates:
                raise SystemExit('Capture exceeds the candidate limit')
            spent=db.execute('SELECT coalesce(sum(credits),0),count(*) FROM usage WHERE id>=?',(stream['id'],)).fetchone()
            if plan['remaining_credits']<PILOT_PROBE.credits-spent[0] or plan['remaining_requests']<PILOT_PROBE.operations-spent[1] or setting(db,'halt'):
                raise SystemExit('Insufficient remaining reservation for recovery')
            plan=prior['plan']
        else:
            if plan['additional_credits_required'] or plan['remaining_requests']<PILOT_PROBE.operations or setting(db,'halt'):
                raise SystemExit('Probe budget unavailable: '+dumps(plan))
            if stream:
                raise SystemExit('A probe is already recorded in this ledger')
        key=read_key()
        now=time.time()
        raw_path=STATE/f'provisional-{int(now)}.jsonl' if saved is None else saved.with_suffix('.reconciled.jsonl')
        with raw_path.open('x',encoding='utf-8',buffering=1) as journal:
            if saved is None:
                with atomic(db):
                    stream_id=db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                        ('probeWebSocket','bounded-provisional-probe',now,PILOT_PROBE.stream_credits,'reserved')).lastrowid
            else:
                stream_id=stream['id']
            experiment=Experiment(db,key,journal,live_status=LIVE_STATUS if saved is None else None)
            try:
                data=asyncio.run(execute(experiment,saved,prior))
            except Exception as e:
                data=dict(outcome='inconclusive',error=type(e).__name__,eligible_launches=len(experiment.eligible),
                          observed_uncompressed_bytes=experiment.bytes, reference_transactions=0,
                          capture_stop=experiment.stop_reason, pipeline_failures=experiment.failures)
            db.execute('UPDATE usage SET status=? WHERE id=?',
                ('stream_acknowledged' if experiment.acks else 'stream_unverified',stream_id))
            tally=db.execute('SELECT count(*),sum(credits) FROM usage WHERE id>=?',(stream_id,)).fetchone()
            total=db.execute('SELECT sum(credits) FROM usage').fetchone()[0]
            data.update(plan=plan,reserved_credits=tally[1],ledger_entries=tally[0],
                        controls_sent=experiment.messages_sent if prior is None else prior['controls_sent'],
                        ledger_total_credits=total,raw_evidence=str(saved or raw_path),as_of=time.time())
            if saved is not None:
                data.update(recovered_from_saved_capture=True, capture_error=prior['error'], reconciliation_journal=str(raw_path))
            data['pilot_partial_cases']=[row for row in partial_cases(db) if row['cohort']=='pilot']
            write_report(report_path,data)
            print(json.dumps({k:v for k,v in data.items() if k not in ('candidates','results')},indent=2))
