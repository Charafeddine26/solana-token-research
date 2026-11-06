"""Offline replay of tracked fixtures and explicitly supplied read-only cache databases."""

import argparse
from collections import Counter
from contextlib import closing
from dataclasses import asdict, is_dataclass
import json
from pathlib import Path
import sqlite3

from suite.decode import ZERO, sig
from suite.execution_model import _fee_amounts
from suite.execution_observed import replay_observed_v3

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures'


def _transactions(db):
    for method, raw in db.execute(
        "SELECT method, result FROM cache WHERE method IN (?, ?) ORDER BY received, key",
        ('getTransaction', 'getTransactionsForAddress'),
    ):
        value = json.loads(raw)
        if method == 'getTransactionsForAddress':
            yield from (value or {}).get('data', [])
        elif isinstance(value, dict) and 'transaction' in value:
            yield value


def audit(path):
    counts = Counter()
    seen = set()
    rounding_example = None
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        for tx in _transactions(db):
            if not isinstance(tx, dict) or 'transaction' not in tx:
                counts['non_full_page_rows'] += 1
                continue
            signature = sig(tx)
            if signature in seen:
                continue
            seen.add(signature)
            for result in replay_observed_v3(tx):
                label = result.get('instruction', 'unavailable_invocation')
                counts[f"{label} / {result['status']}"] += 1
                counts.update(result['reasons'])
                if result['status'] == 'supported' and result['side'] == 'buy':
                    recomputed = _fee_amounts(result['gross_lamports'], *result['rates_bps'])
                    if recomputed != result['fees_lamports']:
                        counts['buys_requiring_pre_adjustment_fees'] += 1
                        if rounding_example is None:
                            rounding_example = result
    return dict(database=str(path), unique_transactions=len(seen),
                counts=dict(sorted(counts.items())), rounding_example=rounding_example)



def fixture_cash_check(tx, result):
    # The tracked pair has exactly one top-level trade per transaction, and
    # its remaining cash movements are parsed System instructions and the fee.
    message = tx['transaction']['message']
    meta = tx['meta']
    deltas = {key['pubkey']: post - pre for key, pre, post in
              zip(message['accountKeys'], meta['preBalances'], meta['postBalances'], strict=True)}
    user = result['user']
    deposits = other_transfers = 0
    for ix in message['instructions']:
        if ix['programId'] != ZERO:
            continue
        parsed = ix['parsed']
        info = parsed['info']
        if parsed['type'] == 'advanceNonce':
            continue
        if info.get('source') != user:
            raise ValueError('Unexpected fixture System instruction')
        if parsed['type'] == 'createAccountWithSeed':
            deposits += info['lamports']
        elif parsed['type'] == 'transfer':
            other_transfers += info['lamports']
        else:
            raise ValueError('Unmodeled fixture System instruction')
    buy = result['side'] == 'buy'
    buyback = result['fees_lamports']['buyback_in_protocol']
    signed_trade = -result['trade_lamports'] if buy else result['trade_lamports']
    expected_user = signed_trade - meta['fee'] - deposits - other_transfers
    expected_curve = -signed_trade - buyback
    return dict(user_delta=deltas[user], expected_user_delta=expected_user,
                curve_delta=deltas[result['curve']], expected_curve_delta=expected_curve,
                buyback_delta=deltas[result['buyback_recipient']], expected_buyback_delta=buyback,
                token_account_deposit=deposits, other_system_transfers=other_transfers,
                reconciled=(deltas[user] == expected_user and deltas[result['curve']] == expected_curve
                            and deltas[result['buyback_recipient']] == buyback))


def _json(value):
    if is_dataclass(value):
        return asdict(value)
    raise TypeError(type(value).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', action='append', default=[], type=Path)
    args = parser.parse_args()
    fixtures = json.loads((FIXTURES / 'live-v3.json').read_bytes())
    buy, = replay_observed_v3(fixtures[0]['transaction'])
    # Verify the sell against the saved buy's post-state as an additional anchor.
    sell, = replay_observed_v3(fixtures[1]['transaction'], {'2': buy['post_reserves']})
    cash = [fixture_cash_check(fixture['transaction'], result)
            for fixture, result in zip(fixtures, (buy, sell), strict=True)]
    print(json.dumps(dict(fixtures=[buy, sell], fixture_cash_checks=cash,
                          archives=[audit(p) for p in args.database]), default=_json, indent=2))
    if not all(check['reconciled'] for check in cash):
        parser.exit(1, 'Saved fixture balance reconciliation failed\n')


if __name__ == '__main__':
    main()
