"""Operate a registered, bounded batch of retrospective launch research."""
import argparse
import asyncio
from contextlib import closing, contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time

from . import discovery_cohort, knowledge
from .decode import valid
from .rpc import read_key
from .store import STATE

ROOT = STATE / 'research'
SEGMENT_ENDS = {'session_deadline', 'connection_cap', 'frame_cap', 'storage_cap'}
MAX_SEGMENTS = 24
PROCESS_RESTARTS = 2
DEFINITION_FILES = ('research_run.py', 'research_pipeline.py', 'research_materialize.py',
                    'curve_evidence.py', 'decode.py', 'discovery_cohort.py', 'prospective.py', 'rpc.py')


def fingerprints():
    return {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in DEFINITION_FILES}


def batch_path(name, root=ROOT):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}', name):
        raise ValueError('invalid batch name')
    return root / name


def write_once(path, content):
    with NamedTemporaryFile(mode='w', dir=path.parent) as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
        os.link(handle.name, path)


def register(path, *, candidates, target, segments, seconds, wall_seconds, credits, operations,
             storage_bytes, index_growth_bytes, page_cap=None):
    discovery_operations = segments * discovery_cohort.ATTEMPTS * 2
    if not (0 < target <= candidates <= 100_000 and 0 < segments <= MAX_SEGMENTS
            and 0 < seconds <= discovery_cohort.SECONDS and seconds <= wall_seconds <= 7 * 86400
            and credits > 0 and operations > discovery_operations
            and min(storage_bytes, index_growth_bytes) >= 1_048_576
            and (page_cap is None or page_cap >= 1)):
        raise ValueError('invalid batch limits')
    config = dict(candidates=candidates, target=target, segments=segments, seconds=seconds,
                  wall_seconds=wall_seconds,
                  credits=credits, operations=operations, storage_bytes=storage_bytes,
                  discovery_operation_reserve=discovery_operations,
                  process_restart_cap=PROCESS_RESTARTS,
                  index_storage_bytes=index_growth_bytes + (knowledge.DB.stat().st_size if knowledge.DB.exists() else 0),
                  page_cap=page_cap,
                  registered_at=time.time(), version='research-batch-v1', source_sha256=fingerprints())
    path.mkdir(parents=True, exist_ok=True)
    write_once(path / 'batch.json', json.dumps(config, indent=2))
    return config


@contextmanager
def collector_lease():
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'collector.lock').open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another collector holds the workspace lease') from None
        yield


def segment_status(file, discovered):
    if not file.exists():
        return None
    with closing(sqlite3.connect(file.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        result = dict(db.execute('SELECT * FROM config').fetchone())
        result['dispositions'] = dict(db.execute('SELECT disposition, count(*) FROM frames GROUP BY disposition'))
        result['gaps'] = db.execute('SELECT count(*) FROM gaps').fetchone()[0]
        result['latest_gaps'] = [dict(row) for row in db.execute(
            'SELECT started, ended, reason FROM gaps ORDER BY id DESC LIMIT 20')]
        discovered.update(mint for mint, in db.execute('SELECT DISTINCT mint FROM frames WHERE mint IS NOT NULL')
                          if valid(mint, 32))
        return result


def batch_status(path):
    from .research_pipeline import Pipeline
    config = json.loads((path / 'batch.json').read_bytes())
    database = path / 'pipeline.sqlite'
    pipeline_status = None
    if database.exists():
        with closing(Pipeline(database, readonly=True)) as pipeline:
            pipeline_status = pipeline.status()
    discovered = set()
    segments = [segment_status(path / f'discovery-{i:02d}.sqlite', discovered)
                for i in range(1, config['segments'] + 1)]
    return dict(batch=path.name, config=config, pipeline=pipeline_status,
                observed_mints=len(discovered), discovery=segments,
                discovery_operations_upper_bound=2 * sum(s['attempts'] for s in segments if s),
                stop_requested=(path / 'stop').exists(),
                halt='storage_cap' if (path / 'storage-cap').exists() else None,
                process_restarts=sum((path / f'restart-{i}').exists()
                                     for i in range(1, config['process_restart_cap'] + 1)),
                deadline=float((path / 'deadline').read_text()) if (path / 'deadline').exists() else None)


def list_batch_status(root=ROOT):
    return [batch_status(path.parent) for path in sorted(root.glob('*/batch.json'))]


def dashboard(rows):
    from .dashboard import e, page, table, utc
    body = ('<h1>Research batches</h1><p>Follow discovery, history coverage and provider spending for each '
            'bounded batch. Eligibility and history coverage are counted separately.</p>')
    for row in rows:
        config, pipeline = row['config'], row['pipeline'] or {}
        body += f'<h2>{e(row["batch"])}</h2><p>Deadline {utc(row["deadline"])}.</p>'
        fields = [('Observed addresses', row['observed_mints']),
                  ('Queued distinct addresses', pipeline.get('discovered', 0)),
                  ('Eligibility checked', pipeline.get('eligibility_checked', 0)),
                  ('Eligible', pipeline.get('eligible', 0)),
                  ('Assigned detailed history', pipeline.get('history_assigned', 0)),
                  ('History attempted', pipeline.get('history_attempted', 0)),
                  ('Behavior covered', pipeline.get('behavior_covered', 0)),
                  ('Outcomes covered', pipeline.get('outcome_covered', 0)),
                  ('Execution supported', pipeline.get('execution_supported', 0))]
        body += table(['Milestone', 'Addresses'], [(label, e(count)) for label, count in fields])
        operations = row['discovery_operations_upper_bound'] + pipeline.get('operations', 0)
        body += (f'<p>{e(pipeline.get("estimated_credits", 0))} of {e(config["credits"])} estimated credits reserved. '
                 f'At most {e(operations)} of {e(config["operations"])} counted operations used. '
                 f'Detailed history target {e(config["target"])}.</p>')
        if row['stop_requested'] or row['halt'] or pipeline.get('halt'):
            body += f'<p role="status">{e(row["halt"] or pipeline.get("halt") or "Stop requested")}</p>'
    if not rows:
        body += '<p>No research batch has been registered.</p>'
    body += '<p><a href="/api/research-batches">Batch status and discovery gaps (JSON)</a></p>'
    return page('Research batches', body)


def import_segment(db, pipeline, index_path, cohort, candidates, limit, index_limit=None):
    with closing(knowledge.connect(index_path)) as index, index:
        if index_limit is not None:
            knowledge.limit_storage(index, index_limit)
        for item in discovery_cohort.records(db, include_rejections=True):
            mint = item.get('mint')
            source = item['evidence']['database']
            if item.get('kind') == 'gap':
                knowledge.insert(index, cohort, '', 'gap', item, source)
            elif mint is None:
                knowledge.insert(index, cohort, '', 'discovery_exclusion', item, source)
            else:
                if item['status'] in ('candidate', 'duplicate'):
                    if mint in candidates or len(candidates) < limit:
                        candidates.add(mint)
                        pipeline.enqueue(mint, signature=item['signature'], curve=item['curve'],
                                         received=item['received_at'], source=item['evidence'])
                    else:
                        item = dict(item, dispatch='outside_registered_candidate_cap')
                knowledge.insert(index, cohort, mint, 'discovery', item, source)


async def run_batch(path, cohort, config, pipeline, stop, *, index_path=knowledge.DB,
                    capture=discovery_cohort.capture, capture_new=True, wait_for_due=False):
    candidates = set()
    limit = config['candidates']
    async def drain_ready():
        while not stop.is_set() and await pipeline.step():
            pass

    async def wait_until_idle(verify_only=False):
        while not stop.is_set():
            await drain_ready()
            if not wait_for_due:
                return
            status = pipeline.status()
            due = status['next_due']
            if status['halt'] or due is None:
                return
            if verify_only and (status['history_assigned'] >= config['target']
                                or not status.get('verify_pending', 0)):
                return
            now = pipeline.clock() if hasattr(pipeline, 'clock') else time.time()
            if due <= now:
                if not await pipeline.step():
                    return
                continue
            try:
                await asyncio.wait_for(stop.wait(), due - now)
            except TimeoutError:
                pass

    for number in range(1, config['segments'] + 1):
        if stop.is_set():
            return 'operator_stop'
        file = path / f'discovery-{number:02d}.sqlite'
        can_capture = False
        if capture_new and len(candidates) < limit:
            state = pipeline.status()
            can_capture = not state['halt'] and state['history_assigned'] < config['target']
        if not file.exists() and not can_capture:
            break
        with closing(discovery_cohort.open_log(file, cohort)) as journal:
            status = journal.execute('SELECT status FROM config').fetchone()[0]
            if can_capture and status not in SEGMENT_ENDS:
                status = await capture(journal, stop, duration=config['seconds'])
                try:
                    journal.execute('UPDATE config SET status=?', (status,))
                except sqlite3.OperationalError as error:
                    if getattr(error, 'sqlite_errorcode', None) != sqlite3.SQLITE_FULL:
                        raise
            import_segment(journal, pipeline, index_path, cohort, candidates, limit,
                           config.get('index_storage_bytes'))
        if number < config['segments'] and capture_new and len(candidates) < limit:
            await wait_until_idle(verify_only=True)
        else:
            await drain_ready()
    await wait_until_idle()
    return 'operator_stop' if stop.is_set() else 'drained_or_waiting'


def deadline(path, seconds):
    file = path / 'deadline'
    value = time.time() + seconds
    try:
        write_once(file, str(value))
    except FileExistsError:
        return float(file.read_text())
    return value


def supervise(path, batch, config, drain_only):
    command = [sys.executable, '-m', 'suite.research_run',
               'run', batch, '--authorize-provider', '--keep-stop']
    if drain_only:
        command.append('--drain-only')
    with (path / 'supervisor.lock').open('a') as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        expires = deadline(path, config['wall_seconds'])
        if time.time() >= expires:
            return 'session_deadline'
        reservations = [path / 'supervised-start', *(path / f'restart-{i}'
                        for i in range(1, config['process_restart_cap'] + 1))]
        remaining = [marker for marker in reservations if not marker.exists()]
        if not remaining:
            return 'process_restart_cap'
        (path / 'stop').unlink(missing_ok=True)
        child = None
        stopping = False

        def request_stop(signum, frame):
            nonlocal stopping
            stopping = True
            (path / 'stop').touch()
            if child is not None and child.poll() is None:
                child.terminate()

        for signum in (signal.SIGTERM, signal.SIGINT):
            signal.signal(signum, request_stop)
        for marker in remaining:
            if stopping or time.time() >= expires:
                break
            if (path / 'stop').exists():
                return 'operator_stop'
            write_once(marker, str(time.time()))
            child = subprocess.Popen(command)
            if stopping:
                child.terminate()
            code = child.wait()
            if stopping or (path / 'stop').exists():
                return 'operator_stop'
            if code == 0:
                return 'worker_finished'
            if time.time() >= expires:
                return 'session_deadline'
            if marker == remaining[-1]:
                raise RuntimeError(f'Process restart cap reached; last worker exit {code}')
            time.sleep(2)
            if (path / 'stop').exists():
                return 'operator_stop'
        return 'operator_stop' if stopping else 'session_deadline'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('register', 'run', 'supervise', 'status', 'stop'))
    parser.add_argument('batch')
    for name in ('candidates', 'target', 'segments', 'seconds', 'wall-seconds', 'credits',
                 'operations', 'storage-bytes', 'index-growth-bytes', 'page-cap'):
        parser.add_argument('--' + name, type=int)
    parser.add_argument('--authorize-provider', action='store_true')
    parser.add_argument('--drain-only', action='store_true', help='Process saved segments without opening discovery')
    parser.add_argument('--keep-stop', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = batch_path(args.batch)
    if args.command == 'register':
        keys = ('candidates', 'target', 'segments', 'seconds', 'wall_seconds', 'credits',
                'operations', 'storage_bytes', 'index_growth_bytes')
        if any(getattr(args, key) is None for key in keys):
            parser.error('register requires all batch limits')
        kwargs = {key: getattr(args, key) for key in keys}
        if args.page_cap is not None:
            kwargs['page_cap'] = args.page_cap
        print(json.dumps(register(path, **kwargs), indent=2))
        return
    if not (path / 'batch.json').is_file():
        parser.error('register the batch first')
    config = json.loads((path / 'batch.json').read_bytes())
    stop_file = path / 'stop'
    database = path / 'pipeline.sqlite'
    if args.command == 'stop':
        stop_file.touch()
        return

    from .research_pipeline import Pipeline
    if args.command == 'status':
        print(json.dumps(batch_status(path), indent=2))
        return
    if not args.authorize_provider:
        parser.error('provider use requires authorization for this batch')
    if config['source_sha256'] != fingerprints():
        parser.error('registered definitions changed; this batch requires review before provider work can resume')
    if args.command == 'supervise':
        print(json.dumps(dict(reason=supervise(path, args.batch, config, args.drain_only))))
        return
    with collector_lease():
        if (path / 'storage-cap').exists():
            parser.error('batch is halted at its registered storage cap')
        with closing(knowledge.connect()) as index:
            knowledge.limit_storage(index, config['index_storage_bytes'])
        expires = deadline(path, config['wall_seconds'])
        if time.time() >= expires:
            parser.error('batch deadline has passed')
        if args.keep_stop and stop_file.exists():
            return
        if not args.keep_stop:
            stop_file.unlink(missing_ok=True)
        stop = asyncio.Event()
        def stopping():
            return stop.is_set() or stop_file.exists() or time.time() >= expires

        with closing(Pipeline(database, cohort=args.batch, target=config['target'],
                              credits=config['credits'],
                              operations=config['operations'] - config['discovery_operation_reserve'],
                              storage_bytes=config['storage_bytes'], key=read_key(),
                              index_storage_bytes=config['index_storage_bytes'],
                              page_cap=config.get('page_cap'),
                              stop_requested=stopping)) as pipeline:
            async def run():
                loop = asyncio.get_running_loop()
                for sig in (signal.SIGINT, signal.SIGTERM):
                    loop.add_signal_handler(sig, stop.set)

                async def watch_stop():
                    while not stop.is_set():
                        if stopping():
                            stop.set()
                            return
                        await asyncio.sleep(.25)

                watcher = asyncio.create_task(watch_stop())
                try:
                    return await run_batch(path, args.batch, config, pipeline, stop,
                                           capture_new=not args.drain_only and not pipeline.status()['halt'],
                                           wait_for_due=True)
                finally:
                    watcher.cancel()
                    await asyncio.gather(watcher, return_exceptions=True)
            try:
                reason = asyncio.run(run())
            except (knowledge.IndexStorageCap, sqlite3.OperationalError) as error:
                if not isinstance(error, knowledge.IndexStorageCap) and error.sqlite_errorcode != sqlite3.SQLITE_FULL:
                    raise
                (path / 'storage-cap').touch()
                reason = 'storage_cap'
            if reason == 'operator_stop' and time.time() >= expires:
                reason = 'session_deadline'
            print(json.dumps(dict(reason=reason, pipeline=pipeline.status()), indent=2))


if __name__ == '__main__':
    main()
