"""Open the real dashboard with an isolated, disposable operator scenario."""
import argparse
from contextlib import ExitStack, closing
import fcntl
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time


SCENARIOS = ('walkthrough', 'empty', 'running', 'stopped', 'budget', 'partial', 'queued', 'stale',
             'locked', 'interrupted', 'expired', 'rate-limited', 'connection-gap')
QUEUED_MINT = 'So11111111111111111111111111111111111111112'


def seed(scenario, locks, now):
    from suite import audit_jobs, discovery_cohort, knowledge, research_run
    from suite.research_pipeline import Pipeline
    from suite.store import STATE, dumps, setting

    def hold(path):
        handle = locks.enter_context(path.open('a'))
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)

    if scenario == 'empty':
        return
    if scenario == 'queued':
        assert audit_jobs.queue(QUEUED_MINT, audit_jobs.token(), True) == 303
        return
    path = research_run.ROOT / 'batch-100-01'
    cfg = research_run.register(path, candidates=200, target=100, segments=6, seconds=1200,
                                wall_seconds=14_400, credits=50_000, operations=6_836,
                                storage_bytes=1_000_000_000, index_growth_bytes=100_000_000, page_cap=8)
    if scenario == 'locked':
        hold(STATE / 'collector.lock')
        return
    seen = now - (600 if scenario == 'stale' else 5)
    running = scenario in ('walkthrough', 'running', 'stale', 'rate-limited', 'connection-gap')
    partial = scenario in ('walkthrough', 'partial')
    (path / 'deadline').write_text(str(now + (-300 if scenario == 'expired' else 10_800)))
    (path / 'supervised-start').write_text(str(now - 3600))
    if running:
        hold(path / 'supervisor.lock')
        hold(STATE / 'collector.lock')
    if scenario == 'stopped':
        (path / 'stop').touch()
    # Use the bundled report's addresses for drill-down. Batch status and counts here are synthetic.
    pilot = json.loads((Path(__file__).resolve().parents[1] /
                        'docs/research/pilot-reconstructed-outcomes.json').read_text())
    mints = [row['mint'] for row in pilot['tokens'][:18]]
    with closing(discovery_cohort.open_log(path / 'discovery-01.sqlite', path.name)) as db:
        status = 'connecting' if scenario == 'connection-gap' else 'capturing' if running else 'operator_stop'
        db.execute('UPDATE config SET deadline=?, attempts=1, status=?, last_seen=?',
                   (now + 720, status, seen))
        db.executemany("INSERT INTO frames(received,raw,mint,disposition) VALUES (?,X'7B7D',?,'candidate')",
                       [(seen, mint) for mint in mints])
        if scenario == 'connection-gap':
            discovery_cohort.open_gap(db, seen, 'discovery connection interrupted')
    with closing(Pipeline(path / 'pipeline.sqlite', cohort=path.name, credits=cfg['credits'],
                          operations=cfg['operations'] - cfg['discovery_operation_reserve'],
                          storage_bytes=cfg['storage_bytes'], target=cfg['target'], page_cap=cfg['page_cap'],
                          index_path=knowledge.DB)) as pipeline:
        db = pipeline.db
        for i, mint in enumerate(mints[:14]):
            pipeline.enqueue(mint, source='operator preview fixture')
            covered = i < 4
            result = dumps(dict(coverage=dict(behavior_complete=i < 7, outcomes_complete=covered,
                                              execution_supported=False,
                                              barriers=[{'kind':'fee_instruction'}] if i == 7 and partial else []),
                                features=[dict(recorded_at=seen)])) if i < 8 else None
            db.execute("""UPDATE research_jobs SET stage=?, state=?, checked=?, identity=?,
                history_attempted=?, result=? WHERE mint=?""",
                       ('done' if i < 8 else 'history' if i < 10 else 'verify',
                        'complete' if covered else 'partial' if i < 8 else 'queued',
                        int(i < 10), dumps(dict(name=pilot['tokens'][i]['name'])) if i < 10 else None,
                        int(i < 9), result, mint))
        if partial:
            db.execute("INSERT INTO research_scopes(mint,scope,state,reason) VALUES (?, 'curve','page_cap','fixture')",
                       (mints[7],))
        if scenario == 'budget':
            setting(db, 'halt', 'budget_exhausted')
        if scenario == 'rate-limited':
            setting(db, 'retry_until', now + 180)
        ledger = [(seen, 10)] * 5000 if scenario == 'budget' else [(seen, 10)] * 51 + [(seen, 1)] * 9
        db.executemany("INSERT INTO usage(method,started,credits,status) VALUES ('fixture',?,?,'ok')", ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=SCENARIOS)
    parser.add_argument('--port', type=int, default=8876)
    parser.add_argument('--seconds', type=int, default=7200)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='solana-ui-fixture-') as folder, ExitStack() as locks:
        os.environ['SOLANA_RESEARCH_WORK'] = folder
        captured = time.time()
        seed(args.scenario, locks, captured)
        from suite.dashboard import serve
        print(f'Offline fixture: {args.scenario}. Workspace: {folder}', flush=True)
        serve(args.port, args.seconds, controls=False, fixture=(args.scenario, captured))


if __name__ == '__main__':
    main()
