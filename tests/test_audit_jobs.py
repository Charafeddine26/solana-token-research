"""Exercise dashboard admission and repeat submission without provider requests."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from suite import audit_jobs, dashboard, knowledge
from suite.research_pipeline import Pipeline

MINT = '5cUyhn4k5a2AC2bN9dUR4gpvSfzqJ6WeLRDquQjApump'
CACHED = '5fLjyd1fft2rcStJ2GsiYyW8jxVnGYy5NnqTuNGXpump'
MODERN = 'So11111111111111111111111111111111111111112'


class AuditJobsTests(unittest.TestCase):
    def test_dashboard_queue_requires_local_consent_and_keeps_one_allocation(self):
        with TemporaryDirectory() as folder, ThreadingHTTPServer(('127.0.0.1',0), dashboard.Handler) as server:
            directory = Path(folder)
            index = directory/'index.sqlite'
            jobs = directory/'jobs'
            port = server.server_port
            origin = f'http://127.0.0.1:{port}'
            with closing(knowledge.connect(index)) as db, db:
                knowledge.insert(db, 'pilot-100-frozen', CACHED, 'features',
                                 {'coverage':'complete'}, 'fixture', age=120)
                version = 'finalized-research-v1'
                for age in (30,60):
                    knowledge.insert(db, 'research-fixture', MODERN, 'features',
                                     {'status':'verified'}, 'fixture', age=age, version=version)
                knowledge.insert(db, 'research-fixture', MODERN, 'coverage',
                                 {'behavior_complete':True, 'outcomes_complete':True}, 'fixture', version=version)

            def request(method, route, body=None, headers=None):
                with closing(HTTPConnection('127.0.0.1',port)) as connection:
                    connection.request(method, route, body, headers or {})
                    response = connection.getresponse()
                    return response.status, response.getheader('Location'), response.read()

            def post(mint, origin_header=origin, token=None, confirmed=True):
                body = {'mint':mint,'token':audit_jobs.token() if token is None else token}
                if confirmed:
                    body['confirm'] = 'yes'
                return request('POST','/contract-audit/queue',urlencode(body),
                               {'Origin':origin_header,'Content-Type':'application/x-www-form-urlencoded'})

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(audit_jobs,'ROOT',jobs), patch.object(knowledge,'DB',index),                         patch.object(dashboard,'connect',side_effect=lambda: knowledge.connect(index)):
                    self.assertEqual(post(MINT, origin_header='http://example.org')[0],403)
                    self.assertEqual(post(MINT, token='incorrect')[0],403)
                    self.assertEqual(post(MINT, confirmed=False)[0],400)
                    self.assertEqual(post('../outside')[0],400)
                    self.assertFalse(jobs.exists())
                    for address in (CACHED, MODERN):
                        self.assertEqual(post(address)[0],303)
                        self.assertFalse(audit_jobs.path(address).exists())
                    for _ in range(2):
                        self.assertEqual(post(MINT)[:2],(303,f'/contract-audit?mint={MINT}'))
                    status, _, body = request('GET',f'/api/contract-audit?mint={MINT}')
                    self.assertEqual(status,200)
                    payload = json.loads(body)
                    self.assertFalse(payload['found'])
                    self.assertEqual(payload['acquisition']['state'],'queued')
                    self.assertNotIn(audit_jobs.token(),body.decode())
                    status, _, page = request('GET',f'/contract-audit?mint={MINT}')
                    self.assertEqual(status,200)
                    self.assertIn(b'Reserved 0 of 270 estimated credits and 0 of 36 provider requests',page)
                with closing(Pipeline(audit_jobs.path(MINT,jobs), readonly=True)) as pipeline:
                    state = pipeline.status()
                    self.assertEqual(state['discovered'],1)
                    self.assertEqual(state['operations'],0)
                    self.assertEqual(state['estimated_credits'],0)
                    self.assertEqual(state['config']['credits'],audit_jobs.CREDITS)
                    self.assertEqual(state['config']['operations'],audit_jobs.OPERATIONS)
            finally:
                server.shutdown()
                thread.join()
