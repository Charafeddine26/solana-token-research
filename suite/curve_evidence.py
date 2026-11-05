"""Portable copy of the frozen pilot reserve verifier for new research batches.

The original archived implementation and its hashes are preserved.
"""
from collections import Counter

from .decode import CPI, PUMP, SOL, TOKEN, TOKEN22, TRADES, ZERO, decode, event_data, pump_instruction, sig
from .pumpswap import ordered_instructions, token_transfer

TRANSITIONS = {'curve_complete','migration','migration_instruction','unsupported_pool_fill'}
BARRIERS = {'curve_creator_config','curve_account_extension','fee_instruction','unresolved'}


def targets(ix):
    values=set(ix.get('accounts',[]))
    parsed=ix.get('parsed')
    if isinstance(parsed,dict):
        values.update(v for v in parsed.get('info',{}).values() if isinstance(v,str))
    return values


def classify(token, tx, curve_signature):
    """Return verified absolute reserve anchors, or a conservative barrier."""
    tree=list(ordered_instructions(tx))
    decoded=decode(tx,token)
    kinds={kind for _,_,kind,_ in decoded}
    # Unrelated mint-scope instructions do not alter the modeled curve.
    watched={token['curve'],token['curve_ata']}
    touched=any(watched & targets(ix) for _,ix,_ in tree)
    if not curve_signature and not touched:
        return [],None
    if kinds & TRANSITIONS:
        return [],('transition','migration_or_curve_completion')
    if kinds & BARRIERS:
        return [],('transition',','.join(sorted(kinds & BARRIERS)))
    trades={d['parent']:(identity,kind,d) for identity,_,kind,d in decoded if kind in ('buy','sell')}
    if trades and not curve_signature:
        return [],('insufficient','swap_missing_from_curve_history')
    creation_path=None
    anchors=[]
    swap_roles={}
    for path,ix,lineage in tree:
        if ix.get('programId')!=PUMP:
            continue
        method,accounts,raw=pump_instruction(ix)
        if raw.startswith(CPI):
            try:
                event_name,event=event_data(raw)
            except (KeyError,ValueError):
                return [],('insufficient','undecodable_pump_event')
            if event_name=='CreateEvent' and event.get('mint')==token['mint']:
                if sig(tx)!=token['signature'] or not lineage or lineage[-1]!=creation_path:
                    return [],('transition','unexpected_creation_event')
                pair=(event.get('virtual_quote_reserves',event['virtual_sol_reserves']),event['virtual_token_reserves'])
                if (event.get('quote_mint') not in (SOL,ZERO) or event.get('bonding_curve')!=token['curve']
                    or min(pair)<=0):
                    return [],('insufficient','invalid_creation_reserves')
                anchors.append(dict(instruction=path,reserves=pair,kind='creation'))
            continue
        if not (watched & targets(ix)):
            continue
        if method in ('create','create_v2') and sig(tx)==token['signature'] and accounts.get('mint')==token['mint']:
            creation_path=path
        elif method in TRADES and path in trades and accounts.get('bonding_curve')==token['curve']:
            swap_roles[path]=accounts.get('associated_user') or accounts.get('associated_base_user')
        else:
            return [],('transition',method or 'unknown_curve_instruction')
    if sig(tx)==token['signature'] and len(anchors)!=1:
        return [],('insufficient','missing_creation_reserve_anchor')

    recognized=set(swap_roles)
    if creation_path is not None:
        recognized.add(creation_path)
    ancestors={parent for path,_,lineage in tree if path in recognized for parent in lineage}
    moves=Counter()
    for path,ix,lineage in tree:
        if ix.get('programId')==PUMP or not (watched & targets(ix)):
            continue
        if creation_path is not None and (creation_path in lineage or path in ancestors):
            continue
        trade_parent=next((p for p in reversed(lineage) if p in swap_roles),None)
        pid=ix['programId']
        if pid in (TOKEN,TOKEN22):
            transfer=token_transfer(ix)
            if trade_parent is None or transfer is None:
                return [],('transition','unaccounted_curve_vault_instruction')
            source,dest,amount=transfer
            user=swap_roles[trade_parent]
            vault=token['curve_ata']
            _,direction,_=trades[trade_parent]
            pair=(vault,user) if direction=='buy' else (user,vault)
            if (source,dest)!=pair:
                return [],('transition','unaccounted_curve_vault_transfer')
            moves[trade_parent]+=amount
        elif pid==ZERO:
            parsed=ix.get('parsed')
            if trade_parent is None or not isinstance(parsed,dict) or parsed.get('type')!='transfer':
                return [],('transition','unaccounted_curve_system_instruction')
        elif path not in ancestors and trade_parent is None:
            return [],('transition','unsupported_curve_account_reference')
    for path,(identity,kind,detail) in trades.items():
        if path not in swap_roles or not swap_roles[path] or moves[path]!=int(detail['token_raw']):
            return [],('insufficient','unverified_swap_base_transfer')
        pair=(int(detail['virtual_sol_lamports'] or 0),int(detail['virtual_token_raw'] or 0))
        if min(pair)<=0:
            return [],('insufficient','invalid_swap_reserves')
        direction=1 if kind=='buy' else -1
        anchors.append(dict(instruction=identity,reserves=pair,kind=kind,
                            delta=(direction*int(detail['curve_lamports']),-direction*int(detail['token_raw']))))
    positions={path:i for i,(path,_,_) in enumerate(tree)}
    return sorted(anchors,key=lambda row:positions[row['instruction']]),None


def reconstruct(transactions):
    """Track independently verified segments. A barrier breaks the segment."""
    state=None
    pending=None
    epoch=0
    timeline=[]
    for age,signature,anchors,barrier in transactions:
        if barrier:
            epoch+=1
            state=pending=None
            timeline.append(dict(age=age,signature=signature,epoch=epoch,barrier=barrier))
            continue
        for anchor in anchors:
            row=dict(anchor,age=age,signature=signature,epoch=epoch)
            previous=state or pending
            if anchor['kind']=='creation':
                state=row
                timeline.append(row)
            elif previous is None:
                pending=row
            elif tuple(a+b for a,b in zip(previous['reserves'],anchor['delta']))==anchor['reserves']:
                state=row
                pending=None
                timeline.append(row)
            else:
                epoch+=1
                timeline.append(dict(age=age,signature=signature,epoch=epoch,barrier=('insufficient','reserve_delta_mismatch')))
                state=None
                pending=dict(row,epoch=epoch)
    return timeline
