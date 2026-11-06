"""Offline prototype for saved PumpSwap swap events and SPL evidence."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sqlite3

from .audit import write_report
from .decode import CPI, SOL, TOKEN, TOKEN22, Reader, b58d, instructions, success
from .store import DB, ROOT, partial_cases

IDL=json.loads((ROOT/'fixtures/pumpswap-idl.json').read_text())
AMM=IDL['address']
METHODS={bytes(ix['discriminator']):ix for ix in IDL['instructions']}
EVENTS={bytes(event['discriminator']):event['name'] for event in IDL['events']}
FIELDS={event['name']:event['type']['fields'] for event in IDL['types']}
SWAPS={'buy','buy_v2','buy_exact_quote_in','buy_exact_quote_in_v2','sell','sell_v2','boost_buy_and_burn'}


def ordered_instructions(tx):
    stack={}
    for path,ix in instructions(tx):
        depth=1 if '.' not in path else ix.get('stackHeight')
        if type(depth) is not int or depth<1:
            yield path,ix,()
            continue
        stack={k:v for k,v in stack.items() if k<depth}
        lineage=tuple(stack.values()) if len(stack)==depth-1 else ()
        yield path,ix,lineage
        stack[depth]=path


def token_transfer(ix):
    parsed=ix.get('parsed')
    if ix.get('programId') not in (TOKEN,TOKEN22) or not isinstance(parsed,dict):
        return None
    if parsed.get('type') not in ('transfer','transferChecked'):
        return None
    info=parsed['info']
    amount=info.get('amount',info.get('tokenAmount',{}).get('amount'))
    if not isinstance(amount,str) or not amount.isdigit():
        return None
    return info['source'],info['destination'],int(amount)


def token_burn(ix):
    parsed=ix.get('parsed')
    if ix.get('programId') not in (TOKEN,TOKEN22) or not isinstance(parsed,dict):
        return None
    if parsed.get('type') not in ('burn','burnChecked'):
        return None
    info=parsed.get('info') or {}
    amount=info.get('amount',info.get('tokenAmount',{}).get('amount'))
    if not isinstance(amount,str) or not amount.isdigit():
        return None
    return info.get('account'),int(amount)


def token_balances(tx):
    msg = tx['transaction']['message']
    account_keys = msg['accountKeys']
    loaded = (tx.get('meta') or {}).get('loadedAddresses') or {}
    loaded_writable = loaded.get('writable') or []
    loaded_readonly = loaded.get('readonly') or []
    keys = [k['pubkey'] if isinstance(k, dict) else k for k in account_keys] + loaded_writable + loaded_readonly
    return tuple({keys[b['accountIndex']]: (b['mint'], b['uiTokenAmount']['decimals'], int(b['uiTokenAmount']['amount']))
                  for b in (tx.get('meta') or {}).get(phase) or [] if b['accountIndex'] < len(keys)}
                 for phase in ('preTokenBalances', 'postTokenBalances'))


def validate_swap(name, accounts, event, local, all_transfers, before, after, mint, local_burns=(), all_burns=()):
    reasons=[]
    base=accounts['pool_base_token_account']
    quote=accounts['pool_quote_token_account']
    buy=(name.startswith('buy') or name == 'boost_buy_and_burn')

    if name == 'boost_buy_and_burn':
        boost_vault = accounts.get('boost_vault')
        boost_auth = accounts.get('boost_vault_authority')
        if (accounts.get('base_mint') != mint or accounts.get('quote_mint') != SOL
            or event.get('pool') != accounts.get('pool')
            or event.get('user') != boost_auth
            or event.get('user_quote_token_account') != boost_vault
            or event.get('user_base_token_account') != '11111111111111111111111111111111'):
            reasons.append('account_or_quote_mismatch')
        quantity = event.get('base_amount_out')
        base_burned = sum(n for acc, n in local_burns if acc == base)
        if not quantity or quantity != base_burned:
            reasons.append('base_transfer_mismatch')
        user_amount = sum(n for source, dest, n in local if (source, dest) == (boost_vault, quote))
        expected_user = event.get('quote_amount_in_with_lp_fee')
        pool_amount = user_amount
        expected_pool = expected_user
        if user_amount != expected_user:
            reasons.append('quote_transfer_or_fee_mismatch')
    else:
        user_base=accounts['user_base_token_account']
        user_quote=accounts['user_quote_token_account']
        if (accounts.get('base_mint')!=mint or accounts.get('quote_mint')!=SOL
            or any(event.get(k)!=accounts.get(k) for k in ('pool','user','user_base_token_account','user_quote_token_account'))):
            reasons.append('account_or_quote_mismatch')
        quantity=event.get('base_amount_out' if buy else 'base_amount_in')
        base_pair=(base,user_base) if buy else (user_base,base)
        base_transfer=sum(n for source,dest,n in local if (source,dest)==base_pair)
        if not quantity or quantity!=base_transfer:
            reasons.append('base_transfer_mismatch')
        if buy:
            user_amount=sum(n for source,_,n in local if source==user_quote)
            expected_user=event['quote_amount_in_with_lp_fee']+event['protocol_fee']+event['coin_creator_fee']
            pool_amount=sum(n for source,dest,n in local if (source,dest)==(user_quote,quote))
            expected_pool=expected_user-event.get('buyback_fee',0) if name.endswith('_v2') else event['quote_amount_in_with_lp_fee']
        else:
            user_amount=sum(n for source,dest,n in local if (source,dest)==(quote,user_quote))
            expected_user=event['user_quote_amount_out']
            pool_amount=sum(n for source,_,n in local if source==quote)
            expected_pool=expected_user+event.get('buyback_fee',0) if name.endswith('_v2') else event['quote_amount_out_without_lp_fee']
        if user_amount!=expected_user or pool_amount!=expected_pool:
            reasons.append('quote_transfer_or_fee_mismatch')

    balance_evidence={}
    for account,expected_mint,decimals in ((base,mint,6),(quote,SOL,9)):
        pre=before.get(account)
        post=after.get(account)
        delta=(sum((int(dest==account)-int(source==account))*n for source,dest,n in all_transfers)
               - sum(n for acc, n in all_burns if acc == account))
        side='base' if account==base else 'quote'
        if pre is None or post is None:
            reasons.append(side+'_vault_balance_missing')
            continue
        if pre[:2]!=(expected_mint,decimals) or post[:2]!=pre[:2] or post[2]-pre[2]!=delta:
            reasons.append(side+'_vault_balance_mismatch')
        balance_evidence[side]=dict(account=account,pre_raw=str(pre[2]),post_raw=str(post[2]),transfer_delta_raw=str(delta))
    return dict(verification='verified' if not reasons else 'unresolved', reasons=reasons,
                base_raw=str(quantity), user_quote_raw=str(user_amount), expected_user_quote_raw=str(expected_user),
                pool_quote_raw=str(pool_amount), expected_pool_quote_raw=str(expected_pool),
                direction='buy' if buy else 'sell', quote_mint=SOL, vault_balances=balance_evidence)


def decode_pool(tx, mint, pool):
    if not success(tx):
        return []
    tree=list(ordered_instructions(tx))
    before,after=token_balances(tx)
    transfers=[(lineage,transfer) for _,ix,lineage in tree if (transfer:=token_transfer(ix))]
    burns=[(lineage,burn) for _,ix,lineage in tree if (burn:=token_burn(ix))]
    all_transfers=[transfer for _,transfer in transfers]
    all_burns=[burn for _,burn in burns]
    calls={}
    emitted=defaultdict(list)
    orphan=[]
    parent_methods={}
    for path,ix,lineage in tree:
        if ix.get('programId')!=AMM:
            continue
        raw=b58d(ix.get('data',''))
        if raw.startswith(CPI):
            name=EVENTS.get(raw[8:16])
            if name is None:
                continue
            try:
                event=Reader(raw[16:]).fields(FIELDS[name],allow_suffix=True)
            except (ValueError,KeyError):
                event=None
            parent=lineage[-1] if lineage else None
            if parent in calls:
                emitted[parent].append((path,name,event))
            elif event and event.get('pool')==pool:
                orphan.append(dict(instruction=path,parent_instruction=parent,parent_method=parent_methods.get(parent),
                                   verification='unresolved',reasons=['swap_event_without_supported_parent']))
            continue
        spec=METHODS.get(raw[:8])
        if spec:
            parent_methods[path]=spec['name']
        if spec and spec['name'] in SWAPS:
            accounts=dict(zip(spec['accounts'],ix.get('accounts',[])))
            if accounts.get('pool')==pool:
                calls[path]=(spec['name'],accounts)
    rows=orphan
    for path,(method,accounts) in calls.items():
        matched=emitted[path]
        expected='BuyEvent' if (method.startswith('buy') or method == 'boost_buy_and_burn') else 'SellEvent'
        if len(matched)!=1 or matched[0][1]!=expected or matched[0][2] is None:
            rows.append(dict(instruction=path,method=method,verification='unresolved',reasons=['missing_or_ambiguous_cpi_event']))
            continue
        event_path,_,event=matched[0]
        local=[value for lineage,value in transfers if path in lineage]
        local_burns=[value for lineage,value in burns if path in lineage]
        try:
            result=validate_swap(method,accounts,event,local,all_transfers,before,after,mint,local_burns=local_burns,all_burns=all_burns)
        except (KeyError,TypeError,ValueError) as err:
            result=dict(verification='unresolved',reasons=['incomplete_swap_fields: ' + str(err)])
        rows.append(dict(instruction=path,event_instruction=event_path,method=method,**result))
    return rows


def report(db):
    rows=[]
    for case in partial_cases(db):
        mint=case['mint']
        pools=db.execute("SELECT DISTINCT substr(scope,6) FROM history WHERE mint=? AND scope LIKE 'pool:%'",(mint,)).fetchall()
        for pool, in pools:
            records=[]
            count=0
            no_swap=0
            for tx_row in db.execute("""
                SELECT DISTINCT x.signature,x.payload,x.chain_time,t.chain_time launched
                FROM token_txs j JOIN txs x USING(signature) JOIN tokens t USING(mint)
                WHERE j.mint=? AND j.scope IN (?, 'mint:window') AND x.failed=0
                ORDER BY x.slot,x.tx_index
            """,(mint,'pool:'+pool)):
                tx=json.loads(tx_row['payload'])
                count+=1
                try:
                    events=decode_pool(tx,mint,pool)
                except (ValueError,IndexError,KeyError,TypeError):
                    events=[dict(verification='unresolved',reasons=['unsupported_transaction_metadata'])]
                if not events:
                    no_swap+=1
                records.extend(dict(e,signature=tx_row['signature'],age=tx_row['chain_time']-tx_row['launched']) for e in events)
            rows.append(dict(mint=mint,name=case['name'],pool=pool,pilot_coverage='partial',source_transactions=count,
                             no_supported_swap=no_swap, counts=dict(Counter(x['verification'] for x in records)),
                             unresolved_reasons=dict(Counter(reason for x in records for reason in x['reasons'])),
                             first_minute=dict(Counter(x['verification'] for x in records if 0<=x['age']<60)),
                             swaps=records))
    return dict(scope='offline PumpSwap prototype over saved union of mint and pool references', partial_cases=partial_cases(db), pools=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        data=report(db)
    write_report(args.output,data)
    print(json.dumps([{k:v for k,v in row.items() if k!='swaps'} for row in data['pools']],indent=2))
