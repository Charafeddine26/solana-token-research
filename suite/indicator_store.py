"""Persistent indicator registry, coverage, quota, and rotating receipt journal."""
import hashlib
import json
import os
import sqlite3
import time

from .store import STATE, atomic, connect, dumps, setting

ROOT = STATE/'indicator'
TARGET, CANDIDATES, PENDING = 12, 36, 8
SECONDS = 1_200
STREAM_BYTES = 20_000_000
BYTE_LEASE = 262_144
FRAME_MAX = 65_536
RAW_LIMIT, SEGMENT_LIMIT = 96_000_000, 8_000_000
DB_LIMIT = 128_000_000
PHASES = {'stream': (3,3), 'control': (216,0), 'creation': (72,72),
          'history': (192,1920), 'watermark': (24,24)}
STREAM_RESERVE = 447
OPERATIONS = sum(n for n,_ in PHASES.values())
CREDITS = STREAM_RESERVE+sum(c for _,c in PHASES.values())
SCHEMA = """
CREATE TABLE IF NOT EXISTS indicator_phase (
    usage INTEGER PRIMARY KEY REFERENCES usage(id), phase TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS indicator_launch (
    ordinal INTEGER PRIMARY KEY, mint TEXT UNIQUE NOT NULL, curve TEXT NOT NULL,
    signature TEXT UNIQUE NOT NULL, receipt REAL NOT NULL, name TEXT,
    state TEXT NOT NULL DEFAULT 'pending', reason TEXT, verified_at REAL, verified TEXT);
CREATE TABLE IF NOT EXISTS indicator_hint (
    id INTEGER PRIMARY KEY, receipt REAL NOT NULL, mint TEXT, signature TEXT, disposition TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS indicator_check (
    mint TEXT NOT NULL, attempt INTEGER NOT NULL, state TEXT NOT NULL,
    PRIMARY KEY(mint,attempt));
CREATE TABLE IF NOT EXISTS indicator_connection (
    id INTEGER PRIMARY KEY, channel TEXT NOT NULL, opened REAL NOT NULL, ended REAL,
    last_pong REAL, reason TEXT);
CREATE TABLE IF NOT EXISTS indicator_outage (
    id INTEGER PRIMARY KEY, channel TEXT NOT NULL, start REAL NOT NULL, end REAL, reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS indicator_subscription (
    connection INTEGER NOT NULL, mint TEXT NOT NULL, request INTEGER NOT NULL,
    sent REAL NOT NULL, ack REAL, remote INTEGER, ended REAL, reason TEXT,
    PRIMARY KEY(connection,mint), UNIQUE(connection,request), UNIQUE(connection,remote));
CREATE TABLE IF NOT EXISTS indicator_event (
    mint TEXT NOT NULL, signature TEXT NOT NULL, slot INTEGER NOT NULL, ordinal INTEGER NOT NULL,
    received REAL NOT NULL, persisted REAL NOT NULL, processed REAL NOT NULL,
    evidence TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(mint,signature,slot,ordinal));
CREATE TABLE IF NOT EXISTS indicator_fault (
    id INTEGER PRIMARY KEY, at REAL NOT NULL, channel TEXT NOT NULL, mint TEXT,
    reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS indicator_decision (
    mint TEXT NOT NULL, age INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(mint,age));
CREATE TABLE IF NOT EXISTS indicator_decision_commit (
    mint TEXT NOT NULL, age INTEGER NOT NULL, committed REAL NOT NULL, PRIMARY KEY(mint,age));
CREATE TABLE IF NOT EXISTS indicator_audit (
    mint TEXT NOT NULL, age INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(mint,age));
CREATE TABLE IF NOT EXISTS indicator_outcome (
    mint TEXT NOT NULL, age INTEGER NOT NULL, horizon INTEGER NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(mint,age,horizon));
CREATE TABLE IF NOT EXISTS indicator_work (
    mint TEXT PRIMARY KEY, status TEXT NOT NULL, updated REAL NOT NULL);
"""


class CapReached(RuntimeError):
    pass


class Registry:
    def __init__(self, path, registration=None, *, readonly=False):
        self.path = path
        if readonly:
            self.db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=3)
            self.db.row_factory = sqlite3.Row
            return
        self.db = connect(path)
        self.db.executescript(SCHEMA)
        page_size = self.db.execute('PRAGMA page_size').fetchone()[0]
        self.db.execute(f'PRAGMA max_page_count={DB_LIMIT//page_size}')
        if registration is not None:
            saved = self.get('registration')
            if saved and saved!=registration:
                raise ValueError('existing run registration differs')
            if not saved:
                self.set('registration',registration)

    def close(self):
        self.db.close()

    def get(self, key, default=None):
        raw = setting(self.db,'indicator_'+key)
        return json.loads(raw) if raw is not None else default

    def set(self, key, value):
        setting(self.db,'indicator_'+key,dumps(value))

    def rows(self, query, params=()):
        return [dict(row) for row in self.db.execute(query,params)]

    def quota(self):
        totals = {row['phase']:(row['n'],row['c']) for row in self.rows(
            'SELECT phase,count(*) n,sum(credits) c FROM indicator_phase JOIN usage ON usage.id=indicator_phase.usage GROUP BY phase')}
        phases = {phase:dict(operations=totals.get(phase,(0,0))[0], credits=totals.get(phase,(0,0))[1],
                             operation_cap=limit[0],credit_cap=limit[1]) for phase,limit in PHASES.items()}
        n,c = self.db.execute('SELECT COUNT(*),COALESCE(SUM(credits),0) FROM usage').fetchone()
        observed = self.get('observed_bytes',0)
        return dict(phases=phases,operations=n,operation_cap=OPERATIONS,credit_cap=CREDITS,
                    reserved_credits=c+(STREAM_RESERVE if phases['stream']['operations'] else 0),
                    observed_bytes=observed,byte_leases=self.get('leased_bytes',0),
                    estimated_consumption=c+2*((observed+99_999)//100_000),
                    verified_provider_bill=None)

    def reserve(self, phase, method, key, credits):
        if not self.db.in_transaction:
            with atomic(self.db):
                return self.reserve(phase,method,key,credits)
        quota = self.quota()
        row = quota['phases'][phase]
        overhead = STREAM_RESERVE if phase=='stream' and not row['operations'] else 0
        if (row['operations']>=row['operation_cap'] or row['credits']+credits>row['credit_cap']
            or quota['operations']>=OPERATIONS or quota['reserved_credits']+credits+overhead>CREDITS):
            raise CapReached(phase+'_cap')
        usage = self.db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                                (method,key,time.time(),credits,'reserved')).lastrowid
        self.db.execute('INSERT INTO indicator_phase VALUES(?,?)',(usage,phase))
        return usage

    def lease(self):
        with atomic(self.db):
            used = self.get('leased_bytes',0)
            chunk = min(BYTE_LEASE,STREAM_BYTES-used)
            if chunk<FRAME_MAX:
                raise CapReached('stream_byte_cap')
            self.set('leased_bytes',used+chunk)
            return chunk

    def storage(self, directory):
        raw = sum(p.stat().st_size for p in directory.glob('receipts-*.jsonl'))
        db = sum(p.stat().st_size for p in directory.glob('indicator.sqlite*'))
        return dict(raw_bytes=raw,database_bytes=db,raw_cap=RAW_LIMIT,database_cap=DB_LIMIT)

    def fault(self, channel, reason, at=None, mint=None):
        self.db.execute('INSERT INTO indicator_fault(at,channel,mint,reason) VALUES(?,?,?,?)',
                        (time.time() if at is None else at,channel,mint,reason))

    def outage(self, channel, at, reason):
        existing = self.db.execute('SELECT id FROM indicator_outage WHERE channel=? AND end IS NULL',(channel,)).fetchone()
        if not existing:
            self.db.execute('INSERT INTO indicator_outage(channel,start,reason) VALUES(?,?,?)',(channel,at,reason))

    def restored(self, channel, at):
        self.db.execute('UPDATE indicator_outage SET end=? WHERE channel=? AND end IS NULL',(at,channel))

    def recover(self, now):
        """An interrupted process never provides coverage after its last durable pong."""
        with atomic(self.db):
            for row in self.rows('SELECT * FROM indicator_connection WHERE ended IS NULL'):
                end = row['last_pong'] or row['opened']
                self.outage(row['channel'],end,'interrupted_process')
                self.close_connection(row['id'],end,'interrupted_process')
            self.db.execute("UPDATE indicator_check SET state='interrupted' WHERE state='in_flight'")
            self.db.execute("UPDATE indicator_work SET status='pending',updated=? WHERE status='running'",(now,))

    def close_connection(self, connection, ended, reason):
        self.db.execute('UPDATE indicator_connection SET ended=?,reason=? WHERE id=? AND ended IS NULL',
                        (ended,reason,connection))
        self.db.execute('UPDATE indicator_subscription SET ended=?,reason=? WHERE connection=? AND ended IS NULL',
                        (ended,reason,connection))

    def append_decision(self, mint, age, payload):
        inserted = self.db.execute('INSERT OR IGNORE INTO indicator_decision VALUES(?,?,?)',
                                   (mint,age,dumps(payload))).rowcount==1
        if inserted:
            self.db.execute('INSERT INTO indicator_decision_commit VALUES(?,?,?)',(mint,age,time.time()))
        return inserted

    def decisions(self, mint=None):
        where, params = (' WHERE d.mint=?',(mint,)) if mint is not None else ('',())
        rows = self.rows('SELECT d.*,c.committed FROM indicator_decision d LEFT JOIN '
                         'indicator_decision_commit c USING(mint,age)'+where,params)
        output = {}
        for row in rows:
            item = json.loads(row['payload'])
            item['committed_at'] = row['committed']
            if item['availability']=='on_time' and (not row['committed'] or row['committed']>item['scheduled_at']):
                item.update(availability='late' if row['committed'] else 'unavailable',
                            signal='insufficient_data',coverage='incomplete',
                            reasons=['decision persistence was late or unproven'])
            output[row['mint'],row['age']] = item
        return output


class RotatingJournal:
    """Append only. A crash-torn segment is retained and never reused."""
    def __init__(self, directory, segment_limit=SEGMENT_LIMIT, total_limit=RAW_LIMIT):
        self.directory = directory
        self.segment_limit, self.total_limit = segment_limit,total_limit
        files = sorted(directory.glob('receipts-*.jsonl'))
        self.segment = int(files[-1].stem.split('-')[-1])+1 if files else 1
        self.total = sum(p.stat().st_size for p in files)
        self.size = 0

    def append(self, rows):
        keys = []
        while rows:
            lines = []
            size = 0
            if self.size>=self.segment_limit:
                self.segment += 1
                self.size = 0
            for row in rows:
                line = (dumps(row)+'\n').encode()
                if len(line)>self.segment_limit:
                    raise CapReached('journal_record_cap')
                if self.size+size+len(line)>self.segment_limit:
                    break
                lines.append(line)
                size += len(line)
            if not lines:
                self.segment += 1
                self.size = 0
                continue
            if self.total+size>self.total_limit:
                raise CapReached('journal_storage_cap')
            path = self.directory/f'receipts-{self.segment:06}.jsonl'
            new = not path.exists()
            with path.open('ab',buffering=0) as out:
                for line in lines:
                    if out.write(line)!=len(line):
                        raise OSError('short journal write')
                    keys.append(dict(file=path.name,offset=self.size,sha256=hashlib.sha256(line).hexdigest()))
                    self.size += len(line)
                os.fsync(out.fileno())
            if new:
                fd = os.open(self.directory,os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            self.total += size
            rows = rows[len(lines):]
        return keys
