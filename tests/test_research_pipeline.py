"""Focused queue controls with saved Pump10 transactions and a fixture provider."""
import asyncio
from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from suite.decode import Reader, TYPES, b58d, b58e, event_data, instructions, sig
from suite.reference import MINT, CURVE
from suite.research_pipeline import Pipeline
from suite.store import ROOT


TXS = json.loads((ROOT/'fixtures/pump10-opening.json').read_text())['response']['result']['data']
CREATION = TXS[0]


class ResearchQueueControls(unittest.IsolatedAsyncioTestCase):
    async def run_queue(self, transport, *, enqueue, credits=270, stop_requested=lambda: False):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime']+360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            kwargs = dict(index_path=root/'index.sqlite',transport=transport,clock=lambda: now,
                          sleep=sleep,stop_requested=stop_requested)
            with closing(Pipeline(root/'queue.sqlite',cohort='fixture',credits=credits,operations=36,
                                  storage_bytes=8_000_000,target=1,**kwargs)) as queue:
                enqueue(queue)
                for _ in range(40):
                    if not await queue.step():
                        break
                else:
                    self.fail('fixture queue failed to reach a durable resting state')
                return queue.status(MINT),queue.status()

    def known_hint(self,queue):
        queue.enqueue(MINT,signature=sig(CREATION),curve=CURVE)

    def canonical_response(self,method):
        if method=='getSlot':
            return CREATION['slot']+1000
        if method=='getBlockTime':
            return CREATION['blockTime']+300
        if method=='getTransaction':
            return CREATION
        return {'data':TXS}

    async def test_alternate_hint_does_not_replace_original_receipt_or_reset_ledger(self):
        wrong = b58e(b'\x01'*64)

        def enqueue(queue):
            queue.enqueue(MINT,signature=wrong,curve=CURVE,received=1,source='first hint')
            queue.enqueue(MINT,signature=sig(CREATION),curve=CURVE,received=2,source='later hint')

        async def transport(method,params):
            result = None if method=='getTransaction' and params[0]==wrong else self.canonical_response(method)
            return 200,None,{'result':result}

        row,stats = await self.run_queue(transport,enqueue=enqueue)
        self.assertEqual(row['state'],'completed')
        self.assertEqual(row['received'],1)
        self.assertEqual(row['identity']['signature'],sig(CREATION))
        self.assertEqual([r['reason'] for r in row['hints']],['finalized_creation_not_found','verified'])
        self.assertEqual(stats['history_assigned'],1)
        self.assertEqual(stats['operations'],7)

    async def test_wrong_curve_is_unverified_but_exact_unsupported_variant_is_identified(self):
        incorrect_curve = b58e(b'\x03'*32)
        unsupported = deepcopy(CREATION)
        for _,instruction in instructions(unsupported):
            raw = b58d(instruction.get('data',''))
            if event_data(raw)[0] == 'CreateEvent':
                reader = Reader(raw[16:])
                for field in TYPES['CreateEvent']:
                    if field['name'] == 'quote_mint':
                        position = 16+reader.pos
                        instruction['data'] = b58e(raw[:position]+b'\x03'*32+raw[position+32:])
                        break
                    reader.get(field['type'])

        def enqueue(queue):
            queue.enqueue(MINT,signature=sig(CREATION),curve=incorrect_curve)

        async def canonical(method,params):
            return 200,None,{'result':CREATION}

        row,stats = await self.run_queue(canonical,enqueue=enqueue)
        self.assertEqual(row['state'],'partial')
        self.assertIn('discovery_curve',row['reason'])
        self.assertEqual(stats['history_attempted'],0)

        async def alternate_quote(method,params):
            return 200,None,{'result':unsupported}

        row,stats = await self.run_queue(alternate_quote,enqueue=self.known_hint)
        self.assertEqual(row['state'],'unsupported')
        self.assertEqual(row['eligibility_evidence']['quote_asset'],'SPL')
        self.assertEqual(stats['history_attempted'],0)

    async def test_malformed_cursor_keeps_outcome_unavailable(self):
        async def transport(method,params):
            result = self.canonical_response(method)
            if method=='getTransactionsForAddress' and params[0]==CURVE:
                result = dict(result,paginationToken=False)
            return 200,None,{'result':result}

        row,stats = await self.run_queue(transport,enqueue=self.known_hint)
        self.assertEqual(row['state'],'partial')
        self.assertEqual(stats['history_attempted'],1)
        self.assertEqual(stats['outcome_covered'],0)
        self.assertIn('invalid_cursor',[r['state'] for r in row['coverage']['scopes']])
        self.assertTrue(all('change_bps' not in r for r in row['result']['outcomes']))

    async def test_budget_halt_publishes_partial_coverage_for_existing_assignment(self):
        async def transport(method,params):
            return 200,None,{'result':self.canonical_response(method)}

        row,stats = await self.run_queue(transport,enqueue=self.known_hint,credits=3)
        self.assertEqual(stats['halt'],'budget_exhausted')
        self.assertEqual(stats['operations'],3)
        self.assertEqual((row['stage'],row['state']),('done','partial'))
        self.assertEqual(row['reason'],'budget_exhausted')
        self.assertFalse(row['coverage']['history_attempted'])
        self.assertTrue(all(r['state']=='halted' for r in row['coverage']['scopes']))

    async def test_operator_stop_prevents_retry_reservation(self):
        stop = asyncio.Event()

        async def transport(method,params):
            stop.set()
            return 429,None,{'error':{'code':429}}

        row,stats = await self.run_queue(transport,enqueue=self.known_hint,stop_requested=stop.is_set)
        self.assertEqual(stats['operations'],1)
        self.assertIsNone(stats['halt'])
        self.assertEqual(row['stage'],'verify')


    async def test_verification_waits_for_pending_earlier_discovery_hint(self):
        calls = []

        async def transport(method,params):
            calls.append(params[0])
            return 200,None,{'result':None}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            birth = CREATION['blockTime']
            now = birth+46

            async def sleep(seconds):
                nonlocal now
                now += seconds

            first = b58e(b'\x04'*64)
            later = b58e(b'\x05'*64)
            other = b58e(b'\x06'*32)
            with closing(Pipeline(root/'queue.sqlite',cohort='fixture',credits=20,operations=20,
                                  storage_bytes=8_000_000,target=1,index_path=root/'index.sqlite',
                                  transport=transport,clock=lambda:now,sleep=sleep)) as queue:
                queue.enqueue(MINT,signature=first,curve=CURVE,received=birth)
                queue.enqueue(other,signature=later,curve=CURVE,received=birth+1)
                queue.enqueue(MINT,signature=sig(CREATION),curve=CURVE,received=birth+10)
                self.assertTrue(await queue.step())
                self.assertTrue(await queue.step())
                self.assertFalse(await queue.step())
                self.assertEqual(queue.status()['next_due'],birth+55)
                self.assertEqual(calls,[first])
                now = birth+55
                while await queue.step():
                    pass
                self.assertEqual(calls,[first,sig(CREATION),later])
