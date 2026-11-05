"""Run the local indicator with persistent limits. Only explicit start opens providers."""
import argparse
import asyncio
import base64
from collections import Counter
from contextlib import contextmanager, suppress
from contextvars import ContextVar
import fcntl
import hashlib
import json
from pathlib import Path
import re
import signal
import sqlite3
import time
from urllib.parse import urlencode

from websockets.exceptions import WebSocketException

from .audit import write_report
from .decode import VERSION as DECODER, creation, decode, sig, success, valid
from .indicator import DEFINITION, PAPER, VERSION, WINDOWS, assess, behavior, comparison
from .indicator_store import (CANDIDATES,CREDITS,DB_LIMIT,FRAME_MAX,OPERATIONS,PENDING,
                              ROOT,SECONDS,TARGET,CapReached,Registry,RotatingJournal)
from .probe import FEED, parse_logs, percentile, reject_json_constant, websocket
from .prospective import History, hypothetical, price_interval, trade_key
from .rpc import RPC, Halt, RequestFailed, read_key
from .store import DB, STATE, atomic, dumps, setting

RECONNECT_DELAYS = (0,2,4)
HISTORY_PAGES = 8
OUTCOME_END = 246
VERIFY_AT = (12,22)
PHASE = ContextVar('indicator_rpc_phase')
RUN_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,47}\Z')


@contextmanager
def phase(name):
    token = PHASE.set(name)
    try:
        yield
    finally:
        PHASE.reset(token)


def registration():
    source_paths = [Path(__file__),Path(__file__).with_name('indicator.py'),
                    Path(__file__).with_name('indicator_store.py'),Path(__file__).with_name('rpc.py'),
                    Path(__file__).with_name('decode.py'),Path(__file__).with_name('prospective.py'),
                    STATE/'pilot_state_reconstruction.py']
    fingerprints = {path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
    return json.loads(dumps(dict(definitions=DEFINITION, decoder=DECODER, target=TARGET,
        candidate_limit=CANDIDATES, pending_limit=PENDING, elapsed_seconds=SECONDS,
        reconnect_delays=RECONNECT_DELAYS, credits=CREDITS, operations=OPERATIONS,
        creation_lookup_offsets=VERIFY_AT, max_history_pages_per_scope=HISTORY_PAGES,
        windows_close_before_checkpoint_seconds=1, held_out='untouched prospective launches',
        source_sha256=fingerprints)))


def ws_payload(raw):
    try:
        return json.loads(raw,parse_constant=reject_json_constant)
    except (UnicodeError,ValueError):
        return None


class Service:
    def __init__(self, registry, key, directory, *, ws=websocket, transport=None):
        self.reg = registry
        self.db = registry.db
        self.key = key
        self.directory = directory
        self.ws = ws
        self.stop = asyncio.Event()
        self.capture_done = asyncio.Event()
        self.journal = RotatingJournal(directory)
        self.queue = asyncio.Queue(maxsize=512)
        self.lease_left = 0
        self.in_process = {}
        self.discovery_ack = set()
        self.previous_launches = set()
        self.scheduler_tick = time.time()
        self.clock_offset = self.scheduler_tick-time.monotonic()
        self.rpc = RPC(self.db,key,attempts=1,transport=transport,
                       reserve=lambda method,key,cost: self.reserve(PHASE.get(),method,key,cost))

    def scheduler_healthy(self, now):
        if self.stop.is_set():
            return False
        if now-self.scheduler_tick<=5 and abs(now-time.monotonic()-self.clock_offset)<=.25:
            return True
        reason = 'scheduler_gap' if now-self.scheduler_tick>5 else 'clock_discontinuity'
        with atomic(self.db):
            for row in self.reg.rows('SELECT * FROM indicator_connection WHERE ended IS NULL'):
                boundary = min(self.scheduler_tick,row['last_pong'] or row['opened'])
                self.reg.close_connection(row['id'],boundary,reason)
                self.reg.outage(row['channel'],boundary,reason)
            self.fail(reason)
        return False

    def reserve(self, phase_name, method, key, cost):
        # RPC invokes this inside its reservation transaction.
        if self.stop.is_set() or time.time()-self.scheduler_tick>5:
            raise CapReached('scheduler_or_operator_stop')
        deadline = self.reg.get('deadline')
        if deadline is not None and time.time()>=deadline:
            raise CapReached('session_deadline')
        if phase_name in ('creation','history','watermark'):
            if not self.db.in_transaction:
                self.db.execute('PRAGMA wal_checkpoint(PASSIVE)')
            if self.reg.storage(self.directory)['database_bytes']>=DB_LIMIT-34_000_000:
                raise CapReached('database_storage_headroom')
        return self.reg.reserve(phase_name,method,key,cost)

    def fail(self, reason):
        self.reg.set('stop_reason',reason)
        self.stop.set()

    def record(self, kind, **payload):
        # Outcome records point to the durable RPC cache.
        if kind=='outcome_page':
            self.reg.set('last_history_page',payload)

    async def persist_frames(self):
        while True:
            entry = await self.queue.get()
            batch = [entry]
            while len(batch)<64 and not self.queue.empty():
                batch.append(self.queue.get_nowait())
            try:
                evidence = await asyncio.to_thread(self.journal.append,[record for record,_ in batch])
                ready = time.time()
                for (_,future),source in zip(batch,evidence):
                    if not future.done():
                        future.set_result((ready,source))
            except (CapReached,OSError) as error:
                reason = str(error) if isinstance(error,CapReached) else 'journal_write_failure'
                self.reg.fault('journal',reason)
                self.fail(reason)
                for _,future in batch:
                    if not future.done():
                        future.set_exception(CapReached(reason))
                while not self.queue.empty():
                    _,future = self.queue.get_nowait()
                    if not future.done():
                        future.set_exception(CapReached(reason))
                return
            finally:
                for _ in batch:
                    self.queue.task_done()

    def enqueue(self, raw, channel, connection, received):
        future = asyncio.get_running_loop().create_future()
        record = dict(channel=channel,connection=connection,received=received,
                      monotonic=time.monotonic(),payload_b64=base64.b64encode(raw).decode())
        try:
            self.queue.put_nowait((record,future))
        except asyncio.QueueFull:
            self.reg.fault(channel,'receipt_queue_overflow',received)
            raise CapReached('receipt_queue_overflow') from None
        return future

    async def reader(self, ws, channel, connection, processing):
        while not self.stop.is_set() and not self.capture_done.is_set():
            if channel=='trade' and self.lease_left<FRAME_MAX:
                self.lease_left += self.reg.lease()
            raw = await ws.recv(decode=False)
            received = time.time()
            if not self.scheduler_healthy(received):
                return
            if channel=='trade':
                self.lease_left -= len(raw)
                self.reg.set('observed_bytes',self.reg.get('observed_bytes',0)+len(raw))
            raw = raw.replace(self.key.encode(),b'[REDACTED]') if self.key else raw
            future = self.enqueue(raw,channel,connection,received)
            if channel=='trade':
                self.in_process[id(future)] = received
            try:
                processing.put_nowait((raw,received,future))
            except asyncio.QueueFull:
                self.in_process.pop(id(future),None)
                future.add_done_callback(lambda done: done.exception() if not done.cancelled() else None)
                raise CapReached('processing_queue_overflow') from None

    async def processor(self, channel, connection, processing):
        while True:
            raw,received,future = await processing.get()
            try:
                persisted,source = await future
                payload = await asyncio.to_thread(ws_payload,raw)
                if not isinstance(payload,dict):
                    self.reg.fault(channel,'malformed_frame',received)
                    continue
                if channel=='trade':
                    await self.trade_frame(connection,payload,received,persisted,source)
                else:
                    if payload.get('txType')=='create' or 'successfully subscribed' in str(payload.get('message','')).lower():
                        self.discovery_ack.add(connection)
                        self.reg.restored(channel,received)
                    self.discovery_frame(payload,received)
            finally:
                self.in_process.pop(id(future),None)
                processing.task_done()

    def discovery_frame(self, payload, received):
        if payload.get('txType')!='create':
            return
        mint,curve,signature = (payload.get(k) for k in ('mint','bondingCurveKey','signature'))
        existing = self.reg.rows('SELECT mint FROM indicator_launch WHERE mint=? OR signature=?',(mint if isinstance(mint,str) else None,
                                                                                                signature if isinstance(signature,str) else None))
        if not all((valid(mint,32),valid(curve,32),valid(signature,64))):
            why = 'malformed_hint'
        elif payload.get('pool')!='pump' or payload.get('is_mayhem_mode') is not False:
            why = 'feed_variant_excluded'
        elif existing or mint in self.previous_launches:
            why = 'duplicate_hint'
        elif self.reg.get('admission_closed'):
            why = 'admission_closed'
        else:
            counts = Counter(r['state'] for r in self.reg.rows('SELECT state FROM indicator_launch'))
            if sum(counts.values())>=CANDIDATES or counts['eligible']>=TARGET or counts['pending']>=PENDING:
                why = 'candidate_or_pending_cap'
                self.reg.set('admission_closed',why)
            else:
                why = 'candidate'
                self.db.execute('INSERT INTO indicator_launch(mint,curve,signature,receipt,name) VALUES(?,?,?,?,?)',
                    (mint,curve,signature,received,payload.get('name') if isinstance(payload.get('name'),str) else None))
        self.db.execute('INSERT INTO indicator_hint(receipt,mint,signature,disposition) VALUES(?,?,?,?)',
                        (received,mint if isinstance(mint,str) else None,signature if isinstance(signature,str) else None,why))

    async def trade_frame(self, connection, payload, received, persisted, source):
        if type(payload.get('id')) is int and payload['id']<10_000:
            subscription = self.db.execute('SELECT mint,ack FROM indicator_subscription WHERE connection=? AND request=?',
                                           (connection,payload['id'])).fetchone()
            if not subscription:
                self.reg.fault('trade','unknown_ack',received)
            elif type(payload.get('result')) is int and payload['result']>=0:
                binding = self.db.execute('SELECT mint FROM indicator_subscription WHERE connection=? AND remote=?',
                                          (connection,payload['result'])).fetchone()
                if binding and binding['mint']!=subscription['mint']:
                    self.reg.fault('trade','conflicting_remote_subscription',received,subscription['mint'])
                    return
                if subscription['ack'] is None:
                    self.db.execute('UPDATE indicator_subscription SET ack=?,remote=? WHERE connection=? AND request=?',
                                    (received,payload['result'],connection,payload['id']))
            else:
                self.reg.fault('trade','subscription_rejected',received,subscription['mint'])
                self.db.execute("UPDATE indicator_subscription SET ended=?,reason='subscription_rejected' "
                                'WHERE connection=? AND request=?',(received,connection,payload['id']))
            return
        if payload.get('method')!='logsNotification':
            return
        mint = None
        try:
            params = payload['params']
            remote = params['subscription']
            if type(remote) is not int:
                raise ValueError()
            row = self.db.execute('SELECT mint,ack,ended FROM indicator_subscription WHERE connection=? AND remote=?',
                                  (connection,remote)).fetchone()
            if not row:
                raise ValueError()
            mint = row['mint']
            result = params['result']
            value,slot = result['value'],result['context']['slot']
            signature = value['signature']
            if row['ended'] is not None and row['ended']<=received:
                return
            if not valid(signature,64) or type(slot) is not int or row['ack']>received:
                raise ValueError()
            if value['err'] is not None:
                return
            if not isinstance(value['logs'],list) or not all(isinstance(line,str) for line in value['logs']):
                raise ValueError()
            events,truncated,malformed = await asyncio.to_thread(parse_logs,value['logs'],mint)
            if truncated or malformed:
                self.reg.fault('trade','truncated_logs' if truncated else 'malformed_logs',received,mint)
                return
            processed = time.time()
            with atomic(self.db):
                for event in events:
                    event.update(mint=mint,signature=signature,slot=slot,received=received,
                                 persisted=persisted,processed=processed,connection=connection)
                    self.db.execute('INSERT OR IGNORE INTO indicator_event VALUES(?,?,?,?,?,?,?,?,?)',
                        (mint,signature,slot,event['ordinal'],received,persisted,processed,dumps(source),dumps(event)))
        except (KeyError,TypeError,IndexError,ValueError):
            self.reg.fault('trade','malformed_notification',received,mint)

    async def pong(self, ws, connection, channel):
        while not self.stop.is_set() and not self.capture_done.is_set():
            pong = await ws.ping()
            try:
                await asyncio.wait_for(pong,timeout=6)
            except TimeoutError:
                raise TimeoutError('heartbeat_timeout') from None
            now = time.time()
            if not self.scheduler_healthy(now):
                return
            self.db.execute('UPDATE indicator_connection SET last_pong=? WHERE id=?',(now,connection))
            if channel=='trade':
                self.reg.restored(channel,now)
            await asyncio.sleep(2)

    async def controls(self, ws, connection):
        while not self.stop.is_set() and not self.capture_done.is_set():
            now = time.time()
            rows = self.reg.rows('SELECT l.*,s.request,s.remote,s.sent,s.ended,s.ack FROM indicator_launch l LEFT JOIN '
                'indicator_subscription s ON l.mint=s.mint AND s.connection=? ORDER BY l.ordinal',(connection,))
            for row in rows:
                # An unresolved creation has a provisional TTL based on discovery receipt.
                birth = json.loads(row['verified'])['chain_time'] if row['verified'] else row['receipt']
                wanted = row['state'] in ('eligible','pending') and now<birth+65
                if wanted and row['request'] is None:
                    request = row['ordinal']
                    with atomic(self.db):
                        usage = self.reserve('control','logsSubscribe',f'{connection}:{request}',0)
                        self.db.execute('INSERT INTO indicator_subscription(connection,mint,request,sent) VALUES(?,?,?,?)',
                                        (connection,row['mint'],request,now))
                    await ws.send(dumps(dict(jsonrpc='2.0',id=request,method='logsSubscribe',
                                             params=[{'mentions':[row['curve']]},{'commitment':'processed'}])))
                    self.db.execute("UPDATE usage SET status='sent' WHERE id=?",(usage,))
                elif row['ended'] is None and row['request'] is not None and not wanted:
                    with atomic(self.db):
                        usage = (self.reserve('control','logsUnsubscribe',f'{connection}:{row["request"]}',0)
                                 if row['remote'] is not None else None)
                        self.db.execute("UPDATE indicator_subscription SET ended=?,reason='retired' WHERE connection=? AND mint=?",
                                        (now,connection,row['mint']))
                    if usage is not None:
                        await ws.send(dumps(dict(jsonrpc='2.0',id=10_000+row['request'],method='logsUnsubscribe',
                                                 params=[row['remote']])))
                        self.db.execute("UPDATE usage SET status='sent' WHERE id=?",(usage,))
                elif wanted and row['request'] and row['ended'] is None and row['ack'] is None and now-row['sent']>8:
                    raise TimeoutError('subscription_ack_timeout')
            await asyncio.sleep(.10)

    async def discovery_ack_guard(self, connection):
        await asyncio.sleep(8)
        if connection not in self.discovery_ack:
            raise TimeoutError('discovery_ack_timeout')
        await self.capture_done.wait()

    async def session(self, ws, channel, connection):
        if channel=='discovery':
            await ws.send(dumps(dict(method='subscribeNewToken')))
        processing = asyncio.Queue(maxsize=512)
        reader = asyncio.create_task(self.reader(ws,channel,connection,processing))
        worker = asyncio.create_task(self.processor(channel,connection,processing))
        tasks = [reader,worker,asyncio.create_task(self.pong(ws,connection,channel))]
        if channel=='trade':
            tasks.append(asyncio.create_task(self.controls(ws,connection)))
        else:
            tasks.append(asyncio.create_task(self.discovery_ack_guard(connection)))
        try:
            done,_ = await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        except (OSError,TimeoutError,WebSocketException,CapReached):
            last = self.db.execute('SELECT opened,last_pong FROM indicator_connection WHERE id=?',(connection,)).fetchone()
            boundary = last['last_pong'] or last['opened']
            with atomic(self.db):
                self.reg.close_connection(connection,boundary,'connection_interrupted')
                self.reg.outage(channel,boundary,'connection_interrupted')
            raise
        finally:
            for task in tasks:
                if task is not worker:
                    task.cancel()
            await asyncio.gather(*(t for t in tasks if t is not worker),return_exceptions=True)
            try:
                if not worker.done() and not self.stop.is_set():
                    await asyncio.wait_for(processing.join(),timeout=2)
            except TimeoutError:
                self.reg.fault(channel,'unprocessed_frames_at_disconnect')
            finally:
                worker.cancel()
                await asyncio.gather(worker,return_exceptions=True)
                while not processing.empty():
                    _,_,future = processing.get_nowait()
                    self.in_process.pop(id(future),None)
                    future.cancel()
                    processing.task_done()

    async def channel(self, channel):
        url = FEED if channel=='discovery' else 'wss://mainnet.helius-rpc.com/?'+urlencode({'api-key':self.key})
        setting_name = channel+'_attempts'
        self.reg.outage(channel,time.time(),'awaiting_connection')
        while not self.stop.is_set() and not self.capture_done.is_set():
            index = self.reg.get(setting_name,0)
            if index>=len(RECONNECT_DELAYS):
                self.reg.fault(channel,'reconnect_cap')
                self.reg.set('admission_closed',channel+'_reconnect_cap')
                return
            await asyncio.sleep(RECONNECT_DELAYS[index])
            if self.stop.is_set() or self.capture_done.is_set():
                return
            with atomic(self.db):
                if channel=='trade':
                    self.reserve('stream','indicatorWebSocket',str(index),1)
                self.reg.set(setting_name,index+1)
            self.lease_left = 0 if channel=='trade' else self.lease_left
            opened = time.time()
            connection = self.db.execute('INSERT INTO indicator_connection(channel,opened) VALUES(?,?)',
                                         (channel,opened)).lastrowid
            reason = 'capture_closed'
            try:
                async with self.ws(url,open_timeout=7,close_timeout=1,max_size=FRAME_MAX,max_queue=16,
                                   compression=None,ping_interval=None) as ws:
                    await self.session(ws,channel,connection)
            except (OSError,TimeoutError,WebSocketException) as error:
                known_timeouts = {'heartbeat_timeout','subscription_ack_timeout','discovery_ack_timeout'}
                reason = (str(error) if isinstance(error,TimeoutError) and str(error) in known_timeouts
                          else 'transport_timeout' if isinstance(error,TimeoutError) else type(error).__name__)
                self.reg.fault(channel,reason)
            except CapReached as error:
                reason = str(error)
                self.reg.fault(channel,reason)
                self.reg.set('admission_closed',reason)
                return
            finally:
                pong = self.db.execute('SELECT last_pong FROM indicator_connection WHERE id=?',(connection,)).fetchone()[0]
                boundary = time.time() if reason=='capture_closed' else (pong or opened)
                with atomic(self.db):
                    self.reg.close_connection(connection,boundary,reason)
                    self.reg.outage(channel,boundary,reason)

    async def verify(self):
        while not self.stop.is_set() and not self.capture_done.is_set():
            rows = self.reg.rows("SELECT * FROM indicator_launch WHERE state='pending' ORDER BY ordinal LIMIT 1")
            if not rows or self.reg.get('admission_closed') in ('indeterminate_creation','cohort_target'):
                await asyncio.sleep(.15)
                continue
            item = rows[0]
            checks = self.reg.rows('SELECT * FROM indicator_check WHERE mint=? ORDER BY attempt',(item['mint'],))
            # Completed RPC responses survive process interruption independently of candidate state.
            cached = self.reg.rows("SELECT result,received FROM cache WHERE method='getTransaction' "
                                   "AND json_extract(params,'$[0]')=? AND result!='null' ORDER BY received LIMIT 1",
                                   (item['signature'],))
            if cached:
                self.apply_creation(item,json.loads(cached[0]['result']),cached[0]['received'])
                continue
            attempt = len(checks)
            if attempt>=len(VERIFY_AT):
                with atomic(self.db):
                    self.db.execute("UPDATE indicator_launch SET state='indeterminate',reason='creation not verified within fixed attempts' WHERE mint=?",
                                    (item['mint'],))
                    self.reg.set('admission_closed','indeterminate_creation')
                continue
            due = item['receipt']+VERIFY_AT[attempt]
            if time.time()<due:
                await asyncio.sleep(min(.15,due-time.time()))
                continue
            self.db.execute("INSERT INTO indicator_check VALUES(?,?,'in_flight')",(item['mint'],attempt))
            try:
                with phase('creation'):
                    tx,received,_ = await self.rpc.call('getTransaction',[item['signature'],
                        {'commitment':'finalized','encoding':'jsonParsed','maxSupportedTransactionVersion':1}],
                        unique=f'creation:{attempt}',nullable=True)
            except (CapReached,Halt) as error:
                self.fail(str(error))
                return
            except RequestFailed:
                self.db.execute("UPDATE indicator_check SET state='request_failed' WHERE mint=? AND attempt=?",
                                (item['mint'],attempt))
                continue
            with atomic(self.db):
                self.db.execute('UPDATE indicator_check SET state=? WHERE mint=? AND attempt=?',
                                ('null' if tx is None else 'returned',item['mint'],attempt))
                if tx is not None:
                    self.apply_creation(item,tx,received)

    def apply_creation(self, item, tx, received):
        try:
            if sig(tx)!=item['signature']:
                self.reg.set('admission_closed','indeterminate_creation')
                self.db.execute("UPDATE indicator_launch SET state='indeterminate',reason='creation signature mismatch' WHERE mint=?",
                                (item['mint'],))
                return
            if success(tx) and (type(tx.get('blockTime')) is not int or type(tx.get('slot')) is not int):
                raise TypeError('missing finalized launch clock')
            info = creation(tx,item['mint'],item['curve'])
        except (KeyError,ValueError,IndexError,TypeError,AttributeError) as exc:
            state = 'excluded' if type(exc) is ValueError else 'indeterminate'
            reason = str(exc) if state=='excluded' else 'creation response could not be decoded'
            if state=='indeterminate':
                self.reg.set('admission_closed','indeterminate_creation')
            self.db.execute('UPDATE indicator_launch SET state=?,reason=?,verified_at=? WHERE mint=?',
                            (state,reason,received,item['mint']))
        else:
            count = self.db.execute("SELECT COUNT(*) FROM indicator_launch WHERE state='eligible'").fetchone()[0]
            if count>=TARGET:
                self.reg.set('admission_closed','cohort_target')
                return
            self.db.execute("UPDATE indicator_launch SET state='eligible',verified_at=?,verified=? WHERE mint=?",
                            (received,dumps(info),item['mint']))
            if count+1==TARGET:
                self.reg.set('admission_closed','cohort_target')
                self.db.execute("UPDATE indicator_launch SET state='outside_cohort',reason='cohort target reached' WHERE state='pending'")

    def evaluate(self, item, age, now):
        verified = json.loads(item['verified'])
        born,mint = verified['chain_time'],item['mint']
        deadline = born+age
        low,high = born+WINDOWS[age][0][0],born+WINDOWS[age][-1][1]
        blockers = []
        if not self.scheduler_healthy(time.time()):
            blockers.append('collector_stopped_or_scheduler_gap')
        if item['verified_at']>deadline:
            blockers.append('creation_verified_after_deadline')
        if now>deadline:
            blockers.append('evaluation_after_deadline')
        covering = self.reg.rows("""SELECT s.*,c.last_pong FROM indicator_subscription s
            JOIN indicator_connection c ON c.id=s.connection
            WHERE s.mint=? AND s.ack+5<=? AND (s.ended IS NULL OR s.ended>?)
            AND c.last_pong>=? AND c.last_pong<=? ORDER BY s.ack DESC LIMIT 1""",
            (mint,low,now,now-10,now))
        started = self.db.execute("""SELECT 1 FROM indicator_subscription WHERE mint=? AND ack+5<=?
            AND (ended IS NULL OR ended>?) LIMIT 1""",(mint,low,low)).fetchone()
        if not covering:
            blockers.append('subscription_warmup_or_heartbeat_gap')
        if self.db.execute("""SELECT 1 FROM indicator_outage WHERE channel='trade' AND start<=?
                              AND (end IS NULL OR end>?) LIMIT 1""",(now,low)).fetchone():
            blockers.append('trade_outage_overlaps_required_window')
        if self.db.execute("""SELECT 1 FROM indicator_fault WHERE channel IN ('trade','journal') AND at>=?
                              AND at<=? AND (mint IS NULL OR mint=?) LIMIT 1""",(low,now,mint)).fetchone():
            blockers.append('receipt_or_decode_gap')
        if any(low<=stamp<=now for stamp in self.in_process.values()):
            blockers.append('unprocessed_receipt_at_snapshot')
        rows = self.reg.rows("""SELECT * FROM indicator_event WHERE mint=? AND received<=? AND processed<=?
                                ORDER BY slot,received,ordinal""",(mint,now,now))
        evidence,events = [],[]
        for row in rows:
            event = json.loads(row['payload'])
            if low<=event['event_timestamp']<high:
                events.append(event)
                evidence.append(dict(signature=row['signature'],slot=row['slot'],ordinal=row['ordinal'],
                    received=row['received'],persisted=row['persisted'],processed=row['processed'],
                    event_timestamp=event['event_timestamp'],
                    match_key=trade_key(event),raw=json.loads(row['evidence'])))
        computed = behavior(events,verified['creator'],born,WINDOWS[age]) if not blockers else None
        evaluated = time.time()
        if abs(evaluated-time.monotonic()-self.clock_offset)>.25:
            blockers.append('clock_discontinuity')
        if evaluated>deadline and 'evaluation_after_deadline' not in blockers:
            blockers.append('evaluation_after_deadline')
        if blockers:
            computed = None
        signal,reasons = assess(age,computed,blockers)
        availability = ('late' if 'evaluation_after_deadline' in blockers else
                        'startup_censored' if not started else 'unavailable' if blockers else 'on_time')
        opening = self.db.execute('SELECT MIN(ack) FROM indicator_subscription WHERE mint=?',(mint,)).fetchone()[0]
        return dict(mint=mint,signature=item['signature'],age=age,scheduled_at=deadline,evaluated_at=evaluated,
                    input_snapshot_at=now,verified_at=item['verified_at'],launch_time=born,launch_slot=verified['slot'],
                    launch_time_basis='finalized creation blockTime',creator=verified['creator'],version=VERSION,
                    availability=availability,signal=signal,reasons=reasons,features=computed,
                    required_windows=WINDOWS[age],opening_startup_censored=opening is None or opening+5>born,
                    coverage='operational_pending_reference' if not blockers else 'incomplete',
                    required_window_startup_censored=not bool(started),
                    token_activity=('observed_trades' if events else 'quiet_observed') if not blockers else 'unknown',
                    subscription=covering[0] if covering else None,evidence=evidence if not blockers else [],
                    observed_events_in_required_windows=len(events))

    async def decisions(self):
        while not self.stop.is_set():
            for item in self.reg.rows("SELECT * FROM indicator_launch WHERE state='eligible' ORDER BY ordinal"):
                self.seal(item)
            await asyncio.sleep(.08)

    def seal(self, item, force=False):
        born = json.loads(item['verified'])['chain_time']
        for age in WINDOWS:
            now = time.time()
            if not force and now<born+age-.5:
                continue
            if self.db.execute('SELECT 1 FROM indicator_decision WHERE mint=? AND age=?',(item['mint'],age)).fetchone():
                continue
            decision = self.evaluate(item,age,now)
            if force and now<born+age-.5:
                decision.update(signal='insufficient_data',availability='unavailable',features=None,evidence=[],
                                coverage='incomplete',reasons=['capture stopped before checkpoint'])
            self.reg.append_decision(item['mint'],age,decision)

    async def history(self, item):
        # The fixed absolute deadline and the same budget survive restart.
        from types import SimpleNamespace
        from .prospective import reconstruction
        mint = item['mint']
        required = item['chain_time']+OUTCOME_END
        try:
            with phase('watermark'):
                slot,_,_ = await self.rpc.call('getSlot',[{'commitment':'finalized'}],unique=mint)
                stamp,_,_ = await self.rpc.call('getBlockTime',[slot],unique=mint)
        except (RequestFailed,CapReached):
            stamp = 0
        if stamp<required:
            self.unavailable_outcomes(mint,'finality_watermark_unproven')
            return
        curve = History(item,'curve',0,OUTCOME_END)
        mint_scope = History(item,'mint',0,OUTCOME_END)
        with phase('history'):
            for _ in range(HISTORY_PAGES):
                for scope in (curve,mint_scope):
                    if scope.status=='pending':
                        await self.defer_for_creation()
                        try:
                            await scope.page(self)
                        except CapReached:
                            scope.status = 'request_error'
                if self.stop.is_set() or time.time()>=self.reg.get('deadline'):
                    return
        for scope in (curve,mint_scope):
            if scope.status=='pending':
                scope.status = 'page_cap'
        reference = ('terminal',curve.txs,[])
        tail = SimpleNamespace(end=curve.end,txs={})
        timeline,end,migration = reconstruction(item,reference,(tail,mint_scope))
        final, gaps = [],[]
        for tx in curve.txs.values():
            try:
                for path,_,kind,detail in decode(tx,item):
                    if kind in ('buy','sell'):
                        final.append(dict(detail,kind=kind,signature=sig(tx),slot=tx['slot'],
                                          event_timestamp=tx['blockTime'],instruction=path))
                    elif kind in ('unresolved','unsupported_pool_fill','migration','curve_complete','migration_instruction'):
                        gaps.append(tx['blockTime'])
            except (KeyError,ValueError,IndexError,TypeError,AttributeError):
                gaps.append(tx['blockTime'])
        evidence = dict(curve=curve.evidence(),mint=mint_scope.evidence(),verified_prefix_age=end,migration_age=migration)
        self.write_outcomes(item,timeline,end,migration,final,gaps,evidence)

    async def defer_for_creation(self):
        while not self.capture_done.is_set() and not self.stop.is_set():
            rows = self.reg.rows("SELECT receipt FROM indicator_launch WHERE state='pending' ORDER BY ordinal LIMIT 1")
            if (self.reg.get('admission_closed') in ('indeterminate_creation','cohort_target') or
                not rows or time.time()<rows[0]['receipt']+VERIFY_AT[0]-1):
                return
            await asyncio.sleep(.1)

    def write_outcomes(self, item, timeline, end, migration, final, gaps, history_evidence):
        mint,born = item['mint'],item['chain_time']
        decisions = self.reg.decisions(mint)
        with atomic(self.db):
            for age,windows in WINDOWS.items():
                d = decisions.get((mint,age),{})
                in_window = lambda stamp:any(born+lo<=stamp<born+hi for lo,hi in windows)
                ref = [event for event in final if in_window(event['event_timestamp'])]
                complete = end>=windows[-1][-1] and not any(in_window(stamp) for stamp in gaps)
                if complete and d.get('availability')=='on_time':
                    observed = Counter(tuple(row['match_key']) for row in d['evidence'])
                    expected = Counter(trade_key(row) for row in ref)
                    match = observed==expected
                    def bin_index(stamp):
                        return next(i for i,(lo,hi) in enumerate(windows) if born+lo<=stamp<born+hi)
                    observed_order = [(tuple(row['match_key']),bin_index(row['event_timestamp'])) for row in d['evidence']]
                    expected_order = [(trade_key(row),bin_index(row['event_timestamp'])) for row in ref]
                    ordered_match = observed_order==expected_order
                    matched = sum((observed&expected).values())
                    clocks = {trade_key(row):row['event_timestamp'] for row in ref}
                    delays = percentile([row['received']-clocks[tuple(row['match_key'])] for row in d['evidence']
                                         if tuple(row['match_key']) in clocks])
                    bounds = (d['input_snapshot_at'],born+windows[0][0])
                    gap = self.db.execute("""SELECT 1 FROM indicator_outage WHERE channel='trade' AND start<=?
                        AND (end IS NULL OR end>?) LIMIT 1""",bounds).fetchone()
                    audit = ('outage_correction' if gap else
                             'corrected_or_missing_inputs' if not match else
                             'event_order_or_bin_differs' if not ordered_match else 'verified')
                else:
                    audit, matched, delays = 'not_evaluable',None,None
                payload = dict(input_coverage=audit,history=history_evidence,finalized_reference_events=len(ref),
                               matched_events=matched,delivery_seconds=delays,
                               retrospective=behavior(ref,item['creator'],born,windows) if complete else None,
                               retrospective_source='finalized chain replay')
                self.db.execute('INSERT OR IGNORE INTO indicator_audit VALUES(?,?,?)',(mint,age,dumps(payload)))
                for horizon in PAPER['horizons']:
                    price = price_interval(timeline,end,age,age+horizon,migration)
                    delayed = price_interval(timeline,end,age+PAPER['entry_delay_seconds'],
                                             age+horizon+PAPER['exit_delay_seconds'],migration)
                    execution = (hypothetical(delayed) if d.get('availability')=='on_time' and
                                 d.get('signal')!='insufficient_data' else
                                 dict(status='unavailable',reason='no_on_time_signal_opportunity'))
                    self.db.execute('INSERT OR IGNORE INTO indicator_outcome VALUES(?,?,?,?)',
                                    (mint,age,horizon,dumps(dict(price=price,execution=execution,paper_version=PAPER['version']))))
            self.db.execute("UPDATE indicator_work SET status='complete',updated=? WHERE mint=?",(time.time(),mint))

    def unavailable_outcomes(self, mint, reason):
        with atomic(self.db):
            for age in WINDOWS:
                for horizon in PAPER['horizons']:
                    payload = dict(price=dict(status='insufficient_history',reason=reason),
                                   execution=dict(status='unavailable',reason=reason),paper_version=PAPER['version'])
                    self.db.execute('INSERT OR IGNORE INTO indicator_outcome VALUES(?,?,?,?)',(mint,age,horizon,dumps(payload)))
            self.db.execute("UPDATE indicator_work SET status='unavailable',updated=? WHERE mint=?",(time.time(),mint))

    async def outcomes(self):
        while not self.stop.is_set():
            for launch in self.reg.rows("SELECT * FROM indicator_launch WHERE state='eligible' ORDER BY ordinal"):
                self.db.execute("INSERT OR IGNORE INTO indicator_work VALUES(?,'pending',?)",(launch['mint'],time.time()))
                verified = json.loads(launch['verified'])
                if time.time()<verified['chain_time']+OUTCOME_END+45:
                    continue
                item = dict(launch,**{k:v for k,v in verified.items() if k not in launch})
                changed = self.db.execute("UPDATE indicator_work SET status='running',updated=? WHERE mint=? AND status='pending'",
                                          (time.time(),launch['mint'])).rowcount
                if not changed:
                    continue
                try:
                    await self.history(item)
                except Halt as error:
                    self.fail(str(error))
                    return
            await asyncio.sleep(.25)

    async def manage(self):
        while not self.stop.is_set():
            now = time.time()
            if not self.scheduler_healthy(now):
                break
            self.scheduler_tick = now
            self.reg.set('heartbeat',now)
            if self.reg.get('stop_requested'):
                self.fail('operator_stop')
                break
            if now>=self.reg.get('deadline'):
                self.fail('session_deadline')
                break
            if self.reg.storage(self.directory)['database_bytes']>=DB_LIMIT:
                self.fail('database_storage_cap')
                break
            if self.reg.get('admission_closed'):
                rows = self.reg.rows('SELECT * FROM indicator_launch ORDER BY ordinal')
                still_pending = any(r['state']=='pending' for r in rows) and self.reg.get('admission_closed') not in (
                    'indeterminate_creation','cohort_target')
                windows_end = max((json.loads(r['verified'])['chain_time']+65 for r in rows if r['verified']),default=0)
                if not still_pending and now>=windows_end:
                    self.capture_done.set()
                    finished = self.db.execute("""SELECT COUNT(*) FROM indicator_launch l LEFT JOIN indicator_work w
                        USING(mint) WHERE l.state='eligible' AND (w.status IS NULL OR w.status IN ('pending','running'))""").fetchone()[0]
                    if not finished:
                        self.fail('cohort_complete_or_admission_closed')
                        break
            self.db.execute('PRAGMA wal_checkpoint(PASSIVE)')
            await asyncio.sleep(.5)

    async def run(self):
        worker = asyncio.create_task(self.persist_frames())
        tasks = [asyncio.create_task(method()) for method in
                 (lambda:self.channel('trade'),lambda:self.channel('discovery'),self.verify,
                  self.decisions,self.outcomes,self.manage)]
        try:
            await asyncio.wait(tasks,return_when=asyncio.FIRST_EXCEPTION)
            for task in tasks:
                if task.done() and not task.cancelled():
                    task.result()
        finally:
            self.stop.set()
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
            with suppress(TimeoutError):
                await asyncio.wait_for(self.queue.join(),timeout=2)
            worker.cancel()
            await asyncio.gather(worker,return_exceptions=True)
            terminal = self.reg.get('stop_reason') in ('session_deadline','cohort_complete_or_admission_closed',
                                                          'database_storage_cap','journal_storage_cap')
            for item in self.reg.rows("SELECT * FROM indicator_launch WHERE state='eligible'"):
                self.seal(item,force=terminal)


def summary(reg, directory):
    launches = reg.rows('SELECT * FROM indicator_launch ORDER BY ordinal')
    for row in launches:
        row['verified'] = json.loads(row['verified']) if row['verified'] else None
    enrolled = {r['mint']:r['verified'] for r in launches if r['state']=='eligible'}
    decisions = reg.decisions()
    audits = {(r['mint'],r['age']):json.loads(r['payload']) for r in reg.rows('SELECT * FROM indicator_audit')}
    outcomes = {(r['mint'],r['age'],r['horizon']):json.loads(r['payload']) for r in reg.rows('SELECT * FROM indicator_outcome')}
    frames = []
    for mint in enrolled:
        for age in WINDOWS:
            frame = decisions.get((mint,age))
            if frame:
                item = dict(frame)
            else:
                item = dict(mint=mint,age=age,availability='pending',signal=None)
            item.update(reference_audit=audits.get((mint,age)),
                        outcomes={str(h):outcomes.get((mint,age,h)) for h in PAPER['horizons']})
            frames.append(item)
    heartbeat = reg.get('heartbeat')
    active = reg.get('running',False) and heartbeat is not None and time.time()-heartbeat<5
    connections = reg.rows('SELECT * FROM indicator_connection ORDER BY id')
    by_channel = {}
    for channel in ('discovery','trade'):
        recent = next((r for r in reversed(connections) if r['channel']==channel),None)
        by_channel[channel] = ('healthy' if active and recent and recent['ended'] is None and
                               recent['last_pong'] and time.time()-recent['last_pong']<=10 else
                               'unconfirmed' if active and recent and recent['ended'] is None else 'offline')
    return dict(state='running' if active else 'interrupted' if reg.get('running') else 'stopped',
                heartbeat=heartbeat,reason=reg.get('stop_reason'),deadline=reg.get('deadline'),
                registration=reg.get('registration'),quota=reg.quota(),storage=reg.storage(directory),
                admission_closed=reg.get('admission_closed'),transport=by_channel,
                subscriptions=reg.rows('SELECT * FROM indicator_subscription ORDER BY connection,request'),
                outages=reg.rows('SELECT * FROM indicator_outage ORDER BY id'),
                faults=reg.rows('SELECT * FROM indicator_fault ORDER BY id DESC LIMIT 50'),
                launches=launches,enrolled=len(enrolled),decisions=frames,
                discovery_counts=reg.rows('SELECT disposition,count(*) n FROM indicator_hint GROUP BY disposition'),
                candidate_table=comparison(enrolled,decisions,outcomes,audits),
                alerts={str(age):dict(count=sum(f['age']==age and f.get('signal')=='paper_entry_candidate' for f in frames),
                                      denominator=len(enrolled)) for age in WINDOWS})


def open_existing(directory, *, readonly=False):
    path = directory/'indicator.sqlite'
    if not path.is_file():
        raise SystemExit('No existing indicator run at that ID')
    return Registry(path,readonly=readonly)


def prior_mints(directory):
    known = set()
    sources = [(DB,'SELECT mint FROM tokens')]
    sources.extend((path,"SELECT mint FROM indicator_launch WHERE state='eligible'")
                   for path in ROOT.glob('*/indicator.sqlite') if path.parent!=directory)
    for path,query in sources:
        if not path.is_file():
            continue
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            known.update(row[0] for row in db.execute(query))
    return known


def start(directory, args):
    if (args.credits,args.operations)!=(CREDITS,OPERATIONS):
        raise SystemExit(f'Start requires an explicit allocation of {CREDITS} estimated credits and {OPERATIONS} operations')
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (STATE/'collector.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('The collector lock is already held') from None
        directory.mkdir(mode=0o700,parents=True,exist_ok=True)
        reg = Registry(directory/'indicator.sqlite',registration())
        try:
            now = time.time()
            existing_deadline = reg.get('deadline')
            if existing_deadline is not None and now>=existing_deadline:
                raise SystemExit('The original run deadline has passed. The ledger remains available for offline analysis.')
            if reg.get('stop_reason') in ('cohort_complete_or_admission_closed','database_storage_cap','journal_storage_cap'):
                raise SystemExit('This run is closed. Review the existing ledger and outcomes.')
            if setting(reg.db,'halt'):
                raise SystemExit('Provider halt is persisted. Review the provider and ledger before requesting another run.')
            key = read_key()
            reg.recover(now)
            if existing_deadline is None:
                reg.set('deadline',now+SECONDS)
                write_report(directory/'registration.json',registration())
            else:
                for channel in ('discovery','trade'):
                    reg.outage(channel,reg.get('heartbeat',now),'restart_gap')
            reg.set('stop_requested',False)
            reg.set('running',True)
            reg.set('heartbeat',now)
            reg.set('stop_reason',None)
            write_report(ROOT/'current.json',dict(run_id=directory.name))
            async def run_service():
                service = Service(reg,key,directory)
                service.previous_launches = prior_mints(directory)
                loop = asyncio.get_running_loop()
                for sig in (signal.SIGTERM,signal.SIGINT):
                    loop.add_signal_handler(sig,service.fail,'operator_stop')
                await service.run()
            try:
                asyncio.run(run_service())
            except Exception as error:
                reg.fault('service',type(error).__name__)
                reg.set('stop_reason',type(error).__name__)
            finally:
                reg.set('running',False)
            # The registry remains authoritative if indexing is temporarily unavailable.
            from .knowledge import sync_registry
            try:
                sync_registry(reg.path)
            except (OSError,sqlite3.Error,ValueError) as error:
                reg.fault('knowledge','indexing_pending:'+type(error).__name__)
            write_report(directory/'result.json',summary(reg,directory))
            print(json.dumps({k:summary(reg,directory)[k] for k in ('state','reason','enrolled','quota')},indent=2))
        finally:
            reg.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    sub.add_parser('plan')
    for command in ('start','status','stop'):
        p = sub.add_parser(command)
        p.add_argument('--run-id',required=True)
        if command=='start':
            p.add_argument('--credits',type=int,required=True)
            p.add_argument('--operations',type=int,required=True)
    args = parser.parse_args()
    if args.command=='plan':
        print(json.dumps(registration(),indent=2))
        return
    if not RUN_ID.fullmatch(args.run_id):
        parser.error('Invalid run ID')
    directory = ROOT/args.run_id
    if args.command=='start':
        start(directory,args)
        return
    reg = open_existing(directory,readonly=args.command=='status')
    try:
        if args.command=='stop':
            reg.set('stop_requested',True)
            print('Stop requested')
        else:
            print(json.dumps(summary(reg,directory),indent=2))
    finally:
        reg.close()


if __name__=='__main__':
    main()
