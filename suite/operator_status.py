"""Read existing batch receipts and local locks without opening a collector."""
from contextlib import closing
import fcntl
import math
import sqlite3
import time

from . import research_run
from .research_pipeline import Pipeline
from .store import STATE, setting

# A dashboard display threshold, not a collector timeout or heartbeat.
SAVED_EVIDENCE_MAX_AGE = 120


def lock_state(path):
    """Probe an existing advisory lock without creating a file or retaining a lease."""
    try:
        with path.open('rb') as handle:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except FileNotFoundError:
        return 'free'
    except BlockingIOError:
        return 'held'
    except OSError:
        return 'unknown'
    return 'free'


def batch_details(path, row):
    pipeline_path = path / 'pipeline.sqlite'
    coverage, timing = {}, {}
    if pipeline_path.is_file():
        with closing(Pipeline(pipeline_path, readonly=True)) as pipeline:
            db = pipeline.db
            db.execute('BEGIN')
            row['pipeline'] = pipeline.status()
            update = db.execute(
                "SELECT max(stamp) FROM (SELECT max(received) stamp FROM cache "
                "UNION ALL SELECT max(checked_at) FROM research_hints "
                "UNION ALL SELECT max(json_extract(result, '$.features[0].recorded_at')) FROM research_jobs)"
            ).fetchone()[0]
            scopes = db.execute("SELECT count(DISTINCT mint) FROM research_scopes WHERE state='page_cap'").fetchone()[0]
            barriers = db.execute("""SELECT count(*) FROM research_jobs
                WHERE json_array_length(result, '$.coverage.barriers') > 0""").fetchone()[0]
            retry = float(setting(db, 'retry_until') or 0)
            coverage = dict(db.execute("""
                SELECT count(*) FILTER (WHERE stage='done') terminal_attempts,
                       count(*) FILTER (WHERE behavior AND outcomes) both_covered,
                       count(*) FILTER (WHERE verified_window AND buys=0 AND sells=0) verified_inactive,
                       count(*) FILTER (WHERE verified_window AND buys>=0 AND sells>=0
                                             AND (buys>0 OR sells>0)) verified_active
                FROM (
                    SELECT stage, json_extract(result, '$.coverage.behavior_complete') behavior,
                           json_extract(result, '$.coverage.outcomes_complete') outcomes,
                           json_extract(result, '$.coverage.behavior_complete')=1
                             AND json_extract(result, '$.features[1].age')=60
                             AND json_extract(result, '$.features[1].status')='verified'
                             AND json_extract(result, '$.features[1].windows')='[[0,30],[30,60]]'
                             AND json_type(result, '$.features[1].features.total.buys')='integer'
                             AND json_type(result, '$.features[1].features.total.sells')='integer' verified_window,
                           json_extract(result, '$.features[1].features.total.buys') buys,
                           json_extract(result, '$.features[1].features.total.sells') sells
                    FROM research_jobs WHERE history_attempted=1
                )
            """).fetchone())
            timing = dict(db.execute("""
                SELECT min(json_extract(identity, '$.chain_time')) first_launch,
                       max(json_extract(identity, '$.chain_time')) last_launch,
                       max(json_extract(result, '$.features[0].recorded_at')) last_materialized
                FROM research_jobs WHERE history_attempted=1
            """).fetchone())
            timing['first_rpc'] = db.execute('SELECT min(started) FROM usage').fetchone()[0]
            timing['last_rpc_response'] = db.execute('SELECT max(received) FROM cache').fetchone()[0]
    else:
        update, scopes, barriers, retry = None, 0, 0, 0
    segments = [segment for segment in row['discovery'] if segment]
    receipts = [segment['last_seen'] for segment in segments if segment['last_seen'] is not None]
    if update is not None:
        receipts.append(update)
    discovery_receipts = []
    for index, segment in enumerate(row['discovery'], start=1):
        if segment:
            uri = (path / f'discovery-{index:02d}.sqlite').resolve().as_uri()
            with closing(sqlite3.connect(uri + '?mode=ro', uri=True)) as db:
                discovery_receipts.extend(
                    stamp for stamp in db.execute('SELECT min(received), max(received) FROM frames').fetchone()
                    if stamp is not None)
    if discovery_receipts:
        timing.update(first_receipt=min(discovery_receipts), last_receipt=max(discovery_receipts))
    marker = path / 'supervised-start'
    if marker.is_file():
        started = float(marker.read_text())
        if math.isfinite(started):
            timing['supervised_start'] = started
    row.update(
        last_update=max(receipts, default=None), page_capped_launches=scopes,
        barrier_launches=barriers, retry_until=retry,
        supervisor=lock_state(path / 'supervisor.lock'),
        supervised_start=marker.is_file(), coverage=coverage, timing=timing,
        definitions_match=row['config'].get('source_sha256') == research_run.fingerprints(),
    )


def state_for(row, workspace, now):
    pipeline = row['pipeline'] or {}
    halt = row['halt'] or pipeline.get('halt')
    deadline = row['deadline']
    if halt:
        return 'Needs attention', halt
    if row['stop_requested']:
        if row['supervisor'] == 'held':
            return 'Stopping', 'operator_stop'
        return ('Stopped', 'operator_stop') if workspace == 'free' else ('Needs attention', 'stop_unconfirmed')
    if row['supervisor'] == 'unknown' or workspace == 'unknown':
        return 'Needs attention', 'lock_unknown'
    if row['supervisor'] == 'held':
        if deadline and now >= deadline:
            return 'Needs attention', 'session_deadline'
        if row['retry_until'] > now:
            return 'Waiting', 'rate_limit'
        if workspace != 'held':
            return 'Waiting', 'supervisor_only'
        return 'Collector lock held', 'processing'
    discovery = row.get('discovery') or []
    segments_done = (bool(discovery) and len(discovery) == row['config'].get('segments', 0) and
                     all(s and s.get('status') in ('session_deadline', 'connection_cap', 'frame_cap', 'storage_cap')
                         for s in discovery))
    if (deadline and (pipeline.get('history_attempted', 0) >= row['config'].get('target', float('inf'))
                      or pipeline.get('discovered', 0) >= row['config'].get('candidates', float('inf'))
                      or segments_done)
            and row['coverage'].get('terminal_attempts') == pipeline.get('history_attempted')
            and not pipeline.get('verify_pending') and pipeline.get('next_due') is None):
        if pipeline.get('history_attempted', 0) >= row['config'].get('target', float('inf')):
            reason = 'target_drained'
        elif pipeline.get('discovered', 0) >= row['config'].get('candidates', float('inf')):
            reason = 'candidate_cap_drained'
        else:
            reason = 'segments_drained'
        return 'Completed · saved batch', reason
    if workspace == 'held':
        return 'Needs attention', 'other_collector'
    if not deadline:
        return 'Idle', 'registered'
    if now >= deadline:
        return 'Stopped', 'session_deadline'
    if row['process_restarts'] >= row['config']['process_restart_cap']:
        return 'Needs attention', 'restart_cap'
    return 'Needs attention', 'ended_unconfirmed'


def resume_for(row, workspace, now):
    if not row['definitions_match']:
        return 'The collector code differs from the registration. The original definitions need to be restored or reviewed.'
    if row['deadline'] is None:
        return 'This batch has no saved start. A first start needs explicit approval.'
    if row['reason'] in ('target_drained', 'candidate_cap_drained', 'segments_drained'):
        return 'This completed batch has no queued work to resume.'
    if row['halt'] or (row['pipeline'] or {}).get('halt'):
        return 'The registered batch has a recorded hard halt. Keep its evidence and ask the coordinator to review it.'
    pipe = row['pipeline'] or {}
    if (pipe.get('estimated_credits', 0) >= row['config']['credits'] or
            (pipe.get('config') and pipe['operations'] >= pipe['config']['operations'])):
        return 'A provider allocation is fully reserved. Ask the coordinator to check if any offline work remains.'
    if row['deadline'] <= now:
        return 'The original deadline passed. This registration cannot resume.'
    if row['supervised_start'] and row['process_restarts'] >= row['config']['process_restart_cap']:
        return 'All supervised starts have been used. The supervisor cannot resume this registration.'
    if row['supervisor'] != 'free' or workspace != 'free':
        return 'Resume needs a confirmed free collector and supervisor lock.'
    return ('The saved deadline, collector definitions and locks pass the displayed checks. '
            'Ask the coordinator to verify remaining work, original run mode and authorization before resuming '
            'under the same registration. Saved reservations and the deadline carry forward.')


def snapshot(*, now=None):
    now = time.time() if now is None else now
    workspace = lock_state(STATE / 'collector.lock')
    rows, errors = [], []
    for registration in sorted(research_run.ROOT.glob('*/batch.json')):
        path = registration.parent
        try:
            row = research_run.batch_status(path)
            if row['deadline'] is not None and not math.isfinite(row['deadline']):
                raise ValueError('Invalid saved deadline')
            batch_details(path, row)
            row['activity'], row['reason'] = state_for(row, workspace, now)
            row['resume'] = resume_for(row, workspace, now)
            rows.append(row)
        except (OSError, ValueError, TypeError, LookupError, AttributeError, sqlite3.Error) as error:
            errors.append(dict(batch=path.name, error=str(error)))
    rows.sort(key=lambda row: (row['supervisor'] == 'held', row['config']['registered_at']), reverse=True)
    return dict(rows=rows, errors=errors, workspace=workspace, checked_at=now)


def stop_eligible(path):
    """The browser can identify supervised batches. A bare worker has only a shared lock."""
    return ((path / 'batch.json').is_file() and not (path / 'stop').exists()
            and lock_state(path / 'supervisor.lock') == 'held'
            and lock_state(STATE / 'collector.lock') == 'held')


def launch_rows(batch):
    """Saved per-launch coverage flags from the existing pipeline, without reclassification."""
    database = research_run.batch_path(batch, root=research_run.ROOT) / 'pipeline.sqlite'
    if not database.is_file():
        return []
    with closing(Pipeline(database, readonly=True)) as pipeline:
        return [dict(row) for row in pipeline.db.execute("""
            SELECT j.mint, json_extract(j.identity, '$.name') name, j.stage, j.state, j.checked,
                   j.history_attempted, j.identity IS NOT NULL eligible,
                   json_extract(j.result, '$.coverage.behavior_complete') behavior,
                   json_extract(j.result, '$.coverage.outcomes_complete') outcomes,
                   json_array_length(j.result, '$.coverage.barriers') barriers,
                   EXISTS(SELECT 1 FROM research_scopes s WHERE s.mint=j.mint AND s.state='page_cap') capped
            FROM research_jobs j ORDER BY j.ordinal
        """)]
