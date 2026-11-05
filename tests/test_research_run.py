from contextlib import closing
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from suite import discovery_cohort, knowledge, research_run
from suite.decode import b58e


class BatchTest(unittest.IsolatedAsyncioTestCase):
    async def test_saved_segments_preserve_gaps_and_candidate_cap_on_replay(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            index_path = path / 'knowledge.sqlite'
            candidates = [b58e(bytes([i]) * 32) for i in range(1, 4)]
            hints = [b58e(bytes([i]) * 64) for i in range(1, 5)]
            curve = b58e(bytes([5]) * 32)
            with closing(discovery_cohort.open_log(path / 'discovery-01.sqlite', 'trial')) as db:
                for mint, signature in zip([candidates[0], *candidates], hints):
                    raw = dict(txType='create', pool='pump', is_mayhem_mode=False, mint=mint,
                               signature=signature, bondingCurveKey=curve)
                    self.assertEqual(discovery_cohort.ingest(db, 10, json.dumps(raw).encode())[0], 'candidate')
                self.assertEqual(discovery_cohort.ingest(db, 11, json.dumps(raw).encode())[0], 'duplicate')
                discovery_cohort.open_gap(db, 12, 'fixture gap')

            class Queue:
                def __init__(self):
                    self.hints = set()

                def enqueue(self, mint, *, signature, **kwargs):
                    self.hints.add((mint, signature))

                async def step(self):
                    return False

            config = dict(segments=2, candidates=2)
            queue = Queue()
            for _ in range(2):
                await research_run.run_batch(path, 'trial', config, queue, asyncio.Event(),
                                             index_path=index_path, capture_new=False)
            self.assertEqual(queue.hints, {(candidates[0], hints[0]), (candidates[0], hints[1]),
                                           (candidates[1], hints[2])})
            self.assertFalse((path / 'discovery-02.sqlite').exists())
            with closing(knowledge.connect(index_path, readonly=True)) as index:
                rows = list(knowledge.records(index))
            self.assertEqual(len(rows), 6)
            self.assertEqual(sum(row['kind'] == 'gap' for row in rows), 1)
            self.assertEqual(sum(row['payload'].get('dispatch') == 'outside_registered_candidate_cap'
                                 for row in rows), 2)
