"""Timestamped local evidence and deliberately unavailable paper returns."""
import math,time
from urllib.parse import urlsplit
from .decode import valid
from .replay import replay
from .store import dumps

CONTEXT_TYPES={'x_post','exact_contract_mention','website_claim','website_contract_match','narrative','discovery_feed'}
CONFIDENCE={'unverified','low','medium','high'}

def timestamp(value):
    if value is None: return None
    v=float(value)
    if not math.isfinite(v) or not 0<=v<=time.time()+60: raise ValueError('Expected valid UTC epoch seconds')
    return v

def source_url(s):
    u=urlsplit(s)
    if u.scheme not in ('https','http') or not u.hostname or u.username or u.password or len(s)>4000:
        raise ValueError('Expected public source URL')
    return s

def add_context(db,mint,kind,url,published,precision,claim,confidence):
    if not valid(mint,32) or kind not in CONTEXT_TYPES or confidence not in CONFIDENCE or precision not in ('second','minute','day','unknown'):
        raise ValueError('Invalid contract, evidence type, precision or confidence')
    if (published is None)!=(precision=='unknown'):
        raise ValueError('Supply publication time and its precision together')
    if not claim or len(claim)>8000: raise ValueError('Expected evidence note')
    if kind=='exact_contract_mention' and mint not in claim:
        raise ValueError('Exact-contract claim must contain the mint')
    return db.execute('INSERT INTO context(mint,kind,url,published,received,precision,claim,confidence) VALUES(?,?,?,?,?,?,?,?)',
        (mint,kind,source_url(url),timestamp(published),time.time(),precision,claim,confidence)).lastrowid

def add_label(db,address,label,source,confidence,published):
    if not valid(address,32) or not label or len(label)>150 or confidence not in CONFIDENCE:
        raise ValueError('Invalid wallet label')
    return db.execute('INSERT INTO wallet_labels(address,label,source,confidence,received,published) VALUES(?,?,?,?,?,?)',
        (address,label,source_url(source),confidence,time.time(),timestamp(published))).lastrowid

def add_paper(db,mint,age,width,position,entry,exit_delay,fees,source,rule,strategy):
    t=db.execute('SELECT * FROM tokens WHERE mint=?',(mint,)).fetchone()
    if not t: raise ValueError('Unknown cohort mint')
    decision=timestamp(t['chain_time']+age)
    if decision>time.time(): raise ValueError('Decision must have occurred')
    if not (str(position).isdigit() and 0<int(position)<=2**64-1 and all(math.isfinite(v) and v>=0 for v in (entry,exit_delay))
        and fees and source and rule and strategy):
        raise ValueError('Expected positive raw lamports, nonnegative delays and explicit assumptions')
    features=replay(db,t,'availability',age,width)
    features.pop('timeline')
    return db.execute('''INSERT INTO paper(mint,decision,features,position_lamports,entry_delay,exit_delay,fee_assumptions,
      price_source,exit_rule,strategy_version,recorded) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
      (mint,decision,dumps(features),str(position),entry,exit_delay,fees,source,rule,strategy,time.time())).lastrowid
