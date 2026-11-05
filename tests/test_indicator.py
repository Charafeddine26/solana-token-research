import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from suite.decode import b58e
from suite.indicator import WINDOWS, assess, behavior, comparison
from suite.indicator_service import Service, phase, registration, summary
from suite.indicator_store import CREDITS, OPERATIONS, CapReached, Registry, RotatingJournal
from suite.rpc import Halt
from suite.store import dumps

MINT = b58e(bytes(range(32)))
CURVE = b58e(bytes(range(1,33)))
SIGNATURE = b58e(bytes(range(64)))


class IndicatorTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.reg = Registry(self.path/'indicator.sqlite',registration())
        self.addCleanup(self.reg.close)
        self.service = Service(self.reg,'fixture-key',self.path)
        self.born = int(time.time())-58

    def launch(self):
        info = dict(chain_time=self.born,slot=1,creator='creator')
        self.reg.db.execute("INSERT INTO indicator_launch(mint,curve,signature,receipt,state,verified_at,verified) "
                            "VALUES(?,?,?,?,'eligible',?,?)",
                            (MINT,CURVE,SIGNATURE,self.born,self.born+12,dumps(info)))
        return self.reg.rows('SELECT * FROM indicator_launch')[0]

    def subscribe(self, opened, ack, pong, ended=None):
        connection = self.reg.db.execute('INSERT INTO indicator_connection(channel,opened,last_pong,ended) VALUES(?,?,?,?)',
                                         ('trade',opened,pong,ended)).lastrowid
        self.reg.db.execute('INSERT INTO indicator_subscription(connection,mint,request,sent,ack,remote,ended) VALUES(?,?,?,?,?,?,?)',
                            (connection,MINT,1,opened,ack,connection,ended))
        return connection

    def test_quiet_covered_vs_startup_censored(self):
        item = self.launch()
        now = self.born+59.6
        self.subscribe(self.born,self.born+2,now-.1)
        frame = self.service.evaluate(item,60,now)
        self.assertEqual(frame['signal'],'watch')
        self.assertEqual(frame['availability'],'on_time')
        self.assertTrue(frame['opening_startup_censored'])
        self.assertEqual(frame['features']['bins'][0]['buy_count'],0)
        self.reg.db.execute('UPDATE indicator_subscription SET ack=?',(self.born+29,))
        frame = self.service.evaluate(item,60,now)
        self.assertEqual(frame['signal'],'insufficient_data')
        self.assertEqual(frame['availability'],'startup_censored')
        self.assertIsNone(frame['features'])

    def test_reconnect_restores_only_a_complete_required_window(self):
        item = self.launch()
        now = self.born+59.6
        first = self.subscribe(self.born,self.born+1,self.born+20,self.born+20)
        self.reg.outage('trade',self.born+20,'test_disconnect')
        self.subscribe(self.born+22,self.born+23,now-.1)
        self.reg.restored('trade',self.born+22)
        self.assertEqual(self.service.evaluate(item,60,now)['signal'],'watch')
        self.reg.db.execute('UPDATE indicator_outage SET end=?',(self.born+35,))
        frame = self.service.evaluate(item,60,now)
        self.assertEqual(frame['signal'],'insufficient_data')
        self.assertIn('trade_outage_overlaps_required_window',frame['reasons'])
        self.assertEqual(first,1)

    def test_processing_and_decisions_are_never_backdated(self):
        item = self.launch()
        now = self.born+59.6
        self.subscribe(self.born,self.born+2,now-.1)
        self.service.in_process[42] = now-.01
        self.assertIn('unprocessed_receipt_at_snapshot',self.service.evaluate(item,60,now)['reasons'])
        self.service.in_process.clear()
        frame = self.service.evaluate(item,60,now)
        self.assertTrue(self.reg.append_decision(MINT,60,frame))
        self.assertFalse(self.reg.append_decision(MINT,60,dict(frame,signal='avoid')))
        self.assertEqual(self.reg.decisions()[MINT,60]['signal'],'watch')
        self.reg.db.execute('DELETE FROM indicator_decision_commit')
        self.assertEqual(self.reg.decisions()[MINT,60]['signal'],'insufficient_data')

    async def test_malformed_and_duplicate_frames_do_not_stop_collection(self):
        self.launch()
        now = time.time()
        c = self.subscribe(now-8,now-7,now-.1)
        payload = dict(method='logsNotification',params=dict(subscription=c,result=dict(
            context=dict(slot=5),value=dict(signature=SIGNATURE,logs=[],err=None))))
        event = dict(kind='buy',address='wallet',curve_lamports='5',token_raw='4',ordinal=1,event_timestamp=self.born+40)
        await self.service.trade_frame(c,dict(method='logsNotification',params=[]),now,now,{})
        with patch('suite.indicator_service.parse_logs',side_effect=lambda *args:([event.copy()],False,False)):
            await self.service.trade_frame(c,payload,now,now+.001,dict(file='fixture',offset=1))
            await self.service.trade_frame(c,payload,now+.05,now+.06,dict(file='duplicate',offset=2))
        saved = self.reg.rows('SELECT received,evidence FROM indicator_event')
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]['received'],now)
        self.assertEqual(json.loads(saved[0]['evidence'])['file'],'fixture')
        self.assertEqual(self.reg.rows('SELECT reason FROM indicator_fault')[0]['reason'],'malformed_notification')

    async def test_heartbeat_disconnects_backoff_and_persist_attempts(self):
        @asynccontextmanager
        async def ws(*args,**kwargs):
            yield object()
        self.service.ws = ws
        attempted = []
        async def session(socket,channel,connection):
            attempted.append(connection)
            if len(attempted)==1:
                raise TimeoutError()
            if len(attempted)==2:
                raise OSError()
            self.service.capture_done.set()
        self.service.session = session
        with patch('suite.indicator_service.RECONNECT_DELAYS',(0,0,0)):
            await self.service.channel('trade')
        self.assertEqual(len(attempted),3)
        self.assertEqual(self.reg.get('trade_attempts'),3)
        self.assertEqual(self.reg.quota()['operations'],3)
        self.assertEqual(self.reg.quota()['reserved_credits'],450)
        self.assertTrue(self.reg.rows('SELECT * FROM indicator_outage'))
        resumed = Service(self.reg,'fixture-key',self.path,ws=ws)
        await resumed.channel('trade')
        self.assertEqual(self.reg.quota()['operations'],3)

    async def test_provider_error_and_crash_keep_reservations(self):
        async def quota_error(method,params):
            return 402,None,{'error':{'code':402,'message':'quota'}}
        self.service.rpc.transport = quota_error
        with phase('creation'),self.assertRaises(Halt):
            await self.service.rpc.call('getTransaction',[SIGNATURE],nullable=True)
        self.assertEqual(self.reg.quota()['operations'],1)
        with phase('creation'),self.assertRaises(Halt):
            await self.service.rpc.call('getTransaction',[SIGNATURE],nullable=True,unique='again')
        self.assertEqual(self.reg.quota()['operations'],1)
        now = time.time()
        self.subscribe(now-10,now-8,now-2)
        chunk = self.reg.lease()
        self.reg.recover(now)
        self.assertEqual(self.reg.quota()['byte_leases'],chunk)
        self.assertEqual(self.reg.rows('SELECT reason FROM indicator_outage')[0]['reason'],'interrupted_process')
        self.assertEqual(self.reg.rows('SELECT ended FROM indicator_connection')[0]['ended'],now-2)

    async def test_journal_failure_fails_closed(self):
        writer = asyncio.create_task(self.service.persist_frames())
        with patch.object(self.service.journal,'append',side_effect=OSError()):
            pending = self.service.enqueue(b'bad','trade',1,time.time())
            with self.assertRaises(CapReached):
                await pending
            await writer
        self.assertTrue(self.service.stop.is_set())
        self.assertEqual(self.reg.get('stop_reason'),'journal_write_failure')
        self.assertFalse(self.reg.rows('SELECT * FROM indicator_event'))

    def test_journal_rotation_and_restart_preserve_original_bytes(self):
        j = RotatingJournal(self.path,segment_limit=35,total_limit=100)
        j.append([{'x':'1234567890'},{'x':'abcdefghij'}])
        saved = {p.name:p.read_bytes() for p in self.path.glob('receipts-*')}
        self.assertEqual(len(saved),2)
        restart = RotatingJournal(self.path,segment_limit=35,total_limit=100)
        restart.append([{'x':'next'}])
        self.assertTrue(all((self.path/name).read_bytes()==body for name,body in saved.items()))
        with self.assertRaises(CapReached):
            restart.append([{'x':'1234567890'} for _ in range(4)])

    def test_fixed_rules_and_launch_denominator(self):
        events = [dict(kind='buy',address=str(i),curve_lamports='10',event_timestamp=100+(32 if i<3 else 46))
                  for i in range(5)]
        self.assertEqual(assess(60,behavior(events,'creator',100,WINDOWS[60]),[])[0],'paper_entry_candidate')
        self.assertEqual(assess(60,None,['gap'])[0],'insufficient_data')
        rows = comparison({'a':{'creator':'c'},'b':{'creator':'c'}},
                          {('a',60):{'signal':'paper_entry_candidate','availability':'on_time'}},{})
        row = next(r for r in rows if r['age']==60 and r['horizon']==60 and r['group']=='all_enrolled')
        self.assertEqual(row['count'],2)
        self.assertEqual(row['price_missing'],{'pending':2})
        self.assertEqual((CREDITS,OPERATIONS),(2466,507))


    async def test_rpc_cache_survives_restart_and_receipt_pipeline_writes_once(self):
        async def finalized_slot(method,params):
            return 200,None,{'result':42}
        self.service.rpc.transport = finalized_slot
        with phase('watermark'):
            result = await self.service.rpc.call('getSlot',[{'commitment':'finalized'}],unique=MINT)
        self.assertEqual(result[0],42)
        resumed = Service(self.reg,'fixture-key',self.path)
        with phase('watermark'):
            cached = await resumed.rpc.call('getSlot',[{'commitment':'finalized'}],unique=MINT)
        self.assertEqual(cached,result)
        self.assertEqual(self.reg.quota()['operations'],1)

        writer = asyncio.create_task(resumed.persist_frames())
        work = asyncio.Queue()
        receiver = asyncio.create_task(resumed.processor('discovery',1,work))
        raw = dumps(dict(txType='create',pool='pump',is_mayhem_mode=False,mint=MINT,
                         bondingCurveKey=CURVE,signature=SIGNATURE)).encode()
        for frame in (b'bad json',raw,raw):
            received = time.time()
            pending = resumed.enqueue(frame,'discovery',1,received)
            await work.put((frame,received,pending))
        await asyncio.wait_for(work.join(),timeout=2)
        writer.cancel()
        receiver.cancel()
        await asyncio.gather(writer,receiver,return_exceptions=True)
        self.assertEqual(len(self.reg.rows('SELECT * FROM indicator_launch')),1)
        self.assertEqual([r['disposition'] for r in self.reg.rows('SELECT * FROM indicator_hint')],
                         ['candidate','duplicate_hint'])
        self.assertEqual(len(list(self.path.glob('receipts-*'))),1)
        self.assertEqual(self.reg.rows('SELECT reason FROM indicator_fault')[0]['reason'],'malformed_frame')

    def test_outcome_reconciliation_preserves_decision_and_quote_gate(self):
        item = self.launch()
        now = self.born+59.6
        self.subscribe(self.born,self.born+2,now-.1)
        frame = self.service.evaluate(item,60,now)
        self.reg.append_decision(MINT,60,frame)
        before = self.reg.rows('SELECT payload FROM indicator_decision')[0]['payload']
        self.reg.db.execute("INSERT INTO indicator_work VALUES(?,'running',?)",(MINT,now))
        self.service.write_outcomes(dict(mint=MINT,chain_time=self.born,creator='creator'),
            [dict(age=0,reserves=(100,200))],246,None,[],[],{})
        data = summary(self.reg,self.path)
        row = next(r for r in data['decisions'] if r['age']==60)
        self.assertEqual(row['reference_audit']['input_coverage'],'verified')
        self.assertEqual(row['outcomes']['180']['price']['price_direction'],'equal')
        self.assertEqual(row['outcomes']['180']['execution']['reason'],'historical_fee_schedule_and_permissions_unverified')
        self.assertEqual(self.reg.rows('SELECT payload FROM indicator_decision')[0]['payload'],before)


    async def test_service_start_stop_with_fake_discovery_and_trade_sockets(self):
        self.reg.set('deadline',time.time()+10)
        discovery = dumps(dict(txType='create',pool='pump',is_mayhem_mode=False,mint=MINT,
                               bondingCurveKey=CURVE,signature=SIGNATURE)).encode()
        test = self

        class Socket:
            def __init__(self,is_discovery):
                self.incoming = asyncio.Queue()
                if is_discovery:
                    self.incoming.put_nowait(discovery)
            async def ping(self):
                result = asyncio.get_running_loop().create_future()
                result.set_result(None)
                return result
            async def recv(self,decode=False):
                return await self.incoming.get()
            async def send(self,body):
                message = json.loads(body)
                if message['method']=='logsSubscribe':
                    await self.incoming.put(dumps(dict(id=message['id'],result=1234)).encode())
                else:
                    test.assertEqual(message['method'],'subscribeNewToken')

        @asynccontextmanager
        async def fake_ws(url,**kwargs):
            yield Socket('pumpportal' in url)

        self.service.ws = fake_ws
        task = asyncio.create_task(self.service.run())
        try:
            for _ in range(30):
                if self.reg.rows('SELECT ack FROM indicator_subscription WHERE ack IS NOT NULL'):
                    break
                await asyncio.sleep(.03)
            self.assertEqual(len(self.reg.rows('SELECT ack FROM indicator_subscription WHERE ack IS NOT NULL')),1)
        finally:
            self.service.fail('operator_stop')
            await asyncio.wait_for(task,timeout=4)
        self.assertEqual(self.reg.quota()['operations'],2)
        self.assertEqual(len(self.reg.rows('SELECT * FROM indicator_launch')),1)
        self.assertFalse(self.reg.rows('SELECT * FROM indicator_connection WHERE ended IS NULL'))

    def test_suspended_scheduler_cannot_reuse_a_late_pong_for_eligibility(self):
        item = self.launch()
        now = time.time()
        self.subscribe(now-25,now-23,now-.01)
        self.service.scheduler_tick = now-8
        decision = self.service.evaluate(item,60,now)
        self.assertEqual(decision['signal'],'insufficient_data')
        self.assertEqual(self.reg.get('stop_reason'),'scheduler_gap')
        outage = self.reg.rows('SELECT start,end,reason FROM indicator_outage')[0]
        self.assertEqual(outage['start'],now-8)
        self.assertIsNone(outage['end'])
        self.assertEqual(outage['reason'],'scheduler_gap')
