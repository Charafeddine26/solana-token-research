"""Exercise the new browser stop path against an isolated registration."""
from contextlib import closing
import fcntl
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from suite import dashboard, operator_status, research_run


class OperatorStatusTests(unittest.TestCase):
    def test_terminal_batch_remains_completed_past_deadline(self):
        row = dict(config={'target':100, 'process_restart_cap':2}, deadline=1000,
                   pipeline={'history_attempted':100, 'next_due':None, 'verify_pending':0},
                   coverage={'terminal_attempts':100}, halt=None, stop_requested=False,
                   supervisor='free', process_restarts=0)
        self.assertEqual(operator_status.state_for(row, 'free', 1001),
                         ('Completed · saved batch', 'target_drained'))
        row['coverage']['terminal_attempts'] = 99
        self.assertEqual(operator_status.state_for(row, 'free', 1001),
                         ('Stopped', 'session_deadline'))

    def test_candidate_cap_drained_batch_remains_completed_past_deadline(self):
        row = dict(config={'target':100, 'candidates':200, 'process_restart_cap':2}, deadline=1000,
                   pipeline={'history_attempted':86, 'discovered':200, 'next_due':None, 'verify_pending':0},
                   coverage={'terminal_attempts':86}, halt=None, stop_requested=False,
                   supervisor='free', process_restarts=0)
        self.assertEqual(operator_status.state_for(row, 'free', 1001),
                         ('Completed · saved batch', 'candidate_cap_drained'))

    def test_recent_evidence_does_not_attest_worker_activity(self):
        row = dict(pipeline=None, halt=None, stop_requested=False, supervisor='held',
                   deadline=2000, retry_until=0, last_update=999,
                   discovery=[{'status':'capturing', 'deadline':1200, 'last_seen':999}])
        expected = ('Collector lock held', 'processing')
        self.assertEqual(operator_status.state_for(row, 'held', 1000), expected)
        self.assertEqual(operator_status.state_for(row, 'held', 1400), expected)


class OperatorStopTests(unittest.TestCase):
    def test_stop_requires_local_consent_and_matching_supervisor(self):
        with TemporaryDirectory() as folder, ThreadingHTTPServer(('127.0.0.1', 0), dashboard.Handler) as server:
            state = Path(folder) / 'token-research-suite'
            root = state / 'research'
            batch = root / 'test-batch'
            batch.mkdir(parents=True)
            (batch / 'batch.json').write_text('{}')
            port = server.server_port
            origin = f'http://127.0.0.1:{port}'

            def stop(name=batch.name, token=dashboard._BATCH_STOP_TOKEN, confirmed='yes', source=origin):
                form = urlencode(dict(batch=name, token=token, confirm=confirmed))
                with closing(HTTPConnection('127.0.0.1', port, timeout=10)) as client:
                    client.request('POST', '/research-batches/stop', form,
                                   {'Origin': source, 'Content-Type': 'application/x-www-form-urlencoded'})
                    response = client.getresponse()
                    response.read()
                    return response.status, response.getheader('Location')

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.dict('os.environ', SOLANA_RESEARCH_WORK=folder),                         patch.object(research_run, 'ROOT', root), patch.object(operator_status, 'STATE', state),                         (state / 'collector.lock').open('a') as worker,                         (batch / 'supervisor.lock').open('a') as supervisor:
                    fcntl.flock(worker, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.assertEqual(stop()[0], 409)
                    fcntl.flock(supervisor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.assertEqual(stop(source='https://example.org')[0], 403)
                    self.assertEqual(stop(token='invalid')[0], 403)
                    self.assertEqual(stop(confirmed='no')[0], 400)
                    self.assertEqual(stop(name='../outside')[0], 400)
                    server.controls_enabled = False
                    self.assertEqual(stop()[0], 403)
                    self.assertFalse((batch / 'stop').exists())
                    server.controls_enabled = True
                    self.assertEqual(stop(), (303, '/research-batches?batch=test-batch'))
                    self.assertTrue((batch / 'stop').is_file())
                    self.assertEqual(stop()[0], 409)
            finally:
                server.shutdown()
                thread.join()


class OperatorResultsTests(unittest.TestCase):
    def test_cumulative_results_view_renders_comparable_cohort(self):
        from suite import operator_results
        html = operator_results.view({'batch': 'cumulative'}, 'cumulative')
        self.assertIn('Cumulative &amp; Comparable', html)
        self.assertIn('N = 103', html)
        self.assertIn('No Stable Predictive Pattern', html)
        self.assertIn('Directional conflict', html)

        filtered = operator_results.view({'batch': 'cumulative', 'batch_filter': 'batch-100-01', 'pattern': 'persistent'}, 'cumulative')
        self.assertIn('Showing 4 of 103 launches', filtered)
