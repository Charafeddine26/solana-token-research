from copy import deepcopy
import asyncio,json,sqlite3,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch

from suite.collect import manage,page_scope,record_tx,receive,interpret
from suite.decode import PUMP,TOKEN22,VERSION,creation,decode,instructions,sig
from suite.process import derive
from suite.records import add_context,add_paper
from suite.replay import replay
from suite.rpc import RPC,Halt,RequestFailed
from suite.store import ROOT,connect,dumps,overview,setting

P10='5swCxtB6Y1kC5EWzrmACxw6qsnJSk3vWdJuWr7qHpump'
CURVE='wpDoDjCYcfRUMtNcYuvs7MUR2X9jkyTmCs7XLf2w7xq'
OPEN=json.loads((ROOT/'fixtures/pump10-opening.json').read_text())['response']['result']['data']
START=OPEN[0]['blockTime']
SLOT=OPEN[0]['slot']
T=creation(OPEN[0],P10,CURVE)|{'mint':P10}

def seed(db,received=START+10):
    db.execute("INSERT INTO cohorts VALUES('smoke',5,?)",(received,))
    db.execute("INSERT INTO discoveries VALUES(?,'smoke',1,?,'PUMP10',?,?,'admitted')",(P10,received,sig(OPEN[0]),CURVE))
    db.execute('''INSERT INTO tokens(mint,cohort,signature,curve,curve_ata,creator,chain_time,slot,tx_index,
        decimals,variant,quote,created_received) VALUES(?,'smoke',?,?,?,?,?,?,?,?,?,?,?)''',
        (P10,sig(OPEN[0]),T['curve'],T['curve_ata'],T['creator'],START,SLOT,77,6,T['variant'],'SOL',received))
    return db.execute('SELECT * FROM tokens WHERE mint=?',(P10,)).fetchone()

class TemporaryDB:
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.sqlite'
        self.db=connect(self.path)
        self.addCleanup(self.db.close)

class DecodeTests(unittest.TestCase):
    def test_pump10_chain_order_and_exact_amounts(self):
        self.assertEqual([x['transactionIndex'] for x in OPEN],[77,78,79])
        self.assertEqual({(x['blockTime'],x['slot']) for x in OPEN},{(START,SLOT)})
        self.assertEqual(T['decimals'],6)
        trades=[d for x in OPEN for _,_,kind,d in decode(x,T) if kind=='buy']
        self.assertEqual([d['token_raw'] for d in trades],['50000000000000','152720021746390','147279978253595'])
        self.assertEqual([d['curve_lamports'] for d in trades],['1466275660','5521821050','7534724868'])
        self.assertEqual([d['quote_with_protocol_fees_lamports'] for d in trades],['1484604106','5590843814','7628908930'])
        self.assertEqual(sum(int(d['quote_with_protocol_fees_lamports']) for d in trades[1:]),13219752744)
        self.assertEqual([d['is_launch_creator'] for d in trades],[True,False,False])
        self.assertNotEqual(trades[1]['address'],trades[2]['address'])
        self.assertTrue(any(k=='mint_supply' for _,_,k,_ in decode(OPEN[0],T)))

    def test_live_v3_curve_quote_and_fee_inclusive_amount_are_distinct(self):
        xs=json.loads((ROOT/'fixtures/live-v3.json').read_text())
        amounts=[('buy','1204938271','1220000000'),('sell','1204938270','1189876541')]
        for x,(side,curve,fee_inclusive) in zip(xs,amounts,strict=True):
            trades=[d for _,_,kind,d in decode(x['transaction'],x) if kind==side]
            self.assertEqual(len(trades),1)
            d=trades[0]
            self.assertEqual(d['token_raw'],'38850947065560')
            self.assertEqual(d['curve_lamports'],curve)
            self.assertEqual(d['quote_with_protocol_fees_lamports'],fee_inclusive)
            if side=='buy':
                self.assertTrue(any(
                    isinstance(ix.get('parsed'),dict) and ix['parsed'].get('type')=='transfer'
                    and ix['parsed']['info'].get('destination')==x['curve']
                    and ix['parsed']['info'].get('lamports')==int(fee_inclusive)
                    for _,ix in instructions(x['transaction'])))

    def test_repeated_identical_trade_instruction_is_two_events(self):
        x=deepcopy(OPEN[1])
        msg=x['transaction']['message']
        msg['instructions'].append(deepcopy(msg['instructions'][3]))
        group=deepcopy(x['meta']['innerInstructions'][-1])
        group['index']=4
        x['meta']['innerInstructions'].append(group)
        rows=[(i,d['parent']) for i,_,k,d in decode(x,T) if k=='buy']
        self.assertEqual(rows,[('3.6','3'),('4.6','4')])

    def test_standalone_transfer_and_burn_are_not_trades(self):
        x=deepcopy(OPEN[1])
        x['transaction']['message']['instructions']=[
          {'programId':TOKEN22,'parsed':{'type':'transferChecked','info':{
            'mint':P10,'source':T['curve_ata'],'destination':'destination','tokenAmount':{'amount':'9007199254740993','decimals':6}}}},
          {'programId':TOKEN22,'parsed':{'type':'burn','info':{'mint':P10,'account':'destination','amount':'7'}}},
          {'programId':'other','parsed':'rawMemoExample'}]
        x['meta']['innerInstructions']=[]
        rows=decode(x,T)
        self.assertEqual([k for _,_,k,_ in rows],['transfer','burn'])
        self.assertEqual(rows[0][3]['token_raw'],'9007199254740993')

    def test_failed_and_unknown_are_not_trades(self):
        x=deepcopy(OPEN[1])
        x['meta']['err']={'InstructionError':[3,{'Custom':1}]}
        self.assertEqual([k for _,_,k,_ in decode(x,T)],['failed'])
        x['meta']['err']=None
        x['meta']['innerInstructions']=[]
        self.assertTrue(any(k=='unresolved' for _,_,k,_ in decode(x,T)))
        self.assertFalse(any(k=='buy' for _,_,k,_ in decode(x,T)))
        x['transaction']['message']['instructions']=[{'programId':PUMP,'accounts':[CURVE],'data':'11111111'}]
        self.assertEqual([k for _,_,k,_ in decode(x,T)],['unresolved'])

class HistoryTests(TemporaryDB,unittest.IsolatedAsyncioTestCase):
    async def test_operator_stop_signal_is_scoped_to_current_run(self):
        now=time.time()
        self.db.execute("INSERT INTO runs(id,cohort,started,heartbeat,state) VALUES(7,'smoke',?,?,'running')",(now,now))
        setting(self.db,'stop_run',7)
        result=await manage(self.db,None,7,'smoke',5,now+10,asyncio.Event())
        self.assertEqual(result,('paused','operator_stop'))

    async def test_page_cache_restart_overlap_and_empty_terminal_page(self):
        queried=[]
        async def provider(method,params):
            cfg=params[1]
            self.assertEqual(cfg['sortOrder'],'asc')
            self.assertEqual(cfg['filters']['blockTime'],{'gte':START,'lt':START+60})
            self.assertEqual(cfg['filters']['status'],'succeeded')
            cursor=cfg.get('paginationToken')
            queried.append(cursor)
            d={None:([OPEN[0]],'first'), 'first':([OPEN[0],OPEN[1]],'second'),'second':([],'terminal')}[cursor]
            return 200,None,{'result':{'data':d[0],'paginationToken':d[1]}}
        clock=FakeClock()
        rpc=RPC(self.db,transport=provider,clock=clock.now,sleep=clock.sleep)
        status=await page_scope(self.db,rpc,P10,'curve:window',CURVE,START,START+60,SLOT)
        self.assertEqual(status,('terminal_empty',3))
        self.assertEqual(queried,[None,'first','second'])
        self.assertEqual(self.db.execute('SELECT count(*) FROM txs').fetchone()[0],2)
        second=connect(self.path)
        try:
            fresh=RPC(second,transport=provider,clock=clock.now,sleep=clock.sleep)
            self.assertEqual(await page_scope(second,fresh,P10,'curve:window',CURVE,START,START+60,SLOT),status)
            self.assertEqual(len(queried),3)
            self.assertEqual(second.execute('SELECT count(*) FROM history').fetchone()[0],3)
        finally:
            second.close()

    async def test_provisional_checkpoint_preserves_raw_page_and_does_not_certify_tail(self):
        calls=[]
        async def provider(method,params):
            calls.append(params)
            return 200,None,{'result':{'data':[OPEN[0]],'paginationToken':'cursor'}}
        c=FakeClock()
        rpc=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
        result=await page_scope(self.db,rpc,P10,'curve:first60',CURVE,START,START+60,SLOT)
        self.assertEqual(result,('provisional_first_page',1))
        self.assertEqual(len(calls),1)
        self.assertEqual(self.db.execute('SELECT next_cursor FROM history').fetchone()[0],'cursor')

    async def test_failed_signature_scope_and_cursor_cycle(self):
        async def provider(method,params):
            self.assertEqual(params[1]['transactionDetails'],'signatures')
            self.assertEqual(params[1]['limit'],1000)
            self.assertEqual(params[1]['filters']['status'],'failed')
            x=OPEN[1]
            return 200,None,{'result':{'data':[dict(signature=sig(x),slot=SLOT,transactionIndex=78,blockTime=START,err={'test':1})],
                'paginationToken':'cycle'}}
        c=FakeClock()
        rpc=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
        self.assertEqual((await page_scope(self.db,rpc,P10,'failed:curve',CURVE,START,START+60,SLOT,'failed'))[0],
            'cursor_cycle_or_invalid')
        self.assertEqual(self.db.execute('SELECT failed FROM txs').fetchone()[0],1)

class FakeClock:
    def __init__(self): self.value=START+700
    def now(self): return self.value
    async def sleep(self,seconds): self.value+=seconds

class BudgetTests(TemporaryDB,unittest.IsolatedAsyncioTestCase):
    async def test_persistent_limit_reserves_before_network_and_cache_is_free(self):
        c=FakeClock()
        calls=[]
        async def provider(method,params):
            self.assertEqual(overview(self.db)['estimated_credits_reserved'],10*len(calls)+10)
            calls.append(c.now())
            return 200,None,{'result':{'data':[]}}
        args=[CURVE,{'limit':100,'transactionDetails':'full'}]
        with patch('suite.rpc.MAX_CREDITS',20):
            r=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
            await r.call('getTransactionsForAddress',args)
            fresh=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
            await fresh.call('getTransactionsForAddress',args)
            await fresh.call('getTransactionsForAddress',[P10,args[1]])
            with self.assertRaisesRegex(Halt,'budget_exhausted'):
                await fresh.call('getTransactionsForAddress',[P10,args[1]|{'paginationToken':'different'}])
            self.assertEqual(len(calls),2)
            self.assertGreaterEqual(calls[1]-calls[0],.5)
            self.assertEqual(overview(self.db)['requests'],2)

    async def test_retry_after_auth_and_stop_persist(self):
        c=FakeClock()
        times=[]
        async def provider(method,params):
            times.append(c.now())
            return (429,'4',None) if len(times)==1 else (401,None,None)
        r=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
        with self.assertRaisesRegex(Halt,'authentication'):
            await r.call('getTransaction',[sig(OPEN[0])])
        self.assertGreaterEqual(times[1]-times[0],4)
        fresh=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
        with self.assertRaisesRegex(Halt,'authentication'):
            await fresh.call('getTransaction',[sig(OPEN[1])])
        self.assertEqual(len(times),2)
        self.assertEqual(overview(self.db)['estimated_credits_reserved'],2)

    async def test_transient_retry_cap_survives_restart(self):
        c=FakeClock()
        times=[]
        async def provider(method,params):
            times.append(c.now())
            return 503,None,None
        for _ in range(2):
            r=RPC(self.db,transport=provider,clock=c.now,sleep=c.sleep)
            with self.assertRaisesRegex(RequestFailed,'persistent_retry_limit'):
                await r.call('getTransaction',[sig(OPEN[0])])
        self.assertEqual([b-a for a,b in zip(times,times[1:])],[1,2,4])
        self.assertEqual(len(times),4)

class ReplayTests(TemporaryDB,unittest.TestCase):
    def test_feed_recovery_duplicate_discovery_and_gap_accounting(self):
        raw=dumps(dict(txType='create',mint=P10,pool='pump',signature=sig(OPEN[0]),bondingCurveKey=CURVE,is_mayhem_mode=False))
        fid=self.db.execute('INSERT INTO feed(run,received,payload) VALUES(1,?,?)',(START,raw)).lastrowid
        interpret(self.db,'smoke',fid,raw,START)
        receive(self.db,2,'smoke',raw,START+10)
        self.assertEqual(self.db.execute('SELECT count(*) FROM feed').fetchone()[0],2)
        self.assertEqual(self.db.execute('SELECT count(*) FROM discoveries').fetchone()[0],1)
        self.db.execute("INSERT INTO gaps(run,started,ended,reason) VALUES(1,?,?,'disconnected')",(START,START+10))
        self.assertEqual(overview(self.db)['gaps'][0]['reason'],'disconnected')

    def test_event_availability_separation_no_future_transactions_or_duplicate_derivation(self):
        t=seed(self.db)
        late=deepcopy(OPEN[2])
        late['blockTime']+=35
        late['slot']+=70
        for tx,when in ((OPEN[0],START+10),(OPEN[1],START+100),(late,START+200)):
            record_tx(self.db,P10,'curve:window',tx,when)
            record_tx(self.db,P10,'mint:window',tx,when)
        for _ in range(2): derive(self.db,P10,False)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events WHERE kind='buy'").fetchone()[0],3)
        r=replay(self.db,t,'event',30,15)
        self.assertEqual(r['frames'][0]['buy']['events'],2)
        self.assertEqual(r['frames'][1]['buy']['events'],0)
        self.assertEqual(r['frames'][1]['coverage'],'observed_only')
        self.assertEqual(replay(self.db,t,'availability',5,15)['coverage_as_of'],'creation_not_received')
        self.assertEqual(replay(self.db,t,'availability',30,15)['frames'][0]['buy']['events'],1)
        self.assertEqual(replay(self.db,t,'availability',60,15,START+150)['frames'][2]['buy']['events'],0)
        self.assertEqual(replay(self.db,t,'availability',60,15,START+201)['frames'][2]['buy']['events'],1)
        self.assertEqual(replay(self.db,t,'event',50,30)['frames'][1]['coverage'],'partial_duration')

    def test_order_learned_later_does_not_leak_into_availability(self):
        t=seed(self.db)
        creation_tx=deepcopy(OPEN[0])
        creation_tx.pop('transactionIndex')
        record_tx(self.db,P10,'creation',creation_tx,START+10)
        derive(self.db,P10,False)
        record_tx(self.db,P10,'curve:window',OPEN[0],START+100)
        before=replay(self.db,t,'availability',60,30,START+50)
        after=replay(self.db,t,'availability',60,30,START+100)
        self.assertTrue(all(x['tx_index'] is None for x in before['timeline']))
        self.assertTrue(all(x['tx_index']==77 for x in after['timeline']))

    def test_terminal_empty_is_not_complete_without_creation_and_status_evidence(self):
        t=seed(self.db)
        record_tx(self.db,P10,'creation',OPEN[0],START+10)
        progress={k:['terminal_empty',0] for k in ('curve:window','mint:window','failed:curve')}
        self.db.execute('UPDATE tokens SET progress=?',(dumps(progress),))
        derive(self.db,P10,True)
        t=self.db.execute('SELECT * FROM tokens').fetchone()
        self.assertEqual(t['coverage'],'partial')
        self.assertIn('Creation anchor absent',t['reason'])

    def test_social_paper_replay_treats_late_research_as_late(self):
        from suite.dashboard import context_for
        t=seed(self.db)
        add_context(self.db,P10,'exact_contract_mention','https://x.com/p10perps/status/2117959138399682669',START+25,'minute',P10,'high')
        self.assertEqual(context_for(self.db,P10,replay(self.db,t,'event',60),START),[])
        self.assertEqual(len(context_for(self.db,P10,replay(self.db,t,'event',90),START)),1)
        self.assertEqual(context_for(self.db,P10,replay(self.db,t,'availability',90),START),[])
        pid=add_paper(self.db,P10,60,30,'50000000',5,5,'explicit fee assumptions','unavailable','time exit','test')
        row=self.db.execute('SELECT * FROM paper WHERE id=?',(pid,)).fetchone()
        self.assertEqual(row['outcome_status'],'unavailable')
        self.assertIsNone(row['net_lamports'])
        self.assertEqual(json.loads(row['features'])['mode'],'availability')

class ProvisionalTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_trade_journal_preserves_receipt_and_reconciles(self):
        from io import StringIO
        from suite.probe import Experiment, reconcile

        tx = OPEN[1]
        receipt = START + 2.25
        item = {'mint': P10, 'state': 'unverified', 'chain_time': START, 'ack': START - 1}
        journal = StringIO()
        experiment = Experiment(None, 'unused', journal)
        experiment.decode_queue.put_nowait((item, receipt, {
            'context': {'slot': tx['slot']},
            'value': {'signature': sig(tx), 'err': None, 'logs': tx['meta']['logMessages']},
        }))
        experiment.decode_queue.put_nowait(None)
        await experiment.decode_live()
        row = json.loads(journal.getvalue())
        self.assertEqual((row['kind'], row['trade_kind'], row['received']), ('provisional_event', 'buy', receipt))
        reference = [dict(detail, kind=kind, slot=tx['slot'], signature=sig(tx), block_time=START)
                     for _, _, kind, detail in decode(tx, T) if kind == 'buy']
        observed = experiment.provisional_events[P10]
        result, _ = reconcile(item, 'terminal', {sig(tx): tx}, reference, observed, START + 60)
        self.assertEqual(result['matched_events'], 1)
        self.assertEqual(result['delivery_seconds']['median'], 2.25)
        changed = [dict(observed[0], slot=tx['slot']-1)]
        result, _ = reconcile(item, 'terminal', {sig(tx): tx}, reference, changed, START + 60)
        self.assertEqual([x['state'] for x in result['updates']], ['finalized_only', 'slot_corrected'])

    async def test_malformed_and_decoder_exceptions_do_not_drop_following_trade(self):
        from io import StringIO
        from suite.probe import Experiment, parse_logs

        journal = StringIO()
        experiment = Experiment(None,'unused',journal)
        item = {'mint':P10,'state':'unverified'}
        experiment.candidates.append(item)
        experiment.ingest({'id':1,'result':5},START)
        experiment.ingest({'method':'logsNotification','params':{'subscription':5,'result':None}},START+.1)
        for tx in OPEN:
            logs=tx['meta']['logMessages'] if tx is not OPEN[0] else [None]
            payload={'method':'logsNotification','params':{'subscription':5,'result':{
                'context':{'slot':tx['slot']},'value':{'signature':sig(tx),'err':None,'logs':logs}}}}
            experiment.ingest(payload,START+1)
        experiment.decode_queue.put_nowait(None)
        with patch('suite.probe.parse_logs',side_effect=[RuntimeError('parser fault'),parse_logs(OPEN[2]['meta']['logMessages'],P10)]):
            await experiment.decode_live()
        self.assertFalse(experiment.stream_stop.is_set())
        self.assertEqual([f['stage'] for f in experiment.failures],['ingestion','decoding','decoding'])
        self.assertEqual(experiment.provisional_events[P10][0]['signature'],sig(OPEN[2]))

    async def test_journal_io_and_short_write_stop_with_visible_diagnostics(self):
        from io import StringIO
        from suite.probe import Experiment, JournalWriteError

        class FullDisk(StringIO):
            def write(self,value):
                raise OSError('disk full')

        class ShortWrite(StringIO):
            def write(self,value):
                return len(value)-1

        class FlushFailure(StringIO):
            def flush(self):
                raise OSError('flush failed')

        for writer in (FullDisk(),ShortWrite(),FlushFailure()):
            experiment=Experiment(None,'unused',writer)
            with self.assertRaises(JournalWriteError):
                experiment.record('stream_message',received=START,payload={})
            self.assertTrue(experiment.stream_stop.is_set())
            self.assertEqual(experiment.stop_reason,'journal_write_failure')
            self.assertEqual(experiment.failures[0]['received'],START)
        experiment=Experiment(None,'unused',FullDisk())
        item={'mint':P10,'state':'unverified'}
        tx=OPEN[1]
        experiment.decode_queue.put_nowait((item,START+1,{'context':{'slot':tx['slot']},
            'value':{'signature':sig(tx),'err':None,'logs':tx['meta']['logMessages']}}))
        await experiment.decode_live()
        self.assertTrue(experiment.stream_stop.is_set())
        self.assertFalse(experiment.provisional_events[P10])
        self.assertEqual(experiment.failures[0]['record_type'],'provisional_event')

    def test_features_gate_coverage_and_only_use_available_receipts(self):
        from suite.offline_probe import features
        trade={'trade_kind':'buy','received':START+6,'curve_lamports':'5','address':'wallet'}
        evidence={'capture_cutoff':START+60,'ack':START,'feed_received':START,'verified_received':START+9,
                  'transport_markers':[{'state':'pong','received':START+5}]}
        before=features([trade],[],[],START+5,START+6,evidence)
        self.assertEqual(before['buy_count'],0)
        self.assertTrue(before['feature_available']['provisional'])
        self.assertFalse(before['feature_available']['finalized'])
        after=features([trade],[START+6],[{'received':START+1}],START+5,START+10,evidence)
        self.assertEqual(after['buy_count'],1)
        self.assertIn('pipeline_gap',after['coverage_blockers'])
        self.assertIsNone(after['score'])

    def test_quiet_token_on_healthy_socket_has_zero_trade_features(self):
        from suite.offline_probe import features
        evidence={'capture_cutoff':START+60,'ack':START,'feed_received':START,'verified_received':START+8,
                  'transport_markers':[{'state':'connected','received':START-1},{'state':'pong','received':START+9}]}
        frame=features([],[],[],START+5,START+10,evidence)
        self.assertEqual(frame['transport_health'],'healthy')
        self.assertEqual(frame['subscription_health'],'acknowledged')
        self.assertEqual(frame['token_activity'],'quiet_observed')
        self.assertEqual(frame['verified_coverage'],'unverified_as_of')
        self.assertIsNone(frame['last_notification_age_s'])
        self.assertEqual(frame['feature_available'],{'provisional':True,'finalized':True})
        self.assertIsNone(frame['score'])

    def test_active_token_after_disconnect_does_not_restore_health(self):
        from suite.offline_probe import features
        trade={'trade_kind':'buy','received':START+9,'curve_lamports':'5','address':'wallet'}
        evidence={'capture_cutoff':START+60,'ack':START,'feed_received':START,'verified_received':START+4,
                  'transport_traffic':[START+9],
                  'transport_markers':[{'state':'connected','received':START-1},{'state':'pong','received':START+5},
                                       {'state':'disconnected','received':START+8}]}
        frame=features([trade],[START+9],[],START+5,START+10,evidence)
        self.assertEqual(frame['transport_health'],'disconnected')
        self.assertEqual(frame['subscription_health'],'needs_ack')
        self.assertEqual(frame['token_activity'],'trades_observed')
        self.assertEqual(frame['feature_available'],{'provisional':False,'finalized':False})
        evidence['transport_markers'] += [{'state':'connected','received':START+8.5},
                                          {'state':'pong','received':START+9}]
        restored=features([trade],[START+9],[],START+5,START+10,evidence)
        self.assertEqual(restored['transport_health'],'healthy')
        self.assertEqual(restored['subscription_health'],'needs_ack')
        self.assertFalse(restored['feature_available']['provisional'])

    def test_enrolled_without_ack_or_comparison_stays_in_availability_denominator(self):
        from io import StringIO
        from suite.offline_probe import evaluate
        from suite.probe import Experiment
        experiment=Experiment(None,'unused',StringIO())
        experiment.closed_at=START+10
        prior={'enrolled_mints':[P10],'candidates':[{'mint':P10,'state':'eligible','chain_time':START,
                                                     'feed_received':START}],'results':[]}
        with tempfile.TemporaryDirectory() as directory:
            journal=Path(directory)/'receipts.jsonl'
            journal.write_text('')
            result=evaluate(journal,prior,journal,experiment)
        self.assertEqual(result['enrolled_launches'],1)
        self.assertEqual(result['planned_frames'],11)
        self.assertEqual(result['launches'][0]['reference_coverage'],'missing')
        self.assertEqual(result['availability']['provisional']['launches_with_features'],0)
        self.assertEqual(result['availability']['finalized']['available_frames'],0)


class PumpSwapTests(unittest.TestCase):
    def test_saved_v2_buy_and_legacy_sell_reconcile_and_balance_tamper_is_flagged(self):
        from suite.pumpswap import decode_pool

        fixtures=json.loads((ROOT/'fixtures/pumpswap-saved.json').read_text())
        for row in fixtures:
            tx=row['transaction']
            target=row['target']
            decoded=decode_pool(tx,row['mint'],row['pool'])
            match=next(x for x in decoded if x['instruction']==target['instruction'])
            self.assertEqual(match['verification'],'verified')
            self.assertEqual({k:match[k] for k in target},target)
            corrupt=deepcopy(tx)
            vault=match['vault_balances']['base']['account']
            keys=[v['pubkey'] if isinstance(v,dict) else v for v in corrupt['transaction']['message']['accountKeys']]
            index=keys.index(vault)
            balance=next(x for x in corrupt['meta']['postTokenBalances'] if x['accountIndex']==index)
            balance['uiTokenAmount']['amount']=str(int(balance['uiTokenAmount']['amount'])+1)
            tampered=next(x for x in decode_pool(corrupt,row['mint'],row['pool']) if x['instruction']==target['instruction'])
            self.assertEqual(tampered['verification'],'unresolved')
            self.assertIn('base_vault_balance_mismatch',tampered['reasons'])

class ProbeTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_json_and_nonfinite_json_leave_receiver_running(self):
        from io import StringIO
        from suite.probe import Experiment

        journal=StringIO()
        experiment=Experiment(None,'unused',journal)
        experiment.deadline=time.monotonic()+5
        experiment.candidates.append({'mint':P10,'state':'unverified'})
        frames=iter([b'{',b'{"value":NaN}',b'{"jsonrpc":"2.0","id":1,"result":5}'])

        class Socket:
            async def recv(self, **kwargs):
                frame=next(frames,None)
                if frame is None:
                    experiment.stream_stop.set()
                    return b'{}'
                return frame

        await experiment.receive(Socket())
        self.assertEqual(experiment.acks,1)
        self.assertEqual([row['reason'] for row in experiment.failures],['invalid_json','invalid_json'])
        self.assertEqual(experiment.stop_reason,'time_limit')
        self.assertIn('"result":5',journal.getvalue())

class ValidationPlanTests(TemporaryDB,unittest.TestCase):
    def test_start_without_separate_allocation_stops_before_network(self):
        from suite.probe import VALIDATION,run_validation

        self.assertEqual((VALIDATION.credits,VALIDATION.operations),(2442,409))
        validation_db=self.path.with_name('validation.sqlite')
        with patch('suite.probe.connect',side_effect=lambda:connect(self.path)), \
             patch('suite.probe.VALIDATION_DB',validation_db), patch('suite.probe.read_key') as key:
            with self.assertRaisesRegex(SystemExit,'separate authorization'):
                run_validation(self.path.with_suffix('.json'))
        key.assert_not_called()
        self.assertFalse(validation_db.exists())

    def test_terminal_missed_events_count_and_active_launch_minimum_applies(self):
        from suite.probe import validation_statistics

        def rows(n):
            return [dict(mint=str(mint),acknowledged_at=0,status='terminal',updates=[
                dict(state='finalized_only',finalized=dict(block_time=10,signature=str(tx)))
                for tx in range(11)]) for mint in range(n)]
        insufficient=validation_statistics(rows(11),24)
        self.assertEqual((insufficient['reference_transactions'],insufficient['outcome']),(121,'inconclusive'))
        enough=validation_statistics(rows(12),24)
        self.assertEqual((enough['active_launches'],enough['operational_recall'],enough['outcome']),(12,0,'missed_targets'))
