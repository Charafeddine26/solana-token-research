"""Offline coverage checks for the raw discovery recorder."""
import asyncio
from contextlib import asynccontextmanager, closing
import json
from pathlib import Path
import tempfile
import unittest

from suite.decode import b58e
from suite.discovery_cohort import capture, open_log


def creation_frame(seed):
    return json.dumps(dict(txType='create', pool='pump', is_mayhem_mode=False,
        mint=b58e(bytes([seed])*32), bondingCurveKey=b58e(bytes([seed+1])*32),
        signature=b58e(bytes([seed])*64))).encode()


class IndependentDiscoveryChecks(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_recovers_and_keeps_a_closed_unobserved_gap(self):
        with tempfile.TemporaryDirectory() as tmp, closing(open_log(Path(tmp)/'raw.sqlite','acceptance')) as db:
            stop = asyncio.Event()
            initial, later = creation_frame(1), creation_frame(3)
            replies = [[initial, OSError('offline forced disconnect')], [later]]
            ack_messages = []

            class FakeSocket:
                def __init__(self, index):
                    self.index = index

                async def send(self, message):
                    ack_messages.append(json.loads(message))

                async def recv(self, *, decode):
                    assert not decode
                    value = replies[self.index].pop(0)
                    if isinstance(value, Exception):
                        raise value
                    if self.index == 1:
                        stop.set()
                    return value

            @asynccontextmanager
            async def socket(*args, **kwargs):
                yield FakeSocket(len(ack_messages))

            self.assertEqual(await capture(db,stop,websocket=socket), 'operator_stop')
            self.assertEqual(ack_messages, [{'method':'subscribeNewToken'}]*2)
            frames = db.execute('SELECT raw,received FROM frames ORDER BY id').fetchall()
            self.assertEqual([row['raw'] for row in frames], [initial,later])
            gaps = db.execute('SELECT started,ended,reason FROM gaps ORDER BY id').fetchall()
            self.assertEqual(len(gaps),3)
            self.assertEqual((gaps[1]['started'],gaps[1]['ended']), (frames[0]['received'],frames[1]['received']))
            self.assertIsNone(gaps[-1]['ended'])

    async def test_storage_rejection_does_not_commit_receipt_or_claim_coverage(self):
        with tempfile.TemporaryDirectory() as tmp, closing(open_log(Path(tmp)/'raw.sqlite','acceptance')) as db:
            pages = db.execute('PRAGMA page_count').fetchone()[0]
            db.execute(f'PRAGMA max_page_count={pages}')
            saved = creation_frame(1)
            unwritable = b'{"text":"' + b'x'*60_000 + b'"}'
            replies = iter([saved,unwritable])

            class FakeSocket:
                async def send(self, message):
                    pass

                async def recv(self, *, decode):
                    return next(replies)

            @asynccontextmanager
            async def socket(*args, **kwargs):
                yield FakeSocket()

            self.assertEqual(await capture(db,asyncio.Event(),websocket=socket), 'storage_cap')
            frames = db.execute('SELECT raw,received FROM frames').fetchall()
            self.assertEqual([row['raw'] for row in frames], [saved])
            state = db.execute('SELECT last_seen,bytes FROM config').fetchone()
            self.assertEqual((state['last_seen'],state['bytes']), (frames[0]['received'],len(saved)))
            gap = db.execute('SELECT started,ended FROM gaps WHERE ended IS NULL').fetchone()
            self.assertEqual(gap['started'],frames[0]['received'])
