"""Point-in-time recomputation; event and availability clocks are independent."""
import collections, json, time
from decimal import Decimal, localcontext
from .decode import VERSION, movements

WINDOWS=(15,30,60)

def events(db,t,left,right,cutoff):
    rows=db.execute('''SELECT * FROM (SELECT e.signature,e.identity,e.ordinal,e.kind,e.received,e.version,e.detail,
          x.chain_time,x.slot,
          CASE WHEN json_type(x.payload,'$.transactionIndex')='integer' OR EXISTS (
            SELECT 1 FROM token_txs ord WHERE ord.signature=x.signature AND ord.scope!='creation' AND ord.received<=?
          ) THEN x.tx_index ELSE NULL END AS tx_index
          FROM events e JOIN txs x USING(signature)
          WHERE e.mint=? AND e.version=? AND x.chain_time>=? AND x.chain_time<? AND e.received<=?)
          ORDER BY slot,tx_index IS NULL,tx_index,ordinal,signature,identity''',
          (cutoff,t['mint'],VERSION,left,right,cutoff)).fetchall()
    return [dict(r)|{'detail':json.loads(r['detail'])} for r in rows
            if r['slot']!=t['slot'] or t['tx_index'] is None or r['tx_index'] is None or r['tx_index']>=t['tx_index']]

def trade_stats(trades,side,seen,previous):
    rows=[r for r in trades if r['kind']==side]
    addresses=collections.Counter(r['detail']['address'] for r in rows)
    lamports=sum(int(r['detail']['curve_lamports']) for r in rows)
    return dict(events=len(rows),transactions=len({r['signature'] for r in rows}),addresses=len(addresses),
                new_addresses=len(addresses.keys()-seen),returning_addresses=len(addresses.keys()&seen),
                addresses_with_multiple_events=sum(x>1 for x in addresses.values()),
                curve_lamports=str(lamports),curve_lamports_change_from_prior=str(lamports-int(previous['curve_lamports'])) if previous else None,
                event_count_change_from_prior=len(rows)-previous['events'] if previous else None,
                token_raw=str(sum(int(r['detail']['token_raw']) for r in rows))),set(addresses)

def ratio(n,d):
    if not d: return None
    with localcontext() as ctx:
        ctx.prec=24
        return str(Decimal(n)/Decimal(d))

def replay(db,t,mode='event',age=600,width=30,available=None):
    if mode not in ('event','availability') or width not in WINDOWS or not 0<=age<=600:
        raise ValueError('Invalid replay range or mode')
    started=t['chain_time']
    now=time.time()
    # Default to the same decision instant on both clocks; a user can inspect later ingestion separately.
    cutoff=now if mode=='event' else min(now,started+age if available is None else available)
    verified=(t['coverage']=='complete' and t['verified_at'] is not None and t['verified_at']<=cutoff)
    base=dict(mode=mode,as_of_age_seconds=age,available_cutoff=cutoff,calculated_at=now,
              trade_units='curve-side lamports before protocol and creator fees; raw token units',
              balance_scope='Latest snapshots of observed accounts. May be stale, incomplete, or include unlabelled escrows. No full holder count.',
              evidence_scope='Pump SOL curve, plus mint and detected migration pool references. No exhaustive holder or other venue coverage.',
              coverage_as_of=('complete_curve' if verified else 'unverified_or_partial'),
              frames=[],timeline=[])
    if cutoff<t['created_received']:
        return base|{'coverage_as_of':'creation_not_received'}
    timeline=events(db,t,started,started+age,cutoff)
    base['timeline']=timeline
    txs=db.execute('''SELECT x.*,min(j.received) scoped_received FROM txs x JOIN token_txs j USING(signature)
        WHERE j.mint=? AND x.chain_time>=? AND x.chain_time<? AND j.received<=?
        GROUP BY x.signature ORDER BY x.chain_time,x.slot,x.tx_index''',(t['mint'],started,started+age,cutoff)).fetchall()
    by_frame=collections.defaultdict(list)
    for r in timeline:
        by_frame[(r['chain_time']-started)//width].append(r)
    snapshots=collections.defaultdict(list)
    for tx in txs:
        if tx['failed']!=0: continue
        if tx['slot']==t['slot'] and t['tx_index'] is not None and tx['tx_index'] is not None and tx['tx_index']<t['tx_index']: continue
        try: snaps=list(movements(json.loads(tx['payload']),t['mint']))
        except (KeyError,TypeError,IndexError): continue
        snapshots[(tx['chain_time']-started)//width].extend(snaps)
    owners={}
    seen_buy,seen_sell,early=set(),set(),set()
    last=None
    prev={}
    previous_positive=None
    last_trade=None
    pool_owners=set()
    for n,left in enumerate(range(0,age,width)):
        right=min(age,left+width)
        rows=by_frame[n]
        current_quality='complete_curve' if verified and right-left==width else ('partial_duration' if right-left<width else 'observed_only')
        trades=[r for r in rows if r['kind'] in ('buy','sell')]
        comparison=last if right-left==width else None
        buy,new_buy=trade_stats(trades,'buy',seen_buy,comparison and comparison['buy'])
        sell,new_sell=trade_stats(trades,'sell',seen_sell,comparison and comparison['sell'])
        seen_buy.update(new_buy)
        seen_sell.update(new_sell)
        early.update(r['detail']['address'] for r in trades if r['kind']=='buy' and r['chain_time']<started+60)
        pool_owners.update(r['detail']['pool'] for r in rows if r['kind'] in ('migration','migration_instruction') and r['detail'].get('pool'))
        for snap in snapshots[n]:
            owners[snap['account']]=snap['post']
        known=collections.Counter()
        for account,s in owners.items():
            if s and s['owner'] and s['decimals']==t['decimals'] and account!=t['curve_ata'] and s['owner']!=t['curve'] and s['owner'] not in pool_owners:
                known[s['owner']]+=int(s['amount'])
        positive={a for a,v in known.items() if v>0}
        total=sum(known.values())
        creator=t['creator']
        before=prev.get(creator) if creator in prev else None
        after=known.get(creator) if creator in known else None
        quote=trades[-1]['detail'] if trades else {}
        spot=(ratio(int(quote['virtual_sol_lamports'])*10**t['decimals'],int(quote['virtual_token_raw'])*10**9)
              if quote.get('virtual_sol_lamports') and quote.get('virtual_token_raw') else None)
        change=None
        if spot is not None and last_trade is not None:
            q,v=int(quote['virtual_sol_lamports']),int(quote['virtual_token_raw'])
            q0,v0=int(last_trade['virtual_sol_lamports']),int(last_trade['virtual_token_raw'])
            change=ratio(10_000*(q*v0-q0*v),q0*v) if q0 else None
        if spot is not None:
            last_trade=quote
        same_early=early & known.keys() & prev.keys()
        address_stats={'positive_observed_addresses':len(positive) if known else None,
            'new_positive_observed_addresses':len(positive-previous_positive) if previous_positive is not None else None,
            'no_longer_positive_observed_addresses':len({a for a in previous_positive-positive if a in known}) if previous_positive is not None else None,
            'unknown_after_previous_positive':len(previous_positive-known.keys()) if previous_positive is not None else None,
            'top_5_share_of_observed_snapshot':ratio(sum(v for _,v in known.most_common(5)),total),
            'observed_supply_raw_excluding_curve':str(total) if known else None,
            'creator_observed_balance_raw':str(after) if after is not None else None,
            'creator_observed_change_raw':str(after-before) if after is not None and before is not None else None,
            'early_wallet_observed_balance_raw':str(sum(known[a] for a in early if a in known)) if early&known.keys() else None,
            'early_wallets_with_observed_balance':len(early&known.keys()),
            'early_wallet_observed_change_raw':str(sum(known[a]-prev[a] for a in same_early)) if same_early else None,
            'early_buyer_addresses_selling':len({r['detail']['address'] for r in trades if r['kind']=='sell' and r['detail']['address'] in early}),
            'creator_buys':sum(r['kind']=='buy' and r['detail']['address']==creator for r in trades),
            'creator_sells':sum(r['kind']=='sell' and r['detail']['address']==creator for r in trades)}
        frame=dict(start_age=left,end_age=right,coverage=current_quality,buy=buy,sell=sell,
          distinct_trade_transactions=len({r['signature'] for r in trades}),observed_transactions=len({r['signature'] for r in rows}),
          failed_transactions=len({r['signature'] for r in rows if r['kind']=='failed'}),
          unresolved_events=sum(r['kind']=='unresolved' for r in rows),
          observed_addresses=address_stats,
          net_curve_flow_lamports=str(int(buy['curve_lamports'])-int(sell['curve_lamports'])),
          last_trade_marginal_sol_per_token=spot,
          last_trade_marginal_change_bps=change,
          end_trade_reserves={k:quote.get(k) for k in ('virtual_sol_lamports','virtual_token_raw','real_sol_lamports','real_token_raw')} if quote else None)
        base['frames'].append(frame)
        prev=known
        previous_positive=positive
        last=frame
    return base
