"""Persistent finalized evidence queue. Collection is retrospective by construction."""
import asyncio
from contextlib import closing
import fcntl
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import time

from . import knowledge
from .decode import TOKEN22, creation, creation_events, launch_info, sig, success, valid
from .rpc import RPC, Halt, RequestFailed
from .store import atomic, connect, dumps, setting

VERSION = 'finalized-research-v1'
END_AGE = 246
FINALITY_GRACE = 45
HINT_CAP = 3
PAGE_CAP = 4
REQUEST_ATTEMPTS = 2
WATERMARK_TRIES = 2
SCOPES = ('curve', 'curve_ata', 'mint')
AUDIT_CREDITS = 270
AUDIT_OPERATIONS = 36
AUDIT_STORAGE_BYTES = 96_000_000
DEFAULT_SAMPLE = (1, 1, 'all')
FINALIZED = {'commitment': 'finalized'}
PARSED = FINALIZED | {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 1}
HISTORY = PARSED | {'transactionDetails': 'full', 'sortOrder': 'asc', 'limit': 100}
VERIFY_FRONTIER = "(stage!='verify' OR ordinal=(SELECT min(ordinal) FROM research_jobs WHERE stage='verify'))"
DECODE_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError)

SCHEMA = """
CREATE TABLE IF NOT EXISTS research_jobs (
    ordinal INTEGER PRIMARY KEY, mint TEXT NOT NULL UNIQUE, received REAL, source TEXT,
    stage TEXT NOT NULL DEFAULT 'verify', state TEXT NOT NULL DEFAULT 'queued',
    reason TEXT, due REAL NOT NULL DEFAULT 0, checked INTEGER NOT NULL DEFAULT 0,
    identity TEXT, eligibility_evidence TEXT, history_attempted INTEGER NOT NULL DEFAULT 0,
    watermark_attempts INTEGER NOT NULL DEFAULT 0, watermark TEXT, result TEXT
);
CREATE TABLE IF NOT EXISTS research_hints (
    id INTEGER PRIMARY KEY, mint TEXT NOT NULL REFERENCES research_jobs(mint),
    signature TEXT NOT NULL, curve TEXT NOT NULL, received REAL, source TEXT,
    reason TEXT, checked_at REAL, cache_key TEXT,
    UNIQUE(mint,signature,curve)
);
CREATE TABLE IF NOT EXISTS research_scopes (
    mint TEXT NOT NULL REFERENCES research_jobs(mint), scope TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending', reason TEXT, cursor TEXT,
    last_slot INTEGER, last_index INTEGER, last_time INTEGER, PRIMARY KEY(mint,scope)
);
CREATE TABLE IF NOT EXISTS research_pages (
    mint TEXT NOT NULL, scope TEXT NOT NULL, page INTEGER NOT NULL, cursor TEXT,
    cache_key TEXT NOT NULL REFERENCES cache, count INTEGER NOT NULL, next_cursor TEXT,
    PRIMARY KEY(mint,scope,page)
);
CREATE TABLE IF NOT EXISTS research_transactions (
    mint TEXT NOT NULL, scope TEXT NOT NULL, signature TEXT NOT NULL,
    position INTEGER NOT NULL, cache_key TEXT NOT NULL REFERENCES cache,
    PRIMARY KEY(mint,scope,signature)
);
CREATE INDEX IF NOT EXISTS research_due ON research_jobs(stage,due,ordinal);
"""


def json_or_none(value):
    return json.loads(value) if value is not None else None


class Pipeline:
    def __init__(self, path, *, cohort=None, credits=None, operations=None, storage_bytes=None,
                 target=None, sample=None, index_path=None, transport=None, key=None,
                 clock=time.time, sleep=asyncio.sleep, readonly=False, stop_requested=lambda: False,
                 index_storage_bytes=None, page_cap=None):
        self.path = Path(path).resolve()
        supplied_index = str(Path(index_path).resolve()) if index_path is not None else None
        self.index_path = Path(supplied_index or knowledge.DB)
        self.clock = clock
        self.key, self.transport = key, transport
        self.active_history_mint = None
        self.stop_requested, self.readonly = stop_requested, readonly
        self.sleep = sleep
        self.storage_marker = self.path.with_suffix(self.path.suffix+'.storage-full')
        supplied = dict(cohort=cohort, credits=credits, operations=operations,
                        storage_bytes=storage_bytes, target=target,
                        sample=list(sample) if sample is not None else None,
                        index_storage_bytes=index_storage_bytes,index_path=supplied_index,
                        page_cap=page_cap)
        if self.path == self.index_path.resolve():
            raise ValueError('Pipeline ledger and knowledge index must use different files')
        if not self.path.is_file() and any(supplied[k] is None for k in supplied if k not in ('sample','index_storage_bytes','index_path','page_cap')):
            raise ValueError('A new pipeline needs explicit cohort, budget, storage and target')
        if readonly:
            self.db = sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True)
            self.db.row_factory = sqlite3.Row
            self.config = json_or_none(setting(self.db,'research_config'))
            if self.config is None:
                self.db.close()
                raise ValueError('Pipeline is missing its immutable configuration')
            self.page_cap = page_cap or self.config.get('page_cap', PAGE_CAP)
            return
        self.db = connect(self.path,journal_mode="DELETE")
        try:
            self.db.executescript(SCHEMA)
            with atomic(self.db):
                current = json_or_none(setting(self.db, 'research_config'))
                if current is None:
                    if self.db.execute('SELECT 1 FROM usage LIMIT 1').fetchone():
                        raise ValueError('Refusing to register research allocation on an existing usage ledger')
                    if supplied['sample'] is None:
                        supplied['sample'] = list(DEFAULT_SAMPLE)
                    supplied['index_path'] = str(self.index_path.resolve())
                    if supplied['page_cap'] is None:
                        supplied['page_cap'] = PAGE_CAP
                    self.validate(supplied)
                    supplied['version'] = VERSION
                    setting(self.db, 'research_config', dumps(supplied))
                    current = supplied
                elif any(value is not None and value != current.get(field)
                         for field,value in supplied.items() if field not in ('index_path', 'page_cap')):
                    raise ValueError('Existing pipeline allocation and sampling configuration are immutable')
                elif (supplied_index is not None and supplied_index != current.get('index_path')
                      and not (Path(supplied_index) == knowledge.DB.resolve()
                               and Path(current.get('index_path', '')).name == knowledge.DB.name)):
                    raise ValueError('Existing pipeline allocation and sampling configuration are immutable')
                if supplied.get('page_cap') is not None and supplied['page_cap'] != current.get('page_cap'):
                    if type(supplied['page_cap']) is not int or supplied['page_cap'] < 1:
                        raise ValueError('Invalid pipeline page_cap')
                    current['page_cap'] = supplied['page_cap']
                    setting(self.db, 'research_config', dumps(current))
            self.config = current
            self.page_cap = self.config.get('page_cap', PAGE_CAP)
            saved_index = Path(current.get('index_path',self.index_path))
            if supplied_index is not None:
                self.index_path = Path(supplied_index)
            elif not saved_index.exists() and saved_index.name == knowledge.DB.name:
                self.index_path = knowledge.DB.resolve()
            else:
                self.index_path = saved_index
            if self.path == self.index_path.resolve():
                raise ValueError('Pipeline ledger and knowledge index must use different files')
            page_size = self.db.execute('PRAGMA page_size').fetchone()[0]
            pages = self.db.execute('PRAGMA page_count').fetchone()[0]
            ceiling = current['storage_bytes'] // page_size
            if pages > ceiling:
                raise ValueError('Existing database already exceeds its storage allocation')
            self.db.execute(f'PRAGMA max_page_count={ceiling}')
            self.rpc = RPC(self.db,key=key,transport=transport,clock=clock,sleep=self.sleep_until_ready,
                           attempts=REQUEST_ATTEMPTS,reserve=self.reserve)
        except BaseException:
            self.db.close()
            raise

    @staticmethod
    def validate(config):
        for field, minimum in (('credits', 0), ('operations', 0), ('target', 1), ('storage_bytes', 1_048_576)):
            if type(config[field]) is not int or config[field] < minimum:
                raise ValueError(f'Invalid pipeline {field}')
        if config.get('page_cap') is not None and (type(config['page_cap']) is not int or config['page_cap'] < 1):
            raise ValueError('Invalid pipeline page_cap')
        index_limit = config.get('index_storage_bytes')
        if index_limit is not None and (type(index_limit) is not int or index_limit < 1_048_576):
            raise ValueError('Invalid pipeline index_storage_bytes')
        if not isinstance(config['cohort'],str) or not config['cohort'] or len(config['cohort']) > 150:
            raise ValueError('Invalid pipeline cohort')
        if len(config['sample'])!=3:
            raise ValueError('Sample needs numerator, denominator and seed')
        numerator,denominator,seed = config['sample']
        if not (type(numerator) is int and type(denominator) is int and
                0 < numerator <= denominator <= 1_000_000 and isinstance(seed,str) and seed):
            raise ValueError('Invalid sample numerator, denominator or seed')

    async def sleep_until_ready(self, delay):
        while delay>0:
            if self.stop_requested():
                raise Halt('operator_stop')
            interval = min(delay,1)
            await self.sleep(interval)
            delay -= interval

    def close(self):
        self.db.close()

    def reserve(self, method, key, cost):
        # RPC calls this inside the same write transaction that guards the reservation.
        if self.stop_requested():
            raise Halt('operator_stop')
        used = self.usage()
        if (used['operations'] >= self.config['operations'] or
                used['estimated_credits'] + cost > self.config['credits']):
            setting(self.db,'halt','budget_exhausted')
            return None
        reservation = self.db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                                      (method,key,self.clock(),cost,'reserved')).lastrowid
        if self.active_history_mint is not None:
            self.mark_history_attempted(self.active_history_mint)
        return reservation

    def usage(self):
        operations, credits = self.db.execute('SELECT count(*),coalesce(sum(credits),0) FROM usage').fetchone()
        return dict(operations=operations, estimated_credits=credits)

    def enqueue(self, mint, *, signature=None, curve=None, received=None, source=None):
        if not valid(mint,32):
            raise ValueError('Invalid mint')
        if (signature is not None or curve is not None) and not (valid(signature,64) and valid(curve,32)):
            raise ValueError('A hint needs a valid signature and curve')
        if received is not None and (type(received) not in (float,int) or not math.isfinite(received)):
            raise ValueError('Invalid receipt timestamp')
        due = received + FINALITY_GRACE if received is not None and signature is not None else 0
        with atomic(self.db):
            inserted = self.db.execute(
                'INSERT OR IGNORE INTO research_jobs(mint,received,source,due) VALUES(?,?,?,?)',
                (mint,received,dumps(source),due)).rowcount
            if signature is not None:
                added = self.db.execute(
                    '''INSERT OR IGNORE INTO research_hints(mint,signature,curve,received,source)
                    SELECT ?,?,?,?,? WHERE (SELECT count(*) FROM research_hints WHERE mint=?)<?''',
                    (mint,signature,curve,received,dumps(source),mint,HINT_CAP)).rowcount
                if added and not inserted:
                    self.db.execute(
                        """UPDATE research_jobs SET stage='verify',state='queued',reason=NULL,due=?
                        WHERE mint=? AND identity IS NULL AND stage IN ('publish','done')""", (due,mint))
        return self.status(mint)

    def status(self,mint=None):
        if mint is not None:
            row = self.db.execute('SELECT * FROM research_jobs WHERE mint=?',(mint,)).fetchone()
            if row is None:
                return None
            result = dict(row)
            for field in ('identity','eligibility_evidence','result','watermark','source'):
                result[field] = json_or_none(result[field])
            if result['result'] is not None:
                result['coverage'] = result['result']['coverage']
            result['hints'] = [dict(item) for item in self.db.execute(
                'SELECT signature,curve,received,reason,checked_at,cache_key FROM research_hints WHERE mint=? ORDER BY id',
                (mint,))]
            result['allocation'] = self.config.copy()
            result['usage'] = self.usage()
            result['halt'] = self.halt_reason()
            return result
        counts = self.db.execute("""
            SELECT count(*) discovered,coalesce(sum(checked),0) eligibility_checked,
                   count(identity) eligible,coalesce(sum(history_attempted),0) history_attempted,
                   coalesce(sum(json_extract(result,'$.coverage.behavior_complete')),0) behavior_covered,
                   coalesce(sum(json_extract(result,'$.coverage.outcomes_complete')),0) outcome_covered,
                   coalesce(sum(json_extract(result,'$.coverage.execution_supported')),0) execution_supported,
                   count(CASE WHEN identity IS NOT NULL AND state!='unselected' THEN 1 END) history_assigned,
                   count(CASE WHEN identity IS NOT NULL AND stage!='done' AND state!='unselected' THEN 1 END) assigned_pending,
                   count(CASE WHEN stage='verify' THEN 1 END) verify_pending
            FROM research_jobs
        """).fetchone()
        return dict(config=self.config,**self.usage(),**dict(counts),halt=self.halt_reason(),
                    next_due=self.db.execute(
                        f"SELECT min(due) FROM research_jobs WHERE stage!='done' AND {VERIFY_FRONTIER}").fetchone()[0],
                    states={r['state']:r['count'] for r in self.db.execute(
                        'SELECT state,count(*) count FROM research_jobs GROUP BY state')})

    def halt_reason(self):
        return setting(self.db,'halt') or ('storage_cap' if self.storage_marker.exists() else None)

    async def step(self):
        """Advance one durable unit of work. Reopening resumes the persisted frontier."""
        if self.readonly:
            raise ValueError('Read-only pipeline cannot process jobs')
        with self.path.with_suffix(self.path.suffix+'.lock').open('a') as lease:
            try:
                fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            return await self.advance()

    async def advance(self):
        halt = self.halt_reason()
        if self.stop_requested() or halt in ('storage_cap','index_storage_cap'):
            return False
        if halt:
            self.seal_assigned(halt)
        job = self.db.execute(
            f"""SELECT * FROM research_jobs WHERE stage!='done' AND due<=?
            AND (? IS NULL OR stage IN ('materialize','publish')) AND {VERIFY_FRONTIER}
            ORDER BY CASE stage WHEN 'publish' THEN 0 WHEN 'materialize' THEN 1
                      WHEN 'verify' THEN 2 ELSE 3 END,ordinal LIMIT 1""", (self.clock(),halt)).fetchone()
        if job is None:
            return False
        if job['stage'] in ('verify','watermark','history') and self.key is None and self.transport is None:
            raise ValueError('Provider work requires an explicit worker credential or fixture transport')
        try:
            if job['stage'] in ('verify','watermark','history'):
                self.db.execute("UPDATE research_jobs SET state='running' WHERE mint=?",(job['mint'],))
            if job['stage']=='verify':
                await self.verify(job)
            elif job['stage']=='watermark':
                await self.watermark(job)
            elif job['stage']=='history':
                await self.history(job)
            elif job['stage']=='materialize':
                self.materialize(job)
            else:
                self.publish(job)
        except Halt as error:
            # A persistent provider/budget halt blocks new requests. Keep the frontier visible.
            if str(error)=='operator_stop':
                return False
            if setting(self.db,'halt'):
                self.db.execute("UPDATE research_jobs SET reason=? WHERE mint=?",(str(error),job['mint']))
                return True
            cooldown = float(setting(self.db,'retry_until') or 0)
            if cooldown > self.clock():
                with atomic(self.db):
                    self.db.execute(
                        "UPDATE research_jobs SET state=CASE WHEN stage='verify' THEN 'queued' ELSE state END,reason=? WHERE mint=?",
                        (str(error),job['mint']))
                    self.db.execute(
                        "UPDATE research_jobs SET due=? WHERE stage IN ('verify','watermark','history') AND due<?",
                        (cooldown,cooldown))
                return False
            raise
        except (sqlite3.OperationalError,knowledge.IndexStorageCap) as error:
            if not isinstance(error,knowledge.IndexStorageCap) and getattr(
                    error,'sqlite_errorcode',None) != sqlite3.SQLITE_FULL:
                raise
            # Do not make further requests if even the ledger cannot persist the halt marker.
            try:
                halt_reason = 'index_storage_cap' if job['stage']=='publish' else 'storage_cap'
                setting(self.db,'halt',halt_reason)
            except sqlite3.Error:
                self.storage_marker.touch()
            return False
        return True

    def seal_assigned(self, reason):
        with atomic(self.db):
            self.db.execute("UPDATE research_scopes SET state='halted',reason=? WHERE state='pending'", (reason,))
            self.db.execute("UPDATE research_jobs SET stage='materialize',state='partial',due=0,reason=? "
                            "WHERE stage IN ('watermark','history')",(reason,))
            self.db.execute("UPDATE research_jobs SET state='queued',reason=? "
                            "WHERE stage='verify' AND state='running'",(reason,))

    def stage(self, mint, stage, *, reason=None, state='running', due=0):
        self.db.execute('UPDATE research_jobs SET stage=?,state=?,reason=?,due=? WHERE mint=?',
                        (stage,state,reason,due,mint))

    async def verify(self,job):
        mint = job['mint']
        hint = self.db.execute('SELECT * FROM research_hints WHERE mint=? AND checked_at IS NULL ORDER BY id LIMIT 1',
                               (mint,)).fetchone()
        if hint and hint['received'] is not None:
            due = hint['received']+FINALITY_GRACE
            if due>self.clock():
                self.stage(mint,'verify',state='queued',due=due)
                return
        info = None
        tx = None
        launch = None
        key = None
        received = None
        try:
            if hint:
                tx,received,key = await self.rpc.call('getTransaction',[hint['signature'],PARSED],nullable=True)
                if tx is None:
                    raise ValueError('finalized_creation_not_found')
                if sig(tx) != hint['signature']:
                    raise ValueError('creation_signature_mismatch')
                curve,signature = hint['curve'],hint['signature']
            elif self.db.execute('SELECT 1 FROM research_hints WHERE mint=?',(mint,)).fetchone():
                self.stage(mint,'publish',state='partial',reason='no_verified_creation_from_saved_hints')
                return
            else:
                opts = HISTORY | {'filters': {'status':'succeeded','tokenAccounts':'none'}}
                result,received,key = await self.rpc.call('getTransactionsForAddress',[mint,opts])
                if not result['data']:
                    raise ValueError('no_finalized_mint_history')
                # A creation after the first returned transaction is not an earliest proven creation.
                tx = result['data'][0]
                signature = sig(tx)
                events = creation_events(tx,mint)
                if len(events) != 1:
                    raise ValueError('earliest_transaction_has_no_unique_supported_creation')
                curve = events[0]['bonding_curve']
            if not valid(signature,64) or not valid(curve,32):
                raise ValueError('invalid_creation_signature_or_curve')
            if type(tx.get('blockTime')) is not int or type(tx.get('slot')) is not int:
                raise ValueError('missing_finalized_creation_clock')
            info = creation(tx,mint,curve)
            event = creation_events(tx,mint)[0]
            info.update(name=event['name'],symbol=event['symbol'])
        except RequestFailed as exc:
            reason,terminal = str(exc),'partial'
        except DECODE_ERRORS as exc:
            reason = str(exc)
            if isinstance(tx,dict) and reason!='creation_signature_mismatch':
                launch = launch_info(tx,mint)
            unsupported = launch and (
                launch['quote_asset']=='SPL' or launch['token_program'] not in (None,TOKEN22) or
                any(launch[field] is True for field in ('mayhem','cashback','holder_reward')))
            terminal = 'unsupported' if unsupported else 'partial'
            if reason=='Curve, token program or mode outside supported population' and not unsupported:
                reason = 'discovery_curve_does_not_match_finalized_creation_or_eligibility_unproven'
        with atomic(self.db):
            self.db.execute('UPDATE research_jobs SET checked=1 WHERE mint=?',(mint,))
            if info is None:
                if launch is not None:
                    evidence = dict(launch,cache_key=key,response_received=received)
                    self.db.execute('UPDATE research_jobs SET eligibility_evidence=? WHERE mint=?',
                                    (dumps(evidence),mint))
                if hint:
                    self.db.execute('UPDATE research_hints SET reason=?,checked_at=?,cache_key=? WHERE id=?',
                                    (reason,self.clock(),key,hint['id']))
                    if self.db.execute('SELECT 1 FROM research_hints WHERE mint=? AND checked_at IS NULL',
                                       (mint,)).fetchone():
                        self.stage(mint,'verify',state='queued',reason=reason)
                        return
                self.stage(mint,'publish',reason=reason,state=terminal)
                return
            if hint:
                self.db.execute("UPDATE research_hints SET reason='verified',checked_at=?,cache_key=? WHERE id=?",
                                (self.clock(),key,hint['id']))
            identity = dict(info,mint=mint,signature=signature,verified_at=received,cache_key=key)
            self.db.execute('UPDATE research_jobs SET identity=? WHERE mint=?',(dumps(identity),mint))
            n,d,seed = self.config['sample']
            selected = int(hashlib.sha256((seed+'\0'+mint).encode()).hexdigest(),16)%d < n
            assigned = self.db.execute(
                "SELECT count(*) FROM research_jobs WHERE mint!=? AND identity IS NOT NULL AND state!='unselected'",
                (mint,)).fetchone()[0]
            if not selected or assigned >= self.config['target']:
                reason = 'not_selected_by_fixed_hash' if not selected else 'history_assignment_target_reached'
                self.stage(mint,'publish',state='unselected',reason=reason)
                return
            self.stage(mint,'watermark',due=identity['chain_time']+END_AGE+FINALITY_GRACE)

    async def watermark(self,job):
        mint = job['mint']
        item = json.loads(job['identity'])
        boundary = item['chain_time']+END_AGE
        attempt = job['watermark_attempts']
        proof = None
        try:
            slot,_,slot_key = await self.rpc.call('getSlot',[FINALIZED],unique=f'{mint}:{attempt}')
            timestamp,received,time_key = await self.rpc.call('getBlockTime',[slot])
            proof = dict(slot=slot,block_time=timestamp,received=received,slot_key=slot_key,time_key=time_key)
        except RequestFailed as exc:
            reason = str(exc)
        else:
            reason = 'finality_watermark_before_horizon'
        with atomic(self.db):
            self.db.execute('UPDATE research_jobs SET watermark_attempts=watermark_attempts+1,watermark=? WHERE mint=?',
                            (dumps(proof),mint))
            if proof and proof['block_time'] >= boundary and proof['slot'] >= item['slot']:
                self.db.executemany('INSERT INTO research_scopes(mint,scope) VALUES(?,?)',
                                    ((mint,scope) for scope in SCOPES))
                self.stage(mint,'history')
            elif attempt+1 < WATERMARK_TRIES:
                self.stage(mint,'watermark',reason=reason,due=self.clock()+15)
            else:
                self.stage(mint,'materialize',reason=reason,state='partial')

    def scope_status(self, mint):
        return [dict(row) for row in self.db.execute('''
            SELECT s.*,count(p.page) pages FROM research_scopes s LEFT JOIN research_pages p USING(mint,scope)
            WHERE s.mint=? GROUP BY s.mint,s.scope ORDER BY s.scope
        ''',(mint,))]

    def tx_at(self, key, position):
        raw = self.db.execute('SELECT result FROM cache WHERE key=?',(key,)).fetchone()[0]
        return json.loads(raw)['data'][position]

    async def history(self,job):
        mint = job['mint']
        item = json.loads(job['identity'])
        scope = next((r for r in self.scope_status(mint) if r['state']=='pending'),None)
        if scope is None:
            self.stage(mint,'materialize')
            return
        label = scope['scope']
        address = item[label]
        born = item['chain_time']
        opts = HISTORY | {'filters': {'status':'succeeded','tokenAccounts':'none',
                                       'blockTime': {'gte':born,'lt':born+END_AGE},
                                       'slot':{'gte':item['slot']}}}
        if scope['cursor'] is not None:
            opts['paginationToken'] = scope['cursor']
        self.active_history_mint = mint
        try:
            result,_,key = await self.rpc.call('getTransactionsForAddress',[address,opts])
        except RequestFailed as exc:
            self.finish_scope(mint,label,'request_error',str(exc))
            return
        finally:
            self.active_history_mint = None

        page_cap = getattr(self, 'page_cap', self.config.get('page_cap', PAGE_CAP))
        cursor = result.get('paginationToken')
        if cursor is not None and (not isinstance(cursor,str) or not cursor or not result['data'] or
                cursor == scope['cursor'] or self.db.execute(
                    'SELECT 1 FROM research_pages WHERE mint=? AND scope=? AND next_cursor=?',
                    (mint,label,cursor)).fetchone()):
            state,reason = 'invalid_cursor','empty, repeated or malformed pagination cursor'
        elif cursor is None:
            state,reason = 'terminal',None
        elif scope['pages']+1 >= page_cap:
            state,reason = 'page_cap','history scope exhausted its fixed page cap'
        else:
            state,reason = 'pending',None
        last = (scope['last_slot'],scope['last_index'])
        last_time = scope['last_time']
        within_page = {}
        additions = []
        try:
            for position,tx in enumerate(result['data']):
                signature = sig(tx)
                order = tx['slot'],tx['transactionIndex']
                timestamp = tx['blockTime']
                keys = tx['transaction']['message']['accountKeys']
                if not (valid(signature,64) and success(tx) and type(timestamp) is int and
                        born<=timestamp<born+END_AGE and all(type(part) is int and part>=0 for part in order)
                        and order[0]>=item['slot'] and address in {
                            k.get('pubkey') if isinstance(k,dict) else k for k in keys
                        }):
                    raise ValueError('history row outside requested scope or missing order')
                if signature in within_page:
                    if within_page[signature]!=tx:
                        raise ValueError('conflicting history row within page')
                    continue
                within_page[signature] = tx
                previous = self.db.execute('SELECT cache_key,position FROM research_transactions '
                    'WHERE mint=? AND scope=? AND signature=?',(mint,label,signature)).fetchone()
                if previous:
                    if self.tx_at(*previous)!=tx:
                        raise ValueError('conflicting history row across pages')
                    continue
                if last_time is not None and (order<=last or timestamp<last_time):
                    raise ValueError('history row order regressed')
                last,last_time = order,timestamp
                additions.append((mint,label,signature,position,key))
        except DECODE_ERRORS as exc:
            state,reason = 'invalid_page',str(exc)
            last,last_time = (scope['last_slot'],scope['last_index']),scope['last_time']
            additions.clear()
        with atomic(self.db):
            self.mark_history_attempted(mint)
            self.db.execute('INSERT INTO research_pages VALUES(?,?,?,?,?,?,?)',
                            (mint,label,scope['pages']+1,scope['cursor'],key,len(result['data']),
                             cursor if isinstance(cursor,str) else None))
            self.db.executemany('INSERT INTO research_transactions VALUES(?,?,?,?,?)',additions)
            self.db.execute('UPDATE research_scopes SET state=?,reason=?,cursor=?,last_slot=?,last_index=?,last_time=? '
                            'WHERE mint=? AND scope=?',(state,reason,cursor if state in ('pending','page_cap') else None,
                            *last,last_time,mint,label))

    def continue_history(self, mint=None, *, page_cap=None, additional_credits=0, additional_operations=0):
        """Resume history collection for scopes that reached page_cap.
        
        Progress is durable: uses persisted next_cursor from research_scopes or research_pages.
        Does not duplicate RPC calls or discard already retrieved transactions.
        Strictly complies with budget limits.
        """
        if self.readonly:
            raise ValueError('Read-only pipeline cannot continue history')
        if page_cap is not None:
            if type(page_cap) is not int or page_cap < 1:
                raise ValueError('Invalid pipeline page_cap')
            self.config['page_cap'] = page_cap
            self.page_cap = page_cap
            setting(self.db, 'research_config', dumps(self.config))
        effective_cap = getattr(self, 'page_cap', self.config.get('page_cap', PAGE_CAP))

        if additional_credits > 0 or additional_operations > 0:
            if type(additional_credits) is not int or additional_credits < 0:
                raise ValueError('Invalid additional_credits')
            if type(additional_operations) is not int or additional_operations < 0:
                raise ValueError('Invalid additional_operations')
            self.config['credits'] += additional_credits
            self.config['operations'] += additional_operations
            setting(self.db, 'research_config', dumps(self.config))
            if setting(self.db, 'halt') == 'budget_exhausted':
                setting(self.db, 'halt', '')

        with atomic(self.db):
            query = """
                SELECT s.mint, s.scope, s.cursor, count(p.page) pages
                FROM research_scopes s
                LEFT JOIN research_pages p ON p.mint=s.mint AND p.scope=s.scope
                WHERE s.state='page_cap'
            """
            params = []
            if mint is not None:
                query += " AND s.mint=?"
                params.append(mint)
            query += " GROUP BY s.mint, s.scope"

            capped_scopes = self.db.execute(query, params).fetchall()
            affected_mints = set()

            for row in capped_scopes:
                m, sc, sc_cursor, pages = row['mint'], row['scope'], row['cursor'], row['pages']
                if pages >= effective_cap:
                    continue
                resume_cursor = sc_cursor
                if resume_cursor is None:
                    last_page = self.db.execute(
                        "SELECT next_cursor FROM research_pages WHERE mint=? AND scope=? ORDER BY page DESC LIMIT 1",
                        (m, sc)).fetchone()
                    resume_cursor = last_page['next_cursor'] if last_page else None

                if resume_cursor is None:
                    self.db.execute(
                        "UPDATE research_scopes SET state='terminal', reason=NULL, cursor=NULL WHERE mint=? AND scope=?",
                        (m, sc))
                else:
                    self.db.execute(
                        "UPDATE research_scopes SET state='pending', reason=NULL, cursor=? WHERE mint=? AND scope=?",
                        (resume_cursor, m, sc))
                    affected_mints.add(m)

            for m in affected_mints:
                self.db.execute(
                    "UPDATE research_jobs SET stage='history', state='running', reason=NULL, due=0 WHERE mint=?",
                    (m,))

            check_mints = [mint] if mint is not None else [r['mint'] for r in self.db.execute(
                "SELECT DISTINCT mint FROM research_jobs WHERE state='partial'").fetchall()]
            for m in check_mints:
                if m in affected_mints:
                    continue
                sc_states = [r['state'] for r in self.db.execute(
                    "SELECT state FROM research_scopes WHERE mint=?", (m,)).fetchall()]
                if sc_states and all(st == 'terminal' for st in sc_states):
                    self.db.execute(
                        "UPDATE research_jobs SET stage='materialize', state='running', reason=NULL, due=0 WHERE mint=?",
                        (m,))

        return len(affected_mints)

    def mark_history_attempted(self,mint):
        self.db.execute('UPDATE research_jobs SET history_attempted=1 WHERE mint=?',(mint,))

    def finish_scope(self,mint,label,state,reason):
        self.db.execute('UPDATE research_scopes SET state=?,reason=? WHERE mint=? AND scope=?',
                        (state,reason,mint,label))

    def materialize(self, job):
        from .research_materialize import materialize
        mint = job['mint']
        result = materialize(self,job)
        coverage = result['coverage']
        complete = coverage['behavior_complete'] and coverage['outcomes_complete']
        with atomic(self.db):
            self.db.execute('UPDATE research_jobs SET result=? WHERE mint=?',(dumps(result),mint))
            self.stage(mint,'publish',reason=coverage['reason'],
                       state='completed' if complete else 'partial')

    def publish(self,job):
        mint = job['mint']
        result = json_or_none(job['result'])
        cohort = self.config['cohort']
        source = str(self.path)
        with closing(knowledge.connect(self.index_path)) as db, db:
            if self.config.get('index_storage_bytes') is not None:
                knowledge.limit_storage(db,self.config['index_storage_bytes'])
            knowledge.insert(db,cohort,mint,'discovery',dict(mint=mint,received=job['received'],
                source=json_or_none(job['source'])),source,version=VERSION)
            knowledge.insert(db,cohort,mint,'launch_status',dict(state=job['state'],reason=job['reason'],
                checked=bool(job['checked']),history_attempted=bool(job['history_attempted']),
                eligibility_evidence=json_or_none(job['eligibility_evidence'])),source,version=VERSION)
            if job['identity']:
                knowledge.insert(db,cohort,mint,'identity',json.loads(job['identity']),source,version=VERSION)
            if result:
                knowledge.insert(db,cohort,mint,'coverage',result['coverage'],source,version=VERSION)
                for row in result['features']:
                    knowledge.insert(db,cohort,mint,'features',row,source,age=row['age'],
                                     mode='retrospective',version=VERSION)
                for row in result['outcomes']:
                    knowledge.insert(db,cohort,mint,'outcome',row,source,age=row['age'],
                                     horizon=row['horizon'],mode='marginal_curve',version=VERSION)
                for row in result['events']:
                    knowledge.insert(db,cohort,mint,'event',row,source,mode='retrospective',version=VERSION)
        self.stage(mint,'done',reason=job['reason'],state=job['state'])
