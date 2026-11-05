"""Archived reference evidence, separate from live discovery and cohort denominators."""
import json
from .decode import creation,decode,sig
from .store import ROOT

MINT='5swCxtB6Y1kC5EWzrmACxw6qsnJSk3vWdJuWr7qHpump'
CURVE='wpDoDjCYcfRUMtNcYuvs7MUR2X9jkyTmCs7XLf2w7xq'

def opening():
    evidence=json.loads((ROOT/'fixtures/pump10-opening.json').read_text())
    txs=evidence['response']['result']['data']
    t=creation(txs[0],MINT,CURVE)|{'mint':MINT}
    rows=[]
    for tx in txs:
        for identity,_,kind,d in decode(tx,t):
            if kind=='buy':
                rows.append(dict(signature=sig(tx),slot=tx['slot'],index=tx['transactionIndex'],identity=identity)|d)
    return dict(name='PUMP10',mint=MINT,creation=t,buys=rows,source_received=evidence['received_at'],
       archived_creator_swap_lamports='1482201719',
       scope='Three archived transactions; no claim of complete history or independently controlled wallets.')

def raw(signature):
    evidence=json.loads((ROOT/'fixtures/pump10-opening.json').read_text())
    return next((t for t in evidence['response']['result']['data'] if sig(t)==signature),None)
