from contextlib import asynccontextmanager, closing
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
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
