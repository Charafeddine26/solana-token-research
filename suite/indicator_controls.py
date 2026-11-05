"""Local browser controls for the bounded indicator collector."""
from contextlib import closing
import hmac
import secrets
import subprocess
import sys
from threading import Lock
import time

from .indicator_store import CREDITS, OPERATIONS, ROOT, Registry
from .store import ROOT as SUITE_ROOT


class RunControls:
    def __init__(self):
        self.lock = Lock()
        self.token = secrets.token_urlsafe(32)
        self.child = None
        self.run_id = None
        self.notice = None

    def status(self):
        with self.lock:
            running = self.child is not None and self.child.poll() is None
            failed = self.child is not None and self.child.returncode not in (None, 0)
            notice = self.notice
            if failed:
                notice = 'The collector exited before finishing. Review the latest run status.'
            return dict(token=self.token, starting=running, notice=notice, run_id=self.run_id)

    def act(self, action, token, confirmed, live):
        with self.lock:
            if not hmac.compare_digest(token.encode(), self.token.encode()):
                return 403
            if action == 'start' and not confirmed:
                return 400
            owned_running = self.child is not None and self.child.poll() is None
            registry_running = live and live['state'] == 'running'
            if action == 'start':
                if owned_running or registry_running:
                    return 409
                run_id = 'dashboard-' + time.strftime('%Y%m%d-%H%M%S', time.gmtime()) + '-' + secrets.token_hex(4)
                ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
                self.child = subprocess.Popen(
                    [sys.executable, '-m', 'suite.indicator_service', 'start', '--run-id', run_id,
                     '--credits', str(CREDITS), '--operations', str(OPERATIONS)],
                    cwd=SUITE_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True)
                self.run_id = run_id
                self.notice = 'Run requested. This page updates while the collector is active.'
            elif action == 'stop':
                if not owned_running and not registry_running:
                    return 409
                run_id = self.run_id if owned_running else live['run_id']
                path = ROOT/run_id/'indicator.sqlite'
                if owned_running and (not live or live['run_id'] != run_id):
                    self.child.terminate()
                else:
                    with closing(Registry(path)) as registry:
                        registry.set('stop_requested', True)
                self.notice = 'Stop requested. The collector will save its progress.'
            else:
                return 404
            self.token = secrets.token_urlsafe(32)
            return 303


CONTROLS = RunControls()
