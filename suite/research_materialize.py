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
    watermark_obj = json.loads(job['watermark']) if job['watermark'] else {}
    live_limit = watermark_obj.get('observed_age_limit') if isinstance(watermark_obj, dict) else None
    effective_end_age = min(END_AGE, int(live_limit)) if live_limit is not None else END_AGE
    history_end = effective_end_age if scopes_complete else 0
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


def materialize_dual_track_cohort(db_path_or_conn, batch_name=None):
    """Evaluate a completed batch database under Track 1 and Track 2 separately.

    Keeps Track 1 (standard single-epoch benchmark) and Track 2 (piecewise multi-epoch &
    PumpSwap AMM recovery) populations, denominators, and coverage statuses strictly
    separate and never pooled.

    Parameters:
        db_path_or_conn: Path to pipeline SQLite database (str or Path) or sqlite3.Connection.
        batch_name: Optional batch identifier string (e.g., 'batch-100-01').

    Returns:
        Dictionary containing strictly disjoint track_1 and track_2 cohorts.
    """
    import sqlite3
    from pathlib import Path
    from .piecewise_recovery import recover_launch

    close_when_done = False
    if isinstance(db_path_or_conn, (str, Path)):
        conn = sqlite3.connect(str(db_path_or_conn))
        conn.row_factory = sqlite3.Row
        close_when_done = True
        batch_label = batch_name or Path(db_path_or_conn).parent.name
    else:
        conn = db_path_or_conn
        batch_label = batch_name or 'unknown_cohort'

    try:
        jobs = conn.execute(
            'SELECT * FROM research_jobs WHERE result IS NOT NULL ORDER BY ordinal'
        ).fetchall()

        t1_items = []
        t2_outcome_recovered = []
        t2_behavior_only = []
        t2_unverified = []
        t2_all_items = []
        amm_pools = []

        for job in jobs:
            res = json.loads(job['result'])
            cov = res.get('coverage', {})
            identity = json.loads(job['identity'])
            mint = identity['mint']
            ordinal = job['ordinal']

            if cov.get('coverage') == 'complete':
                # Track 1: standard single-epoch benchmark
                t1_items.append(dict(
                    mint=mint,
                    ordinal=ordinal,
                    track='track_1_benchmark',
                    coverage='complete',
                    behavior_complete=cov.get('behavior_complete', True),
                    outcomes_complete=cov.get('outcomes_complete', True),
                    features=res.get('features'),
                    outcomes=res.get('outcomes'),
                    barriers=cov.get('barriers', []),
                    result=res
                ))
            else:
                # Track 2: piecewise multi-epoch recovery
                rec = recover_launch(conn, job)
                beh_valid = all(f['status'] == 'verified' for f in rec['features'].values())
                out_valid = (len(rec['supported_horizons']) == 4)
                is_recovered = bool(rec['is_recovered'])

                classification = (
                    'outcome_recovered' if is_recovered
                    else 'behavior_only' if beh_valid
                    else 'unverified'
                )

                t2_entry = dict(
                    mint=mint,
                    ordinal=ordinal,
                    track='track_2_piecewise',
                    classification=classification,
                    is_recovered=is_recovered,
                    behavior_complete=beh_valid,
                    outcomes_complete=out_valid,
                    history_coverage_limit=rec.get('history_coverage_limit'),
                    epochs_count=len(rec.get('epochs', [])),
                    transitions_count=len(rec.get('transitions', [])),
                    supported_horizons=rec.get('supported_horizons', []),
                    remaining_uncertainty=rec.get('remaining_uncertainty'),
                    features=rec.get('features'),
                    outcomes=rec.get('outcomes'),
                    suitability=rec.get('suitability'),
                    amm_graduation_analysis=rec.get('amm_graduation_analysis')
                )
                t2_all_items.append(t2_entry)

                if is_recovered:
                    t2_outcome_recovered.append(t2_entry)
                elif beh_valid:
                    t2_behavior_only.append(t2_entry)
                else:
                    t2_unverified.append(t2_entry)

                if rec.get('amm_graduation_analysis'):
                    amm_pools.append(dict(
                        batch=batch_label,
                        ordinal=ordinal,
                        mint=mint,
                        analysis=rec['amm_graduation_analysis']
                    ))

        # Enforce strict population disjointness invariant
        t1_mints = {x['mint'] for x in t1_items}
        t2_mints = {x['mint'] for x in t2_all_items}
        assert t1_mints.isdisjoint(t2_mints), 'Invariant violation: Track 1 and Track 2 mints overlap!'

        return dict(
            batch=batch_label,
            total_jobs=len(jobs),
            track_1=dict(
                name='Track 1 Benchmark (Single-Epoch Pump Curve)',
                count=len(t1_items),
                denominator=len(t1_items),
                benchmark_complete=t1_items
            ),
            track_2=dict(
                name='Track 2 Piecewise Multi-Epoch Recovery',
                total_partials_count=len(t2_all_items),
                outcome_recovered_count=len(t2_outcome_recovered),
                outcome_recovered=t2_outcome_recovered,
                behavior_complete_count=len(t2_outcome_recovered) + len(t2_behavior_only),
                behavior_complete=t2_outcome_recovered + t2_behavior_only,
                behavior_only_count=len(t2_behavior_only),
                behavior_only=t2_behavior_only,
                unverified_count=len(t2_unverified),
                unverified=t2_unverified,
                graduated_amm_pools_count=len(amm_pools),
                graduated_amm_pools=amm_pools,
                denominator_outcomes=len(t2_outcome_recovered),
                denominator_behavior=len(t2_outcome_recovered) + len(t2_behavior_only)
            ),
            pooling_prohibited=True,
            prohibition_note=(
                'Track 1 single-epoch benchmark and Track 2 multi-epoch piecewise recovery '
                'populations must remain strictly disjoint and never pooled.'
            )
        )
    finally:
        if close_when_done:
            conn.close()


def materialize_dual_track_all_batches(base_dir=None, batches=None):
    """Aggregate dual-track materialization across multiple completed batches.

    Parameters:
        base_dir: Base directory containing batch subdirectories (default: work/token-research-suite/research).
        batches: List of batch directory names (default: ['batch-100-01', 'batch-100-02', 'batch-100-03']).

    Returns:
        Aggregated summary dictionary verifying cross-batch invariants.
    """
    from pathlib import Path

    if base_dir is None:
        base_dir = Path('work/token-research-suite/research')
    else:
        base_dir = Path(base_dir)

    if batches is None:
        batches = ['batch-100-01', 'batch-100-02', 'batch-100-03']

    per_batch = {}
    tot_jobs = 0
    t1_tot = 0
    t2_partials_tot = 0
    t2_outcome_tot = 0
    t2_behavior_tot = 0
    t2_beh_only_tot = 0
    t2_unverified_tot = 0
    amm_pools_all = []

    for bname in batches:
        db_path = base_dir / bname / 'pipeline.sqlite'
        if not db_path.exists():
            continue
        res = materialize_dual_track_cohort(db_path, batch_name=bname)
        per_batch[bname] = res

        tot_jobs += res['total_jobs']
        t1_tot += res['track_1']['count']
        t2_partials_tot += res['track_2']['total_partials_count']
        t2_outcome_tot += res['track_2']['outcome_recovered_count']
        t2_behavior_tot += res['track_2']['behavior_complete_count']
        t2_beh_only_tot += res['track_2']['behavior_only_count']
        t2_unverified_tot += res['track_2']['unverified_count']
        amm_pools_all.extend(res['track_2']['graduated_amm_pools'])

    return dict(
        batches=per_batch,
        totals=dict(
            total_jobs=tot_jobs,
            track_1_benchmark_complete=t1_tot,
            track_2_total_partials=t2_partials_tot,
            track_2_outcome_recovered=t2_outcome_tot,
            track_2_behavior_complete=t2_behavior_tot,
            track_2_behavior_only=t2_beh_only_tot,
            track_2_unverified=t2_unverified_tot,
            graduated_amm_pools_count=len(amm_pools_all),
            graduated_amm_continuous_count=sum(
                1 for p in amm_pools_all
                if p['analysis'].get('vault_continuity_status') == 'verified_continuous'
            )
        ),
        pooling_prohibited=True,
        prohibition_note=(
            'Track 1 single-epoch benchmark and Track 2 multi-epoch piecewise recovery '
            'populations must remain strictly disjoint and never pooled.'
        )
    )
