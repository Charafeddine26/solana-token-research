"""Dashboard admission to fixed, single-contract evidence-acquisition jobs."""
import argparse
import asyncio
from contextlib import closing
import hmac
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
from threading import Lock
import time

from . import knowledge
from .decode import valid
from .operator_status import lock_state
from .research_pipeline import AUDIT_CREDITS as CREDITS, AUDIT_OPERATIONS as OPERATIONS
from .research_pipeline import AUDIT_STORAGE_BYTES as STORAGE_BYTES, Pipeline
from .store import KEY_FILE, ROOT as REPO_ROOT, STATE, WORK

ROOT = STATE/'research'/'contract-audits'

_TOKEN = secrets.token_urlsafe(32)
_LOCK = Lock()


def token():
    return _TOKEN


def path(mint, root=None):
    if not valid(mint, 32):
        raise ValueError('Invalid contract address')
    return (ROOT if root is None else Path(root))/mint/'pipeline.sqlite'


def status(mint, *, root=None, accounting=False):
    job = path(mint, root)
    if not job.is_file():
        return None
    with closing(Pipeline(job, readonly=True)) as pipeline:
        result = pipeline.status(mint)
        if result is not None:
            result['stop_requested'] = stop_path(job).exists()
        if accounting:
            return dict(job=result, pipeline=pipeline.status())
        return result


def queue(mint, supplied_token, confirmed, *, root=None, index_path=None):
    """Admit a single fixed-cap job without making provider requests."""
    if not hmac.compare_digest(supplied_token.encode(), _TOKEN.encode()):
        return 403
    if not confirmed or not valid(mint, 32):
        return 400
    job = path(mint, root)
    index_path = knowledge.DB if index_path is None else index_path
    with _LOCK:
        if index_path.is_file():
            with closing(knowledge.connect(index_path, readonly=True)) as db:
                rows = knowledge.records(db, "WHERE mint=? AND kind IN ('identity','discovery','features','coverage')", (mint,))
        else:
            rows = []
        if sufficient(rows):
            return 303
        job.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(Pipeline(job, cohort='audit-'+mint, credits=CREDITS, operations=OPERATIONS,
                              storage_bytes=STORAGE_BYTES, target=1, index_path=index_path)) as pipeline:
            hints = {}
            for row in rows:
                evidence = row['payload']
                signature = evidence.get('signature') or evidence.get('creation_signature')
                curve = evidence.get('curve')
                if valid(signature,64) and valid(curve,32):
                    hints[(signature,curve)] = row['source']
            pipeline.enqueue(mint, source='local contract audit request')
            if len(hints)==1:
                (signature,curve), source = next(iter(hints.items()))
                pipeline.enqueue(mint, signature=signature, curve=curve, source=source)
    return 303


def sufficient(rows):
    verified_ages = {}
    complete = set()
    for row in rows:
        payload = row['payload']
        if row['kind']=='features' and payload.get('coverage')=='complete':
            return True
        if row['version']!='finalized-research-v1':
            continue
        if row['kind']=='features' and payload.get('status')=='verified':
            verified_ages.setdefault(row['cohort'], set()).add(row['age'])
        if row['kind']=='coverage' and payload.get('behavior_complete') and payload.get('outcomes_complete'):
            complete.add(row['cohort'])
    return any({30,60} <= verified_ages.get(cohort,set()) for cohort in complete)


def stop_path(job):
    return job.with_name('stop')


def key_available():
    return KEY_FILE.is_file() or (REPO_ROOT / 'work' / 'helius.env').is_file()


def workspace_lock_free():
    return lock_state(STATE / 'collector.lock') == 'free'


def run_instant(mint, supplied_token, confirmed=True, *, root=None, index_path=None, refresh=False,
                transport=None, key=None, clock=None, timeout=15.0, page_cap=4):
    """Run an instant on-demand live coin snapshot audit synchronously in 2-4 seconds."""
    from .live_coin_audit import normalize_mint_input, run_instant_audit
    if not hmac.compare_digest(supplied_token.encode(), _TOKEN.encode()):
        return 403
    mint = normalize_mint_input(mint)
    if not confirmed or not valid(mint, 32):
        return 400
    if not workspace_lock_free():
        return 409
    if transport is None and key is None and not key_available():
        return 503
    kwargs = dict(
        root=root,
        index_path=index_path,
        refresh=refresh,
        transport=transport,
        key=key,
        timeout=timeout,
        page_cap=page_cap,
    )
    if clock is not None:
        kwargs['clock'] = clock
    run_instant_audit(mint, **kwargs)
    return 303


def run_background(mint, supplied_token, confirmed, authorized, *, root=None, index_path=None):
    """Queue (if needed) and launch an authorized single-contract audit worker in the background."""
    if not hmac.compare_digest(supplied_token.encode(), _TOKEN.encode()):
        return 403
    if not confirmed or not authorized or not valid(mint, 32):
        return 400
    if not workspace_lock_free():
        return 409
    if not key_available():
        return 503
    q_status = queue(mint, supplied_token, True, root=root, index_path=index_path)
    if q_status != 303:
        return q_status
    job = path(mint, root)
    if not job.is_file():
        return 303
    cur = status(mint, root=root)
    if cur and cur.get('stage') == 'done':
        return 303
    env = dict(os.environ, SOLANA_RESEARCH_WORK=str(WORK))
    subprocess.Popen(
        [sys.executable, '-m', 'suite.audit_jobs', 'run', mint, '--authorize-provider'],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return 303


async def drain(pipeline, stop_file):
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, stop.set)
    deadline = time.monotonic()+360
    try:
        while not stop.is_set() and not stop_file.exists():
            if time.monotonic()>=deadline:
                return 'worker_time_limit'
            if await pipeline.step():
                continue
            state = pipeline.status()
            due = state.get('next_due')
            now = pipeline.clock()
            if state.get('halt') or due is None:
                return 'drained_or_waiting'
            if due <= now:
                if not await pipeline.step():
                    return 'drained_or_waiting'
                continue
            try:
                await asyncio.wait_for(stop.wait(), min(1, due-now))
            except TimeoutError:
                pass
    finally:
        for signum in (signal.SIGINT, signal.SIGTERM):
            loop.remove_signal_handler(signum)
    return 'operator_stop' if stop.is_set() or stop_file.exists() else 'drained_or_waiting'


def main():
    from .live_coin_audit import normalize_mint_input, run_instant_audit
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('status', 'run', 'run-live', 'stop'))
    parser.add_argument('mint')
    parser.add_argument('--authorize-provider', action='store_true')
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    mint = normalize_mint_input(args.mint)
    try:
        job = path(mint)
    except ValueError as exc:
        parser.error(str(exc))
    if args.command == 'status':
        print(json.dumps(status(mint, accounting=True), indent=2))
        return
    if args.command == 'run-live':
        if not args.authorize_provider:
            parser.error('provider use requires authorization for this exact audit')
        result = run_instant_audit(mint, refresh=args.refresh)
        print(json.dumps(dict(reason=result['reason'], observed_age=result.get('observed_age'),
                              job=result['job'], pipeline=result['pipeline']), indent=2))
        return
    if not job.is_file():
        parser.error('queue this contract from the dashboard first')
    stop_file = stop_path(job)
    if args.command == 'stop':
        stop_file.touch()
        return
    if not args.authorize_provider:
        parser.error('provider use requires authorization for this exact audit')
    from .research_run import collector_lease
    from .rpc import read_key
    with collector_lease():
        stop_file.unlink(missing_ok=True)
        with closing(Pipeline(job, key=read_key(), index_path=knowledge.DB)) as pipeline:
            reason = asyncio.run(drain(pipeline, stop_file))
            print(json.dumps(dict(reason=reason, job=pipeline.status(mint),
                                  pipeline=pipeline.status()), indent=2))


if __name__ == '__main__':
    main()
