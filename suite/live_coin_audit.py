"""Instant on-demand live coin snapshot auditor (2-4s execution, no 291s wait wall).

Supports auditing a coin of any age (10s, 35s, 60s, or 1+ hours old) immediately:
- Normalizes full URLs (https://pump.fun/coin/<MINT>, https://solscan.io/token/<MINT>, etc.) to base58 mints.
- Queries getTransactionsForAddress with commitment='confirmed' (falling back to 'finalized' if needed).
- Captures creation + opening history across curve, curve_ata, and mint up to min(now, born + 246).
- Materializes Track 1 and Track 2 piecewise recovery into contract-audits/<mint>/pipeline.sqlite.
"""

import asyncio
from contextlib import closing
import json
from pathlib import Path
import re
import time

from . import audit_jobs, knowledge
from .decode import SOL, TOKEN22, ZERO, creation, creation_events, launch_info, sig, success, valid
from .piecewise_recovery import recover_launch
from .research_pipeline import (
    AUDIT_CREDITS as CREDITS,
    AUDIT_OPERATIONS as OPERATIONS,
    AUDIT_STORAGE_BYTES as STORAGE_BYTES,
    DECODE_ERRORS,
    END_AGE,
    HISTORY,
    PAGE_CAP,
    PARSED,
    SCOPES,
    Pipeline,
)
from .rpc import Halt, RequestFailed
from .store import KEY_FILE, ROOT as REPO_ROOT, atomic, dumps, setting

CONFIRMED = {'commitment': 'confirmed'}
CONFIRMED_PARSED = CONFIRMED | {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 1}
CONFIRMED_HISTORY = CONFIRMED_PARSED | {'transactionDetails': 'full', 'sortOrder': 'asc', 'limit': 100}


def normalize_mint_input(raw_input, aliases=None):
    """Extract a valid 32-byte base58 mint address (or known alias) from raw input or URL."""
    if not raw_input or not isinstance(raw_input, str):
        return ''
    text = raw_input.strip()
    if not text:
        return ''
    alias_map = aliases if aliases is not None else {}
    if text in alias_map or valid(text, 32):
        return text
    if '..' in text:
        return text
    parts = [p for p in re.split(r'[/?&#=\s]+', text) if p]
    for part in reversed(parts):
        if part in alias_map:
            return part
        if valid(part, 32) and part not in (SOL, ZERO):
            return part
    return text


def read_helius_key():
    """Read HELIUS_API_KEY from KEY_FILE or work/helius.env."""
    for candidate in (KEY_FILE, REPO_ROOT / 'work' / 'helius.env'):
        if candidate.is_file():
            for line in candidate.read_text(encoding='utf-8').splitlines():
                k, sep, v = line.strip().partition('=')
                if sep and k.strip() == 'HELIUS_API_KEY' and v.strip().strip('"\''):
                    return v.strip().strip('"\'')
    raise Halt('missing_backend_key')


async def _noop_sleep(_delay):
    return None


async def _call_history_with_fallback(pipeline, address, filters, *, cursor=None, unique=None):
    """Query getTransactionsForAddress with commitment='confirmed', falling back to 'finalized'."""
    confirmed_opts = dict(CONFIRMED_HISTORY, filters=dict(filters))
    if cursor is not None:
        confirmed_opts['paginationToken'] = cursor
    try:
        result, received, key = await pipeline.rpc.call(
            'getTransactionsForAddress', [address, confirmed_opts], unique=unique
        )
        if result and isinstance(result.get('data'), list) and len(result['data']) > 0:
            return result, received, key
    except RequestFailed:
        result = None

    finalized_opts = dict(HISTORY, filters=dict(filters))
    if cursor is not None:
        finalized_opts['paginationToken'] = cursor
    fb_unique = f'{unique}:finalized' if unique else None
    return await pipeline.rpc.call('getTransactionsForAddress', [address, finalized_opts], unique=fb_unique)


async def _verify_creation_instant(pipeline, job, *, unique=None):
    """Verify token creation immediately using confirmed commitment (with finalized fallback)."""
    mint = job['mint']
    hint = pipeline.db.execute(
        'SELECT * FROM research_hints WHERE mint=? AND checked_at IS NULL ORDER BY id LIMIT 1',
        (mint,),
    ).fetchone()
    info = None
    tx = None
    launch = None
    key = None
    received = None
    reason = None
    terminal = 'partial'
    try:
        if hint:
            tx, received, key = await pipeline.rpc.call(
                'getTransaction', [hint['signature'], CONFIRMED_PARSED], nullable=True, unique=unique
            )
            if tx is None:
                tx, received, key = await pipeline.rpc.call(
                    'getTransaction', [hint['signature'], PARSED], nullable=True, unique=unique
                )
            if tx is None:
                raise ValueError('finalized_creation_not_found')
            if sig(tx) != hint['signature']:
                raise ValueError('creation_signature_mismatch')
            curve, signature = hint['curve'], hint['signature']
        else:
            filters = {'status': 'succeeded', 'tokenAccounts': 'none'}
            result, received, key = await _call_history_with_fallback(
                pipeline, mint, filters, unique=unique
            )
            if not result or not result.get('data'):
                raise ValueError('no_finalized_mint_history')
            tx = result['data'][0]
            signature = sig(tx)
            events = creation_events(tx, mint)
            if len(events) != 1:
                raise ValueError('earliest_transaction_has_no_unique_supported_creation')
            curve = events[0]['bonding_curve']
        if not valid(signature, 64) or not valid(curve, 32):
            raise ValueError('invalid_creation_signature_or_curve')
        if type(tx.get('blockTime')) is not int or type(tx.get('slot')) is not int:
            raise ValueError('missing_finalized_creation_clock')
        info = creation(tx, mint, curve)
        event = creation_events(tx, mint)[0]
        info.update(name=event['name'], symbol=event['symbol'])
    except RequestFailed as exc:
        reason, terminal = str(exc), 'partial'
    except DECODE_ERRORS as exc:
        reason = str(exc)
        if isinstance(tx, dict) and reason != 'creation_signature_mismatch':
            launch = launch_info(tx, mint)
        unsupported = launch and (
            launch['quote_asset'] == 'SPL'
            or launch['token_program'] not in (None, TOKEN22)
            or any(launch[field] is True for field in ('mayhem', 'cashback', 'holder_reward'))
        )
        terminal = 'unsupported' if unsupported else 'partial'
        if reason == 'Curve, token program or mode outside supported population' and not unsupported:
            reason = 'discovery_curve_does_not_match_finalized_creation_or_eligibility_unproven'

    with atomic(pipeline.db):
        pipeline.db.execute('UPDATE research_jobs SET checked=1 WHERE mint=?', (mint,))
        if info is None:
            if launch is not None:
                evidence = dict(launch, cache_key=key, response_received=received)
                pipeline.db.execute(
                    'UPDATE research_jobs SET eligibility_evidence=? WHERE mint=?',
                    (dumps(evidence), mint),
                )
            if hint:
                pipeline.db.execute(
                    'UPDATE research_hints SET reason=?,checked_at=?,cache_key=? WHERE id=?',
                    (reason, pipeline.clock(), key, hint['id']),
                )
            pipeline.stage(mint, 'publish', reason=reason, state=terminal)
            return False
        if hint:
            pipeline.db.execute(
                "UPDATE research_hints SET reason='verified',checked_at=?,cache_key=? WHERE id=?",
                (pipeline.clock(), key, hint['id']),
            )
        identity = dict(info, mint=mint, signature=signature, verified_at=received, cache_key=key)
        pipeline.db.execute('UPDATE research_jobs SET identity=? WHERE mint=?', (dumps(identity), mint))
        pipeline.stage(mint, 'history', state='running', due=0)
    return True


async def _fetch_scope_page_instant(pipeline, mint, identity, scope, *, unique=None):
    """Fetch one page of confirmed/finalized history for a single scope without waiting 291s."""
    label = scope['scope']
    address = identity[label]
    born = identity['chain_time']
    filters = {
        'status': 'succeeded',
        'tokenAccounts': 'none',
        'blockTime': {'gte': born, 'lt': born + END_AGE},
        'slot': {'gte': identity['slot']},
    }
    pipeline.active_history_mint = mint
    try:
        result, _, key = await _call_history_with_fallback(
            pipeline, address, filters, cursor=scope['cursor'], unique=unique
        )
    except RequestFailed as exc:
        pipeline.finish_scope(mint, label, 'request_error', str(exc))
        return
    finally:
        pipeline.active_history_mint = None

    page_cap = getattr(pipeline, 'page_cap', pipeline.config.get('page_cap', PAGE_CAP))
    cursor = result.get('paginationToken')
    if cursor is not None and (
        not isinstance(cursor, str)
        or not cursor
        or not result['data']
        or cursor == scope['cursor']
        or pipeline.db.execute(
            'SELECT 1 FROM research_pages WHERE mint=? AND scope=? AND next_cursor=?',
            (mint, label, cursor),
        ).fetchone()
    ):
        state, reason = 'invalid_cursor', 'empty, repeated or malformed pagination cursor'
    elif cursor is None:
        state, reason = 'terminal', None
    elif scope['pages'] + 1 >= page_cap:
        state, reason = 'page_cap', 'history scope exhausted its fixed page cap'
    else:
        state, reason = 'pending', None

    last = (scope['last_slot'], scope['last_index'])
    last_time = scope['last_time']
    within_page = {}
    additions = []
    try:
        for position, tx in enumerate(result['data']):
            signature = sig(tx)
            order = tx['slot'], tx['transactionIndex']
            timestamp = tx['blockTime']
            keys = tx['transaction']['message']['accountKeys']
            meta = tx.get('meta') or {}
            loaded = meta.get('loadedAddresses') or {}
            loaded_keys = (loaded.get('writable') or []) + (loaded.get('readonly') or []) if isinstance(loaded, dict) else []
            all_addrs = {
                k.get('pubkey') if isinstance(k, dict) else k for k in keys
            } | set(loaded_keys)
            if not (
                valid(signature, 64)
                and success(tx)
                and type(timestamp) is int
                and born <= timestamp < born + END_AGE
                and all(type(part) is int and part >= 0 for part in order)
                and order[0] >= identity['slot']
                and address in all_addrs
            ):
                raise ValueError('history row outside requested scope or missing order')
            if signature in within_page:
                if within_page[signature] != tx:
                    raise ValueError('conflicting history row within page')
                continue
            within_page[signature] = tx
            previous = pipeline.db.execute(
                'SELECT cache_key,position FROM research_transactions WHERE mint=? AND scope=? AND signature=?',
                (mint, label, signature),
            ).fetchone()
            if previous:
                if pipeline.tx_at(*previous) != tx:
                    raise ValueError('conflicting history row across pages')
                continue
            if last_time is not None and (order <= last or timestamp < last_time):
                raise ValueError('history row order regressed')
            last, last_time = order, timestamp
            additions.append((mint, label, signature, position, key))
    except DECODE_ERRORS as exc:
        state, reason = 'invalid_page', str(exc)
        last, last_time = (scope['last_slot'], scope['last_index']), scope['last_time']
        additions.clear()

    with atomic(pipeline.db):
        pipeline.mark_history_attempted(mint)
        pipeline.db.execute(
            'INSERT INTO research_pages VALUES(?,?,?,?,?,?,?)',
            (
                mint,
                label,
                scope['pages'] + 1,
                scope['cursor'],
                key,
                len(result['data']),
                cursor if isinstance(cursor, str) else None,
            ),
        )
        pipeline.db.executemany('INSERT INTO research_transactions VALUES(?,?,?,?,?)', additions)
        pipeline.db.execute(
            'UPDATE research_scopes SET state=?,reason=?,cursor=?,last_slot=?,last_index=?,last_time=? '
            'WHERE mint=? AND scope=?',
            (
                state,
                reason,
                cursor if state in ('pending', 'page_cap') else None,
                *last,
                last_time,
                mint,
                label,
            ),
        )


async def run_instant_audit_async(pipeline, mint, *, refresh=False):
    """Execute instant creation verification, scope history fetch, materialization, and Track 2 recovery."""
    pipeline.enqueue(mint, source='instant live contract audit')
    job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()

    needs_recollect = bool(
        refresh
        or job['result'] is None
        or not job['history_attempted']
        or job['reason'] == 'finality_watermark_before_horizon'
    )
    if not needs_recollect and job['stage'] == 'done':
        rec = recover_launch(pipeline.db, job) if job['identity'] else None
        return dict(
            mint=mint,
            reason='already_completed',
            job=pipeline.status(mint),
            pipeline=pipeline.status(),
            recovered=rec,
        )

    unique_tag = None
    if refresh or (job['history_attempted'] and job['stage'] == 'done'):
        unique_tag = f'live-{int(pipeline.clock() * 1000)}'
        used = pipeline.usage()
        rem_credits = pipeline.config['credits'] - used['estimated_credits']
        rem_ops = pipeline.config['operations'] - used['operations']
        if rem_credits < CREDITS or rem_ops < OPERATIONS:
            pipeline.continue_history(
                mint,
                additional_credits=max(0, CREDITS - rem_credits),
                additional_operations=max(0, OPERATIONS - rem_ops),
            )
        with atomic(pipeline.db):
            pipeline.db.execute('DELETE FROM research_transactions WHERE mint=?', (mint,))
            pipeline.db.execute('DELETE FROM research_pages WHERE mint=?', (mint,))
            pipeline.db.execute('DELETE FROM research_scopes WHERE mint=?', (mint,))
            pipeline.db.execute(
                "UPDATE research_jobs SET stage='history', state='running', reason=NULL, due=0 WHERE mint=?",
                (mint,),
            )

    if setting(pipeline.db, 'halt') == 'budget_exhausted':
        used = pipeline.usage()
        if used['estimated_credits'] < pipeline.config['credits'] and used['operations'] < pipeline.config['operations']:
            setting(pipeline.db, 'halt', '')

    job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()
    if job['identity'] is None:
        ok = await _verify_creation_instant(pipeline, job, unique=unique_tag)
        job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()
        if not ok:
            pipeline.publish(job)
            return dict(
                mint=mint,
                reason=job['reason'] or 'verification_failed',
                job=pipeline.status(mint),
                pipeline=pipeline.status(),
                recovered=None,
            )

    identity = json.loads(job['identity'])
    born = identity['chain_time']

    with atomic(pipeline.db):
        for sc in SCOPES:
            pipeline.db.execute(
                'INSERT OR IGNORE INTO research_scopes(mint,scope) VALUES(?,?)',
                (mint, sc),
            )
        for sc_row in pipeline.scope_status(mint):
            if sc_row['pages'] == 0 and sc_row['state'] != 'pending':
                pipeline.db.execute(
                    "UPDATE research_scopes SET state='pending', reason=NULL, cursor=NULL WHERE mint=? AND scope=?",
                    (mint, sc_row['scope']),
                )

    try:
        while True:
            pending_scope = next((r for r in pipeline.scope_status(mint) if r['state'] == 'pending'), None)
            if pending_scope is None:
                break
            await _fetch_scope_page_instant(pipeline, mint, identity, pending_scope, unique=unique_tag)
    except Halt as halt_err:
        pipeline.seal_assigned(str(halt_err))

    scope_rows = pipeline.scope_status(mint)
    last_times = [r['last_time'] for r in scope_rows if r.get('last_time') is not None]
    last_slots = [r['last_slot'] for r in scope_rows if r.get('last_slot') is not None]
    max_tx_time = max(last_times, default=born)
    max_slot = max(last_slots, default=identity['slot'])
    max_tx_age = max(0, int(max_tx_time - born))

    wall_now = int(pipeline.clock())
    wall_age = int(wall_now - born)
    any_page_cap = any(r.get('state') == 'page_cap' for r in scope_rows)
    if any_page_cap and max_tx_age < 246:
        observed_age = min(END_AGE, max_tx_age)
    elif pipeline.transport is not None and wall_age > 86400:
        observed_age = min(END_AGE, max_tx_age)
    else:
        observed_age = min(END_AGE, max(max_tx_age, max(0, wall_age)))

    watermark_proof = dict(
        slot=max_slot,
        block_time=born + observed_age,
        received=pipeline.clock(),
        mode='instant_live_confirmed',
        observed_age_limit=observed_age,
        max_tx_age=max_tx_age,
        page_capped=any_page_cap,
    )
    with atomic(pipeline.db):
        pipeline.db.execute(
            'UPDATE research_jobs SET watermark_attempts=watermark_attempts+1, watermark=? WHERE mint=?',
            (dumps(watermark_proof), mint),
        )

    job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()
    pipeline.materialize(job)
    job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()
    pipeline.publish(job)
    job = pipeline.db.execute('SELECT * FROM research_jobs WHERE mint=?', (mint,)).fetchone()
    rec = recover_launch(pipeline.db, job)

    p_status = pipeline.status()
    return dict(
        status='ok',
        mint=mint,
        reason='completed_instant_live_audit',
        observed_age=observed_age,
        observed_age_seconds=observed_age,
        effective_age_limit=observed_age,
        max_tx_age=max_tx_age,
        operations_used=p_status['operations'],
        credits_used=p_status['estimated_credits'],
        job=pipeline.status(mint),
        pipeline=p_status,
        recovered=rec,
    )


def run_instant_audit(
    mint,
    *,
    root=None,
    index_path=None,
    key=None,
    transport=None,
    clock=time.time,
    sleep=None,
    refresh=False,
    page_cap=PAGE_CAP,
    timeout=15.0,
):
    """Run an instant on-demand live coin audit synchronously (default 15s timeout)."""
    mint = normalize_mint_input(mint)
    if not valid(mint, 32):
        raise ValueError('Invalid contract address')
    job_path = audit_jobs.path(mint, root=root)
    job_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    idx_path = knowledge.DB if index_path is None else Path(index_path)
    idx_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not idx_path.is_file():
        with closing(knowledge.connect(idx_path)):
            pass

    if key is None and transport is None:
        key = read_helius_key()

    effective_sleep = sleep if sleep is not None else (_noop_sleep if transport is not None else asyncio.sleep)

    if job_path.is_file():
        pipeline_ctx = Pipeline(
            job_path,
            index_path=idx_path,
            transport=transport,
            key=key,
            clock=clock,
            sleep=effective_sleep,
            page_cap=page_cap,
        )
    else:
        pipeline_ctx = Pipeline(
            job_path,
            cohort=f'audit-{mint}',
            credits=CREDITS,
            operations=OPERATIONS,
            storage_bytes=STORAGE_BYTES,
            target=1,
            index_path=idx_path,
            transport=transport,
            key=key,
            clock=clock,
            sleep=effective_sleep,
            page_cap=page_cap,
        )

    with closing(pipeline_ctx) as pipeline:
        return asyncio.run(
            asyncio.wait_for(
                run_instant_audit_async(pipeline, mint, refresh=refresh),
                timeout=timeout,
            )
        )
