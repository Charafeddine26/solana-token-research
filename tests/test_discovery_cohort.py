from contextlib import asynccontextmanager, closing
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest

from suite.decode import b58e
from suite.discovery_cohort import capture, ingest, open_log, records


class DiscoveryTest(unittest.IsolatedAsyncioTestCase):
    async def test_fake_capture_resume_and_evidence_export(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'discovery.sqlite'
            with closing(open_log(path,'cohort-test')) as db:
                stop = asyncio.Event()
                raw = json.dumps(dict(txType='create',pool='pump',is_mayhem_mode=False,
                    mint=b58e(bytes(range(32))),bondingCurveKey=b58e(bytes(range(1,33))),
                    signature=b58e(bytes(range(64))))).encode()
                class FakeSocket:
                    async def send(self, message):
                        assert json.loads(message)['method']=='subscribeNewToken'
                    async def recv(self, decode=False):
                        stop.set()
                        return raw
                @asynccontextmanager
                async def fake(*args,**kwargs):
                    yield FakeSocket()
                self.assertEqual(await capture(db,stop,websocket=fake),'operator_stop')
                saved = dict(db.execute('SELECT * FROM config').fetchone())
                self.assertEqual(saved['attempts'],1)
            with closing(open_log(path,'cohort-test')) as db:
                self.assertEqual(db.execute('SELECT deadline FROM config').fetchone()[0],saved['deadline'])
                self.assertEqual(ingest(db,20,raw)[0],'duplicate')
                self.assertEqual(ingest(db,21,b'{bad')[0],'malformed')
                output = list(records(db))
                self.assertEqual([r['status'] for r in output if 'status' in r],['candidate','duplicate'])
                self.assertTrue(all(Path(r['evidence']['database']).resolve()==path.resolve() for r in output if 'status' in r))
                self.assertTrue(any(r.get('kind')=='gap' and r['ended_at'] is None for r in output))

    async def test_transient_disconnect_and_reconnect_backoff_logging(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'discovery.sqlite'
            with closing(open_log(path, 'cohort-transient')) as db:
                stop = asyncio.Event()
                raw = json.dumps(dict(txType='create', pool='pump', is_mayhem_mode=False,
                                      mint=b58e(bytes(range(32))), bondingCurveKey=b58e(bytes(range(1, 33))),
                                      signature=b58e(bytes(range(64))))).encode()
                raw2 = json.dumps(dict(txType='create', pool='pump', is_mayhem_mode=False,
                                       mint=b58e(bytes([1]*32)), bondingCurveKey=b58e(bytes([2]*32)),
                                       signature=b58e(bytes([3]*64)))).encode()
                replies_by_attempt = [
                    [raw, ConnectionResetError('socket dropped')],
                    [raw2],
                ]
                attempt_count = 0

                class FailingThenSucceedingSocket:
                    def __init__(self, idx):
                        self.idx = idx
                    async def send(self, message):
                        pass
                    async def recv(self, decode=False):
                        val = replies_by_attempt[self.idx].pop(0)
                        if isinstance(val, Exception):
                            raise val
                        if self.idx == 1:
                            stop.set()
                        return val

                @asynccontextmanager
                async def mock_ws(*args, **kwargs):
                    nonlocal attempt_count
                    ws = FailingThenSucceedingSocket(attempt_count)
                    attempt_count += 1
                    yield ws

                # Custom deterministic backoff list
                res = await capture(db, stop, websocket=mock_ws, backoff_schedule=[0.01, 0.02], connection_cap=4)
                self.assertEqual(res, 'operator_stop')
                self.assertEqual(attempt_count, 2)

                # Verify gaps logged reconnect_backoff_seconds
                gaps = db.execute('SELECT * FROM gaps ORDER BY id').fetchall()
                # Should have initial gap, and interruption gap
                interruption_gaps = [g for g in gaps if 'interrupted' in g['reason']]
                self.assertGreaterEqual(len(interruption_gaps), 1)
                self.assertEqual(interruption_gaps[0]['reconnect_backoff_seconds'], 0.01)

                # Verify records() contains reconnect_backoff_seconds
                gap_records = [r for r in records(db) if r.get('kind') == 'gap']
                interruption_records = [r for r in gap_records if 'interrupted' in r['reason']]
                self.assertGreaterEqual(len(interruption_records), 1)
                self.assertEqual(interruption_records[0]['reconnect_backoff_seconds'], 0.01)

    async def test_connection_cap_exhaustion_without_extending_deadline(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'discovery.sqlite'
            with closing(open_log(path, 'cohort-cap')) as db:
                stop = asyncio.Event()

                @asynccontextmanager
                async def always_failing_ws(*args, **kwargs):
                    raise OSError('connection failed')
                    yield

                initial_now = time.time()
                res = await capture(
                    db, stop, websocket=always_failing_ws,
                    duration=100.0, connection_cap=3,
                    backoff_schedule=[0.01, 0.01, 0.01]
                )
                self.assertEqual(res, 'connection_cap')

                cfg = db.execute('SELECT * FROM config').fetchone()
                self.assertEqual(cfg['attempts'], 3)
                self.assertEqual(cfg['connection_cap'], 3)
                # Verify deadline was NOT extended
                self.assertLessEqual(cfg['deadline'], initial_now + 105.0)

    async def test_callable_backoff_schedule_override(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'discovery.sqlite'
            with closing(open_log(path, 'cohort-callable')) as db:
                stop = asyncio.Event()

                @asynccontextmanager
                async def failing_ws(*args, **kwargs):
                    raise TimeoutError('timed out')
                    yield

                # Callable schedule: idx -> 0.01 * (idx + 1)
                res = await capture(
                    db, stop, websocket=failing_ws,
                    duration=100.0, connection_cap=2,
                    backoff_schedule=lambda idx: 0.05 * (idx + 1)
                )
                self.assertEqual(res, 'connection_cap')
                cfg = db.execute('SELECT * FROM config').fetchone()
                # On attempt index 1 (the 2nd failure), backoff was 0.05 * (1 + 1) = 0.10
                self.assertAlmostEqual(cfg['reconnect_backoff_seconds'], 0.10)

    async def test_deadline_bounds_backoff_sleep(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'discovery.sqlite'
            with closing(open_log(path, 'cohort-deadline')) as db:
                stop = asyncio.Event()

                @asynccontextmanager
                async def failing_ws(*args, **kwargs):
                    raise OSError('fail')
                    yield

                # Set tiny duration so deadline triggers during/after error
                t0 = time.time()
                res = await capture(
                    db, stop, websocket=failing_ws,
                    duration=0.05, connection_cap=5,
                    backoff_schedule=[10.0, 10.0]
                )
                elapsed = time.time() - t0
                self.assertEqual(res, 'session_deadline')
                # Must exit promptly, well under the 10.0s backoff
                self.assertLess(elapsed, 1.0)

