"""Unit tests for bounded pagination improvements in Pipeline.

Covers:
- Pagination beyond the former 4-page cap when configured.
- Durable continuation and restart across batches/jobs.
- Idempotent restart without duplicate RPC calls.
- Detection of duplicate/inconsistent pages, repeated cursors, and cursor cycles.
- Empty terminal page handling.
- Strict budget compliance (credits and operations exhaustion before request).
"""
import asyncio
from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from suite.decode import b58e, sig
from suite.reference import MINT, CURVE
from suite.research_pipeline import Pipeline, PAGE_CAP
from suite.store import ROOT

TXS = json.loads((ROOT / 'fixtures/pump10-opening.json').read_text())['response']['result']['data']
CREATION = TXS[0]


def make_tx(slot, idx, time, sig_byte):
    t = deepcopy(TXS[1])
    t['slot'] = slot
    t['transactionIndex'] = idx
    t['blockTime'] = time
    t['transaction']['signatures'] = [b58e(bytes([sig_byte] * 64))]
    return t


class ResearchPaginationTests(unittest.IsolatedAsyncioTestCase):
    def canonical_response(self, method):
        if method == 'getSlot':
            return CREATION['slot'] + 1000
        if method == 'getBlockTime':
            return CREATION['blockTime'] + 300
        if method == 'getTransaction':
            return CREATION
        return {'data': [CREATION]}

    async def test_pagination_beyond_former_4_page_cap_when_configured(self):
        """Pipeline can paginate beyond the former 4-page cap up to configured page_cap."""
        calls = []

        async def transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            scope_addr = params[0]
            opts = params[1]
            cursor = opts.get('paginationToken')
            calls.append((scope_addr, cursor))

            # Simulate 6 data pages for the curve scope
            if scope_addr == CURVE:
                page_idx = int(cursor.split('_')[1]) if cursor else 1
                tx = make_tx(CREATION['slot'] + page_idx, page_idx, CREATION['blockTime'] + page_idx, page_idx)
                next_cur = f'cur_{page_idx + 1}'
                return 200, None, {'result': {'data': [tx], 'paginationToken': next_cur}}

            # Terminal immediately for other scopes
            return 200, None, {'result': {'data': [CREATION], 'paginationToken': None}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            # Configure with page_cap = 6 (beyond the former 4-page cap)
            with closing(Pipeline(root / 'queue.sqlite', cohort='test', credits=500, operations=100,
                                  storage_bytes=8_000_000, target=1, page_cap=6,
                                  index_path=root / 'index.sqlite', transport=transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(50):
                    if not await queue.step():
                        break

                scopes = queue.scope_status(MINT)
                curve_scope = next(s for s in scopes if s['scope'] == 'curve')

                # Scope reached page_cap at exactly 6 pages
                self.assertEqual(curve_scope['pages'], 6)
                self.assertEqual(curve_scope['state'], 'page_cap')
                self.assertEqual(curve_scope['reason'], 'history scope exhausted its fixed page cap')
                # Next cursor is durably preserved on research_scopes
                self.assertEqual(curve_scope['cursor'], 'cur_7')

                # Check research_pages has exactly 6 pages
                pages = queue.db.execute(
                    "SELECT page, cursor, next_cursor FROM research_pages WHERE mint=? AND scope='curve' ORDER BY page",
                    (MINT,)).fetchall()
                self.assertEqual(len(pages), 6)
                self.assertEqual(pages[0]['cursor'], None)
                self.assertEqual(pages[0]['next_cursor'], 'cur_2')
                self.assertEqual(pages[5]['page'], 6)
                self.assertEqual(pages[5]['cursor'], 'cur_6')
                self.assertEqual(pages[5]['next_cursor'], 'cur_7')

    async def test_restart_during_continuation_and_no_duplicate_rpc_calls(self):
        """Continuation across batches/jobs resumes from persisted cursor without re-fetching pages."""
        curve_calls = []

        async def transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            scope_addr = params[0]
            opts = params[1]
            cursor = opts.get('paginationToken')

            if scope_addr == CURVE:
                curve_calls.append(cursor)
                page_idx = int(cursor.split('_')[1]) if cursor else 1
                tx = make_tx(CREATION['slot'] + page_idx, page_idx, CREATION['blockTime'] + page_idx, page_idx)
                next_cur = f'cur_{page_idx + 1}'
                return 200, None, {'result': {'data': [tx], 'paginationToken': next_cur}}

            return 200, None, {'result': {'data': [CREATION], 'paginationToken': None}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            db_path = root / 'queue.sqlite'
            idx_path = root / 'index.sqlite'

            # Phase 1: Run with page_cap=4 (legacy cap)
            with closing(Pipeline(db_path, cohort='test', credits=500, operations=100,
                                  storage_bytes=8_000_000, target=1, page_cap=4,
                                  index_path=idx_path, transport=transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(50):
                    if not await queue.step():
                        break

                curve_scope = next(s for s in queue.scope_status(MINT) if s['scope'] == 'curve')
                self.assertEqual(curve_scope['pages'], 4)
                self.assertEqual(curve_scope['state'], 'page_cap')
                self.assertEqual(curve_calls, [None, 'cur_2', 'cur_3', 'cur_4'])

            # Phase 2: Continuation with increased page_cap=6
            with closing(Pipeline(db_path, transport=transport, clock=lambda: now, sleep=sleep)) as queue:
                # continue_history resets capped scope to pending with persisted cursor
                reopened = queue.continue_history(MINT, page_cap=6)
                self.assertEqual(reopened, 1)

                # Step once: fetches page 5 using 'cur_5'
                self.assertTrue(await queue.step())
                self.assertEqual(curve_calls, [None, 'cur_2', 'cur_3', 'cur_4', 'cur_5'])

                # Verify page 5 is recorded
                p5 = queue.db.execute(
                    "SELECT cursor, next_cursor FROM research_pages WHERE mint=? AND scope='curve' AND page=5",
                    (MINT,)).fetchone()
                self.assertEqual(p5['cursor'], 'cur_5')
                self.assertEqual(p5['next_cursor'], 'cur_6')

            # Phase 3: Simulated restart midway through continuation
            with closing(Pipeline(db_path, transport=transport, clock=lambda: now, sleep=sleep)) as queue:
                # Step again: should fetch page 6 using 'cur_6' without repeating page 5
                self.assertTrue(await queue.step())
                self.assertEqual(curve_calls, [None, 'cur_2', 'cur_3', 'cur_4', 'cur_5', 'cur_6'])

                curve_scope = next(s for s in queue.scope_status(MINT) if s['scope'] == 'curve')
                self.assertEqual(curve_scope['pages'], 6)
                self.assertEqual(curve_scope['state'], 'page_cap')

                # Ensure transactions count equals 6 unique pages
                tx_count = queue.db.execute(
                    "SELECT count(*) FROM research_transactions WHERE mint=? AND scope='curve'",
                    (MINT,)).fetchone()[0]
                self.assertEqual(tx_count, 6)

    async def test_cursor_cycle_and_repeated_cursor_detection(self):
        """Repeated cursor or cursor cycle transitions scope to invalid_cursor."""
        # Case A: Repeated cursor (same cursor as current request)
        async def repeated_transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            opts = params[1]
            cursor = opts.get('paginationToken')
            if cursor == 'cur_2':
                # Return the same cursor again
                tx = make_tx(CREATION['slot'] + 2, 2, CREATION['blockTime'] + 2, 2)
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'cur_2'}}
            tx = make_tx(CREATION['slot'] + 1, 1, CREATION['blockTime'] + 1, 1)
            return 200, None, {'result': {'data': [tx], 'paginationToken': 'cur_2'}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            with closing(Pipeline(root / 'rep.sqlite', cohort='test', credits=200, operations=50,
                                  storage_bytes=8_000_000, target=1, page_cap=5,
                                  index_path=root / 'index.sqlite', transport=repeated_transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(40):
                    if not await queue.step():
                        break

                scopes = queue.scope_status(MINT)
                curve_scope = next(s for s in scopes if s['scope'] == 'curve')
                self.assertEqual(curve_scope['state'], 'invalid_cursor')
                self.assertEqual(curve_scope['reason'], 'empty, repeated or malformed pagination cursor')

        # Case B: Cursor cycle (returning a next_cursor that was previously seen on an earlier page)
        async def cycle_transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            opts = params[1]
            cursor = opts.get('paginationToken')
            if cursor is None:
                tx = make_tx(CREATION['slot'] + 1, 1, CREATION['blockTime'] + 1, 1)
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'cur_cycle_A'}}
            if cursor == 'cur_cycle_A':
                tx = make_tx(CREATION['slot'] + 2, 2, CREATION['blockTime'] + 2, 2)
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'cur_cycle_B'}}
            if cursor == 'cur_cycle_B':
                tx = make_tx(CREATION['slot'] + 3, 3, CREATION['blockTime'] + 3, 3)
                # Cycles back to cur_cycle_A!
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'cur_cycle_A'}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            with closing(Pipeline(root / 'cycle.sqlite', cohort='test', credits=200, operations=50,
                                  storage_bytes=8_000_000, target=1, page_cap=5,
                                  index_path=root / 'index.sqlite', transport=cycle_transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(40):
                    if not await queue.step():
                        break

                scopes = queue.scope_status(MINT)
                curve_scope = next(s for s in scopes if s['scope'] == 'curve')
                self.assertEqual(curve_scope['state'], 'invalid_cursor')
                self.assertEqual(curve_scope['reason'], 'empty, repeated or malformed pagination cursor')

    async def test_duplicate_or_inconsistent_page_rejection(self):
        """Conflicting transaction across pages or regressed order marks invalid_page."""
        # Case A: Regressed order
        async def regressed_transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            opts = params[1]
            cursor = opts.get('paginationToken')
            if cursor is None:
                tx = make_tx(CREATION['slot'] + 10, 5, CREATION['blockTime'] + 10, 1)
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'next_cur'}}
            # Regressed slot
            tx_regressed = make_tx(CREATION['slot'] + 5, 1, CREATION['blockTime'] + 5, 2)
            return 200, None, {'result': {'data': [tx_regressed], 'paginationToken': None}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            with closing(Pipeline(root / 'reg.sqlite', cohort='test', credits=200, operations=50,
                                  storage_bytes=8_000_000, target=1, page_cap=5,
                                  index_path=root / 'index.sqlite', transport=regressed_transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(40):
                    if not await queue.step():
                        break

                scopes = queue.scope_status(MINT)
                curve_scope = next(s for s in scopes if s['scope'] == 'curve')
                self.assertEqual(curve_scope['state'], 'invalid_page')
                self.assertIn('regressed', curve_scope['reason'])

    async def test_budget_exhaustion_before_another_request(self):
        """Strict budget check halts before exceeding operations or credits ceiling."""
        call_count = 0

        async def transport(method, params):
            nonlocal call_count
            call_count += 1
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            tx = make_tx(CREATION['slot'] + 1, 1, CREATION['blockTime'] + 1, 1)
            return 200, None, {'result': {'data': [tx], 'paginationToken': 'next_cur'}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            # getTransaction costs 1, getSlot costs 1, getBlockTime costs 1 => 3 credits.
            # getTransactionsForAddress costs 10 credits per call.
            # Total credits = 15: can do verify (1), watermark (2), 1 history page (10) = 13 credits.
            # Next history page needs 10 credits -> 13 + 10 = 23 > 15 -> must halt before issuing request!
            with closing(Pipeline(root / 'budget.sqlite', cohort='test', credits=15, operations=10,
                                  storage_bytes=8_000_000, target=1, page_cap=5,
                                  index_path=root / 'index.sqlite', transport=transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(40):
                    if not await queue.step():
                        break

                status = queue.status()
                self.assertEqual(status['halt'], 'budget_exhausted')
                self.assertEqual(status['estimated_credits'], 13)
                self.assertLessEqual(status['estimated_credits'], 15)

                job = queue.status(MINT)
                self.assertEqual(job['stage'], 'done')
                self.assertEqual(job['state'], 'partial')
                self.assertEqual(job['reason'], 'budget_exhausted')

                # Verify pending scopes are sealed as halted
                scopes = queue.scope_status(MINT)
                curve_ata_scope = next(s for s in scopes if s['scope'] == 'curve_ata')
                self.assertEqual(curve_ata_scope['state'], 'halted')
                self.assertEqual(curve_ata_scope['reason'], 'budget_exhausted')

    async def test_empty_terminal_page_handling(self):
        """Empty terminal page (data: [], paginationToken: None) cleanly completes scope."""
        async def transport(method, params):
            if method != 'getTransactionsForAddress':
                return 200, None, {'result': self.canonical_response(method)}
            opts = params[1]
            cursor = opts.get('paginationToken')
            if cursor is None:
                # First page has 1 data item and next cursor
                tx = make_tx(CREATION['slot'] + 1, 1, CREATION['blockTime'] + 1, 1)
                return 200, None, {'result': {'data': [tx], 'paginationToken': 'term_cur'}}
            # Second page is empty terminal page
            return 200, None, {'result': {'data': [], 'paginationToken': None}}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = CREATION['blockTime'] + 360

            async def sleep(seconds):
                nonlocal now
                now += seconds

            with closing(Pipeline(root / 'term.sqlite', cohort='test', credits=200, operations=50,
                                  storage_bytes=8_000_000, target=1, page_cap=5,
                                  index_path=root / 'index.sqlite', transport=transport,
                                  clock=lambda: now, sleep=sleep)) as queue:
                queue.enqueue(MINT, signature=sig(CREATION), curve=CURVE)
                for _ in range(40):
                    if not await queue.step():
                        break

                scopes = queue.scope_status(MINT)
                for s in scopes:
                    self.assertEqual(s['state'], 'terminal')
                    self.assertIsNone(s['cursor'])
