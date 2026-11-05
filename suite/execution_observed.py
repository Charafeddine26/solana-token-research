"""Replay saved Pump v3 invocations without promoting event rates to historical fees."""

from .decode import PUMP, SOL, TOKEN, TOKEN22, ZERO, b58d, event_data, pump_instruction, sig
from .execution_model import (
    REPLAYED_BUYBACK_BPS, Reserves, _buy_amounts, _fee_amounts, _result, _sell_gross,
)
from .pumpswap import ordered_instructions, token_transfer

ROUTES = {'buy_exact_quote_in_v3', 'sell_v3'}


def _refs(tx, path):
    return (f"solana:{sig(tx)}#{path}",)


def _replay(tx, path, name, accounts, raw, children, prior):
    kind = 'observed_historical_trade'
    refs = _refs(tx, path)
    meta = tx.get('meta') or {}
    if 'err' not in meta:
        return _result(kind, ('missing_transaction_status',), refs)
    if meta['err'] is not None:
        return _result(kind, ('transaction_failed',), refs, instruction=name, transaction_error=meta['err'],
                       network_fee_lamports=meta.get('fee'))

    events = [event for ix in children if ix.get('programId') == PUMP
              for event in [event_data(b58d(ix.get('data', '')))] if event[0] is not None]
    if len(events) != 1 or events[0][0] != 'TradeEvent':
        return _result(kind, ('missing_unique_nontransition_trade_event',), refs, instruction=name)
    _, e = events[0]
    buy = name == 'buy_exact_quote_in_v3'
    if (accounts['quote_mint'] != SOL or accounts['base_token_program'] != TOKEN22
            or accounts['quote_token_program'] != TOKEN or e['quote_mint'] not in (ZERO, SOL)
            or e['fee_recipient'] != ZERO or e['mayhem_mode'] is not False
            or any(e[k] for k in ('cashback_fee_basis_points', 'cashback', 'holder_rewards_bps',
                                  'holder_rewards', 'shareholders'))):
        return _result(kind, ('unsupported_observed_variant',), refs, instruction=name)
    if (e['mint'] != accounts['base_mint'] or e['user'] != accounts['user'] or e['is_buy'] != buy
            or e['sol_amount'] != e['quote_amount']
            or e['virtual_sol_reserves'] != e['virtual_quote_reserves']
            or e['real_sol_reserves'] != e['real_quote_reserves']
            or len(raw) < 24):
        return _result(kind, ('inconsistent_trade_identity_or_units',), refs)
    amount = int.from_bytes(raw[8:16], 'little')
    minimum = int.from_bytes(raw[16:24], 'little')
    g, t = e['quote_amount'], e['token_amount']
    direction = 1 if buy else -1
    after = Reserves(e['virtual_quote_reserves'], e['virtual_token_reserves'],
                     e['real_quote_reserves'], e['real_token_reserves'])
    implied = Reserves(after.virtual_sol - direction * g, after.virtual_tokens + direction * t,
                       after.real_sol - direction * g, after.real_tokens + direction * t)
    if prior is not None and prior != implied:
        return _result(kind, ('independent_prestate_mismatch',), refs)
    if (min(implied.virtual_sol, implied.virtual_tokens, implied.real_tokens, g, t) <= 0
            or not 0 <= implied.real_sol <= implied.virtual_sol
            or not 0 < implied.real_tokens <= implied.virtual_tokens
            or (buy and t >= implied.real_tokens) or (not buy and g > implied.real_sol)):
        return _result(kind, ('unsupported_observed_reserve_constraints',), refs)

    rates = (e['fee_basis_points'], e['creator_fee_basis_points'] if e['creator'] != ZERO else 0,
             e['buyback_fee_basis_points'])
    if rates[2] != REPLAYED_BUYBACK_BPS:
        return _result(kind, ('unsupported_buyback_split',), refs, instruction=name)
    if buy:
        gross, tokens, fees = _buy_amounts(implied, amount, rates)
    else:
        tokens, gross = amount, _sell_gross(implied, amount)
        fees = _fee_amounts(gross, *rates)
    trade_sol = gross + direction * (fees['protocol'] + fees['creator'])
    reasons = []
    if (gross, tokens) != (g, t):
        reasons.append('trade_amount_mismatch')
    if tuple(fees.values()) != (e['fee'], e['creator_fee'], e['buyback_fee']):
        reasons.append('trade_fee_mismatch')
    if (tokens if buy else trade_sol) < minimum or (buy and trade_sol > amount):
        reasons.append('instruction_limit_mismatch')
    elif buy and trade_sol < amount:
        reasons.append('unverified_exact_input_budget_residual')

    vault, user = accounts['associated_base_bonding_curve'], accounts['associated_base_user']
    source, dest = (vault, user) if buy else (user, vault)
    moves = []
    for ix in children:
        if ix.get('programId') != TOKEN22:
            continue
        move = token_transfer(ix)
        if move is not None:
            parsed = ix['parsed']
            info = parsed['info']
            moves.append((parsed['type'], *move, info.get('mint'), info.get('tokenAmount', {}).get('decimals')))
    if moves != [('transferChecked', source, dest, tokens, e['mint'], 6)]:
        reasons.append('token_transfer_mismatch_or_missing')
    if buy:
        incoming = []
        for ix in children:
            if ix.get('programId') != ZERO:
                continue
            parsed = ix.get('parsed') or {}
            info = parsed.get('info', {})
            if parsed.get('type') == 'transfer' and info.get('destination') == accounts['bonding_curve']:
                incoming.append((info.get('source'), info.get('lamports')))
        if incoming != [(accounts['user'], trade_sol)]:
            reasons.append('buy_sol_transfer_mismatch_or_missing')
    if reasons:
        return _result(kind, reasons, refs, instruction=name)
    return _result(kind, refs=refs, instruction=name, side='buy' if buy else 'sell',
                   mint=e['mint'], curve=accounts['bonding_curve'],
                   buyback_recipient=accounts['buyback_fee_recipient'],
                   user=accounts['user'], instruction_path=path, amount_in=amount, minimum=minimum,
                   prestate_basis='separate_anchor' if prior is not None else 'event_inversion',
                   rates_basis='same_invocation_event', rates_bps=rates, pre_reserves=implied,
                   post_reserves=after, gross_lamports=gross, token_raw=tokens,
                   fees_lamports=fees, trade_lamports=trade_sol,
                   network_fee_lamports=meta.get('fee'))


def replay_observed_v3(tx: dict, prior_by_path: dict[str, Reserves] | None = None) -> list[dict]:
    """Check exact-input buys and exact-token sells from parsed, saved transactions.

    Without a separate prior anchor, the event's implied pre-state is checked
    against instruction arguments and transfer amounts. Its rates are local to
    this invocation. The network fee belongs to the entire transaction.
    """
    kind = 'observed_historical_trade'
    try:
        refs = (f'solana:{sig(tx)}',)
        entries = list(ordered_instructions(tx))
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return [_result(kind, ('malformed_saved_transaction',))]
    results = []
    for path, ix, _ in entries:
        try:
            if ix.get('programId') != PUMP:
                continue
            name, accounts, raw = pump_instruction(ix)
            if name in ROUTES:
                children = [child for _, child, lineage in entries if path in lineage]
                prior = None if prior_by_path is None else prior_by_path.get(path)
                results.append(_replay(tx, path, name, accounts, raw, children, prior))
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            results.append(_result(kind, ('malformed_saved_invocation',), refs))
    return results
