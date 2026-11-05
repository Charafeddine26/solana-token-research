"""Dashboard controls use a fake collector process, never provider credentials."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

from suite.dashboard import Handler
from suite.indicator_controls import RunControls
from suite.indicator_store import CREDITS, OPERATIONS, Registry


class RunControlsTest(unittest.TestCase):
    def test_confirmation_duplicate_start_and_registry_stop(self):
        controls = RunControls()
        token = controls.status()['token']
        child = Mock(returncode=None)
        child.poll.return_value = None
        with TemporaryDirectory() as folder, patch('suite.indicator_controls.ROOT', Path(folder)), \
                patch('suite.indicator_controls.subprocess.Popen', return_value=child) as launch:
            self.assertEqual(controls.act('start', 'wrong', True, None), 403)
            self.assertEqual(controls.act('start', token, False, None), 400)
            launch.assert_not_called()
            self.assertEqual(controls.act('start', token, True, None), 303)
            argv = launch.call_args.args[0]
            self.assertEqual(argv[-4:], ['--credits', str(CREDITS), '--operations', str(OPERATIONS)])
            self.assertEqual(controls.act('start', token, True, None), 403)
            current = controls.status()
            self.assertEqual(controls.act('start', current['token'], True, None), 409)
            launch.assert_called_once()
            directory = Path(folder)/current['run_id']
            directory.mkdir()
            live = {'state':'running','run_id':current['run_id']}
            with closing(Registry(directory/'indicator.sqlite')) as registry:
                self.assertEqual(controls.act('stop', current['token'], False, live), 303)
                self.assertTrue(registry.get('stop_requested'))
                child.terminate.assert_not_called()

    def test_post_rejects_cross_origin_and_redirects_after_valid_action(self):
        controls = Mock()
        controls.act.return_value = 303
        with ThreadingHTTPServer(('127.0.0.1',0), Handler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_port
                body = urlencode({'token':'form-token','confirm':'yes'})
                with patch('suite.indicator_controls.CONTROLS', controls), \
                        patch('suite.indicator_dashboard.data', return_value={'live':None}):
                    for origin, expected in [('http://example.org',403),(f'http://127.0.0.1:{port}',303)]:
                        with closing(HTTPConnection('127.0.0.1',port)) as conn:
                            conn.request('POST','/indicator/start',body,{'Origin':origin,
                                'Content-Type':'application/x-www-form-urlencoded'})
                            response = conn.getresponse()
                            self.assertEqual(response.status,expected)
                            if expected == 303:
                                self.assertEqual(response.getheader('Location'),'/indicator')
                            response.read()
                    controls.act.assert_called_once_with('start','form-token',True,None)
            finally:
                server.shutdown()
                thread.join()
