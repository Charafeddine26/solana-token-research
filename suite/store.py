from pathlib import Path
import json, sqlite3, time, os
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
# Optional portable location; prefer local repo work/ when present while preserving the original workspace default.
DEFAULT_WORK = ROOT / 'work' if (ROOT / 'work').exists() or not (ROOT.parents[1] / 'work').exists() else ROOT.parents[1] / 'work'
WORK = Path(os.environ.get('SOLANA_RESEARCH_WORK', str(DEFAULT_WORK))).expanduser().resolve()
STATE = WORK / 'token-research-suite'
DB = STATE / 'pilot.sqlite'
KEY_FILE = WORK / 'helius.env'
MAX_CREDITS = 10_000
MAX_REQUESTS = 1_500

def dumps(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False, allow_nan=False)

def connect(path=DB, *, journal_mode="WAL"):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, isolation_level=None, timeout=15)
    db.row_factory = sqlite3.Row
    if journal_mode not in ('WAL','DELETE'):
        db.close()
        raise ValueError('Unsupported journal mode')
    db.execute(f'PRAGMA journal_mode={journal_mode}')
    db.execute('PRAGMA synchronous=FULL')
    db.execute('PRAGMA foreign_keys=ON')
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version == 0:
        try:
            db.executescript((ROOT/'migrations/001.sql').read_text())
        except sqlite3.OperationalError:
            if db.in_transaction:
                db.rollback()
            if db.execute('PRAGMA user_version').fetchone()[0] != 1:
                raise
    elif version != 1:
        raise RuntimeError('Unsupported database schema')
    return db

@contextmanager
def atomic(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()

def setting(db, key, value=None):
    if value is not None:
        db.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,str(value)))
        return value
    row = db.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone()
    return row[0] if row else None

def partial_cases(db):
    return [dict(row) for row in db.execute("""
        SELECT t.cohort,t.mint,d.name,t.state,t.coverage,t.reason
        FROM tokens t JOIN discoveries d USING(mint)
        WHERE t.coverage='partial' ORDER BY t.cohort,d.received
    """)]

def overview(db):
    now=time.time()
    run=db.execute('SELECT * FROM runs ORDER BY id DESC LIMIT 1').fetchone()
    result=dict(run) if run else {'state':'stopped'}
    if run and run['ended'] is None and now-run['heartbeat']>15:
        result.update(state='stopped',reason='Collector heartbeat expired; discovery may have a gap')
    result.update(requests=db.execute('SELECT count(*) FROM usage').fetchone()[0],
                  estimated_credits_reserved=db.execute('SELECT coalesce(sum(credits),0) FROM usage').fetchone()[0],
                  credit_ceiling=MAX_CREDITS,request_ceiling=MAX_REQUESTS,halt=setting(db,'halt'))
    result['cohorts']=[dict(r) for r in db.execute('''SELECT c.name,c.target,
      (SELECT count(*) FROM discoveries d WHERE d.cohort=c.name) discovered,
      (SELECT count(*) FROM tokens t WHERE t.cohort=c.name) admitted,
      (SELECT count(*) FROM tokens t WHERE t.cohort=c.name AND t.coverage='complete') complete_curve,
      (SELECT count(*) FROM tokens t WHERE t.cohort=c.name AND t.coverage='partial') partial,
      (SELECT count(*) FROM tokens t WHERE t.cohort=c.name AND t.coverage='unknown') unknown
      FROM cohorts c ORDER BY started''')]
    result['partial_cases']=partial_cases(db)
    result['discovery_decisions']=[dict(r) for r in db.execute('SELECT cohort,decision,count(*) n FROM discoveries GROUP BY cohort,decision')]
    from .decode import VERSION
    result['event_counts']={r[0]:r[1] for r in db.execute('SELECT kind,count(*) FROM events WHERE version=? GROUP BY kind',(VERSION,))}
    result['lag']=[dict(r) for r in db.execute('''SELECT t.cohort,
      round(avg(d.received-t.chain_time),2) mean_feed_lag_s,
      round(avg(t.created_received-t.chain_time),2) mean_creation_rpc_lag_s,
      round(avg(t.verified_at-t.chain_time-600),2) mean_final_delay_s
      FROM tokens t JOIN discoveries d USING(mint) GROUP BY t.cohort''')]
    result['requests_by_status']={r[0]:r[1] for r in db.execute('SELECT status,count(*) FROM usage GROUP BY status')}
    result['gaps']=[dict(r) for r in db.execute('SELECT * FROM gaps ORDER BY id DESC LIMIT 20')]
    return result
