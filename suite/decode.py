"""Pinned Pump IDL, Anchor self-CPI event data, and RPC-parsed SPL instructions."""
import json
from .store import ROOT

VERSION='pump-639b87f/2'
IDL=json.loads((ROOT/'fixtures/pump-idl.json').read_text())
PUMP=IDL['address']
SOL='So11111111111111111111111111111111111111112'
ZERO='11111111111111111111111111111111'
TOKEN='TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
TOKEN22='TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'
ALPHABET='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
CPI=bytes.fromhex('e445a52e51cb9a1d')
INSTRUCTIONS={bytes(x['discriminator']):x for x in IDL['instructions']}
EVENTS={bytes(x['discriminator']):x['name'] for x in IDL['events']}
TYPES={x['name']:x['type']['fields'] for x in IDL['types'] if x['type']['kind']=='struct'}
TRADES={'buy','sell','buy_exact_sol_in','buy_v2','sell_v2','buy_exact_quote_in_v2',
        'buy_v3','sell_v3','buy_exact_quote_in_v3'}

def b58d(s):
    n=0
    for c in s:
        n=n*58+ALPHABET.index(c)
    return bytes(len(s)-len(s.lstrip('1')))+n.to_bytes((n.bit_length()+7)//8,'big')

def b58e(b):
    n=int.from_bytes(b,'big')
    s=''
    while n:
        n,r=divmod(n,58)
        s=ALPHABET[r]+s
    return '1'*(len(b)-len(b.lstrip(b'\0')))+s

def valid(s,size):
    return isinstance(s,str) and 0<len(s)<=size*2 and all(c in ALPHABET for c in s) and len(b58d(s))==size

class Reader:
    def __init__(self,data):
        self.data,self.pos=data,0
    def take(self,n):
        if n<0 or self.pos+n>len(self.data):
            raise ValueError('truncated field')
        s=self.data[self.pos:self.pos+n]
        self.pos+=n
        return s
    def get(self,t):
        if t=='pubkey':
            return b58e(self.take(32))
        if t in ('u64','i64','u32','u16','u8'):
            return int.from_bytes(self.take(int(t[1:])//8),'little',signed=t=='i64')
        if t=='bool':
            x=self.get('u8')
            if x not in (0,1):
                raise ValueError('invalid bool')
            return bool(x)
        if t=='string':
            return self.take(self.get('u32')).decode()
        if isinstance(t,dict) and 'vec' in t:
            n=self.get('u32')
            if n>1000: raise ValueError('oversized vector')
            return [self.get(t['vec']) for _ in range(n)]
        if isinstance(t,dict) and 'defined' in t:
            return self.fields(TYPES[t['defined']['name']])
        raise ValueError('unsupported IDL type')
    def fields(self,fields,allow_suffix=False):
        result={}
        for f in fields:
            if allow_suffix and self.pos==len(self.data):
                break
            result[f['name']]=self.get(f['type'])
        return result

def sig(tx):
    return tx['transaction']['signatures'][0]

def success(tx):
    meta=tx.get('meta')
    return isinstance(meta,dict) and 'err' in meta and meta['err'] is None

def instructions(tx):
    meta=tx.get('meta') or {}
    children={g['index']:g['instructions'] for g in meta.get('innerInstructions') or []}
    for n,ix in enumerate(tx['transaction']['message']['instructions']):
        yield str(n),ix
        for j,child in enumerate(children.get(n,[])):
            yield f'{n}.{j}',child

def pump_instruction(ix):
    data=b58d(ix.get('data',''))
    spec=INSTRUCTIONS.get(data[:8])
    if not spec:
        return None,{},data
    return spec['name'],dict(zip((x['name'] for x in spec['accounts']),ix.get('accounts',[]))),data

def event_data(data):
    if not data.startswith(CPI):
        return None,{}
    name=EVENTS.get(data[8:16])
    if name is None:
        return None,{}
    return name,Reader(data[16:]).fields(TYPES[name],allow_suffix=True)

def creation_events(tx,mint):
    return [v for _,i in instructions(tx) if i['programId']==PUMP
            for n,v in [event_data(b58d(i.get('data','')))] if n=='CreateEvent' and v.get('mint')==mint]

def launch_info(tx,mint):
    """Evidence-backed labels for the registry, including excluded creations."""
    try:
        found=creation_events(tx,mint) if success(tx) else []
    except (ValueError,KeyError,IndexError,TypeError,AttributeError):
        found=[]
    if len(found)!=1:
        return None
    v=found[0]
    quote=v.get('quote_mint')
    return {'launchpad':'Pump','quote_asset':'SOL' if quote in (SOL,ZERO) else ('SPL' if quote else None),
            'quote_mint':quote,'token_program':v.get('token_program'),'mayhem':v.get('is_mayhem_mode'),
            'cashback':v.get('is_cashback_enabled'),'holder_reward':v.get('is_holder_reward'),
            'creator_fee_bps':v.get('creator_fee_bps'),'source':'finalized Pump CreateEvent CPI'}

def creation(tx,mint,curve_hint):
    if not success(tx) or not isinstance(tx.get('blockTime'),int) or not isinstance(tx.get('slot'),int):
        raise ValueError('Creation failed or lacks finalized chain time')
    matched=[]
    for _,ix in instructions(tx):
        if ix['programId']!=PUMP: continue
        name,a,data=pump_instruction(ix)
        if name=='create_v2' and a.get('mint')==mint:
            fields=Reader(data[8:]).fields(INSTRUCTIONS[data[:8]]['args'][:5])
            matched.append((a,fields))
    if len(matched)!=1: raise ValueError('Expected one Pump create_v2 for exact mint')
    a,f=matched[0]
    if a.get('bonding_curve')!=curve_hint or a.get('token_program')!=TOKEN22 or f['is_mayhem_mode']:
        raise ValueError('Curve, token program or mode outside supported population')
    creates=creation_events(tx,mint)
    if len(creates)!=1: raise ValueError('Missing unique Pump CreateEvent')
    e=creates[0]
    if (e.get('quote_mint') not in (SOL,ZERO) or e.get('creator')!=f['creator'] or e.get('bonding_curve')!=curve_hint
        or e.get('is_mayhem_mode') is not False or e.get('is_cashback_enabled') is not False or e.get('is_holder_reward') is True):
        raise ValueError('Unsupported quote/reward variant or create evidence mismatch')
    decs={i['parsed']['info'].get('decimals') for _,i in instructions(tx)
          if i['programId']==TOKEN22 and i.get('parsed',{}).get('type') in ('initializeMint','initializeMint2')
          and i['parsed']['info'].get('mint')==mint}
    if decs!={6}: raise ValueError('Expected verified six-decimal mint')
    return dict(curve=curve_hint,curve_ata=a['associated_bonding_curve'],creator=f['creator'],
        chain_time=tx['blockTime'],slot=tx['slot'],tx_index=tx.get('transactionIndex'),
        decimals=6,variant='Pump create_v2 / standard SPL Token-2022',quote='SOL')

def movements(tx,mint):
    """Pre/post token-account snapshots. Missing owner or amount remains unknown."""
    m=tx['meta']
    keys=tx['transaction']['message']['accountKeys']
    old,new=[{i['accountIndex']:i for i in m.get(k) or [] if i['mint']==mint}
             for k in ('preTokenBalances','postTokenBalances')]
    for ix in sorted(old.keys()|new.keys()):
        pre,post=old.get(ix),new.get(ix)
        # A missing side is not silently interpreted as a zero balance.
        def snapshot(x):
            return None if x is None else dict(owner=x.get('owner'),amount=x['uiTokenAmount']['amount'],decimals=x['uiTokenAmount']['decimals'])
        key=keys[ix]
        yield dict(account=key['pubkey'] if isinstance(key,dict) else key,pre=snapshot(pre),post=snapshot(post))

def decode(tx,t):
    mint,curve=t['mint'],t['curve']
    if not success(tx):
        return [('tx',0,'failed' if (tx.get('meta') or {}).get('err') is not None else 'unresolved',
                 {'error':(tx.get('meta') or {}).get('err')})]
    entries=list(instructions(tx))
    by_id=dict(entries)
    parents={}
    stack={}
    for ixid,ix in entries:
        depth=1 if '.' not in ixid else ix.get('stackHeight')
        if depth==1:
            stack={1:ixid}
        elif type(depth) is int and depth>=2:
            stack={k:v for k,v in stack.items() if k<depth}
            parents[ixid]=stack.get(depth-1)
            stack[depth]=ixid
        else:
            parents[ixid]=None
            stack={k:v for k,v in stack.items() if k==1}
    token_accounts={}
    for snap in movements(tx,mint):
        token_accounts[snap['account']]=(snap['post'] or snap['pre'])['decimals']
    for _,ix in entries:
        p=ix.get('parsed')
        p=p if isinstance(p,dict) else {}
        info=p.get('info',{})
        if ix['programId'] in (TOKEN,TOKEN22) and p.get('type','').startswith('initializeAccount') and info.get('mint')==mint:
            token_accounts[info['account']]=t['decimals']
    rows=[]
    matched={}
    trade_calls={}
    for ordinal,(ixid,ix) in enumerate(entries):
        pid=ix['programId']
        p=ix.get('parsed')
        p=p if isinstance(p,dict) else {}
        info=p.get('info',{})
        typ=p.get('type')
        def add(kind, detail):
            rows.append((ixid,ordinal,kind,detail))
        if pid==PUMP:
            name,a,raw=pump_instruction(ix)
            addressed=(a.get('mint',a.get('base_mint'))==mint and a.get('bonding_curve')==curve)
            if name in TRADES and addressed:
                trade_calls[ixid]=(ordinal,name)
                continue
            if raw.startswith(CPI):
                try:
                    ename,e=event_data(raw)
                except (ValueError,KeyError):
                    ename,e=None,{}
                parent=parents.get(ixid)
                if ename=='TradeEvent' and e.get('mint')==mint:
                    if parent is None or parent not in trade_calls:
                        add('unresolved',{'reason':'Trade event has no matching supported Pump invocation'})
                        continue
                    trade_name,a,_=pump_instruction(by_id[parent])
                    is_buy=trade_name.startswith('buy')
                    if (e.get('user')!=a.get('user') or e.get('is_buy')!=is_buy or e.get('mayhem_mode') is not False
                        or a.get('quote_mint',SOL) not in (SOL,ZERO) or e.get('quote_mint') not in (SOL,ZERO)
                        or e.get('quote_amount')!=e.get('sol_amount') or not {'fee','creator_fee','token_amount'}<=e.keys()):
                        add('unresolved',{'reason':'Unsupported trade event variant or mismatch','instruction':trade_name})
                        continue
                    matched[parent]=matched.get(parent,0)+1
                    gross=e['quote_amount']
                    fees=e['fee']+e['creator_fee']
                    add('buy' if is_buy else 'sell',dict(address=e['user'],mint=mint,curve=curve,instruction=trade_name,
                          parent=parent,token_raw=str(e['token_amount']),decimals=t['decimals'],quote='SOL',
                          curve_lamports=str(gross),protocol_fee_lamports=str(e['fee']),creator_fee_lamports=str(e['creator_fee']),
                          buyback_fee_lamports=str(e.get('buyback_fee',0)),
                          quote_with_protocol_fees_lamports=str(gross+fees if is_buy else gross-fees),
                          virtual_sol_lamports=str(e['virtual_quote_reserves']) if 'virtual_quote_reserves' in e else None,
                          virtual_token_raw=str(e['virtual_token_reserves']),real_sol_lamports=str(e['real_sol_reserves']),
                          real_token_raw=str(e['real_token_reserves']),creator=e['creator'],
                          is_launch_creator=e['user']==t['creator'],event_timestamp=e['timestamp'],source='Pump TradeEvent CPI'))
                elif ename=='CreateEvent' and e.get('mint')==mint:
                    add('creation',{'creator':e['creator'],'curve':curve,'event_timestamp':e['timestamp'],
                         'supply_raw':str(e['token_total_supply']),'decimals':t['decimals'],'source':'Pump CreateEvent CPI'})
                elif ename in ('CompleteEvent','CompletePumpAmmMigrationEvent','PostCompleteBuyEvent') and e.get('mint')==mint:
                    kind={'CompleteEvent':'curve_complete','CompletePumpAmmMigrationEvent':'migration',
                          'PostCompleteBuyEvent':'unsupported_pool_fill'}[ename]
                    add(kind,{k:(str(v) if type(v) is int and k!='timestamp' else v) for k,v in e.items()}|{'source':ename})
                elif ename in ('SweepBondingCurveFeeEvent','DistributeCreatorFeesEvent') and e.get('mint')==mint and e.get('bonding_curve')==curve:
                    amount=e.get('amount',e.get('distributed'))
                    add('fee_collection',dict(recipient=e.get('recipient'),bucket=e.get('bucket'),raw_quote_amount=str(amount),
                        quote_mint=e.get('quote_mint'),mint_attribution='event names exact mint and curve',source=ename))
                elif ename=='CollectCreatorFeeEvent':
                    a=(pump_instruction(by_id[parent])[1] if parent and by_id[parent]['programId']==PUMP else {})
                    add('fee_collection',dict(recipient=e.get('creator'),vault=a.get('creator_vault'),
                          raw_quote_amount=str(e['creator_fee']),quote_mint=e.get('quote_mint'),
                          mint_attribution='unresolved: vault may aggregate multiple launches',source=ename))
                elif ename is None and (curve in ix.get('accounts',[]) or any(x[1] for x in trade_calls.values())):
                    add('unresolved',{'reason':'Unknown or malformed Pump CPI event'})
                continue
            if addressed and name in ('migrate','migrate_v2'):
                add('migration_instruction',{'pool':a.get('pool'),'quote_mint':a.get('quote_mint',SOL),'source':name})
            elif name=='extend_account' and a.get('account')==curve:
                add('curve_account_extension',{'source':'Pump extend_account','account':curve})
            elif addressed and name in ('sweep_creator_fee','sweep_protocol_fee','distribute_creator_fees','distribute_creator_fees_v2'):
                # Note: Fee sweeps change real curve SOL balance and unmodeled fee distributions
                # break the reserve timeline. Emitted as fee_instruction, which is actively enforced
                # in BARRIERS as both a marginal-price reconstruction barrier and an execution limitation.
                add('fee_instruction',{'source':name,'recipient':a.get('recipient'),'curve':curve,
                    'amount_status':'See exact-mint fee event if present'})
            elif addressed and name in ('migrate_bonding_curve_creator','set_creator','set_metaplex_creator'):
                add('curve_creator_config',{'source':name,'curve':curve,'note':'Launch creator is kept as a separate historical identity'})
            elif curve in ix.get('accounts',[]) and name not in ('create','create_v2'):
                add('unresolved',{'reason':'Other Pump instruction touches curve','instruction':name})
            elif name=='collect_creator_fee':
                # No mint linkage from the shared creator vault. Emitted event retained if present.
                pass
        elif pid in (TOKEN,TOKEN22) and typ in ('transfer','transferChecked','burn','burnChecked','mintTo','mintToChecked'):
            src=info.get('source') or (info.get('account') if typ.startswith('burn') else None)
            dst=info.get('destination') or (info.get('account') if typ.startswith('mintTo') else None)
            if info.get('mint') not in (None,mint) or (info.get('mint') is None and src not in token_accounts and dst not in token_accounts):
                continue
            amount=info.get('tokenAmount',{}).get('amount',info.get('amount'))
            dec=info.get('tokenAmount',{}).get('decimals',t['decimals'])
            if str(amount).isdigit() and dec==t['decimals']:
                add('transfer' if typ.startswith('transfer') else ('burn' if typ.startswith('burn') else 'mint_supply'),
                    dict(source_account=src,destination_account=dst,authority=info.get('authority') or info.get('mintAuthority'),
                         token_raw=str(amount),decimals=dec,source='RPC parsed '+typ))
            else:
                add('unresolved',{'reason':'Token instruction amount or decimals unavailable'})
        elif pid in (TOKEN,TOKEN22) and not p and (
                mint in ix.get('accounts',[]) or any(a in token_accounts for a in ix.get('accounts',[]))):
            add('unresolved',{'reason':'Unparsed token instruction touches mint or observed account'})
    for ixid,(ordinal,name) in trade_calls.items():
        if matched.get(ixid,0)!=1:
            if matched.get(ixid,0)>1:
                # A single invocation with unexpected multiple trade events is not a reliable volume label.
                rows=[r for r in rows if not (r[2] in ('buy','sell') and r[3]['parent']==ixid)]
            rows.append((ixid,ordinal,'unresolved',dict(reason='Expected exactly one supported TradeEvent per invocation',instruction=name)))
    return sorted(rows,key=lambda x:x[1])
