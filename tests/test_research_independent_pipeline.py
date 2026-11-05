"""Independent end-to-end checks. Saved transaction bytes, synthetic provider and timing."""
import asyncio
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from suite import audit_jobs, discovery_cohort, knowledge, knowledge_dashboard, research_run
from suite.decode import b58e, sig
from suite.research_pipeline import Pipeline
from suite.store import ROOT


MINT = '5swCxtB6Y1kC5EWzrmACxw6qsnJSk3vWdJuWr7qHpump'
CURVE = 'wpDoDjCYcfRUMtNcYuvs7MUR2X9jkyTmCs7XLf2w7xq'
OTHER = b58e(bytes([5])*32)
TRANSACTIONS = json.loads((ROOT/'fixtures/pump10-opening.json').read_text())['response']['result']['data']
BIRTH = TRANSACTIONS[0]['blockTime']
SIGNATURE = sig(TRANSACTIONS[0])


def hint(mint, curve, signature):
    return json.dumps(dict(txType='create', pool='pump', is_mayhem_mode=False, mint=mint,
                           bondingCurveKey=curve, signature=signature)).encode()


class Clock:
    def __init__(self):
        self.now = BIRTH+360

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.now += seconds


class IndependentPipelineChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        self.db_path = self.path/'pipeline.sqlite'
        self.index_path = self.path/'index.sqlite'
        self.clock = Clock()

    def open(self, transport, **settings):
        return closing(Pipeline(self.db_path, index_path=self.index_path, transport=transport,
                                clock=self.clock, sleep=self.clock.sleep, **settings))

    def test_registered_batch_limits_and_deadline_cannot_extend_on_reentry(self):
        batch = self.path/'same-batch'
        limits = dict(candidates=4,target=3,segments=2,seconds=120,wall_seconds=400,
                      credits=90,operations=32,storage_bytes=1_048_576,index_growth_bytes=1_048_576)
        registered = research_run.register(batch,**limits)
        with self.assertRaises(FileExistsError):
            research_run.register(batch,**(limits|{'credits':120,'wall_seconds':800}))
        with patch('suite.research_run.time.time',return_value=1_000):
            original = research_run.deadline(batch,400)
        with patch('suite.research_run.time.time',return_value=1_500):
            reentry = research_run.deadline(batch,800)
        self.assertEqual(original,1_400)
        self.assertEqual(reentry,original)
        status = research_run.batch_status(batch)
        self.assertEqual(status['config'],registered)
        self.assertEqual(status['deadline'],original)
        self.assertEqual(status['discovery_operations_upper_bound'],0)

    def test_supervisor_limits_failed_restarts_and_preserves_deadline(self):
        batch = self.path/'supervised-fixture'
        batch.mkdir()
        children = []

        class FailingWorker:
            def __init__(self, command):
                children.append(command)

            def wait(self):
                if len(children)==2:
                    raise InterruptedError('synthetic supervisor termination')
                return 9

        config = dict(wall_seconds=100,process_restart_cap=2)
        with (patch('suite.research_run.time.time',return_value=1_000),
              patch('suite.research_run.time.sleep'),
              patch('suite.research_run.signal.signal'),
              patch('suite.research_run.subprocess.Popen',FailingWorker)):
            with self.assertRaisesRegex(InterruptedError,'synthetic supervisor termination'):
                research_run.supervise(batch,batch.name,config,drain_only=True)
            self.assertEqual(len(children),2)
            self.assertTrue((batch/'supervised-start').exists())
            self.assertTrue((batch/'restart-1').exists())
            self.assertFalse((batch/'restart-2').exists())
            with self.assertRaisesRegex(RuntimeError,'restart cap'):
                research_run.supervise(batch,batch.name,config,drain_only=True)
            self.assertEqual(research_run.supervise(batch,batch.name,config,drain_only=True),'process_restart_cap')
        self.assertEqual(len(children),3)
        self.assertTrue(all(cmd==children[0] and '--drain-only' in cmd for cmd in children))
        self.assertEqual(len(list(batch.glob('restart-[0-9]*'))),2)
        with patch('suite.research_run.time.time',return_value=1_150):
            self.assertEqual(research_run.supervise(batch,batch.name,config,drain_only=True),'session_deadline')
        self.assertEqual(len(children),3)
        self.assertEqual(float((batch/'deadline').read_text()),1_100)

    async def test_discovery_to_audit_survives_verify_and_page_restart(self):
        calls = []
        first = Counter()

        async def transport(method, params):
            calls.append((method,params))
            if method == 'getTransaction':
                self.assertEqual(params[0],SIGNATURE)
                first['verification'] += 1
                if first['verification'] == 1:
                    raise asyncio.CancelledError
                result = TRANSACTIONS[0]
            elif method == 'getSlot':
                result = TRANSACTIONS[0]['slot']+1000
            elif method == 'getBlockTime':
                result = BIRTH+300
            else:
                address, options = params
                self.assertEqual(options['commitment'],'finalized')
                self.assertEqual(options['filters']['status'],'succeeded')
                token = options.get('paginationToken')
                if address == CURVE and token is None:
                    first['curve_page'] += 1
                    if first['curve_page'] == 1:
                        return 429, '7', {'error':{'code':429}}
                    result = {'data':TRANSACTIONS[:2], 'paginationToken':'curve-next'}
                elif address == CURVE:
                    self.assertEqual(token,'curve-next')
                    result = {'data':TRANSACTIONS[1:]}
                else:
                    result = {'data':TRANSACTIONS}
            return 200,None,{'result':result}

        config = dict(candidates=1, target=1, segments=1, seconds=60)
        cohort = 'independent-fixture'
        stop = asyncio.Event()

        async def fake_capture(db, *args, **kwargs):
            raw = hint(MINT,CURVE,SIGNATURE)
            for offset, data in enumerate([raw, raw, hint(OTHER,CURVE,SIGNATURE)]):
                discovery_cohort.ingest(db,BIRTH+offset,data)
            discovery_cohort.open_gap(db,BIRTH+4,'synthetic outage')
            return 'session_deadline'

        with self.open(transport,cohort=cohort,credits=270,operations=36,target=1,
                       storage_bytes=16_000_000) as pipeline:
            with self.assertRaises(asyncio.CancelledError):
                await research_run.run_batch(self.path,cohort,config,pipeline,stop,
                    index_path=self.index_path,capture=fake_capture)
            self.assertEqual(pipeline.usage()['operations'],1)
        with self.open(transport) as pipeline:
            for _ in range(14):
                self.assertTrue(await pipeline.step())
                row = pipeline.db.execute(
                    "SELECT cursor FROM research_pages WHERE scope='curve' AND page=1").fetchone()
                if row is not None:
                    break
            else:
                self.fail('never persisted first curve page')
        with self.open(transport) as pipeline:
            await research_run.run_batch(self.path,cohort,config,pipeline,stop,
                index_path=self.index_path,capture=fake_capture)
            self.assertEqual(pipeline.status(MINT)['stage'],'done')
            self.assertEqual(pipeline.status(MINT)['state'],'completed')
            self.assertIsNone(pipeline.status(OTHER))
            counts = pipeline.status()
            self.assertEqual([counts[field] for field in ('discovered','eligibility_checked','eligible',
                'history_attempted','behavior_covered','outcome_covered','execution_supported')], [1,1,1,1,1,1,0])
            totals = pipeline.usage()
            await research_run.run_batch(self.path,cohort,config,pipeline,stop,
                index_path=self.index_path,capture=fake_capture)
            self.assertEqual(pipeline.usage(),totals)
        self.assertEqual(first,{'verification':2,'curve_page':2})
        self.assertEqual(sum(method=='getTransactionsForAddress' and params[1].get('paginationToken')=='curve-next'
                             for method,params in calls),1)
        with closing(knowledge.connect(self.index_path,readonly=True)) as db:
            data = knowledge.contract(db,MINT)
            outcomes = [r['payload'] for r in data['records'] if r['kind']=='outcome']
            self.assertEqual(len(outcomes),4)
            self.assertTrue(all(row['change_bps']==0 for row in outcomes))
            self.assertTrue(all(row['execution']['status']=='unavailable' for row in outcomes))
            excluded = knowledge.contract(db,OTHER)
            self.assertTrue(excluded['found'])
            self.assertFalse(any(r['kind']=='identity' for r in excluded['records']))

    async def test_unknown_audit_queues_once_then_resolves_with_fixture_provider(self):
        root = self.path/'audits'
        token = audit_jobs.token()
        self.assertEqual(audit_jobs.queue(MINT, 'wrong', True, root=root, index_path=self.index_path),403)
        self.assertEqual(audit_jobs.queue(MINT, token, False, root=root, index_path=self.index_path),400)
        self.assertIsNone(audit_jobs.status(MINT,root=root))
        for _ in range(2):
            self.assertEqual(audit_jobs.queue(MINT,token,True,root=root,index_path=self.index_path),303)
        initial = audit_jobs.status(MINT,root=root,accounting=True)
        self.assertEqual(initial['job']['state'],'queued')
        self.assertEqual(initial['pipeline']['discovered'],1)
        self.assertEqual(initial['pipeline']['operations'],0)

        calls = []

        async def transport(method, params):
            calls.append((method,params))
            if method == 'getSlot':
                result = TRANSACTIONS[0]['slot']+1000
            elif method == 'getBlockTime':
                result = BIRTH+300
            else:
                self.assertEqual(method,'getTransactionsForAddress')
                result = {'data':TRANSACTIONS}
            return 200,None,{'result':result}

        job_db = audit_jobs.path(MINT,root)
        with closing(Pipeline(job_db,index_path=self.index_path,transport=transport,clock=self.clock,
                              sleep=self.clock.sleep)) as pipeline:
            self.assertEqual(await audit_jobs.drain(pipeline,audit_jobs.stop_path(job_db)),'drained_or_waiting')
        self.assertEqual(calls[0][0],'getTransactionsForAddress')
        self.assertEqual(calls[0][1][0],MINT)
        status = audit_jobs.status(MINT,root=root,accounting=True)
        self.assertEqual(status['job']['state'],'completed')
        self.assertEqual(status['pipeline']['operations'],6)
        self.assertEqual(status['pipeline']['estimated_credits'],42)
        with closing(knowledge.connect(self.index_path,readonly=True)) as db:
            payload = knowledge.contract(db,MINT)
            payload['acquisition'] = status['job']
            page = knowledge_dashboard.view(payload)
            self.assertIn('Job completed',page)
            self.assertIn('Reserved 42 of 270 estimated credits',page)
            self.assertIn('6 of 36 provider requests',page)
            self.assertIn('retrospective_only',page)

    async def test_modern_complete_cohort_reuses_cached_research_without_job(self):
        root = self.path/'audits'
        with closing(knowledge.connect(self.index_path)) as db, db:
            knowledge.insert(db,'research-fixture',MINT,'identity',{'chain_time':BIRTH},'fixture')
            knowledge.insert(db,'research-fixture',MINT,'coverage',
                {'coverage':'complete','behavior_complete':True,'outcomes_complete':True},'fixture', version='finalized-research-v1')
            for age in (30,60):
                knowledge.insert(db,'research-fixture',MINT,'features',
                    {'status':'verified','features':{'bins':[]}},'fixture',age=age,
                    version='finalized-research-v1',mode='retrospective')
        self.assertEqual(audit_jobs.queue(MINT,audit_jobs.token(),True,root=root,index_path=self.index_path),303)
        self.assertFalse(audit_jobs.path(MINT,root).exists())

    async def test_provider_timeout_retry_bound_preserves_missing_evidence(self):
        calls = []

        async def transport(method, params):
            calls.append((method,params))
            return 0,None,None

        with self.open(transport,cohort='timeout-fixture',credits=270,operations=36,target=1,
                       storage_bytes=16_000_000) as pipeline:
            pipeline.enqueue(MINT,signature=SIGNATURE,curve=CURVE,received=BIRTH,source='synthetic')
            while await pipeline.step():
                pass
            state = pipeline.status(MINT)
            self.assertEqual((state['stage'],state['state']),('done','partial'))
            self.assertIn('retry_limit',state['reason'])
            self.assertIsNone(state['identity'])
            self.assertEqual(pipeline.status()['history_attempted'],0)
        with self.open(transport) as pipeline:
            self.assertFalse(await pipeline.step())
            self.assertEqual(pipeline.usage(),{'operations':2,'estimated_credits':2})
        self.assertEqual(len(calls),2)
        with closing(knowledge.connect(self.index_path,readonly=True)) as db:
            evidence = knowledge.contract(db,MINT)
            self.assertTrue(evidence['found'])
            self.assertFalse(any(row['kind']=='outcome' for row in evidence['records']))

    async def test_budget_denial_precedes_provider_call_across_reopen(self):
        async def unexpected_provider(*args):
            self.fail('operation budget was exhausted before this call')

        with self.open(unexpected_provider,cohort='no-budget',credits=0,operations=0,target=1,
                       storage_bytes=16_000_000) as pipeline:
            pipeline.enqueue(MINT,signature=SIGNATURE,curve=CURVE,received=BIRTH,source='synthetic')
            await pipeline.step()
            self.assertEqual(pipeline.usage(),{'operations':0,'estimated_credits':0})
        with self.open(unexpected_provider) as pipeline:
            self.assertEqual(pipeline.status()['halt'],'budget_exhausted')
            self.assertFalse(await pipeline.step())
            self.assertEqual(pipeline.usage(),{'operations':0,'estimated_credits':0})

    async def test_cooldown_and_inter_segment_grace_do_not_exit_early_or_open_extra_segment(self):
        second_mint = b58e(bytes([9])*32)
        second_sig = b58e(bytes([9])*64)
        cooldown_seen = False

        async def transport(method, params):
            nonlocal cooldown_seen
            if method == 'getTransaction':
                if not cooldown_seen:
                    cooldown_seen = True
                    return 429, '70', {'error': {'code': 429}}
                if params[0] == SIGNATURE:
                    return 200, None, {'result': TRANSACTIONS[0]}
                return 200, None, {'result': None}
            if method == 'getSlot':
                return 200, None, {'result': TRANSACTIONS[0]['slot']+1000}
            if method == 'getBlockTime':
                return 200, None, {'result': BIRTH+300}
            return 200, None, {'result': {'data': TRANSACTIONS}}

        self.clock.now = BIRTH + 10
        config = dict(candidates=2, target=1, segments=2, seconds=60)
        stop = asyncio.Event()

        async def fake_capture(db, *args, **kwargs):
            discovery_cohort.ingest(db, BIRTH, hint(MINT, CURVE, SIGNATURE))
            return 'session_deadline'

        async def advance_on_wait(fut, timeout):
            fut.close()
            self.clock.now += max(0, timeout) + 0.001
            raise TimeoutError

        old_index = self.path/'old'/'knowledge.sqlite'
        with closing(Pipeline(self.db_path, index_path=old_index, transport=transport,
                              clock=self.clock, sleep=self.clock.sleep, cohort='grace-cooldown',
                              credits=270, operations=36, target=1, storage_bytes=16_000_000)) as pipeline:
            with patch('suite.research_run.asyncio.wait_for', side_effect=advance_on_wait):
                reason = await research_run.run_batch(
                    self.path, 'grace-cooldown', config, pipeline, stop,
                    index_path=old_index, capture=fake_capture, wait_for_due=True)
            self.assertEqual(reason, 'drained_or_waiting')
            self.assertEqual(pipeline.status(MINT)['state'], 'completed')
            self.assertEqual(pipeline.status()['history_assigned'], 1)
            self.assertFalse((self.path/'discovery-02.sqlite').exists())
        with self.assertRaises(ValueError):
            with closing(Pipeline(self.db_path, index_path=self.path/'other.sqlite', transport=transport)):
                pass
        relocated = self.path/'token-research-suite'/'knowledge.sqlite'
        relocated.parent.mkdir(parents=True, exist_ok=True)
        with patch.object(knowledge, 'DB', relocated):
            with closing(Pipeline(self.db_path, index_path=relocated, transport=transport)) as pipeline:
                self.assertEqual(pipeline.index_path, relocated.resolve())
