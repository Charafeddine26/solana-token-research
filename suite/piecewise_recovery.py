"""Track 2: Piecewise Multi-Epoch Recovery Model (piecewise-v1.0).

Recovers active, migrated, and barrier-containing launches by modeling
multi-epoch state transitions, fee sweep invariance, balance-invariant external
references, and protocol-specific AMM migration handoffs.

Preserves:
- Every original barrier and epoch boundaries.
- Exact transition timestamps and source transaction signatures.
- Explicit protocol distinction (Pump curve, migration, PumpSwap AMM, Raydium).
- Unavailable features/outcomes where transitions or truncations cannot be safely decoded.
- Original batch records remain strictly immutable.
"""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sqlite3

from .curve_evidence import targets
from .decode import CPI, PUMP, SOL, TOKEN, TOKEN22, TRADES, ZERO, decode, event_data, pump_instruction, sig
from .prospective import features
from .pumpswap import AMM as PUMPSWAP_AMM, decode_pool, ordered_instructions, token_balances, token_transfer

MODEL_VERSION = 'piecewise-v1.0'
RAYDIUM_CPMM = 'CPMMoo8L3F4NbTegBCKVNunggL7H1ZpdTHKxQB5qKP1C'
RAYDIUM_AMM_V4 = '675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'

AGES = (30, 60)
HORIZONS = (60, 180)


class CoverageLimit(int):
    """Integer representing coverage limit in seconds with metadata dictionary access."""
    def __new__(cls, val, **metadata):
        obj = super().__new__(cls, val)
        obj._meta = dict(metadata)
        return obj

    def get(self, key, default=None):
        return self._meta.get(key, default)

    def __getitem__(self, key):
        return self._meta[key]

    def __contains__(self, key):
        return key in self._meta


def check_balance_invariance(tx, curve_pubkey, curve_ata_pubkey, expected_curve_deltas=0, expected_ata_delta=0):
    """Affirmatively verify whether curve PDA lamports and curve ATA tokens match expected deltas.

    When trades are present, expected deltas account for verified trade moves, retained fees, swept fees.
    When no trades are present, expected deltas are 0 (pure balance invariance) or swept fees.
    Returns (is_invariant, reason, curve_lamport_delta, ata_token_delta).
    Fails closed on malformed or missing metadata, missing keys, or out of bounds indices.
    """
    if not isinstance(tx, dict):
        return False, 'malformed_transaction', 0, 0
    meta = tx.get('meta')
    if not isinstance(meta, dict):
        return False, 'missing_account_key_or_balance', 0, 0

    pre_balances = meta.get('preBalances')
    post_balances = meta.get('postBalances')
    if (not isinstance(pre_balances, list) or not isinstance(post_balances, list) or
            len(pre_balances) != len(post_balances) or len(pre_balances) == 0):
        return False, 'missing_account_key_or_balance', 0, 0

    msg = (tx.get('transaction') or {}).get('message')
    if not isinstance(msg, dict):
        return False, 'missing_account_key_or_balance', 0, 0

    keys = msg.get('accountKeys')
    if not isinstance(keys, list):
        return False, 'missing_account_key_or_balance', 0, 0

    # Resolve full account key lists including meta.loadedAddresses for v0 transactions
    loaded = meta.get('loadedAddresses') or {}
    loaded_writable = loaded.get('writable') or [] if isinstance(loaded, dict) else []
    loaded_readonly = loaded.get('readonly') or [] if isinstance(loaded, dict) else []
    all_keys = [k['pubkey'] if isinstance(k, dict) else k for k in keys] + list(loaded_writable) + list(loaded_readonly)

    curve_idx = None
    ata_idx = None
    for idx, pk in enumerate(all_keys):
        if pk == curve_pubkey:
            curve_idx = idx
        elif pk == curve_ata_pubkey:
            ata_idx = idx

    # If curve_pubkey cannot be resolved or is out of bounds in balance arrays
    if curve_idx is None or curve_idx >= len(pre_balances):
        return False, 'missing_account_key_or_balance', 0, 0

    # If curve_ata_pubkey is required (expected_ata_delta != 0) but cannot be resolved
    if expected_ata_delta != 0 and ata_idx is None:
        return False, 'missing_account_key_or_balance', 0, 0

    curve_delta = post_balances[curve_idx] - pre_balances[curve_idx]

    # Check curve_ata token balance
    pre_tokens = {}
    post_tokens = {}
    for entry in meta.get('preTokenBalances') or []:
        if isinstance(entry, dict) and 'accountIndex' in entry and 'uiTokenAmount' in entry:
            pre_tokens[entry['accountIndex']] = int(entry['uiTokenAmount'].get('amount') or 0)
    for entry in meta.get('postTokenBalances') or []:
        if isinstance(entry, dict) and 'accountIndex' in entry and 'uiTokenAmount' in entry:
            post_tokens[entry['accountIndex']] = int(entry['uiTokenAmount'].get('amount') or 0)

    ata_delta = 0
    if ata_idx is not None:
        pre_amt = pre_tokens.get(ata_idx, 0)
        post_amt = post_tokens.get(ata_idx, 0)
        ata_delta = post_amt - pre_amt

    allowed_curve_deltas = (
        set(expected_curve_deltas) if isinstance(expected_curve_deltas, (set, list, tuple))
        else {expected_curve_deltas}
    )
    is_invariant = (curve_delta in allowed_curve_deltas and ata_delta == expected_ata_delta)
    reason = (
        'all_deltas_accounted_for' if is_invariant
        else f'unaccounted_delta(curve={curve_delta},expected={allowed_curve_deltas},ata={ata_delta},expected_ata={expected_ata_delta})'
    )
    return is_invariant, reason, curve_delta, ata_delta


def classify_piecewise_tx(token, tx, curve_signature, curve_cap_order=None):
    """Classify transaction under piecewise multi-epoch model.

    Distinguishes:
    - Standard Pump curve trade
    - Fee sweep / administrative instruction (virtual reserves invariant)
    - Balance-invariant external lens / wrapper reference
    - Graduation / AMM migration transition
    - Truly unsupported / mutating barrier
    """
    signature = sig(tx)
    tree = list(ordered_instructions(tx))
    decoded = decode(tx, token)
    kinds = {kind for _, _, kind, _ in decoded}
    watched = {token['curve'], token['curve_ata']}
    touched = any(watched & targets(ix) for _, ix, _ in tree)
    is_creation = (signature == token['signature'])

    if not curve_signature and not touched:
        return [], None, 'unrelated_mint_tx', {}

    trades = {d['parent']: (identity, kind, d) for identity, _, kind, d in decoded if kind in ('buy', 'sell')}

    # Check for missing curve history parity: if trades occurred on mint/curve_ata but tx is missing from curve history
    if trades and not curve_signature:
        if curve_cap_order is not None and (tx['slot'], tx.get('transactionIndex', 0)) > curve_cap_order:
            return [], None, 'beyond_curve_page_cap', {}
        return [], ('insufficient', 'swap_missing_from_curve_history'), 'barrier', {}

    # Check for Migration / Graduation
    if 'migration' in kinds:
        migration_details = {k: d for _, _, k, d in decoded if k in ('curve_complete', 'migration', 'migration_instruction', 'unsupported_pool_fill')}
        return [], None, 'migration_handoff', migration_details

    if 'migration_instruction' in kinds and 'curve_complete' not in kinds:
        migration_details = {k: d for _, _, k, d in decoded if k in ('curve_complete', 'migration', 'migration_instruction', 'unsupported_pool_fill')}
        return [], None, 'migration_setup', migration_details

    if 'unsupported_pool_fill' in kinds:
        return [], ('transition', 'unsupported_pool_fill'), 'barrier', {}

    # Calculate expected trade and fee deltas
    # In Pump v3 (TradeEvent v321), protocol and creator fees (net of buyback_fee) remain on bonding_curve PDA until swept:
    # actual_curve_lamport_delta = reserve_delta + protocol_fee - buyback_fee + creator_fee
    reserve_delta = sum(
        int(d['curve_lamports']) * (1 if kind == 'buy' else -1)
        for _, kind, d in trades.values()
    )
    retained_fees = sum(
        int(d.get('protocol_fee_lamports') or 0) - int(d.get('buyback_fee_lamports') or 0) + int(d.get('creator_fee_lamports') or 0)
        for _, _, d in trades.values()
    )
    swept_fees = sum(
        int(d.get('raw_quote_amount') or 0)
        for _, _, k, d in decoded if k == 'fee_collection'
    )
    expected_ata_tokens = sum(
        -int(d['token_raw']) * (1 if kind == 'buy' else -1)
        for _, kind, d in trades.values()
    )
    if is_creation:
        expected_ata_tokens += int(token.get('supply_raw') or 1000000000000000)

    allowed_curve_deltas = {
        reserve_delta + retained_fees - swept_fees,  # Pump v3 with retained fees
        reserve_delta - swept_fees,                  # Legacy Pump v1/v2 or swept in-flight
        reserve_delta + retained_fees - swept_fees + 1493520,  # With rent-exemption increase from extend_account
        reserve_delta - swept_fees + 1493520,
    }

    # Verify balance invariance for external references and fee sweeps
    is_inv, inv_reason, c_delta, ata_delta = check_balance_invariance(
        tx, token['curve'], token['curve_ata'], allowed_curve_deltas, expected_ata_tokens
    )

    # Check for Fee Collection / Fee Instruction when NOT the creation transaction
    is_fee = ('fee_instruction' in kinds or 'fee_collection' in kinds or 'distribute_creator_fees' in kinds or
              any(k in kinds for k in ('curve_creator_config', 'curve_account_extension')))
    if not is_creation and is_fee and not (kinds & {'buy', 'sell'}):
        # Pure fee sweep or admin extension: check if virtual reserves are intact
        fee_info = {}
        for _, _, k, d in decoded:
            if k in ('fee_instruction', 'fee_collection', 'curve_account_extension', 'curve_creator_config'):
                fee_info[k] = d
        # Check if external programs touched curve accounts
        ext_touch = any(watched & targets(ix) for _, ix, _ in tree if ix.get('programId') != PUMP)
        if ext_touch and not is_inv:
            return [], ('transition', 'unsupported_curve_account_reference'), 'barrier', {}
        return [], None, 'fee_or_admin_instruction', fee_info

    creation_path = None
    anchors = []
    swap_roles = {}
    admin_paths = set()
    for path, ix, lineage in tree:
        if ix.get('programId') != PUMP:
            continue
        method, accounts, raw = pump_instruction(ix)
        if raw.startswith(CPI):
            try:
                event_name, event = event_data(raw)
            except (KeyError, ValueError):
                return [], ('insufficient', 'undecodable_pump_event'), 'barrier', {}
            if event_name == 'CreateEvent' and event.get('mint') == token['mint']:
                if signature != token['signature'] or not lineage or lineage[-1] != creation_path:
                    return [], ('transition', 'unexpected_creation_event'), 'barrier', {}
                pair = (event.get('virtual_quote_reserves', event['virtual_sol_reserves']), event['virtual_token_reserves'])
                if (event.get('quote_mint') not in (SOL, ZERO) or event.get('bonding_curve') != token['curve']
                        or min(pair) <= 0):
                    return [], ('insufficient', 'invalid_creation_reserves'), 'barrier', {}
                anchors.append(dict(instruction=path, reserves=pair, kind='creation'))
            continue
        if not (watched & targets(ix)):
            continue
        if method in ('create', 'create_v2') and signature == token['signature'] and accounts.get('mint') == token['mint']:
            creation_path = path
        elif method in TRADES and path in trades and accounts.get('bonding_curve') == token['curve']:
            swap_roles[path] = accounts.get('associated_user') or accounts.get('associated_base_user')
        elif method in ('extend_account', 'set_creator', 'migrate_bonding_curve_creator', 'sweep_creator_fee', 'collect_creator_fee', 'distribute_creator_fees', 'distribute_creator_fees_v2'):
            admin_paths.add(path)
            continue
        else:
            return [], ('transition', method or 'unknown_curve_instruction'), 'barrier', {}

    if signature == token['signature'] and len(anchors) != 1:
        return [], ('insufficient', 'missing_creation_reserve_anchor'), 'barrier', {}

    recognized = set(swap_roles) | admin_paths
    if creation_path is not None:
        recognized.add(creation_path)
    ancestors = {parent for path, _, lineage in tree if path in recognized for parent in lineage}
    moves = Counter()

    for path, ix, lineage in tree:
        if ix.get('programId') == PUMP or not (watched & targets(ix)):
            continue
        if creation_path is not None and (creation_path in lineage or path in ancestors):
            continue
        trade_parent = next((p for p in reversed(lineage) if p in swap_roles), None)
        pid = ix['programId']
        if pid in (TOKEN, TOKEN22):
            transfer = token_transfer(ix)
            if trade_parent is None or transfer is None:
                return [], ('transition', 'unaccounted_curve_vault_instruction'), 'barrier', {}
            source, dest, amount = transfer
            user = swap_roles[trade_parent]
            vault = token['curve_ata']
            _, direction, _ = trades[trade_parent]
            pair = (vault, user) if direction == 'buy' else (user, vault)
            if (source, dest) != pair:
                return [], ('transition', 'unaccounted_curve_vault_transfer'), 'barrier', {}
            moves[trade_parent] += amount
        elif pid == ZERO:
            parsed = ix.get('parsed')
            if trade_parent is None or not isinstance(parsed, dict) or parsed.get('type') != 'transfer':
                return [], ('transition', 'unaccounted_curve_system_instruction'), 'barrier', {}
        elif path not in ancestors and trade_parent is None:
            # Check if this external instruction modified curve accounts
            if is_inv:
                # Affirmatively proved balance-invariant (all deltas accounted for)
                continue
            return [], ('transition', 'unsupported_curve_account_reference'), 'barrier', {}

    for path, (identity, kind, detail) in trades.items():
        if path not in swap_roles or not swap_roles[path] or moves[path] != int(detail['token_raw']):
            return [], ('insufficient', 'unverified_swap_base_transfer'), 'barrier', {}
        pair = (int(detail['virtual_sol_lamports'] or 0), int(detail['virtual_token_raw'] or 0))
        if min(pair) <= 0:
            return [], ('insufficient', 'invalid_swap_reserves'), 'barrier', {}
        direction = 1 if kind == 'buy' else -1
        anchors.append(dict(instruction=identity, reserves=pair, kind=kind,
                            delta=(direction * int(detail['curve_lamports']), -direction * int(detail['token_raw']))))

    positions = {path: i for i, (path, _, _) in enumerate(tree)}
    sorted_anchors = sorted(anchors, key=lambda row: positions[row['instruction']])

    if 'curve_complete' in kinds:
        migration_details = {k: d for _, _, k, d in decoded if k in ('curve_complete', 'migration', 'migration_instruction', 'unsupported_pool_fill')}
        return sorted_anchors, ('transition', 'curve_completed_graduation'), 'curve_complete', migration_details

    return sorted_anchors, None, 'standard_or_invariant_trade', {}


def reconstruct_piecewise_epochs(transactions, token, history_end=246, curve_page_capped=False, curve_scope=None, max_verified_age=246):
    """Reconstruct multi-epoch timeline preserving exact transitions and protocol boundaries."""
    epochs = []
    transitions = []
    timeline_anchors = []

    current_epoch_idx = 0
    current_protocol = 'pump_curve'
    epoch_start_age = 0
    epoch_anchors = []
    state = None
    pending = None
    is_anchored = False

    for age, signature, tx, anchors, barrier, category, detail in transactions:
        if category == 'beyond_curve_page_cap':
            continue

        if category == 'curve_complete':
            # Apply any trade anchors in this completion transaction to Epoch 0 (pump_curve)
            for anchor in anchors:
                row = dict(anchor, age=age, signature=signature, epoch=current_epoch_idx, protocol=current_protocol)
                previous = state or pending
                if anchor['kind'] == 'creation':
                    state = row
                    is_anchored = True
                    epoch_anchors.append(row)
                    timeline_anchors.append(row)
                elif previous is None:
                    pending = row
                elif tuple(a + b for a, b in zip(previous['reserves'], anchor['delta'])) == anchor['reserves']:
                    state = row
                    pending = None
                    epoch_anchors.append(row)
                    timeline_anchors.append(row)
                else:
                    epochs.append(dict(
                        epoch_index=current_epoch_idx,
                        protocol=current_protocol,
                        start_age=epoch_start_age,
                        end_age=age,
                        anchors_count=len(epoch_anchors),
                        is_anchored=is_anchored,
                        terminal_barrier=dict(kind='insufficient', reason='reserve_delta_mismatch', signature=signature, age=age)
                    ))
                    transitions.append(dict(
                        from_epoch=current_epoch_idx,
                        to_epoch=current_epoch_idx + 1,
                        transition_type='reserve_mismatch',
                        transition_time=age,
                        source_transaction=signature,
                        handling='epoch_break_discontinuous',
                        reason='reserve_delta_mismatch',
                        continuity_proof=None
                    ))
                    current_epoch_idx += 1
                    epoch_start_age = age
                    epoch_anchors = []
                    state = None
                    is_anchored = False
                    pending = dict(row, epoch=current_epoch_idx)

            # Close pump_curve epoch with graduation terminal barrier
            epochs.append(dict(
                epoch_index=current_epoch_idx,
                protocol=current_protocol,
                start_age=epoch_start_age,
                end_age=age,
                anchors_count=len(epoch_anchors),
                is_anchored=is_anchored,
                terminal_barrier=dict(kind='graduation', reason='curve_completed_graduation', signature=signature, age=age)
            ))
            # Create single consolidated curve_graduation transition to pumpswap_amm
            transitions.append(dict(
                from_epoch=current_epoch_idx,
                to_epoch=current_epoch_idx + 1,
                transition_type='curve_graduation',
                transition_time=age,
                source_transaction=signature,
                handling='epoch_break_discontinuous',
                reason='bonding_curve_completed',
                continuity_proof=None
            ))
            current_epoch_idx += 1
            epoch_start_age = age
            epoch_anchors = []
            state = pending = None
            is_anchored = False
            current_protocol = 'pumpswap_amm'
            continue

        if category == 'migration_handoff':
            # Attach handoff proof to the curve_graduation transition
            mig_data = detail.get('migration') or {}
            proof = dict(
                pool=mig_data.get('pool'),
                sol_amount=int(mig_data.get('sol_amount') or 0),
                mint_amount=int(mig_data.get('mint_amount') or 0),
                pool_migration_fee=int(mig_data.get('pool_migration_fee') or 0),
                timestamp=mig_data.get('timestamp') or (tx.get('blockTime') if isinstance(tx, dict) else None),
                signature=signature
            )
            for t in reversed(transitions):
                if t['transition_type'] == 'curve_graduation':
                    t['continuity_proof'] = proof
                    break
            continue

        if category == 'migration_setup':
            current_protocol = 'pumpswap_amm'
            continue

        if barrier:
            # An unrecoverable barrier breaks the epoch
            barrier_kind, barrier_reason = barrier
            epochs.append(dict(
                epoch_index=current_epoch_idx,
                protocol=current_protocol,
                start_age=epoch_start_age,
                end_age=age,
                anchors_count=len(epoch_anchors),
                is_anchored=is_anchored,
                terminal_barrier=dict(kind=barrier_kind, reason=barrier_reason, signature=signature, age=age)
            ))
            transitions.append(dict(
                from_epoch=current_epoch_idx,
                to_epoch=current_epoch_idx + 1,
                transition_type='unsupported_barrier',
                transition_time=age,
                source_transaction=signature,
                handling='epoch_break_discontinuous',
                reason=barrier_reason,
                continuity_proof=None
            ))
            current_epoch_idx += 1
            epoch_start_age = age
            epoch_anchors = []
            state = pending = None
            is_anchored = False
            if barrier_reason == 'migration_or_curve_completion':
                current_protocol = 'pumpswap_amm' if 'CompletePumpAmmMigrationEvent' in str(detail) else 'unknown_amm'
            else:
                current_protocol = 'unknown'
            continue

        if category == 'fee_or_admin_instruction':
            # Proved continuous across fee sweep: virtual reserves remain intact
            transitions.append(dict(
                from_epoch=current_epoch_idx,
                to_epoch=current_epoch_idx,
                transition_type='fee_sweep_or_admin',
                transition_time=age,
                source_transaction=signature,
                handling='continuous_proved',
                reason='virtual_reserves_invariant_preserved',
                continuity_proof=dict(virtual_reserves=state['reserves'] if state else None, detail=detail)
            ))
            continue

        for anchor in anchors:
            row = dict(anchor, age=age, signature=signature, epoch=current_epoch_idx, protocol=current_protocol)
            previous = state or pending
            if anchor['kind'] == 'creation':
                state = row
                is_anchored = True
                epoch_anchors.append(row)
                timeline_anchors.append(row)
            elif previous is None:
                pending = row
            elif tuple(a + b for a, b in zip(previous['reserves'], anchor['delta'])) == anchor['reserves']:
                state = row
                pending = None
                epoch_anchors.append(row)
                timeline_anchors.append(row)
            else:
                # Reserve delta mismatch breaks the epoch
                epochs.append(dict(
                    epoch_index=current_epoch_idx,
                    protocol=current_protocol,
                    start_age=epoch_start_age,
                    end_age=age,
                    anchors_count=len(epoch_anchors),
                    is_anchored=is_anchored,
                    terminal_barrier=dict(kind='insufficient', reason='reserve_delta_mismatch', signature=signature, age=age)
                ))
                transitions.append(dict(
                    from_epoch=current_epoch_idx,
                    to_epoch=current_epoch_idx + 1,
                    transition_type='reserve_mismatch',
                    transition_time=age,
                    source_transaction=signature,
                    handling='epoch_break_discontinuous',
                    reason='reserve_delta_mismatch',
                    continuity_proof=None
                ))
                current_epoch_idx += 1
                epoch_start_age = age
                epoch_anchors = []
                state = None
                is_anchored = False
                pending = dict(row, epoch=current_epoch_idx)

    # Close terminal epoch
    last_age = transactions[-1][0] if transactions else epoch_start_age
    terminal_age = history_end if (history_end and history_end > last_age) else last_age
    terminal_barrier = None
    if curve_page_capped and curve_scope is not None:
        terminal_barrier = dict(
            kind='page_cap',
            reason='page_cap',
            age=max_verified_age,
            slot=curve_scope.get('last_slot'),
            tx_index=curve_scope.get('last_index'),
        )
    epochs.append(dict(
        epoch_index=current_epoch_idx,
        protocol=current_protocol,
        start_age=epoch_start_age,
        end_age=terminal_age,
        anchors_count=len(epoch_anchors),
        is_anchored=is_anchored,
        terminal_barrier=terminal_barrier
    ))

    return epochs, transitions, timeline_anchors


def evaluate_piecewise_features(trades, born, age, creator, epochs, history_coverage_limit=246):
    """Evaluate behavioral features ensuring window falls within a verified Pump curve epoch."""
    if age > history_coverage_limit:
        return dict(
            status='unavailable',
            reason=f'history_truncated_by_page_cap: age {age} > limit {history_coverage_limit}',
            features=None
        )

    # Find epoch covering [0, age)
    epoch_0 = next((ep for ep in epochs if ep['epoch_index'] == 0 and ep['protocol'] == 'pump_curve'), None)
    if epoch_0 is None or not epoch_0.get('is_anchored', False) or epoch_0['end_age'] < age or (epoch_0['terminal_barrier'] and epoch_0['terminal_barrier']['age'] < age):
        return dict(
            status='unavailable',
            reason='curve_epoch_terminated_before_window',
            features=None
        )

    # Epoch 0 covers the window cleanly
    feat = features(trades, born, age, creator, 'block_time')
    creator_flows = [0] * (age // 30)
    for trade in trades:
        relative = trade['block_time'] - born
        if trade.get('address') == creator and 0 <= relative < age:
            flow = int(trade['curve_lamports']) * (1 if trade['kind'] == 'buy' else -1)
            creator_flows[relative // 30] += flow
    for bucket, flow in zip(feat['bins'], creator_flows):
        bucket['creator_net_lamports'] = flow
    feat['total']['creator_net_lamports'] = sum(creator_flows)

    cand_patterns = None
    if age == 60:
        cand_patterns = {
            'positive_flow_in_both_30_second_windows': all(b['net_lamports'] > 0 for b in feat['bins'])
        }

    return dict(
        status='verified',
        protocol='pump_curve',
        source_epoch=0,
        features=feat,
        candidate_patterns=cand_patterns
    )


def evaluate_live_snapshot_features(trades, born, snapshot_age, creator, epochs, history_coverage_limit=246, page_capped=False):
    """Evaluate behavioral features across all trades observed up to snapshot_age (even if < 30s or non-30s multiple)."""
    epoch_0 = next((ep for ep in epochs if ep['epoch_index'] == 0 and ep['protocol'] == 'pump_curve'), None)
    if epoch_0 is None or not epoch_0.get('is_anchored', False):
        return dict(
            status='unavailable',
            age=snapshot_age,
            reason='curve_epoch_unanchored_or_terminated_at_0s',
            features=None,
        )

    effective_age = max(0, min(int(snapshot_age), int(history_coverage_limit), int(epoch_0['end_age'])))
    tb = epoch_0.get('terminal_barrier')
    if tb and tb['age'] < effective_age:
        effective_age = int(tb['age'])

    is_page_capped = page_capped or (tb is not None and tb.get('kind') == 'page_cap')
    status = 'verified_live_snapshot' if is_page_capped else 'verified'
    label = (
        f'Verified Opening Snapshot (0s–{effective_age}s · 400-Tx Page Cap Reached)'
        if is_page_capped
        else f'Current Live Snapshot (Age: {effective_age}s)'
    )

    window_trades = [row for row in trades if 0 <= (row['block_time'] - born) <= effective_age]
    previously_bought = set()
    buys_by_addr = Counter()
    sells_by_addr = Counter()
    pbs_addrs = set()
    pbs_lamports = 0
    pbs_count = 0
    repeat_buy_addrs = set()
    repeat_buy_lamports = 0
    repeat_buy_count = 0
    buy_count = 0
    sell_count = 0
    creator_net_lamports = 0

    for row in window_trades:
        addr = row['address']
        amt = int(row['curve_lamports'])
        if row['kind'] == 'buy':
            buy_count += 1
            buys_by_addr[addr] += amt
            if addr in previously_bought:
                repeat_buy_count += 1
                repeat_buy_addrs.add(addr)
                repeat_buy_lamports += amt
            previously_bought.add(addr)
            if addr == creator:
                creator_net_lamports += amt
        else:
            sell_count += 1
            sells_by_addr[addr] += amt
            if addr in previously_bought:
                pbs_count += 1
                pbs_addrs.add(addr)
                pbs_lamports += amt
            if addr == creator:
                creator_net_lamports -= amt

    gross_buy = sum(buys_by_addr.values())
    gross_sell = sum(sells_by_addr.values())
    total_summary = dict(
        buys=buy_count,
        sells=sell_count,
        distinct_buyers=len(buys_by_addr),
        non_creator_buyers=(sum(a != creator for a in buys_by_addr) if creator else len(buys_by_addr)),
        distinct_sellers=len(sells_by_addr),
        buy_lamports=gross_buy,
        sell_lamports=gross_sell,
        net_lamports=gross_buy - gross_sell,
        creator_net_lamports=creator_net_lamports,
        top_buyer_fraction=(max(buys_by_addr.values()) / gross_buy) if gross_buy > 0 else 0.0,
        repeat=dict(
            repeat_buy=dict(instructions=repeat_buy_count, addresses=len(repeat_buy_addrs), lamports=repeat_buy_lamports),
            prior_buyer_sell=dict(instructions=pbs_count, addresses=len(pbs_addrs), lamports=pbs_lamports),
        ),
    )
    return dict(
        status=status,
        age=effective_age,
        observed_age=int(snapshot_age),
        protocol='pump_curve',
        source_epoch=0,
        page_capped=is_page_capped,
        label=label,
        features=dict(total=total_summary, bins=[total_summary]),
    )


def evaluate_piecewise_outcomes(epochs, transitions, timeline_anchors, start_age, end_age, history_coverage_limit=246):
    """Evaluate price outcomes between start_age and end_age across piecewise epochs."""
    # Check if end_age or start_age exceeds history coverage limit
    if end_age > history_coverage_limit:
        return dict(
            status='unavailable',
            reason=f'history_truncated_by_page_cap_or_gap: end_age {end_age} > limit {history_coverage_limit}',
            change_bps=None,
            uncertainty_bps=None,
            transition_handling='page_cap_truncation'
        )
    if start_age > history_coverage_limit:
        return dict(
            status='unavailable',
            reason=f'history_truncated_by_page_cap_or_gap: start_age {start_age} > limit {history_coverage_limit}',
            change_bps=None,
            uncertainty_bps=None,
            transition_handling='page_cap_truncation'
        )

    # Locate anchor for start_age and end_age
    p_start = None
    p_end = None

    anchors_before_start = [a for a in timeline_anchors if a['age'] <= start_age]
    if anchors_before_start:
        p_start = anchors_before_start[-1]

    anchors_before_end = [a for a in timeline_anchors if a['age'] <= end_age]
    if anchors_before_end:
        p_end = anchors_before_end[-1]

    if p_start is None or p_end is None:
        return dict(
            status='unavailable',
            reason='missing_reserve_anchors_for_interval',
            change_bps=None
        )

    start_epoch = p_start['epoch']
    end_epoch = p_end['epoch']

    # If the epoch containing p_start was terminated before start_age or is unanchored/unknown
    if start_epoch < len(epochs):
        ep_s = epochs[start_epoch]
        if ep_s['terminal_barrier'] and ep_s['terminal_barrier']['age'] < start_age:
            return dict(status='unavailable', reason='epoch_terminated_before_start_age', change_bps=None)
        if ep_s.get('protocol') == 'unknown' or not ep_s.get('is_anchored', False):
            return dict(
                status='unavailable',
                reason=f'unverified_or_unknown_protocol_epoch: {ep_s.get("protocol")}',
                change_bps=None,
                uncertainty_bps=None,
                transition_handling='unverified_epoch'
            )

    # If the epoch containing p_end was terminated before end_age or is unanchored/unknown
    if end_epoch < len(epochs):
        ep_e = epochs[end_epoch]
        if ep_e['terminal_barrier'] and ep_e['terminal_barrier']['age'] < end_age:
            barrier_reason = ep_e['terminal_barrier']['reason']
            return dict(
                status='unavailable',
                reason=f'discontinuous_transition: {barrier_reason}',
                change_bps=None,
                uncertainty_bps=None,
                transition_handling='discontinuous_epoch_break'
            )
        if ep_e.get('protocol') == 'unknown' or not ep_e.get('is_anchored', False):
            return dict(
                status='unavailable',
                reason=f'unverified_or_unknown_protocol_epoch: {ep_e.get("protocol")}',
                change_bps=None,
                uncertainty_bps=None,
                transition_handling='unverified_epoch'
            )

    # If within same epoch
    if start_epoch == end_epoch:
        v_sol_0, v_tok_0 = p_start['reserves']
        v_sol_1, v_tok_1 = p_end['reserves']
        p0 = (v_sol_0 * 1_000_000) / (v_tok_0 * 1_000_000_000)
        p1 = (v_sol_1 * 1_000_000) / (v_tok_1 * 1_000_000_000)
        bps = round(((p1 - p0) / p0) * 10_000, 2)
        return dict(
            status='verified_single_epoch',
            source_epochs=[start_epoch],
            start_price_sol=p0,
            end_price_sol=p1,
            change_bps=bps,
            uncertainty_bps=0.0,
            transition_handling='within_continuous_epoch'
        )

    # Check if transition between start_epoch and end_epoch was proved continuous
    intermediate_trans = [t for t in transitions if start_epoch <= t['from_epoch'] < end_epoch]
    all_continuous = all(t['handling'] == 'continuous_proved' for t in intermediate_trans)

    if all_continuous and intermediate_trans:
        v_sol_0, v_tok_0 = p_start['reserves']
        v_sol_1, v_tok_1 = p_end['reserves']
        p0 = (v_sol_0 * 1_000_000) / (v_tok_0 * 1_000_000_000)
        p1 = (v_sol_1 * 1_000_000) / (v_tok_1 * 1_000_000_000)
        bps = round(((p1 - p0) / p0) * 10_000, 2)
        return dict(
            status='verified_piecewise_bridged',
            source_epochs=[start_epoch, end_epoch],
            start_price_sol=p0,
            end_price_sol=p1,
            change_bps=bps,
            uncertainty_bps=0.0,
            transition_handling='continuous_proved_across_fee_or_admin'
        )

    # Discontinuous or unproved transition
    break_reason = intermediate_trans[0]['reason'] if intermediate_trans else 'unknown_epoch_break'
    return dict(
        status='unavailable',
        reason=f'discontinuous_transition: {break_reason}',
        change_bps=None,
        uncertainty_bps=None,
        transition_handling='discontinuous_epoch_break'
    )


def recover_launch(pipeline_db, job_row):
    """Run Track 2 piecewise multi-epoch recovery on a single job row."""
    identity = json.loads(job_row['identity'])
    mint = identity['mint']
    born = identity['chain_time']

    # Load transactions for this mint
    pages = {}
    transactions = {}
    for row in pipeline_db.execute('''
        SELECT t.*, c.received FROM research_transactions t JOIN cache c ON c.key=t.cache_key
        WHERE t.mint=? ORDER BY t.scope, t.cache_key, t.position
    ''', (mint,)):
        key = row['cache_key']
        if key not in pages:
            raw = pipeline_db.execute('SELECT result FROM cache WHERE key=?', (key,)).fetchone()[0]
            pages[key] = json.loads(raw)['data']
        tx = pages[key][row['position']]
        sig_str = row['signature']
        if sig_str not in transactions:
            transactions[sig_str] = (tx, set(), [])
        transactions[sig_str][1].add(row['scope'])

    def order_key(item):
        t = item[1][0]
        return t['slot'], t['transactionIndex']

    ordered = sorted(transactions.items(), key=order_key)

    classified_work = []
    trades = []
    all_anchors = []

    # Check scopes and pagination status from research_scopes
    scope_rows = pipeline_db.execute('SELECT scope, state, reason, last_time, last_slot, last_index FROM research_scopes WHERE mint=?', (mint,)).fetchall()
    scopes_dict = {r['scope']: dict(r) for r in scope_rows}

    curve_scope = scopes_dict.get('curve')
    curve_page_capped = bool(curve_scope and curve_scope['state'] == 'page_cap')
    curve_cap_order = (curve_scope['last_slot'], curve_scope['last_index'] or 0) if (curve_page_capped and curve_scope.get('last_slot') is not None) else None
    curve_last_slot = curve_scope.get('last_slot') if curve_scope else None
    curve_last_index = curve_scope.get('last_index') if curve_scope else None
    curve_last_time = curve_scope.get('last_time') if curve_scope else None
    max_verified_age = max(0, int(curve_last_time - born)) if (curve_last_time and born) else 0

    watermark_raw = job_row['watermark'] if 'watermark' in job_row.keys() else None
    watermark_obj = json.loads(watermark_raw) if isinstance(watermark_raw, str) and watermark_raw else (watermark_raw if isinstance(watermark_raw, dict) else {})
    live_age_limit = watermark_obj.get('observed_age_limit') if isinstance(watermark_obj, dict) else None

    for signature, (tx, scopes, _) in ordered:
        age = tx['blockTime'] - born
        anchors, barrier, cat, detail = classify_piecewise_tx(identity, tx, 'curve' in scopes, curve_cap_order=curve_cap_order)
        classified_work.append((age, signature, tx, anchors, barrier, cat, detail))
        if anchors:
            all_anchors.extend(dict(a, age=age, signature=signature) for a in anchors)
        for _, ordinal, kind, d in decode(tx, identity):
            if kind in ('buy', 'sell'):
                t_dict = dict(d)
                t_dict['kind'] = kind
                t_dict['block_time'] = tx['blockTime']
                t_dict['slot'] = tx['slot']
                t_dict['tx_index'] = tx.get('transactionIndex', 0)
                t_dict['signature'] = signature
                t_dict['event_ordinal'] = ordinal
                t_dict['mint'] = mint
                t_dict['instruction_path'] = d.get('instruction', '')
                trades.append(t_dict)

    if curve_page_capped:
        history_coverage_limit = CoverageLimit(
            max_verified_age,
            reason='page_cap',
            age=max_verified_age,
            slot=curve_last_slot,
            tx_index=curve_last_index,
        )
    else:
        cap_ages = []
        for req_scope in ('curve', 'curve_ata', 'mint'):
            s = scopes_dict.get(req_scope)
            if s is None or s['state'] == 'page_cap':
                if s and s['last_time']:
                    cap_ages.append(s['last_time'] - born)
                else:
                    cap_ages.append(0)

        swap_missing_ages = [
            age for age, sig, tx, anchors, barrier, cat, detail in classified_work
            if barrier and barrier[1] == 'swap_missing_from_curve_history'
        ]

        limit_candidates = cap_ages + swap_missing_ages
        if live_age_limit is not None and int(live_age_limit) < 246:
            limit_candidates.append(int(live_age_limit))
        history_coverage_limit = min(limit_candidates) if limit_candidates else 246

    history_end = min(246, history_coverage_limit)

    epochs, transitions, timeline_anchors = reconstruct_piecewise_epochs(
        classified_work,
        identity,
        history_end,
        curve_page_capped=curve_page_capped,
        curve_scope=curve_scope,
        max_verified_age=max_verified_age,
    )

    # Evaluate age 30 and age 60 features
    recovered_features = {}
    for age in AGES:
        recovered_features[f'age_{age}'] = evaluate_piecewise_features(
            trades, born, age, identity['creator'], epochs, history_coverage_limit
        )

    max_trade_age = max((t['block_time'] - born for t in trades), default=0)
    snapshot_target_age = (
        min(246, max_verified_age)
        if curve_page_capped
        else (
            min(246, max(int(live_age_limit), max_trade_age))
            if live_age_limit is not None
            else min(246, max(1, history_coverage_limit))
        )
    )
    live_snapshot = evaluate_live_snapshot_features(
        trades, born, snapshot_target_age, identity['creator'], epochs, history_coverage_limit, page_capped=curve_page_capped
    )

    # Evaluate outcomes
    recovered_outcomes = {}
    for age in AGES:
        for horizon in HORIZONS:
            recovered_outcomes[f'{age}+{horizon}'] = evaluate_piecewise_outcomes(
                epochs, transitions, timeline_anchors, age, age + horizon, history_coverage_limit
            )

    # Suitability & Uncertainty Assessment
    beh_valid = all(f['status'] == 'verified' for f in recovered_features.values())
    out_valid = all(o['status'].startswith('verified') for o in recovered_outcomes.values())

    supported_horizons = [k for k, v in recovered_outcomes.items() if v['status'].startswith('verified')]

    # Post-Graduation AMM Pool Decoding & Vault Continuity Analysis
    graduation_transition = next((t for t in transitions if t['transition_type'] == 'curve_graduation'), None)
    amm_analysis = None
    if graduation_transition and graduation_transition.get('continuity_proof'):
        proof = graduation_transition['continuity_proof']
        pool = proof.get('pool')
        if pool:
            tx_swaps = []
            all_verified_swaps = []
            all_unresolved_swaps = []
            for sig_str, (tx, scopes, _) in ordered:
                res = decode_pool(tx, mint, pool)
                verified = [r for r in res if r.get('verification') == 'verified']
                unresolved = [r for r in res if r.get('verification') == 'unresolved']
                if verified:
                    tx_swaps.append((sig_str, tx, verified))
                    all_verified_swaps.extend(verified)
                if unresolved:
                    all_unresolved_swaps.extend(unresolved)

            matches = 0
            gaps = 0
            prior_base_post = None
            prior_quote_post = None
            gap_details = []

            for idx, (sig_str, tx, swaps) in enumerate(tx_swaps):
                first_vb = swaps[0].get('vault_balances') or {}
                last_vb = swaps[-1].get('vault_balances') or {}
                cur_base_pre = int(first_vb.get('base', {}).get('pre_raw') or 0)
                cur_base_post = int(last_vb.get('base', {}).get('post_raw') or 0)
                cur_quote_pre = int(first_vb.get('quote', {}).get('pre_raw') or 0)
                cur_quote_post = int(last_vb.get('quote', {}).get('post_raw') or 0)

                if prior_base_post is not None:
                    if cur_base_pre == prior_base_post and cur_quote_pre == prior_quote_post:
                        matches += 1
                    else:
                        gaps += 1
                        gap_details.append(dict(
                            tx_idx=idx,
                            signature=sig_str,
                            expected_base=prior_base_post,
                            actual_base=cur_base_pre,
                            expected_quote=prior_quote_post,
                            actual_quote=cur_quote_pre
                        ))
                prior_base_post = cur_base_post
                prior_quote_post = cur_quote_post

            migrate_tx = transactions.get(proof.get('signature'), (None,))[0]
            if migrate_tx is None:
                migrate_tx = next((tx for age, sig, tx, anc, bar, cat, d in classified_work if cat == 'migration_handoff'), None)

            initial_handoff_verified = False
            handoff_details = None
            if migrate_tx:
                _, after_mig = token_balances(migrate_tx)
                base_acc = None
                quote_acc = None
                boost_vault = None
                for acc, (tmint, dec, amt) in after_mig.items():
                    if tmint == mint and amt == int(proof.get('mint_amount') or 0):
                        base_acc = acc
                    elif tmint == SOL and amt > 50_000_000_000:
                        quote_acc = acc
                    elif tmint == SOL and amt > 10_000_000_000:
                        boost_vault = acc
                sol_amount = int(proof.get('sol_amount') or 0)
                if base_acc and quote_acc and boost_vault and tx_swaps:
                    q_bal = after_mig[quote_acc][2]
                    bv_bal = after_mig[boost_vault][2]
                    base_bal = after_mig[base_acc][2]
                    sum_matches = (q_bal + bv_bal == sol_amount)
                    first_vb = tx_swaps[0][2][0].get('vault_balances') or {}
                    b_pre = int(first_vb.get('base', {}).get('pre_raw') or 0)
                    q_pre = int(first_vb.get('quote', {}).get('pre_raw') or 0)
                    first_matches = (b_pre == base_bal and q_pre == q_bal)
                    if sum_matches and first_matches:
                        initial_handoff_verified = True
                        handoff_details = dict(
                            migrated_sol=sol_amount,
                            pool_quote_initial=q_bal,
                            boost_vault_initial=bv_bal,
                            base_mint_initial=base_bal,
                            sum_matched=True,
                            first_swap_matched=True
                        )

            is_continuous = (gaps == 0 and len(all_unresolved_swaps) == 0 and initial_handoff_verified)

            standard_buys = [s for s in all_verified_swaps if s.get('direction') == 'buy' and s.get('method') != 'boost_buy_and_burn']
            boost_buys = [s for s in all_verified_swaps if s.get('method') == 'boost_buy_and_burn']
            buys = [s for s in all_verified_swaps if s.get('direction') == 'buy']
            sells = [s for s in all_verified_swaps if s.get('direction') == 'sell']
            buy_sol = sum(int(s.get('user_quote_raw') or 0) for s in buys) / 1e9
            sell_sol = sum(int(s.get('user_quote_raw') or 0) for s in sells) / 1e9
            net_sol = buy_sol - sell_sol

            p_initial = None
            p_final = None
            if tx_swaps:
                first_vb = tx_swaps[0][2][0].get('vault_balances') or {}
                last_vb = tx_swaps[-1][2][-1].get('vault_balances') or {}
                b0 = int(first_vb.get('base', {}).get('pre_raw') or 0)
                q0 = int(first_vb.get('quote', {}).get('pre_raw') or 0)
                b1 = int(last_vb.get('base', {}).get('post_raw') or 0)
                q1 = int(last_vb.get('quote', {}).get('post_raw') or 0)
                if b0 > 0 and b1 > 0:
                    p_initial = (q0 * 1e6) / (b0 * 1e9)
                    p_final = (q1 * 1e6) / (b1 * 1e9)
            price_change_bps = round(((p_final - p_initial) / p_initial) * 10000, 2) if (p_initial and p_final) else 0.0

            within_epoch_amm_prices = {}
            for target_age in (30, 60, 90, 120, 180):
                eligible = [item for item in tx_swaps if (item[1]['blockTime'] - born) <= target_age]
                if eligible and target_age <= history_coverage_limit:
                    last_item = eligible[-1]
                    last_swap = last_item[2][-1]
                    vb = last_swap.get('vault_balances') or {}
                    b = int(vb.get('base', {}).get('post_raw') or 0)
                    q = int(vb.get('quote', {}).get('post_raw') or 0)
                    if b > 0 and q > 0:
                        within_epoch_amm_prices[f'age_{target_age}'] = (q * 1e6) / (b * 1e9)

            within_epoch_amm_outcomes = {}
            for start_a, dur in ((30, 60), (30, 180), (60, 60), (60, 180)):
                end_a = start_a + dur
                k = f'{start_a}+{dur}'
                p_start = within_epoch_amm_prices.get(f'age_{start_a}')
                p_end = within_epoch_amm_prices.get(f'age_{end_a}')
                if p_start is not None and p_end is not None:
                    bps = round(((p_end - p_start) / p_start) * 10000, 2)
                    within_epoch_amm_outcomes[k] = dict(
                        status='verified_within_amm_epoch',
                        start_price_sol=p_start,
                        end_price_sol=p_end,
                        change_bps=bps
                    )
                else:
                    within_epoch_amm_outcomes[k] = dict(
                        status='unavailable',
                        reason=f'page_cap_truncation_before_horizon: limit={history_coverage_limit}s'
                    )

            amm_analysis = dict(
                pool=pool,
                total_transactions_decoded=len(ordered),
                amm_swap_transactions=len(tx_swaps),
                verified_swaps_count=len(all_verified_swaps),
                unresolved_swaps_count=len(all_unresolved_swaps),
                standard_buys_count=len(standard_buys),
                boost_buys_count=len(boost_buys),
                buys_count=len(buys),
                sells_count=len(sells),
                buy_volume_sol=round(buy_sol, 4),
                sell_volume_sol=round(sell_sol, 4),
                net_flow_sol=round(net_sol, 4),
                initial_handoff_verified=initial_handoff_verified,
                initial_handoff_details=handoff_details,
                vault_continuity_matches=matches,
                vault_continuity_gaps=gaps,
                vault_continuity_status='verified_continuous' if is_continuous else f'vault_gaps_or_unresolved_detected(gaps={gaps},unresolved={len(all_unresolved_swaps)})',
                initial_amm_price_sol=p_initial,
                final_amm_price_sol=p_final,
                amm_price_change_bps=price_change_bps,
                within_epoch_amm_prices=within_epoch_amm_prices,
                within_epoch_amm_outcomes=within_epoch_amm_outcomes,
                pool_scope_required=not is_continuous
            )

    remaining_uncertainty = []
    if any(t['transition_type'] == 'fee_sweep_or_admin' for t in transitions):
        remaining_uncertainty.append('fee_sweeps_withdraw_sol_lamports_from_real_reserves_without_altering_virtual_invariants')
    if any(t['transition_type'] in ('migration', 'curve_graduation') for t in transitions):
        remaining_uncertainty.append('post_migration_amm_volume_requires_pool_scope_evidence')
    if any(e['terminal_barrier'] for e in epochs):
        remaining_uncertainty.append('terminal_barriers_censor_tail_trajectory')
    if history_coverage_limit < 240:
        remaining_uncertainty.append(f'history_truncated_at_{history_coverage_limit}s_by_page_cap_or_gap')

    is_recovered = (beh_valid and len(supported_horizons) == 4 and history_coverage_limit >= 240)
    suitability = dict(
        retrospective_analysis=is_recovered or (beh_valid and len(supported_horizons) > 0),
        live_scoring=False,
        rationale='Live scoring strictly prohibited. Retrospective piecewise recovery models finalized historical chain state; it does not measure prospective RPC latency, tip auction competition, or real-time frontrunning.'
    )

    result = dict(
        mint=mint,
        ordinal=job_row['ordinal'],
        model_version=MODEL_VERSION,
        is_recovered=is_recovered,
        epochs=epochs,
        transitions=transitions,
        features=recovered_features,
        live_snapshot=live_snapshot,
        observed_age_limit=max_verified_age if curve_page_capped else live_age_limit,
        outcomes=recovered_outcomes,
        supported_horizons=supported_horizons,
        remaining_uncertainty='; '.join(remaining_uncertainty) if remaining_uncertainty else 'none',
        suitability=suitability,
        trades=trades,
        history_coverage_limit=history_coverage_limit,
        timeline_anchors=timeline_anchors
    )
    if amm_analysis:
        result['amm_graduation_analysis'] = amm_analysis
    return result
