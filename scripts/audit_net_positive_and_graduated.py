#!/usr/bin/env python3
"""Offline Net-Positive & Graduated Launch Microstructure Audit Script (BL-05).

Runs strictly offline (0 RPC calls, 0 credits) across saved SQLite databases
and prints formatted audit tables and the Go / No-Go decision for batch-100-04.
"""

import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from suite.microstructure_diagnostic import run_bl05_diagnostic

def main():
    print("Running BL-05 Offline Microstructure Diagnostic...")
    diag = run_bl05_diagnostic()
    
    t1 = diag['track_1_audit']
    t2 = diag['track_2_audit']
    grad = diag['graduated_launches']
    comp = diag['group_comparison']
    rec = diag['batch_100_04_recommendation']

    print("\n" + "="*80)
    print("1. INVENTORY OF NET-POSITIVE LAUNCHES (> 0 bps Net Return at 0.05 SOL Realistic)")
    print("="*80)
    
    print(f"\n--- Track 1 Standard Benchmark Cohort (N = {t1['total_launches']}) ---")
    print(f"Total Launches with >=1 Profitable Horizon: {t1['net_positive_launches_count']} ({t1['net_positive_launches_count']/t1['total_launches']:.2%})")
    for item in t1['inventory']:
        s1 = "PASS" if item['survives_dt1'] else "FAIL"
        s5 = "PASS" if item['survives_dt5'] else "FAIL"
        print(f"  {item['batch']} | Ord {item['ordinal']:3d} | {item['mint']} | Horizon {item['horizon']:6s} | Gross: {item['gross_marginal_bps']:+8.2f} bps | Net(dt=0): {item['net_return_bps_dt0']:+8.2f} bps | Net(dt=1): {item['net_return_bps_dt1']:+8.2f} ({s1}) | Net(dt=5): {item['net_return_bps_dt5']:+8.2f} ({s5})")

    print(f"\n--- Track 2 Piecewise Recovered Active Cohort (N = {t2['total_launches']}) ---")
    print(f"Total Launches with >=1 Profitable Horizon: {t2['net_positive_launches_count']} ({t2['net_positive_launches_count']/t2['total_launches']:.2%})")
    for item in t2['inventory']:
        s1 = "PASS" if item['survives_dt1'] else "FAIL"
        s5 = "PASS" if item['survives_dt5'] else "FAIL"
        print(f"  {item['batch']} | Ord {item['ordinal']:3d} | {item['mint']} | Horizon {item['horizon']:6s} | Gross: {item['gross_marginal_bps']:+8.2f} bps | Net(dt=0): {item['net_return_bps_dt0']:+8.2f} bps | Net(dt=1): {item['net_return_bps_dt1']:+8.2f} ({s1}) | Net(dt=5): {item['net_return_bps_dt5']:+8.2f} ({s5})")

    print("\n" + "="*80)
    print("2. EARLY FEATURE COMPARISON (30s and 60s)")
    print("="*80)
    for age in (30, 60):
        k = f'age_{age}'
        print(f"\n--- Features at {age}s ---")
        ga = comp[k]['group_a_net_positive']
        gb = comp[k]['group_b_graduated_combined']
        gb_c = comp[k]['group_b_graduated_curve_alone']
        gc = comp[k]['group_c_net_negative']
        
        metrics = [
            ('Trades (Count)', 'trades'),
            ('Non-Creator Buyers (Count)', 'non_creator_buyers'),
            ('Top Buyer Fraction (Ratio)', 'top_buyer_fraction'),
            ('Creator Net SOL', 'creator_net_sol'),
            ('Prior-Buyer Sell SOL', 'prior_buyer_sell_sol'),
            ('Gross Buy Volume (SOL)', 'buy_volume_sol'),
            ('Gross Sell Volume (SOL)', 'sell_volume_sol'),
        ]
        print(f"{'Metric':<28} | {'Group a (Net-Pos)':<18} | {'Group b (Grad Comb)':<19} | {'Group b (Curve)':<17} | {'Group c (Net-Neg)':<18}")
        print("-" * 110)
        for label, m_key in metrics:
            a_val = f"{ga[m_key]['median']} ({ga[m_key]['mean']})"
            b_val = f"{gb[m_key]['median']} ({gb[m_key]['mean']})"
            bc_val = f"{gb_c[m_key]['median']} ({gb_c[m_key]['mean']})"
            c_val = f"{gc[m_key]['median']} ({gc[m_key]['mean']})"
            print(f"{label:<28} | {a_val:<18} | {b_val:<19} | {bc_val:<17} | {c_val:<18}")

    ff = diag.get('filter_falsification', {})
    if ff:
        print("\n" + "="*80)
        print("3. FILTER FALSIFICATION AUDIT (Testing Group a Thresholds on Track 2 N=87)")
        print("="*80)
        for age in (30, 60):
            k = f'age_{age}'
            item = ff[k]
            print(f"At {age}s (Thresholds: NCB >= 80, TBF <= 0.15, Buy Vol >= 30 SOL):")
            print(f"  Selected Launches: {item['selected_launches_count']}")
            print(f"  Loss at +60s:  {item['loss_count_at_plus_60']} / {item['selected_launches_count']} ({item['loss_rate_at_plus_60']}%)")
            print(f"  Loss at +180s: {item['loss_count_at_plus_180']} / {item['selected_launches_count']} ({item['loss_rate_at_plus_180']}%)")

    amm_res = diag.get('post_graduation_amm_returns', {})
    if amm_res:
        print("\n" + "="*80)
        print("4. POST-GRADUATION PUMPSWAP AMM NET-RETURN CHECK (N = 4 Graduated Launches)")
        print("="*80)
        for pool in amm_res['pools']:
            print(f"\n  {pool['batch']} | Ord {pool['ordinal']:3d} | Mint: {pool['mint']} | Pool: {pool['pool']}")
            print(f"  Max Verified History Age: {pool['max_verified_age']}s (Page Cap: {pool['page_cap_ceiling_age']}s)")
            for chk_label, chk in pool['checkpoints'].items():
                if chk['status'] == 'supported':
                    print(f"    {chk_label:14s}: Gross = {chk['gross_marginal_bps']:+8.2f} bps | Net = {chk['net_return_bps']:+8.2f} bps | PnL = {chk['net_pnl_sol']:+.6f} SOL")
                else:
                    print(f"    {chk_label:14s}: unavailable ({chk['reason']})")
        print("\n  Early Horizon Loss Summary:")
        for chk_label, s in amm_res['summary_early'].items():
            print(f"    {chk_label:14s}: {s['loss_count']} / {s['total_tested']} losses ({s['loss_rate']}%), {s['unavailable_count']} unavailable")
        print(f"\n  AMM Evaluation Verdict: {amm_res['verdict']}")

    print("\n" + "="*80)
    print("5. BATCH-100-04 GO / NO-GO RECOMMENDATION & FORMAL CLOSURE")
    print("="*80)
    print(f"Decision: {rec['recommendation']}")
    print(f"Positive-EV Hypothesis Identified: {rec['falsifiable_positive_ev_hypothesis_exists']}")
    print(f"Summary: {rec['summary']}")
    print("\nFalsification Reasons:")
    for idx, r in enumerate(rec['reasons'], 1):
        print(f"  {idx}. {r}")
    print("="*80 + "\n")

if __name__ == '__main__':
    main()
