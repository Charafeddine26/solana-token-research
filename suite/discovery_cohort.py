"""Bounded PumpPortal creation-only capture and provider-free export."""
import argparse
import asyncio
from contextlib import closing, suppress
import hashlib
import json
from pathlib import Path
import re
import signal
import sqlite3
import time

from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from .collect import FEED
from .decode import valid
from .store import STATE

SOURCE = 'pumpportal_creation'
ATTEMPTS = 6
STORAGE = 32_000_000
FRAME_LIMIT = 100_000
SECONDS = 3600
DEFAULT_MAX_BACKOFF = 30.0


def open_log(path, cohort):
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA synchronous=FULL')
    db.executescript("""
        CREATE TABLE IF NOT EXISTS config (cohort TEXT PRIMARY KEY, deadline REAL, attempts INTEGER DEFAULT 0,
            status TEXT DEFAULT 'ready', last_seen REAL, bytes INTEGER DEFAULT 0,
            connection_cap INTEGER DEFAULT 6, reconnect_backoff_seconds REAL DEFAULT 0.0);
        CREATE TABLE IF NOT EXISTS frames (id INTEGER PRIMARY KEY, received REAL NOT NULL, raw BLOB NOT NULL,
            mint TEXT, signature TEXT, name TEXT, disposition TEXT NOT NULL, reason TEXT);
        CREATE TABLE IF NOT EXISTS gaps (id INTEGER PRIMARY KEY, started REAL NOT NULL, ended REAL, reason TEXT NOT NULL,
            reconnect_backoff_seconds REAL DEFAULT 0.0);
    """)
    for col, typ, default in [
        ('connection_cap', 'INTEGER', '6'),
        ('reconnect_backoff_seconds', 'REAL', '0.0')
    ]:
        try:
            db.execute(f'ALTER TABLE config ADD COLUMN {col} {typ} DEFAULT {default}')
        except sqlite3.OperationalError:
            pass
    try:
        db.execute('ALTER TABLE gaps ADD COLUMN reconnect_backoff_seconds REAL DEFAULT 0.0')
    except sqlite3.OperationalError:
        pass

    db.execute('DROP INDEX IF EXISTS unique_candidate')
    db.execute("""CREATE INDEX IF NOT EXISTS hint_candidates ON frames(mint,signature)
                  WHERE disposition='candidate'""")
    db.execute(f'PRAGMA max_page_count={STORAGE//db.execute("PRAGMA page_size").fetchone()[0]}')
    current = db.execute('SELECT cohort FROM config').fetchone()
    if current is None:
        db.execute('INSERT INTO config(cohort, connection_cap) VALUES(?, ?)',(cohort, ATTEMPTS))
    elif current['cohort']!=cohort:
        db.close()
        raise ValueError('Existing capture belongs to another cohort')
    return db


def ingest(db, received, raw):
    try:
        event = json.loads(raw)
    except (ValueError, UnicodeError):
        event = None
    mint = signature = name = None
    reason = None
    disposition = 'control'
    if not isinstance(event,dict):
        disposition,reason = 'malformed','invalid discovery frame'
    elif event.get('txType')=='create':
        mint,signature,name = (event.get(k) if isinstance(event.get(k),str) else None
                               for k in ('mint','signature','name'))
        if not valid(mint,32) or not valid(signature,64) or not valid(event.get('bondingCurveKey'),32):
            disposition,reason = 'excluded','invalid mint, signature or curve hint'
        elif event.get('pool')!='pump' or event.get('is_mayhem_mode') is not False:
            disposition,reason = 'excluded','unsupported discovery variant'
        elif any(json.loads(row['raw']).get('bondingCurveKey')==event['bondingCurveKey']
                 for row in db.execute("""SELECT raw FROM frames WHERE mint=? AND signature=?
                                          AND disposition='candidate'""",(mint,signature))):
            disposition,reason = 'duplicate','identical creation hint already observed'
        else:
            disposition = 'candidate'
    db.execute('BEGIN IMMEDIATE')
    try:
        db.execute('INSERT INTO frames(received,raw,mint,signature,name,disposition,reason) VALUES(?,?,?,?,?,?,?)',
                   (received,raw,mint,signature,name,disposition,reason))
        db.execute('UPDATE config SET last_seen=?,bytes=bytes+?',(received,len(raw)))
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()
    return disposition,event


def open_gap(db, started, reason, reconnect_backoff=0.0):
    cur = db.execute('SELECT id FROM gaps WHERE ended IS NULL').fetchone()
    if not cur:
        db.execute('INSERT INTO gaps(started,reason,reconnect_backoff_seconds) VALUES(?,?,?)',
                   (started,reason,reconnect_backoff))
    elif reconnect_backoff > 0.0:
        db.execute('UPDATE gaps SET reconnect_backoff_seconds=? WHERE id=?',
                   (reconnect_backoff, cur['id']))


async def capture(db, stop, websocket=connect, *, duration=SECONDS, connection_cap=None, backoff_schedule=None, max_backoff=DEFAULT_MAX_BACKOFF):
    now = time.time()
    state = db.execute('SELECT * FROM config').fetchone()
    if state['deadline'] is None:
        db.execute('UPDATE config SET deadline=?',(now+duration,))
    elif state['deadline']<=now:
        return 'session_deadline'

    cap = connection_cap if connection_cap is not None else (state['connection_cap'] or ATTEMPTS)
    db.execute('UPDATE config SET connection_cap=?', (cap,))

    open_gap(db,state['last_seen'] or now,'start, restart or unobserved discovery')
    while not stop.is_set():
        state = db.execute('SELECT * FROM config').fetchone()
        remaining = state['deadline']-time.time()
        if remaining<=0:
            return 'session_deadline'
        if state['attempts']>=cap:
            return 'connection_cap'
        db.execute("UPDATE config SET attempts=attempts+1,status='connecting'")
        started = time.time()
        last = started
        try:
            async with asyncio.timeout(remaining):
                async with websocket(FEED,open_timeout=7,close_timeout=1,max_size=65_536,
                                     ping_interval=5,ping_timeout=5,max_queue=16) as ws:
                    await ws.send('{"method":"subscribeNewToken"}')
                    ack = False
                    while not stop.is_set():
                        count = db.execute('SELECT COALESCE(MAX(id),0) FROM frames').fetchone()[0]
                        if count>=FRAME_LIMIT:
                            return 'frame_cap'
                        waiting_since = time.time()
                        try:
                            raw = await asyncio.wait_for(ws.recv(decode=False),timeout=1 if ack else 8)
                        except TimeoutError:
                            if ack and time.time()-waiting_since<=5:
                                continue
                            raise
                        received = time.time()
                        if ack and received-waiting_since>5:
                            raise TimeoutError('discovery scheduler gap')
                        _,event = ingest(db,received,raw)
                        last = received
                        if not ack and isinstance(event,dict) and (event.get('txType')=='create' or
                            'successfully subscribed' in str(event.get('message','')).lower()):
                            db.execute('UPDATE gaps SET ended=? WHERE ended IS NULL',(last,))
                            db.execute("UPDATE config SET status='capturing'")
                            ack = True
        except (TimeoutError,OSError,WebSocketException):
            attempt_idx = state['attempts']
            if callable(backoff_schedule):
                backoff_secs = float(backoff_schedule(attempt_idx))
            elif isinstance(backoff_schedule, (list, tuple)):
                backoff_secs = float(backoff_schedule[min(attempt_idx, len(backoff_schedule)-1)])
            else:
                backoff_secs = min(max_backoff, float(2 ** (attempt_idx + 1)))

            db.execute('UPDATE config SET reconnect_backoff_seconds=?', (backoff_secs,))
            open_gap(db,last,'discovery connection interrupted', reconnect_backoff=backoff_secs)

            rem_after_err = state['deadline'] - time.time()
            if rem_after_err <= 0:
                return 'session_deadline'
            sleep_time = min(backoff_secs, rem_after_err)

            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(),timeout=sleep_time)
        except sqlite3.OperationalError as error:
            if getattr(error,'sqlite_errorcode',None)==sqlite3.SQLITE_FULL:
                return 'storage_cap'
            raise
        finally:
            try:
                open_gap(db,last,'discovery coverage ended')
            except sqlite3.OperationalError as error:
                if getattr(error,'sqlite_errorcode',None)!=sqlite3.SQLITE_FULL:
                    raise
    return 'operator_stop'


def records(db, *, include_rejections=False):
    cohort = db.execute('SELECT cohort FROM config').fetchone()['cohort']
    query = """SELECT * FROM frames WHERE mint IS NOT NULL OR
               (? AND disposition IN ('excluded','malformed')) ORDER BY id"""
    for row in db.execute(query, (include_rejections,)):
        valid_mint = valid(row['mint'],32)
        if not valid_mint and not include_rejections:
            continue
        raw = {} if row['disposition']=='malformed' else json.loads(row['raw'])
        yield dict(mint=row['mint'] if valid_mint else None,
                   signature=row['signature'],name=row['name'],received_at=row['received'],
                   curve=raw.get('bondingCurveKey'),
                   cohort=cohort,source=SOURCE,status=row['disposition'],reason=row['reason'],
                   evidence=dict(database=db.execute('PRAGMA database_list').fetchone()['file'],
                                 table='frames',id=row['id'],sha256=hashlib.sha256(row['raw']).hexdigest()))
    for row in db.execute('SELECT * FROM gaps ORDER BY id'):
        row_keys = row.keys()
        backoff = row['reconnect_backoff_seconds'] if 'reconnect_backoff_seconds' in row_keys else 0.0
        yield dict(kind='gap',cohort=cohort,received_at=row['started'],ended_at=row['ended'],
                   source=SOURCE,reason=row['reason'],reconnect_backoff_seconds=backoff,evidence=dict(
                       database=db.execute('PRAGMA database_list').fetchone()['file'],table='gaps',id=row['id']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('capture','status','export'))
    p.add_argument('--db',required=True,type=Path)
    p.add_argument('--cohort',required=True)
    args = p.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',args.cohort):
        p.error('invalid cohort')
    if args.command!='capture' and not args.db.exists():
        p.error('existing discovery database required')
    with closing(open_log(args.db,args.cohort)) as db:
        if args.command=='capture':
            import fcntl
            with (STATE/'collector.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                async def run():
                    stop = asyncio.Event()
                    loop = asyncio.get_running_loop()
                    for sig in (signal.SIGINT,signal.SIGTERM):
                        loop.add_signal_handler(sig,stop.set)
                    return await capture(db,stop)
                status = asyncio.run(run())
                db.execute('UPDATE config SET status=?',(status,))
        elif args.command=='export':
            for row in records(db):
                print(json.dumps(row))
            return
        print(json.dumps(dict(db.execute('SELECT * FROM config').fetchone())))


if __name__=='__main__':
    main()
