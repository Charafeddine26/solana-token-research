"""Conservative retrospective features and marginal-price outcomes."""
import json

from .curve_evidence import classify, reconstruct
from .decode import decode
from .prospective import features, hypothetical, price_interval
from .research_pipeline import DECODE_ERRORS, END_AGE, SCOPES

AGES = (30,60)
HORIZONS = (60,180)
MIGRATIONS = {'migration','migration_instruction','curve_complete','unsupported_pool_fill'}


def materialize(pipeline, job):
    identity = json.loads(job['identity'])
    mint,born = identity['mint'],identity['chain_time']
    transactions, conflicts = {}, set()
    anchors = set()
    pages = {}
    for row in pipeline.db.execute('''
        SELECT t.*,c.received FROM research_transactions t JOIN cache c ON c.key=t.cache_key
        WHERE t.mint=? ORDER BY t.scope,t.cache_key,t.position
    ''',(mint,)):
        key = row['cache_key']
        if key not in pages:
            raw = pipeline.db.execute('SELECT result FROM cache WHERE key=?',(key,)).fetchone()[0]
            pages[key] = json.loads(raw)['data']
        tx = pages[key][row['position']]
        signature = row['signature']
        if signature == identity['signature']:
            anchors.add(row['scope'])
            if tx['slot']!=identity['slot'] or tx['blockTime']!=born:
                conflicts.add(signature)
        if signature in transactions:
            previous, scopes, evidence = transactions[signature]
            if previous!=tx:
                conflicts.add(signature)
        else:
            scopes,evidence = set(),[]
            transactions[signature] = tx,scopes,evidence
        scopes.add(row['scope'])
        evidence.append(dict(scope=row['scope'],cache_key=row['cache_key'],response_received=row['received']))

    scope_rows = pipeline.scope_status(mint)
    scopes_complete = (len(scope_rows)==len(SCOPES) and
                       all(row['state']=='terminal' for row in scope_rows) and anchors==set(SCOPES))
    history_end = END_AGE if scopes_complete else 0
    seen_orders = {}
    barriers, work, trades, events = [], [], [], []
    migration = None
    previous_age = None

    def order(item):
        return item[1][0]['slot'],item[1][0]['transactionIndex']

    ordered_transactions = sorted(transactions.items(),key=order)
    for signature,(tx,scope,evidence) in ordered_transactions:
        seen_orders.setdefault((tx['slot'],tx['transactionIndex']),[]).append(signature)
    for signature,(tx,scope,evidence) in ordered_transactions:
        age = tx['blockTime']-born
        barrier = None
        state = []
        try:
            if signature in conflicts or len(seen_orders[(tx['slot'],tx['transactionIndex'])])>1:
                raise ValueError('conflicting transaction in joined history')
            if previous_age is not None and age<previous_age:
                history_end = 0
                raise ValueError('block times regress in joined history')
            previous_age = age
            keys = tx['transaction']['message']['accountKeys']
            addresses = {k.get('pubkey') if isinstance(k,dict) else k for k in keys}
            expected_scopes = {label for label in SCOPES if identity[label] in addresses}
            decoded = decode(tx,identity)
            if any(kind in MIGRATIONS for _,_,kind,_ in decoded):
                migration = age if migration is None else min(migration,age)
            state,barrier = classify(identity,tx,'curve' in scope)
            if scopes_complete and expected_scopes - scope:
                state,barrier = [],('insufficient','transaction missing from an applicable terminal scope')
            processed_at = pipeline.clock()
            for path,ordinal,kind,detail in decoded:
                event = dict(kind=kind,detail=detail,signature=signature,instruction=path,
                             ordinal=ordinal,block_time=tx['blockTime'],slot=tx['slot'],
                             source='finalized_history',processed_at=processed_at,
                             receipt_available_for_live_decision=False,evidence=evidence)
                events.append(event)
                if kind in ('buy','sell'):
                    trades.append(dict(detail,kind=kind,block_time=tx['blockTime']))
        except DECODE_ERRORS as exc:
            barrier = ('insufficient','decode_or_cross_scope_validation: '+str(exc))
        if barrier is not None:
            barriers.append(dict(age=age,signature=signature,kind=barrier[0],reason=barrier[1]))
        work.append((age,signature,state,barrier))
    if identity['signature'] in transactions:
        tx = transactions[identity['signature']][0]
        opening_order = tx['slot'],tx['transactionIndex']
        if ordered_transactions and order(ordered_transactions[0]) < opening_order:
            history_end = 0

    timeline = reconstruct(work)
    feature_rows,outcome_rows = [],[]
    for age in AGES:
        cause = None
        if history_end < age:
            cause = 'finalized_history_incomplete'
        elif migration is not None and migration<age:
            cause = 'migration_or_curve_completion'
        elif any(barrier['age']<age for barrier in barriers):
            cause = 'unsupported_or_unresolved_opening_history'
        payload = dict(age=age,chain_time=born,availability='retrospective_only',
                       windows=[[start,start+30] for start in range(0,age,30)],
                       status='unavailable' if cause else 'verified',reason=cause,
                       features=None if cause else features(trades,born,age,identity['creator'],'block_time'))
        if payload['features'] is not None:
            creator_flows = [0]*(age//30)
            for trade in trades:
                relative = trade['block_time']-born
                if trade['address']==identity['creator'] and 0<=relative<age:
                    flow = int(trade['curve_lamports']) * (1 if trade['kind']=='buy' else -1)
                    creator_flows[relative//30] += flow
            for bucket,flow in zip(payload['features']['bins'],creator_flows):
                bucket['creator_net_lamports'] = flow
            payload['features']['total']['creator_net_lamports'] = sum(creator_flows)
            if age==60:
                payload['candidate_patterns'] = {'positive_flow_in_both_30_second_windows':
                    all(bucket['net_lamports']>0 for bucket in payload['features']['bins'])}
        feature_rows.append(payload)
        for horizon in HORIZONS:
            price = price_interval(timeline,history_end,age,age+horizon,migration)
            delayed = price_interval(timeline,history_end,age+5,age+horizon+5,migration)
            outcome_rows.append(dict(price,age=age,horizon=horizon,chain_time=born,
                                     execution=hypothetical(delayed)))
    recorded_at = pipeline.clock()
    for row in feature_rows+outcome_rows:
        row['recorded_at'] = recorded_at
    behavior = all(row['status']=='verified' for row in feature_rows)
    outcomes = all('change_bps' in row for row in outcome_rows)
    reason = job['reason'] or (None if behavior and outcomes else
                               'migration_or_curve_completion' if migration is not None else
                               'one_or_more_required_feature_or_outcome_windows_unavailable')
    coverage = dict(behavior_complete=behavior,outcomes_complete=outcomes,execution_supported=False,
                    history_end=history_end,scopes=scope_rows,creation_scopes=sorted(anchors),
                    barriers=barriers,migration_age=migration,watermark=json.loads(job['watermark']),
                    history_attempted=bool(job['history_attempted']),reason=reason,
                    coverage='complete' if behavior and outcomes else 'partial',
                    receipt_availability='not_measured',outcome='marginal_curve_price_only',
                    holders='not_measured',wallet_relationships='not_measured',social='not_measured')
    return dict(coverage=coverage,features=feature_rows,outcomes=outcome_rows,events=events)
