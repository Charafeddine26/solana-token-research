"""Offline, evidence-gated Pump SOL v3 quotes and fixed-path scenarios."""

from dataclasses import dataclass, replace
from fractions import Fraction

MODEL_VERSION = 'pump-sol-v3-shadow/0.1.1'
MECHANICS = 'pump-v3-sdk-4.1.0'
BPS = 10_000
REPLAYED_BUYBACK_BPS = 5_000
U64 = 2**64 - 1
REFERENCE_POSITION = 50_000_000
STANDARD_SUPPLY = 1_000_000_000_000_000
VARIANT = 'pump-create-v2/sol/token-2022/standard'


@dataclass(frozen=True)
class Boundary:
    """Insertion point before a transaction (index zero means before the slot)."""
    mint: str
    curve: str
    unix_second: int
    slot: int
    tx_index: int

    @property
    def order(self):
        return self.slot, self.tx_index


@dataclass(frozen=True)
class Reserves:
    virtual_sol: int
    virtual_tokens: int
    real_sol: int
    real_tokens: int


@dataclass(frozen=True)
class HistoricalState:
    at: Boundary
    reserves: Reserves
    vault_tokens: int
    # Spendable physical lamports after excluding rent, liabilities, etc.
    spendable_sol: int
    complete: bool
    refs: tuple[str, ...]


@dataclass(frozen=True)
class FeeTier:
    market_cap_lamports: int
    protocol_bps: int
    creator_bps: int


@dataclass(frozen=True)
class HistoricalFees:
    at: Boundary
    tiers: tuple[FeeTier, ...]
    buyback_bps: int
    has_creator: bool
    creator_fee_configurable: bool
    curve_creator_bps: int
    # Refs to a versioned configuration and proof of its validity at 'at'.
    refs: tuple[str, ...]


@dataclass(frozen=True)
class HistoricalPermissions:
    at: Boundary
    variant: str
    decimals: int
    mechanics: str
    buy_allowed: bool
    sell_allowed: bool
    refs: tuple[str, ...]


@dataclass(frozen=True)
class LegEvidence:
    state: HistoricalState | None = None
    fees: HistoricalFees | None = None
    permissions: HistoricalPermissions | None = None


@dataclass(frozen=True)
class HistoricalPath:
    entry: Boundary
    exit: Boundary
    # True attests to complete ordered coverage and no unsupported transitions.
    uninterrupted: bool
    # Both insertion points must be resolved without material same-second ambiguity.
    timing_resolved: bool
    refs: tuple[str, ...]


@dataclass(frozen=True)
class LegCosts:
    base: int
    priority: int
    tip: int
    token_account_deposit: int
    other_account_deposit: int
    setup_fee: int

    @property
    def total(self):
        return sum(vars(self).values())


@dataclass(frozen=True)
class Scenario:
    decision_second: int
    horizon_seconds: int
    # Costs are explicit even when zero. Account deposits are counted as cash
    # outlay and the scenario assumes no recovery during the window.
    entry_costs: LegCosts
    exit_costs: LegCosts
    max_liquidity_share_bps: int
    position_lamports: int = REFERENCE_POSITION
    entry_delay_seconds: int = 5
    exit_delay_seconds: int = 5
    min_entry_tokens: int | None = None
    min_exit_lamports: int | None = None


def _uint(value, minimum=0, maximum=U64):
    return type(value) is int and minimum <= value <= maximum


def _refs(values):
    return isinstance(values, tuple) and bool(values) and all(
        isinstance(value, str) and value.strip() for value in values
    )


def _boundary(at):
    return (isinstance(at, Boundary) and all(
        isinstance(value, str) and value.strip() for value in (at.mint, at.curve)
    ) and all(_uint(value) for value in (at.unix_second, at.slot, at.tx_index)))


def _result(kind, reasons=(), refs=(), **details):
    return dict(kind=kind, status='unavailable' if reasons else 'supported',
                reasons=tuple(reasons), evidence_refs=tuple(dict.fromkeys(refs)),
                model_version=MODEL_VERSION, **details)


def _fee_amounts(gross, protocol, creator, buyback):
    protocol_fee = (gross * protocol + BPS - 1) // BPS
    creator_fee = (gross * creator + BPS - 1) // BPS
    return dict(protocol=protocol_fee, creator=creator_fee,
                buyback_in_protocol=protocol_fee * buyback // BPS)


def _buy_amounts(reserves, budget, rates):
    protocol, creator, _ = rates
    gross = budget * BPS // (BPS + protocol + creator)
    fees = _fee_amounts(gross, *rates)
    # Saved v3 trades retain the fees calculated before the budget correction.
    gross -= max(0, gross + fees['protocol'] + fees['creator'] - budget)
    if gross <= 1:
        return 0, 0, fees
    priced = gross - 1
    return gross, priced * reserves.virtual_tokens // (reserves.virtual_sol + priced), fees


def _sell_gross(reserves, tokens):
    return tokens * reserves.virtual_sol // (reserves.virtual_tokens + tokens)


def _effective_rates(fees, reserves):
    market_cap = reserves.virtual_sol * STANDARD_SUPPLY // reserves.virtual_tokens
    tier = next((tier for tier in reversed(fees.tiers)
                 if tier.market_cap_lamports <= market_cap), fees.tiers[0])
    creator = tier.creator_bps
    if fees.creator_fee_configurable and fees.curve_creator_bps:
        creator = fees.curve_creator_bps
    return (tier.protocol_bps, creator if fees.has_creator else 0, fees.buyback_bps)


def _valid_fees(fees):
    if not (isinstance(fees.tiers, tuple) and fees.tiers
            and _uint(fees.buyback_bps, maximum=BPS)
            and _uint(fees.curve_creator_bps, maximum=BPS)
            and type(fees.has_creator) is bool and type(fees.creator_fee_configurable) is bool):
        return False
    previous = -1
    for tier in fees.tiers:
        if not (isinstance(tier, FeeTier)
                and _uint(tier.market_cap_lamports, previous + 1, 2**128 - 1)
                and _uint(tier.protocol_bps, maximum=BPS)
                and _uint(tier.creator_bps, maximum=BPS)):
            return False
        previous = tier.market_cap_lamports
    return True


def _valid_state(state):
    r = state.reserves
    return (isinstance(r, Reserves)
            and _uint(r.virtual_sol, 1) and _uint(r.virtual_tokens, 1)
            and _uint(r.real_sol, maximum=r.virtual_sol)
            and _uint(r.real_tokens, maximum=r.virtual_tokens)
            and _uint(state.vault_tokens) and _uint(state.spendable_sol)
            and state.vault_tokens >= r.real_tokens
            and state.spendable_sol >= r.real_sol
            and type(state.complete) is bool
            and state.complete == (r.real_tokens == 0))


def quote(evidence: LegEvidence, side: str, amount: int) -> dict:
    """Quote one leg from attested inputs. Buy amount is lamports, sell is raw tokens."""
    kind = 'historical_state_quote'
    state, fees, permissions = evidence.state, evidence.fees, evidence.permissions
    reasons = []
    refs = []
    for label, item in (('curve_state', state), ('fee_configuration', fees),
                        ('permissions', permissions)):
        if item is None or not _refs(item.refs):
            reasons.append('missing_historical_' + label)
        else:
            refs.extend(item.refs)
            if not _boundary(item.at) or (state is not None and item.at != state.at):
                reasons.append('inconsistent_' + label + '_boundary')
    if side not in ('buy', 'sell') or not _uint(amount, 1):
        reasons.append('invalid_quote_request')
    if state is not None and not _valid_state(state):
        reasons.append('inconsistent_reserves_or_vault')
    if state is not None and state.complete is True:
        reasons.append('curve_complete_or_migrated')
    if fees is not None:
        if not _valid_fees(fees):
            reasons.append('invalid_historical_fee_configuration')
        elif fees.buyback_bps != REPLAYED_BUYBACK_BPS:
            reasons.append('unsupported_buyback_split')
    if permissions is not None:
        if (permissions.variant != VARIANT or permissions.mechanics != MECHANICS
                or type(permissions.decimals) is not int or permissions.decimals != 6):
            reasons.append('unsupported_variant_or_deployment')
        if side in ('buy', 'sell') and getattr(permissions, side + '_allowed') is not True:
            reasons.append('historical_trade_permission_unverified_or_denied')
    if reasons:
        return _result(kind, reasons, refs, side=side)

    r = state.reserves
    rates = _effective_rates(fees, r)
    if side == 'buy':
        gross, tokens, fee_costs = _buy_amounts(r, amount, rates)
        if tokens > r.real_tokens:
            return _result(kind, ('insufficient_real_tokens_or_synthetic_migration',), refs, side=side)
        if tokens == r.real_tokens:
            return _result(kind, ('purchase_would_complete_curve',), refs, side=side)
        post = Reserves(r.virtual_sol + gross, r.virtual_tokens - tokens,
                        r.real_sol + gross, r.real_tokens - tokens)
    else:
        tokens, gross = amount, _sell_gross(r, amount)
        fee_costs = _fee_amounts(gross, *rates)
        if gross > r.real_sol:
            return _result(kind, ('insufficient_real_sol',), refs, side=side)
        post = Reserves(r.virtual_sol - gross, r.virtual_tokens + tokens,
                        r.real_sol - gross, r.real_tokens + tokens)
    if not gross or not tokens or any(not _uint(value) for value in vars(post).values()):
        return _result(kind, ('invalid_or_zero_trade_amount',), refs, side=side)
    fee_total = fee_costs['protocol'] + fee_costs['creator']
    wallet_quote = gross + fee_total if side == 'buy' else gross - fee_total
    if wallet_quote <= 0:
        return _result(kind, ('nonpositive_trade_proceeds',), refs, side=side)
    if side == 'buy' and wallet_quote != amount:
        return _result(kind, ('unverified_exact_input_budget_residual',), refs, side=side)
    observed_ratio = Fraction(tokens * r.virtual_sol, gross * r.virtual_tokens)
    impact = 1 - (observed_ratio if side == 'buy' else 1 / observed_ratio)
    return _result(kind, refs=refs, side=side, boundary=state.at, token_raw=tokens,
                   gross_lamports=gross, trade_lamports=wallet_quote, fees_lamports=fee_costs,
                   effective_rates_bps=rates, price_impact=impact,
                   post_trade_reserves=post)


def _valid_scenario(s):
    return (all(_uint(value) for value in (s.decision_second, s.entry_delay_seconds, s.exit_delay_seconds))
            and _uint(s.horizon_seconds, 1) and _uint(s.position_lamports, 1)
            and _uint(s.max_liquidity_share_bps, 1, BPS)
            and all(value is None or _uint(value, 1)
                    for value in (s.min_entry_tokens, s.min_exit_lamports))
            and all(isinstance(costs, LegCosts) and all(_uint(value) for value in vars(costs).values())
                    for costs in (s.entry_costs, s.exit_costs)))


def _delayed_leg(evidence, side, amount, costs, minimum, size_limit):
    q = quote(evidence, side, amount)
    reasons = list(q['reasons'])
    if not reasons:
        r = evidence.state.reserves
        if side == 'buy':
            output, depth = q['token_raw'], r.real_tokens
            quote_depth = r.virtual_sol
        else:
            output, depth = q['trade_lamports'], r.virtual_tokens
            quote_depth = r.real_sol
        if minimum is not None and output < minimum:
            reasons.append('slippage_limit_exceeded')
        if (q['token_raw'] * BPS > depth * size_limit
                or q['gross_lamports'] * BPS > quote_depth * size_limit):
            reasons.append('position_exceeds_scenario_liquidity_limit')
    wallet_outlay = None
    if not reasons:
        wallet_outlay = costs.total + q['trade_lamports'] if side == 'buy' else costs.total - q['trade_lamports']
    return _result('hypothetical_delayed_fill', reasons, q['evidence_refs'], quote=q,
                   inclusion='assumed_if_supported', wallet_outlay_lamports=wallet_outlay,
                   costs=costs, minimum_output=minimum)


def round_trip(entry: LegEvidence, exit: LegEvidence, path: HistoricalPath | None,
               scenario: Scenario) -> dict:
    """Sell all modeled entry tokens on the exogenous historical path."""
    kind = 'simulated_round_trip'
    assumptions = dict(scenario=scenario, market_path='fixed_historical_exit_state',
                       inclusion='assumed', trader_funding='assumed',
                       account_deposit_recovery='none_within_window')
    if not _valid_scenario(scenario):
        return _result(kind, ('invalid_scenario',), assumptions=assumptions)
    buy = _delayed_leg(entry, 'buy', scenario.position_lamports, scenario.entry_costs,
                       scenario.min_entry_tokens, scenario.max_liquidity_share_bps)
    refs = list(buy['evidence_refs'])
    reasons = list(buy['reasons'])
    if entry.state is not None and _boundary(entry.state.at):
        if entry.state.at.unix_second != scenario.decision_second + scenario.entry_delay_seconds:
            reasons.append('entry_delay_boundary_mismatch')
    if reasons:
        return _result(kind, reasons, refs, entry=buy['quote'], assumptions=assumptions)

    if exit.state is not None and _boundary(exit.state.at):
        a, b = entry.state.at, exit.state.at
        if (a.mint, a.curve) != (b.mint, b.curve):
            return _result(kind, ('inconsistent_market_or_order',), refs, entry=buy['quote'],
                           assumptions=assumptions)

    sell = _delayed_leg(exit, 'sell', buy['quote']['token_raw'], scenario.exit_costs,
                        scenario.min_exit_lamports, scenario.max_liquidity_share_bps)
    path_reasons = []
    refs.extend(sell['evidence_refs'])
    if path is None or not _refs(path.refs):
        path_reasons.append('missing_ordered_path_evidence')
    else:
        refs.extend(path.refs)
        if path.uninterrupted is not True:
            path_reasons.append('unsupported_transition_or_gap')
        if path.timing_resolved is not True:
            path_reasons.append('ambiguous_insertion_timing')
        if (path.entry != entry.state.at or exit.state is None or path.exit != exit.state.at):
            path_reasons.append('path_boundary_mismatch')
    if exit.state is not None and _boundary(exit.state.at):
        a, b = entry.state.at, exit.state.at
        if a.order > b.order or a.unix_second >= b.unix_second:
            path_reasons.append('inconsistent_market_or_order')
        if b.unix_second != scenario.decision_second + scenario.horizon_seconds + scenario.exit_delay_seconds:
            path_reasons.append('exit_delay_boundary_mismatch')
        if a.order == b.order and any(
            right is not None and left != replace(right, at=left.at, refs=left.refs)
            for left, right in ((entry.state, exit.state), (entry.fees, exit.fees))
        ):
            return _result(kind, ('conflicting_state_at_same_order',), refs, assumptions=assumptions)
        if not sell['reasons']:
            x, y = entry.state.reserves, exit.state.reserves
            if ((x.virtual_sol - x.real_sol, x.virtual_tokens - x.real_tokens)
                    != (y.virtual_sol - y.real_sol, y.virtual_tokens - y.real_tokens)):
                path_reasons.append('inconsistent_reserve_offsets')
    if path_reasons:
        # Path failure may leave point quotes usable, but no validated delayed pair.
        entry_timed = (path is not None and _refs(path.refs) and path.timing_resolved is True
                       and path.entry == entry.state.at)
        entry_result = buy if entry_timed else buy['quote']
        return _result(kind, (*path_reasons, *sell['reasons']), refs,
                       entry=entry_result, exit=sell['quote'], assumptions=assumptions)
    if sell['reasons']:
        return _result(kind, sell['reasons'], refs, entry=buy, exit=sell, assumptions=assumptions)

    cost = buy['wallet_outlay_lamports']
    net = -sell['wallet_outlay_lamports'] - cost
    return _result(kind, refs=refs, entry=buy, exit=sell, assumptions=assumptions,
                   gross_pnl_lamports=sell['quote']['gross_lamports'] - buy['quote']['gross_lamports'],
                   net_pnl_lamports=net, net_return=Fraction(net, cost))
