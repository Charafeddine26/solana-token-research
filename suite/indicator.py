"""Versioned, deterministic research rules and comparisons."""
from collections import Counter
from statistics import median

from .prospective import distribution

VERSION = 'indicator-v1.0.0'
PAPER_VERSION = 'pump-shadow-v1.0.0'
WINDOWS = {30: ((15,29),), 60: ((31,45),(45,59))}
PAPER = dict(version=PAPER_VERSION, position_lamports=50_000_000, entry_delay_seconds=5,
             exit_delay_seconds=5, horizons=(60,180), network_fee_per_leg_lamports=5_000,
             priority_fee_lamports=0, tip_lamports=0, compatible_token_account_assumed=True,
             route='same verified SOL curve', portfolio='not simulated',
             market_path='recorded path remains exogenous to the hypothetical fills')
DEFINITION = dict(version=VERSION, windows=WINDOWS, snapshot_lead_seconds=.5,
                  subscription_warmup_seconds=5, heartbeat_age_seconds=10,
                  rule_30='watch after verified data eligibility',
                  rule_60='paper_entry_candidate if both net flows > 0 and at least 5 distinct non-creator buyers across both windows; avoid if both net flows < 0; watch otherwise',
                  rationale='Equal fourteen-second bins leave a one-second delivery and decision margin. Later windows allow data eligibility after an early startup gap while preserving the original opening study.',
                  paper=PAPER)


def behavior(events, creator, birth, windows):
    """Only the caller-approved, timely input set is considered."""
    known_buyers = set()
    all_buyers = set()
    bins = []
    for low, high in windows:
        buys, sells = Counter(), Counter()
        repeats, exits = Counter(), Counter()
        creator_flow = 0
        buy_count = sell_count = 0
        repeat_count = exit_count = 0
        for event in events:
            if not low <= event['event_timestamp']-birth < high:
                continue
            address, amount = event['address'], int(event['curve_lamports'])
            if event['kind']=='buy':
                if address in known_buyers:
                    repeats[address] += amount
                    repeat_count += 1
                known_buyers.add(address)
                all_buyers.add(address)
                buys[address] += amount
                buy_count += 1
                creator_flow += amount if address==creator else 0
            else:
                if address in known_buyers:
                    exits[address] += amount
                    exit_count += 1
                sells[address] += amount
                sell_count += 1
                creator_flow -= amount if address==creator else 0
        buy_sol,sell_sol = sum(buys.values()),sum(sells.values())
        bins.append(dict(age_start=low,age_end=high,buy_count=buy_count,sell_count=sell_count,
                         buying_addresses=len(buys),selling_addresses=len(sells),
                         buy_lamports=buy_sol,sell_lamports=sell_sol,net_lamports=buy_sol-sell_sol,
                         top_buy_address_fraction=max(buys.values())/buy_sol if buy_sol else None,
                         repeat_buy_addresses=len(repeats),repeat_buy_lamports=sum(repeats.values()),
                         repeat_buy_count=repeat_count,prior_buyer_sell_addresses=len(exits),
                         prior_buyer_sell_lamports=sum(exits.values()),prior_buyer_sell_count=exit_count,
                         creator_net_lamports=creator_flow if creator else None))
    return dict(bins=bins, non_creator_buyers=len(all_buyers-{creator}) if creator else None,
                net_acceleration_lamports=bins[1]['net_lamports']-bins[0]['net_lamports'] if len(bins)==2 else None)


def assess(age, features, blockers):
    if blockers:
        return 'insufficient_data', blockers
    if age==30:
        return 'watch', ['eligible descriptive checkpoint']
    flows = [b['net_lamports'] for b in features['bins']]
    if all(v>0 for v in flows) and features['non_creator_buyers']>=5:
        return 'paper_entry_candidate', ['positive flow in both v1 bins', 'at least five verified non-creator buying addresses']
    if all(v<0 for v in flows):
        return 'avoid', ['negative net flow in both v1 bins']
    return 'watch', ['v1 participation and flow conditions did not trigger']


def comparison(launches, decisions, outcomes, audits=None):
    """Each launch contributes at most once to each checkpoint/horizon stratum."""
    audits = audits or {}
    rows = []
    for age in WINDOWS:
        cohort = [(mint,decisions.get((mint,age),{})) for mint in launches]
        eligible = [(m,d) for m,d in cohort if d.get('availability')=='on_time' and
                    d.get('signal')!='insufficient_data']
        verified = [(m,d) for m,d in eligible if audits.get((m,age),{}).get('input_coverage')=='verified']
        groups = {'all_enrolled':cohort,'on_time_baseline':eligible,'reference_verified_baseline':verified}
        for signal in ('paper_entry_candidate','watch','avoid'):
            groups[signal] = [(m,d) for m,d in eligible if d['signal']==signal]
            groups['reference_verified_'+signal] = [(m,d) for m,d in verified if d['signal']==signal]
        groups['unavailable'] = [(m,d) for m,d in cohort if (m,d) not in eligible]
        for horizon in PAPER['horizons']:
            for name, members in groups.items():
                states = [outcomes.get((m,age,horizon),{}) for m,_ in members]
                prices = [r['price'] for r in states if 'price' in r]
                verified_moves = [r['change_bps'] for r in prices if 'change_bps' in r]
                paper = [r['execution'] for r in states if 'execution' in r]
                nets = [r['net_return'] for r in paper if r['status']=='modeled']
                missing = Counter(p.get('reason',p['status']) for p in prices if 'change_bps' not in p)
                missing['pending'] += len(members)-len(prices)
                paper_missing = Counter(p.get('reason',p['status']) for p in paper if p['status']!='modeled')
                paper_missing['pending'] += len(members)-len(paper)
                rows.append(dict(age=age,horizon=horizon,group=name,enrolled=len(cohort),count=len(members),
                    directions=dict(Counter(p['price_direction'] for p in prices if 'price_direction' in p)),
                    price_bps=distribution(verified_moves),price_missing=dict(+missing),
                    shadow_return=distribution(nets),shadow_missing=dict(+paper_missing),
                    leave_one_out_median_bps=([min(median(verified_moves[:i]+verified_moves[i+1:]) for i in range(len(verified_moves))),
                                              max(median(verified_moves[:i]+verified_moves[i+1:]) for i in range(len(verified_moves)))]
                                             if len(verified_moves)>1 else None),
                    repeated_creators=dict(Counter(launches[m]['creator'] for m,_ in members
                                                  if launches[m].get('creator')))))
    return rows
