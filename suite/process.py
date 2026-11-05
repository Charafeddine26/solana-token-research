"""Materialize deterministic event records from durable transaction evidence."""
import json, time
from .decode import VERSION, decode
from .store import atomic, dumps

TERMINAL={'terminal_cursor','terminal_empty'}

def derive(db,mint,finish):
    t=db.execute('SELECT * FROM tokens WHERE mint=?',(mint,)).fetchone()
    txs=db.execute('''SELECT x.*,min(j.received) scoped_received FROM txs x JOIN token_txs j USING(signature)
             WHERE j.mint=? AND x.chain_time>=? AND x.chain_time<? AND x.slot>=?
             GROUP BY x.signature ORDER BY x.slot,x.tx_index,x.signature''',
             (mint,t['chain_time'],t['chain_time']+600,t['slot'])).fetchall()
    known=db.execute('SELECT DISTINCT signature FROM events WHERE mint=? AND version=?',(mint,VERSION)).fetchall()
    known={r[0] for r in known}
    with atomic(db):
        for x in txs:
            if x['signature'] in known: continue
            if x['slot']==t['slot'] and t['tx_index'] is not None and x['tx_index'] is not None and x['tx_index']<t['tx_index']: continue
            try:
                rows=decode(json.loads(x['payload']),t)
            except (ValueError,KeyError,IndexError,TypeError):
                rows=[('tx',0,'unresolved',{'reason':'Malformed or unsupported transaction encoding'})]
            if not rows:
                rows=[('tx',0,'other',{'reason':'No decoded activity for this mint; raw evidence preserved'})]
            db.executemany('INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?,?)',
               [(mint,x['signature'],ix,n,kind,x['scoped_received'],VERSION,dumps(v)) for ix,n,kind,v in rows])
    if not finish:
        return
    p=json.loads(t['progress'] or '{}')
    bad=[]
    for k in ('curve:window','mint:window','failed:curve'):
        if k not in p or p[k][0] not in TERMINAL: bad.append(k+': '+(p[k][0] if k in p else 'missing'))
    if not db.execute("SELECT 1 FROM token_txs WHERE mint=? AND signature=? AND scope='curve:window'",(mint,t['signature'])).fetchone():
        bad.append('Creation anchor absent from curve query')
    if not db.execute("SELECT 1 FROM token_txs WHERE mint=? AND signature=? AND scope='mint:window'",(mint,t['signature'])).fetchone():
        bad.append('Creation anchor absent from mint query')
    if db.execute('''SELECT 1 FROM events e WHERE e.mint=? AND e.version=? AND e.kind IN ('buy','sell')
         AND NOT EXISTS(SELECT 1 FROM token_txs j WHERE j.mint=e.mint AND j.signature=e.signature AND j.scope='curve:window') LIMIT 1''',
         (mint,VERSION)).fetchone():
        bad.append('Other evidence found curve trades missing from final curve query')
    if db.execute('''SELECT 1 FROM token_txs j JOIN txs x USING(signature)
         WHERE j.mint=? AND j.scope='curve:window' AND x.chain_time IS NULL LIMIT 1''',(mint,)).fetchone():
        bad.append('Curve contains a transaction without block time')
    if db.execute('''SELECT 1 FROM events WHERE mint=? AND version=? AND kind IN
          ('unresolved','curve_complete','migration','migration_instruction','unsupported_pool_fill') LIMIT 1''',(mint,VERSION)).fetchone():
        bad.append('Unresolved instructions or transition inside the window')
    state='partial' if bad else 'complete'
    why='; '.join(bad) if bad else 'Provider-terminal SOL curve scope; all observed curve trade invocations reconciled. Other venues and holder coverage unverified.'
    db.execute("UPDATE tokens SET state='finished',coverage=?,reason=?,verified_at=?,tx_index=coalesce(tx_index,            (SELECT tx_index FROM txs WHERE signature=tokens.signature)) WHERE mint=?",(state,why,time.time(),mint))
