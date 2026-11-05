"""Free creation feed; independently bounded finalized history workers."""
import asyncio, fcntl, json, os, signal, time
from contextlib import suppress
from websockets.asyncio.client import connect as websocket
from websockets.exceptions import WebSocketException
from .decode import creation, sig, valid
from .rpc import RPC, Halt, RequestFailed, read_key
from .store import STATE, atomic, connect, dumps, overview, setting

FEED='wss://pumpportal.fun/api/data'
WINDOW=600
CHECKPOINT=60
INDEX_GRACE=45
MAX_PAGES=12

def count(db,cohort):
    return db.execute('SELECT count(*) FROM tokens WHERE cohort=?',(cohort,)).fetchone()[0]

def receive(db,run,cohort,raw,now):
    # Commit provider input before interpreting it.
    fid=db.execute('INSERT INTO feed(run,received,payload) VALUES(?,?,?)',(run,now,raw)).lastrowid
    return interpret(db,cohort,fid,raw,now)

def interpret(db,cohort,fid,raw,now):
    try: p=json.loads(raw)
    except ValueError: return
    if not isinstance(p,dict) or p.get('txType')!='create' or not valid(p.get('mint'),32):
        return
    if p.get('pool')!='pump' or p.get('is_mayhem_mode') is not False:
        reason='unsupported_feed_variant'
    elif not valid(p.get('signature'),64) or not valid(p.get('bondingCurveKey'),32):
        reason='missing_creation_evidence'
    else:
        reason='candidate'
    db.execute('INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?,?,?)',
        (p['mint'],cohort,fid,now,str(p.get('name',''))[:200],str(p.get('signature',''))[:100],
         str(p.get('bondingCurveKey',''))[:60],reason))

def record_tx(db,mint,scope,tx,received):
    s=sig(tx)
    if not valid(s,64): raise ValueError('Malformed signature')
    meta=tx.get('meta')
    failed=int(meta['err'] is not None) if isinstance(meta,dict) and 'err' in meta else None
    db.execute('''INSERT INTO txs VALUES(?,?,?,?,?,?,?) ON CONFLICT(signature) DO UPDATE SET
        tx_index=coalesce(txs.tx_index,excluded.tx_index), received=min(txs.received,excluded.received)
        ''',(s,tx.get('slot'),tx.get('transactionIndex'),tx.get('blockTime'),received,failed,dumps(tx)))
    db.execute('INSERT OR IGNORE INTO token_txs VALUES(?,?,?,?)',(mint,s,scope,received))

async def page_scope(db,rpc,mint,scope,address,start,end,min_slot,status='succeeded'):
    """Fetch fixed bounds and use a terminal response, not cursor presence, as evidence."""
    cursor=None
    visited=set()
    prev_order=None
    total=0
    seen=set()
    for n in range(1 if scope=='curve:first60' else MAX_PAGES):
        signatures=status=='failed'
        options={'transactionDetails':'signatures' if signatures else 'full','sortOrder':'asc',
          'limit':1000 if signatures else 100,'commitment':'finalized',
          'filters':{'blockTime':{'gte':start,'lt':end},'slot':{'gte':min_slot},'status':status,'tokenAccounts':'none'}}
        if not signatures: options.update(encoding='jsonParsed',maxSupportedTransactionVersion=1)
        if cursor: options['paginationToken']=cursor
        result,received,key=await rpc.call('getTransactionsForAddress',[address,options])
        rows=result['data']
        if signatures:
            rows=[{'transaction':{'signatures':[x.get('signature')]},'slot':x.get('slot'),'transactionIndex':x.get('transactionIndex'),
                   'blockTime':x.get('blockTime'),'meta':{'err':x.get('err')},'evidence':'failed_signature_only'}
                   if isinstance(x,dict) else {} for x in rows]
        nxt=result.get('paginationToken')
        with atomic(db):
            db.execute('INSERT OR IGNORE INTO history VALUES(?,?,?,?,?,?,?)',(mint,scope,n,key,cursor,len(rows),nxt if isinstance(nxt,str) else None))
            for tx in rows:
                try: record_tx(db,mint,scope,tx,received)
                except (KeyError,TypeError,IndexError,ValueError): continue
        if not rows: return ('terminal_empty',total)
        total+=len(rows)
        for tx in rows:
            try:
                s=sig(tx)
                order=(tx['slot'],tx['transactionIndex'])
                if (not valid(s,64) or not all(type(x) is int for x in order) or order[0]<min_slot
                    or not start<=tx['blockTime']<end or not isinstance(tx.get('meta'),dict)
                    or 'err' not in tx['meta'] or (tx['meta']['err'] is not None)!=(status=='failed')):
                    return ('invalid_bounds_or_metadata',total)
                if s in seen:
                    continue
                if prev_order and order<=prev_order:
                    return ('ordering_violation',total)
                seen.add(s)
                prev_order=order
            except (KeyError,IndexError,TypeError):
                return ('invalid_history_row',total)
        if nxt is None or nxt=='': return ('terminal_cursor',total)
        if not isinstance(nxt,str) or nxt in visited:
            return ('cursor_cycle_or_invalid',total)
        visited.add(nxt)
        cursor=nxt
    return ('provisional_first_page' if scope=='curve:first60' else 'page_cap',total)

async def wait_until(deadline):
    await asyncio.sleep(max(0,deadline-time.time()))

async def observe(db,rpc,t):
    from .process import derive
    mint,start,slot=t['mint'],t['chain_time'],t['slot']
    progress=json.loads(t['progress'] or '{}')
    scopes=[('curve:first60',t['curve'],start,start+CHECKPOINT,'succeeded'),
            ('curve:window',t['curve'],start,start+WINDOW,'succeeded'),
            ('mint:window',mint,start,start+WINDOW,'succeeded'),
            ('failed:curve',t['curve'],start,start+WINDOW,'failed')]
    for name,address,left,right,status in scopes:
        if name in progress:
            derive(db,mint,finish=False)
            continue
        await wait_until(right+INDEX_GRACE)
        try:
            progress[name]=await page_scope(db,rpc,mint,name,address,left,right,slot,status)
        except RequestFailed as e:
            progress[name]=[str(e),0]
        db.execute("UPDATE tokens SET progress=?,coverage='partial',reason=? WHERE mint=?",
            (dumps(progress),'Window still being collected or validated',mint))
        derive(db,mint,finish=False)
    # Follow the verified migration account for evidence; AMM execution remains unsupported.
    for row in db.execute("SELECT detail FROM events WHERE mint=? AND kind IN ('migration','migration_instruction')",(mint,)).fetchall():
        pool=json.loads(row[0]).get('pool')
        if not valid(pool,32) or 'pool:'+pool in progress: continue
        if sum(k.startswith('pool:') for k in progress)>=2: break
        try:
            progress['pool:'+pool]=await page_scope(db,rpc,mint,'pool:'+pool,pool,start,start+WINDOW,slot)
        except RequestFailed as e:
            progress['pool:'+pool]=[str(e),0]
        db.execute('UPDATE tokens SET progress=? WHERE mint=?',(dumps(progress),mint))
    derive(db,mint,finish=True)

async def discover(db,run,cohort,done):
    delay=1
    gap=db.execute("INSERT INTO gaps(run,started,reason) VALUES(?,?,?)",(run,time.time(),'Connecting to discovery feed')).lastrowid
    last=None
    try:
        while not done.is_set():
            try:
                async with websocket(FEED,open_timeout=8,close_timeout=2,ping_interval=15,ping_timeout=10,max_size=512_000) as ws:
                    await ws.send(dumps({'method':'subscribeNewToken'}))
                    acknowledged=False
                    while not done.is_set():
                        try: raw=await asyncio.wait_for(ws.recv(),timeout=1 if acknowledged else 8)
                        except TimeoutError:
                            if acknowledged: continue
                            raise
                        if isinstance(raw,bytes): raw=raw.decode(errors='replace')
                        last=time.time()
                        receive(db,run,cohort,raw,last)
                        if not acknowledged:
                            try: payload=json.loads(raw)
                            except ValueError: continue
                            if isinstance(payload,dict) and (payload.get('txType')=='create' or
                              'successfully subscribed' in str(payload.get('message','')).lower()):
                                acknowledged=True
                                db.execute('UPDATE gaps SET ended=? WHERE id=?',(last,gap))
                                gap=None
                                delay=1
                if done.is_set(): break
            except (OSError,TimeoutError,WebSocketException):
                if gap is None:
                    gap=db.execute("INSERT INTO gaps(run,started,reason) VALUES(?,?,?)",
                         (run,last or time.time(),'Disconnect; launches during gap are unobserved')).lastrowid
                with suppress(TimeoutError):
                    await asyncio.wait_for(done.wait(),timeout=delay)
                delay=min(delay*2,30)
    finally:
        if gap is not None:
            db.execute('UPDATE gaps SET ended=? WHERE id=?',(time.time(),gap))

async def verify_candidate(db,rpc,row):
    mint=row['mint']
    try:
        tx,received,_=await rpc.call('getTransaction',[row['signature'],{
            'encoding':'jsonParsed','commitment':'finalized','maxSupportedTransactionVersion':1}])
        if sig(tx)!=row['signature']: raise ValueError('Creation signature mismatch')
        with atomic(db):
            record_tx(db,mint,'creation',tx,received)
        info=creation(tx,mint,row['curve_hint'])
    except RequestFailed as e:
        decision='creation_unavailable: '+str(e)
    except (ValueError,KeyError,TypeError,IndexError) as e:
        decision='unsupported_or_unverified: '+(str(e) if type(e) is ValueError else type(e).__name__)
    else:
        cols=','.join(info)
        placeholders=','.join('?' for _ in info)
        with atomic(db):
            db.execute(f'''INSERT INTO tokens(mint,cohort,signature,created_received,{cols})
                        VALUES(?,?,?,?,{placeholders})''',(mint,row['cohort'],row['signature'],received,*info.values()))
            db.execute("UPDATE discoveries SET decision='admitted' WHERE mint=?",(mint,))
        return
    db.execute('UPDATE discoveries SET decision=? WHERE mint=?',(decision,mint))

async def manage(db,rpc,run,cohort,target,deadline,stop):
    done=asyncio.Event()
    feed=None
    workers={}
    admission=None
    try:
        while not stop.is_set() and time.time()<deadline:
            db.execute('UPDATE runs SET heartbeat=? WHERE id=?',(time.time(),run))
            if setting(db,'stop_run')==str(run):
                stop.set()
                break
            for m,task in list(workers.items()):
                if task.done():
                    await task
                    del workers[m]
            if admission and admission.done():
                await admission
                admission=None
            if feed and feed.done():
                await feed
            n=count(db,cohort)
            if n<target:
                if feed is None:
                    feed=asyncio.create_task(discover(db,run,cohort,done))
                if admission is None:
                    row=db.execute("""SELECT * FROM discoveries WHERE cohort=? AND decision='candidate'
                                    AND received<=? ORDER BY feed LIMIT 1""",(cohort,time.time()-32)).fetchone()
                    if row:
                        admission=asyncio.create_task(verify_candidate(db,rpc,row))
            else:
                done.set()
                db.execute("UPDATE discoveries SET decision='cohort_full' WHERE cohort=? AND decision='candidate'",(cohort,))
            for row in db.execute("SELECT * FROM tokens WHERE cohort=? AND state='pending' ORDER BY chain_time",(cohort,)).fetchall():
                if row['mint'] not in workers:
                    workers[row['mint']]=asyncio.create_task(observe(db,rpc,row))
            if n>=target and not workers:
                return 'stopped','cohort_finished'
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(),timeout=.5)
        return 'paused',('operator_stop' if stop.is_set() else 'session_deadline')
    finally:
        done.set()
        tasks=list(workers.values())+[t for t in (feed,admission) if t]
        for t in tasks:
            if not t.done(): t.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)

def run_collector(cohort,seconds,report_path=None):
    STATE.mkdir(parents=True,exist_ok=True)
    with (STATE/'collector.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('A collector already holds the workspace lock')
        db=connect()
        target={'smoke':5,'pilot':100}[cohort]
        if cohort=='pilot' and not db.execute(
            "SELECT count(*)=5 AND sum(coverage='complete')>=4 AND sum(state='finished')=5 FROM tokens WHERE cohort='smoke'"
        ).fetchone()[0]:
            raise SystemExit('Pilot requires five finished smoke windows and at least four complete curve windows')
        now=time.time()
        with atomic(db):
            db.execute('INSERT OR IGNORE INTO cohorts VALUES(?,?,?)',(cohort,target,now))
            # Recover a crash between durable feed capture and indexing.
            for row in db.execute("""SELECT f.* FROM feed f JOIN runs r ON r.id=f.run
                WHERE r.cohort=? AND NOT EXISTS(SELECT 1 FROM discoveries d WHERE d.feed=f.id)""",(cohort,)).fetchall():
                interpret(db,cohort,row['id'],row['payload'],row['received'])
            previous=db.execute('SELECT * FROM runs WHERE cohort=? ORDER BY id DESC LIMIT 1',(cohort,)).fetchone()
            db.execute("UPDATE runs SET ended=heartbeat,state='paused',reason='unclean_restart' WHERE ended IS NULL")
            run=db.execute("INSERT INTO runs(cohort,started,heartbeat,state) VALUES(?,?,?,'running')",(cohort,now,now)).lastrowid
            if previous and count(db,cohort)<target:
                db.execute('INSERT INTO gaps(run,started,ended,reason) VALUES(?,?,?,?)',
                    (run,previous['ended'] or previous['heartbeat'],now,'Collector offline between sessions'))
        async def main():
            stop=asyncio.Event()
            loop=asyncio.get_running_loop()
            for s in (signal.SIGINT,signal.SIGTERM):
                loop.add_signal_handler(s,stop.set)
            return await manage(db,RPC(db,read_key()),run,cohort,target,now+seconds,stop)
        unexpected=False
        try:
            halted=setting(db,'halt')
            if halted: raise Halt(halted)
            state,reason=asyncio.run(main())
        except Halt as e:
            reason=str(e)
            state='budget-exhausted' if 'exhausted' in reason else 'paused'
        except Exception as e:
            import traceback
            location=traceback.extract_tb(e.__traceback__)[-1]
            state,reason='paused',f'collector_error: {type(e).__name__} at {os.path.basename(location.filename)}:{location.lineno}'
            unexpected=True
        db.execute('UPDATE runs SET ended=?,state=?,reason=? WHERE id=?',(time.time(),state,reason,run))
        if report_path:
            from .audit import report,write_report
            write_report(report_path,report(db,cohort))
        print(json.dumps(overview(db),indent=2))
        if unexpected:
            raise SystemExit(reason) from None
