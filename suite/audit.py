"""Reproducible coverage and independent SPL-instruction spot checks for captured tokens."""
import argparse,collections,json,os,statistics,tempfile,time
from .decode import VERSION,TOKEN,TOKEN22,ZERO,instructions,launch_info
from .reference import opening
from .store import connect,overview

def sample_checks(db,mint,curve_ata):
    checks=[]
    for kind in ('buy','sell'):
        row=db.execute('''SELECT e.signature,e.identity,e.detail,x.payload,x.slot,x.tx_index
            FROM events e JOIN txs x USING(signature) WHERE e.mint=? AND e.version=? AND e.kind=?
            ORDER BY x.slot,x.tx_index,e.ordinal LIMIT 1''',(mint,VERSION,kind)).fetchone()
        if not row: continue
        d=json.loads(row['detail'])
        tx=json.loads(row['payload'])
        parent=d['parent']
        matching=[]
        quote=[]
        invocation_depth=None
        for identity,ix in instructions(tx):
            depth=1 if '.' not in identity else ix.get('stackHeight')
            if identity==parent:
                invocation_depth=depth
                continue
            if invocation_depth is None: continue
            if depth is None or depth<=invocation_depth: break
            p=ix.get('parsed')
            if not isinstance(p,dict): continue
            v=p.get('info',{})
            if ix['programId'] in (TOKEN,TOKEN22) and p.get('type')=='transferChecked' and v.get('mint')==mint:
                direction=v.get('source') if kind=='buy' else v.get('destination')
                if direction==curve_ata and v.get('tokenAmount',{}).get('amount')==d['token_raw']:
                    matching.append(identity)
            if ix['programId']==ZERO and p.get('type')=='transfer' and kind=='buy' and v.get('source')==d['address'] and v.get('destination')==d['curve']:
                quote.append(int(v['lamports']))
        expected=d['quote_with_protocol_fees_lamports'] if d['instruction'].endswith('_v3') else d['curve_lamports']
        checks.append(dict(kind=kind,signature=row['signature'],identity=row['identity'],slot=row['slot'],tx_index=row['tx_index'],
            token_raw=d['token_raw'],curve_lamports=d['curve_lamports'],
            agreeing_spl_transfer=matching,
            native_comparison_basis=('fee-inclusive quote' if d['instruction'].endswith('_v3') else 'curve-side quote'),
            agreeing_native_curve_transfer=(int(expected) in quote) if quote else None))
    return checks

def report(db,cohort):
    started=time.time()
    data=overview(db)
    p=[]
    for r in db.execute('''SELECT t.*,d.name,d.received feed_received FROM tokens t JOIN discoveries d USING(mint)
         WHERE t.cohort=? ORDER BY d.received''',(cohort,)):
        events=db.execute('SELECT e.kind,e.received-x.chain_time AS lag FROM events e JOIN txs x USING(signature) WHERE e.mint=? AND e.version=?',
                            (r['mint'],VERSION)).fetchall()
        kinds={}
        for k,_ in events:
            kinds[k]=kinds.get(k,0)+1
        lags=[x[1] for x in events if x[0] in ('buy','sell')]
        p.append(dict(mint=r['mint'],name=r['name'],curve=r['curve'],creation_signature=r['signature'],creation_slot=r['slot'],
          chain_time=r['chain_time'],creation_tx_index=r['tx_index'],feed_lag_s=round(r['feed_received']-r['chain_time'],3),
          finalized_creation_lag_s=round(r['created_received']-r['chain_time'],3),
          observed_trade_median_receipt_lag_s=round(statistics.median(lags),3) if lags else None,
          state=r['state'],coverage=r['coverage'],reason=r['reason'],scopes=json.loads(r['progress'] or '{}'),event_counts=kinds,
          checks=sample_checks(db,r['mint'],r['curve_ata'])))
    excluded=collections.Counter()
    for row in db.execute('''SELECT d.mint,d.decision,x.payload FROM discoveries d LEFT JOIN txs x USING(signature)
       WHERE d.cohort=? AND d.decision NOT IN ('admitted','cohort_full','candidate')''',(cohort,)):
        info=launch_info(json.loads(row['payload']),row['mint']) if row['payload'] else None
        if info:
            tags=[k for k in ('mayhem','cashback','holder_reward') if info[k] is True]
            if info['quote_asset']=='SPL': tags.append('non-SOL quote')
            excluded[' / '.join(tags) or 'other verified creation mismatch']+=1
        else:
            excluded[row['decision']]+=1
    return dict(as_of=started,cohort=cohort,overview=data,tokens=p,excluded_variant_breakdown=dict(excluded),pump10_reference=opening())

def write_report(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    name=None
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,prefix='.'+path.name+'.',delete=False) as f:
            name=f.name
            json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
            f.write('\n')
        os.replace(name,path)
        name=None
    finally:
        if name is not None:
            os.unlink(name)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cohort',choices=('smoke','pilot'))
    args=p.parse_args()
    print(json.dumps(report(connect(),args.cohort),indent=2))
