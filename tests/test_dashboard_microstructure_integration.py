"""Offline unit tests for /contract-audit and /indicator microstructure & friction integration.

Verifies:
1. /contract-audit?mint=<mint> and /api/contract-audit?mint=<mint> render:
   - Microstructure Risk & Red-Flag Card (30s and 60s) with Cohort & Track classification
     and all 5 explicit red-flag indicators.
   - Track 2 Piecewise Recovered Features, Epoch Transitions, and Outcomes (including
     Post-Graduation PumpSwap AMM outcomes).
   - Parameterized 0.05 SOL Net-of-Friction Simulation Table (Optimistic, Realistic,
     Pessimistic at dt = 0s, 1s, 5s) alongside Unavailable certified execution.
   Tested across:
   - Track 1 Zero-Barrier Benchmark launch
   - Track 2 Piecewise Recovered Active launch
   - Track 2 Graduated AMM Pool launch
   - Track 2 Behavior-Only and Unverified Partial launches
2. /indicator and /api/indicator render the Gate 3 / Gate 4 Empirical Falsification &
   Closure Banner (BL-04 0.00% win rate, BL-05 91.7%–100% filter loss rate, BL-06 AMM
   check & Gate 3 NO-GO decision) with live start controls disabled by default.
3. Zero provider RPC calls, zero Helius credits, and zero external sockets.
"""

from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from suite import audit_jobs, dashboard, indicator_dashboard, knowledge_dashboard, operator_dashboard, operator_status
from suite.store import ROOT

TRACK1_MINT = '6qzkgR8B5yfv8SiF11TmbKoHF5xbmZaffrwAnSZic95A'       # batch-100-01 Ord 2
TRACK2_REC_MINT = '9PWNbck73WAsGsKEw3Audd8nZeyJ6FoDXMLpuYPkpump'   # batch-100-01 Ord 17
TRACK2_WIN_MINT = 'ESpaw163sCWfjP8FAv3LheqGQNUge1XbiCn9xKuipump'   # batch-100-02 Ord 42
GRADUATED_MINT_1 = '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump'  # batch-100-01 Ord 7
GRADUATED_MINT_2 = '3RWWrY7FcyikEb9V2PFxR7PCBJU6ZW9kkE6pTSYqpump'  # batch-100-02 Ord 106
BEHAVIOR_ONLY_MINT = '6Ryd5HC879Nf49kjp4QPkived3ynBvoEwmhGyN4dpump'  # batch-100-01 Ord 153
UNVERIFIED_MINT = '9z78J8Sn74ztvBKoJBJnwvqexNS1xXPau1FXFTL8pump'   # batch-100-01 Ord 44
CHECKOUT_MINT = '6wUjy47VR2hRdWLLMchYVDR2y4AJiFKMPiS82AZnpump'     # operational-checkout-02 Ord 1
FINALIZED_MINT = '5d4wTq6HRRx7K3HJiFAQYnHaci6r6kQHwsnLyLyf47xy'    # finalized-checkout-01 Ord 6


class DashboardMicrostructureIntegrationTests(unittest.TestCase):

    def test_track_1_launch_contract_audit_json_and_html(self):
        """Verify Track 1 launch renders Risk Card and 0.05 SOL friction simulation table."""
        payload = knowledge_dashboard.data(TRACK1_MINT)
        self.assertTrue(payload['found'])
        self.assertIn('microstructure_risk_card', payload)
        self.assertIn('parameterized_execution_005_sol', payload)

        card = payload['microstructure_risk_card']
        self.assertEqual(card['cohort_track_classification'], 'Track 1 Zero-Barrier Benchmark')
        self.assertEqual(card['batch'], 'batch-100-01')
        self.assertEqual(card['ordinal'], 2)
        self.assertIsNone(card['predictive_buy_recommendation'])
        self.assertFalse(card['live_scoring_enabled'])
        self.assertFalse(card['positive_ev_claim'])
        self.assertEqual(card['certified_execution_status'], 'Unavailable')

        # Check 30s and 60s red flags
        for w_key in ('age_30', 'age_60'):
            w = card['windows'][w_key]
            self.assertEqual(w['status'], 'verified')
            rf = w['red_flags']
            self.assertTrue(rf['failed_slot0_graduation']['flagged'])
            self.assertFalse(rf['creator_selling_outflow']['flagged'])
            self.assertFalse(rf['prior_buyer_selling']['flagged'])
            self.assertTrue(rf['buyer_concentration']['flagged'])
            self.assertEqual(rf['buyer_concentration']['top_buyer_fraction'], 1.0)
            self.assertTrue(rf['inactivity_or_stalling_momentum']['flagged'])
            self.assertEqual(rf['inactivity_or_stalling_momentum']['total_trades'], 2)

        # Check 0.05 SOL simulation grid (4 horizons x 3 delays x 3 regimes = 36 rows)
        pe = payload['parameterized_execution_005_sol']
        self.assertEqual(pe['position_size_sol'], 0.05)
        self.assertEqual(pe['realistic_hurdle_bps'], 688.0)
        self.assertEqual(len(pe['simulations']), 36)

        real_30_60_dt0 = next(
            s for s in pe['simulations']
            if s['horizon_label'] == '30+60s' and s['delay_seconds'] == 0 and s['regime'] == 'realistic'
        )
        self.assertEqual(real_30_60_dt0['status'], 'supported')
        self.assertEqual(real_30_60_dt0['gross_marginal_bps'], 7.16)
        self.assertEqual(real_30_60_dt0['friction_drag_bps'], 686.57)
        self.assertEqual(real_30_60_dt0['net_return_bps'], -679.41)
        self.assertFalse(real_30_60_dt0['cleared_realistic_hurdle'])

        # Render HTML view and verify sections
        html = knowledge_dashboard.view(payload)
        self.assertIn('Microstructure Risk &amp; Friction Audit Card (30s &amp; 60s)', html)
        self.assertIn('Track 1 Zero-Barrier Benchmark', html)
        self.assertIn('Failed Slot-0 Graduation', html)
        self.assertIn('Creator Selling / Outflow', html)
        self.assertIn('Prior-Buyer Selling (Sniper Distribution)', html)
        self.assertIn('Buyer Concentration', html)
        self.assertIn('Inactivity / Stalling Momentum', html)
        self.assertIn('Parameterized 0.05 SOL Net-of-Friction Simulation Table (BL-04 / BL-06)', html)
        self.assertIn('-679.41 bps', html)
        self.assertIn('686.57 bps', html)

    def test_track_2_recovered_launch_contract_audit_json_and_html(self):
        """Verify Track 2 recovered launch renders recovered features, transitions, outcomes, and friction table."""
        payload = knowledge_dashboard.data(TRACK2_REC_MINT)
        self.assertTrue(payload['found'])

        card = payload['microstructure_risk_card']
        self.assertEqual(card['cohort_track_classification'], 'Track 2 Piecewise Recovered Active')
        self.assertEqual(card['batch'], 'batch-100-01')
        self.assertEqual(card['ordinal'], 17)

        # Verify explicit red flags on Track 2 launch at 30s and 60s
        w30 = card['windows']['age_30']
        self.assertTrue(w30['red_flags']['failed_slot0_graduation']['flagged'])
        self.assertTrue(w30['red_flags']['creator_selling_outflow']['flagged'])
        self.assertLess(w30['metrics']['creator_net_sol'], 0)
        self.assertTrue(w30['red_flags']['prior_buyer_selling']['flagged'])
        self.assertAlmostEqual(w30['metrics']['prior_buyer_sell_sol'], 4.0518, places=4)
        self.assertAlmostEqual(w30['metrics']['prior_buyer_sell_pct_of_buy_volume'], 93.95, places=2)
        self.assertTrue(w30['red_flags']['buyer_concentration']['flagged'])
        self.assertGreater(w30['metrics']['top_buyer_fraction'], 0.25)

        # Verify Track 2 piecewise recovery data
        t2 = payload['track_2_recovery']
        self.assertTrue(t2['in_recovered_piecewise_db'])
        self.assertTrue(t2['is_recovered'])
        self.assertTrue(t2['behavior_complete'])
        self.assertTrue(t2['outcomes_complete'])
        self.assertEqual(set(t2['supported_horizons']), {'30+60', '30+180', '60+60', '60+180'})
        self.assertGreaterEqual(len(t2['epochs']), 1)
        self.assertGreaterEqual(len(t2['transitions']), 1)
        self.assertEqual(t2['transitions'][0]['transition_type'], 'fee_sweep_or_admin')
        self.assertEqual(t2['transitions'][0]['handling'], 'continuous_proved')

        # Verify 0.05 SOL simulation table
        pe = payload['parameterized_execution_005_sol']
        real_30_60 = next(
            s for s in pe['simulations']
            if s['horizon_label'] == '30+60s' and s['delay_seconds'] == 0 and s['regime'] == 'realistic'
        )
        self.assertEqual(real_30_60['status'], 'supported')
        self.assertEqual(real_30_60['gross_marginal_bps'], -171.62)
        self.assertEqual(real_30_60['friction_drag_bps'], 677.8)
        self.assertEqual(real_30_60['net_return_bps'], -849.42)

        html = knowledge_dashboard.view(payload)
        self.assertIn('Track 2 Piecewise Recovered Active', html)
        self.assertIn('Track 2 Piecewise Multi-Epoch Recovery (piecewise-v1.0)', html)
        self.assertIn('Piecewise Epoch Transitions', html)
        self.assertIn('fee_sweep_or_admin', html)
        self.assertIn('continuous_proved', html)
        self.assertIn('Track 2 Piecewise Recovered Outcomes (30+60s, 30+180s, 60+60s, 60+180s)', html)
        self.assertIn('-849.42 bps', html)

        # Also check latency-sensitive Track 2 winner (Ord 42: ESpaw163s...)
        win_payload = knowledge_dashboard.data(TRACK2_WIN_MINT)
        win_pe = win_payload['parameterized_execution_005_sol']['simulations']
        dt0 = next(s for s in win_pe if s['horizon_label'] == '60+60s' and s['delay_seconds'] == 0 and s['regime'] == 'realistic')
        dt5 = next(s for s in win_pe if s['horizon_label'] == '60+60s' and s['delay_seconds'] == 5 and s['regime'] == 'realistic')
        self.assertTrue(dt0['cleared_realistic_hurdle'])
        self.assertEqual(dt0['net_return_bps'], 155.24)
        self.assertFalse(dt5['cleared_realistic_hurdle'])
        self.assertLess(dt5['net_return_bps'], 0)

    def test_graduated_amm_launch_contract_audit_json_and_html(self):
        """Verify Graduated AMM Pool launch renders Slot-0 curve + AMM features, continuity, and AMM 0.05 SOL grid."""
        payload = knowledge_dashboard.data(GRADUATED_MINT_1)
        self.assertTrue(payload['found'])

        card = payload['microstructure_risk_card']
        self.assertEqual(card['cohort_track_classification'], 'Track 2 Graduated AMM Pool')
        self.assertEqual(card['batch'], 'batch-100-01')
        self.assertEqual(card['ordinal'], 7)

        w30 = card['windows']['age_30']
        self.assertEqual(w30['status'], 'verified_combined_amm')
        self.assertFalse(w30['red_flags']['failed_slot0_graduation']['flagged'])
        self.assertIn('Slot-0 AMM Graduation', w30['red_flags']['failed_slot0_graduation']['status'])
        self.assertEqual(w30['metrics']['total_trades'], 239)
        self.assertAlmostEqual(w30['metrics']['buy_volume_sol'], 149.184, places=3)

        t2 = payload['track_2_recovery']
        self.assertIsNotNone(t2['amm_graduation_analysis'])
        self.assertEqual(t2['amm_graduation_analysis']['vault_continuity_status'], 'verified_continuous')
        self.assertEqual(t2['amm_graduation_analysis']['vault_continuity_gaps'], 0)
        self.assertIsNotNone(t2['post_graduation_amm_returns'])

        pe = payload['parameterized_execution_005_sol']
        self.assertGreater(len(pe['amm_simulations']), 0)
        amm_5_30 = next(
            s for s in pe['amm_simulations']
            if s['horizon_label'] == '5s -> 30s' and s['delay_seconds'] == 0 and s['regime'] == 'realistic'
        )
        self.assertEqual(amm_5_30['status'], 'supported')
        self.assertEqual(amm_5_30['gross_marginal_bps'], -384.89)
        self.assertEqual(amm_5_30['net_return_bps'], -1002.18)

        amm_30_60 = next(
            s for s in pe['amm_simulations']
            if s['horizon_label'] == '30s -> 60s' and s['delay_seconds'] == 0 and s['regime'] == 'realistic'
        )
        self.assertEqual(amm_30_60['status'], 'unavailable')
        self.assertEqual(amm_30_60['reason'], 'horizon_exceeds_page_cap')

        html = knowledge_dashboard.view(payload)
        self.assertIn('Track 2 Graduated AMM Pool', html)
        self.assertIn('Graduated Launch Microstructure (Slot-0 Bonding Curve vs. Combined Curve + PumpSwap AMM)', html)
        self.assertIn('Post-Graduation PumpSwap AMM Pool Continuity &amp; Outcomes (BL-02 / BL-06)', html)
        self.assertIn('Post-Graduation PumpSwap AMM 0.05 SOL Net-of-Friction Simulation Grid (BL-06)', html)
        self.assertIn('-1002.18 bps', html)
        self.assertIn('horizon_exceeds_page_cap', html)

        # Also check Batch 2 Ord 106 graduated launch (ceiling 193s)
        payload2 = knowledge_dashboard.data(GRADUATED_MINT_2)
        pe2 = payload2['parameterized_execution_005_sol']['amm_simulations']
        amm_30_90 = next(
            s for s in pe2
            if '30s -> 90s' in s['horizon_label'] and s['delay_seconds'] == 0 and s['regime'] == 'realistic'
        )
        self.assertEqual(amm_30_90['status'], 'supported')
        self.assertEqual(amm_30_90['gross_marginal_bps'], 1088.59)
        self.assertEqual(amm_30_90['net_return_bps'], 407.17)
        self.assertTrue(amm_30_90['cleared_realistic_hurdle'])

    def test_behavior_only_and_unverified_partial_classifications(self):
        """Verify Track 2 Behavior-Only and Unverified Partial launches classify and fail closed accurately."""
        beh_payload = knowledge_dashboard.data(BEHAVIOR_ONLY_MINT)
        self.assertEqual(
            beh_payload['microstructure_risk_card']['cohort_track_classification'],
            'Track 2 Behavior-Only'
        )
        self.assertTrue(beh_payload['track_2_recovery']['behavior_complete'])
        self.assertFalse(beh_payload['track_2_recovery']['outcomes_complete'])

        unv_payload = knowledge_dashboard.data(UNVERIFIED_MINT)
        self.assertEqual(
            unv_payload['microstructure_risk_card']['cohort_track_classification'],
            'Unverified Partial'
        )
        self.assertEqual(unv_payload['microstructure_risk_card']['windows']['age_30']['status'], 'unavailable')

    def test_indicator_dashboard_displays_falsification_closure_and_disables_start_controls(self):
        """Verify /indicator renders Gate 3 / Gate 4 falsification banner and disables start controls by default."""
        ind_data = indicator_dashboard.data()
        self.assertIn('falsification_closure', ind_data)
        closure = ind_data['falsification_closure']
        self.assertEqual(closure['status'], 'permanently_closed')
        self.assertEqual(closure['gate_decision'], 'NO-GO')
        self.assertTrue(closure['live_start_controls_disabled'])
        self.assertEqual(closure['bl04_findings']['track_2_net_win_rate_pct'], 0.0)
        self.assertEqual(closure['bl05_findings']['loss_rate_range'], '91.7%–100%')
        self.assertEqual(closure['bl06_findings']['early_checkpoint_loss_rate_pct'], 100.0)

        html = indicator_dashboard.view(ind_data, controls=True)
        self.assertIn('Gate 3 / Gate 4 Empirical Falsification &amp; Program Closure Banner', html)
        self.assertIn('0.00%', html)
        self.assertIn('paper_entry_candidate', html)
        self.assertIn('91.7%–100%', html)
        self.assertIn('STRICT NO-GO', html)
        self.assertIn('<fieldset disabled>', html)
        self.assertIn('<button type="submit" disabled>Start indicator experiment</button>', html)

    def test_http_routes_contract_audit_and_indicator_offline(self):
        """Verify HTTP GET /contract-audit, /api/contract-audit, /indicator, and /api/indicator over loopback."""
        with ThreadingHTTPServer(('127.0.0.1', 0), dashboard.Handler) as server:
            port = server.server_port
            host = f'127.0.0.1:{port}'
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def get(route):
                    with closing(HTTPConnection('127.0.0.1', port, timeout=10)) as conn:
                        conn.request('GET', route, headers={'Host': host})
                        resp = conn.getresponse()
                        return resp.status, resp.getheader('Content-Type'), resp.read().decode('utf-8')

                for mint, expected_track in [
                    (TRACK1_MINT, 'Track 1 Zero-Barrier Benchmark'),
                    (TRACK2_REC_MINT, 'Track 2 Piecewise Recovered Active'),
                    (GRADUATED_MINT_1, 'Track 2 Graduated AMM Pool'),
                ]:
                    st, ctype, html = get(f'/contract-audit?mint={mint}')
                    self.assertEqual(st, 200)
                    self.assertIn('text/html', ctype)
                    self.assertIn(expected_track, html)
                    self.assertIn('Microstructure Risk &amp; Friction Audit Card', html)
                    self.assertIn('Parameterized 0.05 SOL Net-of-Friction Simulation Table', html)

                    st_api, ctype_api, raw_json = get(f'/api/contract-audit?mint={mint}')
                    self.assertEqual(st_api, 200)
                    self.assertIn('application/json', ctype_api)
                    parsed = json.loads(raw_json)
                    self.assertEqual(parsed['microstructure_risk_card']['cohort_track_classification'], expected_track)

                st_ind, ctype_ind, ind_html = get('/indicator')
                self.assertEqual(st_ind, 200)
                self.assertIn('Gate 3 / Gate 4 Empirical Falsification &amp; Program Closure Banner', ind_html)
                self.assertIn('<button type="submit" disabled>Start indicator experiment</button>', ind_html)

                st_ind_api, _, ind_json = get('/api/indicator')
                self.assertEqual(st_ind_api, 200)
                parsed_ind = json.loads(ind_json)
                self.assertEqual(parsed_ind['falsification_closure']['gate_decision'], 'NO-GO')
            finally:
                server.shutdown()
                thread.join()

    def test_on_demand_contract_audit_pipeline_renders_risk_card_and_friction_table(self):
        """Verify checkout cohorts and on-demand contract-audits/<mint>/pipeline.sqlite render full audit coverage."""
        # 1. Verify operational-checkout-02 and finalized-checkout-01 saved cohorts
        checkout_payload = knowledge_dashboard.data(CHECKOUT_MINT)
        self.assertTrue(checkout_payload['found'])
        self.assertEqual(checkout_payload['microstructure_risk_card']['batch'], 'operational-checkout-02')
        self.assertEqual(
            checkout_payload['microstructure_risk_card']['cohort_track_classification'],
            'Track 2 Piecewise Recovered Active',
        )
        self.assertTrue(checkout_payload['track_2_recovery']['is_recovered'])
        self.assertEqual(len(checkout_payload['parameterized_execution_005_sol']['simulations']), 36)

        finalized_payload = knowledge_dashboard.data(FINALIZED_MINT)
        self.assertTrue(finalized_payload['found'])
        self.assertEqual(finalized_payload['microstructure_risk_card']['batch'], 'finalized-checkout-01')
        self.assertEqual(
            finalized_payload['microstructure_risk_card']['cohort_track_classification'],
            'Track 1 Zero-Barrier Benchmark',
        )
        self.assertEqual(len(finalized_payload['parameterized_execution_005_sol']['simulations']), 36)

        # 2. Verify on-demand single-contract audit database at contract-audits/<mint>/pipeline.sqlite
        src_checkout_db = ROOT / 'work' / 'token-research-suite' / 'research' / 'operational-checkout-02' / 'pipeline.sqlite'
        src_batch1_db = ROOT / 'work' / 'token-research-suite' / 'research' / 'batch-100-01' / 'pipeline.sqlite'

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            audit_dir = tmp_root / 'contract-audits' / CHECKOUT_MINT
            audit_dir.mkdir(parents=True, exist_ok=True)
            audit_db = audit_dir / 'pipeline.sqlite'
            shutil.copyfile(src_checkout_db, audit_db)

            # Query via research_root pointing to isolated temp directory (only contract-audits/<mint>/pipeline.sqlite exists)
            offline = knowledge_dashboard.offline_contract_audit(CHECKOUT_MINT, research_root=tmp_root)
            self.assertIsNotNone(offline)
            self.assertEqual(offline['batch'], f'audit-{CHECKOUT_MINT}')
            self.assertEqual(offline['track_classification'], 'Track 2 Piecewise Recovered Active')
            self.assertEqual(offline['risk_card']['windows']['age_30']['status'], 'verified')
            self.assertEqual(len(offline['parameterized_execution']['simulations']), 36)

            # Also verify via audit_jobs.ROOT when research_root is None and cohort dirs are absent
            with patch.object(audit_jobs, 'ROOT', tmp_root / 'contract-audits'), \
                 patch.object(knowledge_dashboard, 'STATE', tmp_root / 'empty_state'), \
                 patch.object(knowledge_dashboard, 'ROOT', tmp_root / 'empty_root'):
                data_payload = knowledge_dashboard.data(CHECKOUT_MINT)
                self.assertTrue(data_payload['found'])
                self.assertEqual(data_payload['microstructure_risk_card']['batch'], f'audit-{CHECKOUT_MINT}')
                self.assertIn('track_2_recovery', data_payload)
                self.assertIn('parameterized_execution_005_sol', data_payload)
                html = knowledge_dashboard.view(data_payload)
                self.assertIn('Microstructure Risk &amp; Friction Audit Card (30s &amp; 60s)', html)
                self.assertIn(f'audit-{CHECKOUT_MINT}', html)
                self.assertIn('Parameterized 0.05 SOL Net-of-Friction Simulation Table (BL-04 / BL-06)', html)

            # 3. Verify newly audited graduated AMM coin in contract-audits/<mint>/pipeline.sqlite (ordinal=1)
            grad_audit_dir = tmp_root / 'contract-audits' / GRADUATED_MINT_1
            grad_audit_dir.mkdir(parents=True, exist_ok=True)
            grad_audit_db = grad_audit_dir / 'pipeline.sqlite'
            shutil.copyfile(src_batch1_db, grad_audit_db)
            with closing(sqlite3.connect(str(grad_audit_db))) as gconn:
                gconn.execute('DELETE FROM research_jobs WHERE mint != ?', (GRADUATED_MINT_1,))
                gconn.execute('UPDATE research_jobs SET ordinal = 1 WHERE mint = ?', (GRADUATED_MINT_1,))
                gconn.commit()

            with patch.object(knowledge_dashboard, 'GRADUATED_TARGETS', []):
                grad_offline = knowledge_dashboard.offline_contract_audit(GRADUATED_MINT_1, research_root=tmp_root)
                self.assertIsNotNone(grad_offline)
                self.assertEqual(grad_offline['batch'], f'audit-{GRADUATED_MINT_1}')
                self.assertEqual(grad_offline['ordinal'], 1)
                self.assertEqual(grad_offline['track_classification'], 'Track 2 Graduated AMM Pool')
                self.assertEqual(grad_offline['risk_card']['windows']['age_30']['status'], 'verified_combined_amm')
                self.assertIsNotNone(grad_offline['track_2_recovery']['post_graduation_amm_returns'])
                self.assertGreater(len(grad_offline['parameterized_execution']['amm_simulations']), 0)

    def test_owner_ui_presets_saved_browser_sol_translator_and_launcher(self):
        """Verify 1-Click presets, 203-coin browser, Executive Verdict, SOL translator, Home hero, and Mac launcher."""
        # 1. Verify start-dashboard.command and HOW-TO-USE.md exist and launcher is executable
        launcher = ROOT / 'start-dashboard.command'
        cheatsheet = ROOT / 'HOW-TO-USE.md'
        self.assertTrue(launcher.is_file())
        self.assertTrue(os.access(launcher, os.X_OK))
        launcher_text = launcher.read_text(encoding='utf-8')
        self.assertIn('export SOLANA_RESEARCH_WORK="$PWD/work"', launcher_text)
        self.assertIn('.venv/bin/python -m suite serve --port 8767 --seconds 14400 --open-browser', launcher_text)
        self.assertTrue(cheatsheet.is_file())
        self.assertIn('start-dashboard.command', cheatsheet.read_text(encoding='utf-8'))

        # 2. Verify /contract-audit landing renders 1-Click Example Coins and 203-coin Saved Coin Browser
        empty_payload = knowledge_dashboard.data('')
        landing_html = knowledge_dashboard.view(empty_payload)
        self.assertIn('1-Click Example Coins (0 Credits — Instant Offline Lookup)', landing_html)
        self.assertIn('8ceb18123989ac1c7d8f7fb1b5b49b1031e53c61', landing_html)
        self.assertIn('Browse All Saved Coins Across All Batches (203 Saved Launches · 0 Credits)', landing_html)

        # 3. Verify /contract-audit?mint=8ceb18123989ac1c7d8f7fb1b5b49b1031e53c61 renders Executive Verdict,
        #    5-Red-Flag Scorecard, and Percentage + SOL translations alongside bps
        preset_mint = '8ceb18123989ac1c7d8f7fb1b5b49b1031e53c61'
        preset_payload = knowledge_dashboard.data(preset_mint)
        self.assertTrue(preset_payload['found'])
        self.assertIsNone(preset_payload['microstructure_risk_card']['predictive_buy_recommendation'])
        self.assertFalse(preset_payload['microstructure_risk_card']['live_scoring_enabled'])
        self.assertFalse(preset_payload['microstructure_risk_card']['positive_ev_claim'])

        preset_html = knowledge_dashboard.view(preset_payload)
        self.assertIn('RARE NET-POSITIVE OUTLIER — Low Early Dumping', preset_html)
        self.assertIn('Age 30s Red-Flag Scorecard', preset_html)
        self.assertIn('Age 60s Red-Flag Scorecard', preset_html)
        self.assertIn('TRIGGERED', preset_html)
        self.assertIn('CLEAR', preset_html)
        self.assertIn('+3799.79 bps', preset_html)
        self.assertIn('+38.0%', preset_html)
        self.assertIn('0.050 SOL -> 0.069 SOL', preset_html)

        # Also check friction_matrix_view alias directly
        fm_html = knowledge_dashboard.friction_matrix_view(preset_payload['offline_audit'])
        self.assertIn('0.050 SOL -> 0.069 SOL', fm_html)

        # 4. Verify Home page (/) renders What We Discovered & Quick Actions and Credit Safety box
        home_html = operator_dashboard.home(operator_status.snapshot(), controls=True)
        self.assertIn('What We Discovered &amp; Quick Actions', home_html)
        self.assertIn('Inspect a Coin / Red-Flag Detector', home_html)
        self.assertIn("Why 'Good Buy' Signals Fail at 30s/60s", home_html)
        self.assertIn('Browse All 3 Research Batches', home_html)
        self.assertIn('What Costs Credits vs. What Is 100% Free', home_html)

    def test_live_coin_audit_helper_command_and_run_route_offline(self):
        """Verify pre-filled CLI command, POST /contract-audit/run CSRF & confirmation checks (mocked Popen), and inspect-live-coin.command."""
        from urllib.parse import urlencode
        from suite import knowledge

        # 1. Verify inspect-live-coin.command exists, is executable, and HOW-TO-USE.md documents live coin auditing
        live_helper = ROOT / 'inspect-live-coin.command'
        self.assertTrue(live_helper.is_file())
        self.assertTrue(os.access(live_helper, os.X_OK))
        helper_text = live_helper.read_text(encoding='utf-8')
        self.assertIn('Paste the Solana token mint address to audit (uses up to 270 Helius credits):', helper_text)
        self.assertIn('.venv/bin/python -m suite.audit_jobs run "$MINT" --authorize-provider', helper_text)
        cheatsheet_text = (ROOT / 'HOW-TO-USE.md').read_text(encoding='utf-8')
        self.assertIn('How to Inspect a Live / Brand-New Coin', cheatsheet_text)
        self.assertIn('inspect-live-coin.command', cheatsheet_text)

        # 2. Verify acquisition_view and POST /contract-audit/run with mocked subprocess.Popen (0 RPC calls)
        unknown_mint = '5cUyhn4k5a2AC2bN9dUR4gpvSfzqJ6WeLRDquQjApump'
        expected_cmd = (
            f'export SOLANA_RESEARCH_WORK="$PWD/work" &amp;&amp; '
            f'.venv/bin/python -m suite.audit_jobs run {unknown_mint} --authorize-provider'
        )

        with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(('127.0.0.1', 0), dashboard.Handler) as server:
            directory = Path(folder)
            index_path = directory / 'index.sqlite'
            jobs_root = directory / 'jobs'
            port = server.server_port
            origin = f'http://127.0.0.1:{port}'
            with closing(knowledge.connect(index_path)):
                pass

            def request(method, route, body=None, headers=None):
                with closing(HTTPConnection('127.0.0.1', port, timeout=10)) as conn:
                    conn.request(method, route, body, headers or {})
                    resp = conn.getresponse()
                    return resp.status, resp.getheader('Location'), resp.read().decode('utf-8')

            def post_run(mint=unknown_mint, origin_hdr=origin, tok=None, confirm='yes', authorize='yes'):
                form = {'mint': mint, 'token': audit_jobs.token() if tok is None else tok}
                if confirm is not None:
                    form['confirm'] = confirm
                if authorize is not None:
                    form['authorize_provider'] = authorize
                return request(
                    'POST',
                    '/contract-audit/run',
                    urlencode(form),
                    {'Host': f'127.0.0.1:{port}', 'Origin': origin_hdr, 'Content-Type': 'application/x-www-form-urlencoded'},
                )

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(audit_jobs, 'ROOT', jobs_root), \
                     patch.object(knowledge, 'DB', index_path), \
                     patch.object(audit_jobs, 'key_available', return_value=True), \
                     patch.object(audit_jobs, 'workspace_lock_free', return_value=True), \
                     patch('suite.audit_jobs.subprocess.Popen') as mock_popen:

                    # GET /contract-audit?mint=<unknown_mint> before queuing shows timing tip, pre-filled command, and run form
                    st, _, page_html = request('GET', f'/contract-audit?mint={unknown_mint}', headers={'Host': f'127.0.0.1:{port}'})
                    self.assertEqual(st, 200)
                    self.assertIn('For a full 30s/60s scorecard and outcome check, the coin should be at least 1–4 minutes old.', page_html)
                    self.assertIn(expected_cmd, page_html)
                    self.assertIn('action="/contract-audit/run"', page_html)
                    self.assertIn('I authorize spending up to 270 Helius credits (38 RPC operations) to fetch this single contract now', page_html)

                    # Security & validation checks on POST /contract-audit/run (0 subprocesses spawned)
                    self.assertEqual(post_run(origin_hdr='http://example.org')[0], 403)
                    self.assertEqual(post_run(tok='bad-token')[0], 403)
                    self.assertEqual(post_run(confirm=None)[0], 400)
                    self.assertEqual(post_run(authorize=None)[0], 400)
                    self.assertEqual(post_run(mint='../invalid')[0], 400)
                    self.assertEqual(mock_popen.call_count, 0)

                    # Workspace lock conflict returns 409; missing key returns 503
                    with patch.object(audit_jobs, 'workspace_lock_free', return_value=False):
                        self.assertEqual(post_run()[0], 409)
                    with patch.object(audit_jobs, 'key_available', return_value=False):
                        self.assertEqual(post_run()[0], 503)
                    self.assertEqual(mock_popen.call_count, 0)

                    # Valid authorized POST queues the job, launches Popen in background, and redirects 303
                    st_ok, loc_ok, _ = post_run()
                    self.assertEqual((st_ok, loc_ok), (303, f'/contract-audit?mint={unknown_mint}'))
                    self.assertTrue(audit_jobs.path(unknown_mint, jobs_root).is_file())
                    self.assertEqual(mock_popen.call_count, 1)
                    spawned_cmd = mock_popen.call_args[0][0]
                    self.assertEqual(spawned_cmd[-4:], ['suite.audit_jobs', 'run', unknown_mint, '--authorize-provider'])

                    # GET /contract-audit?mint=<unknown_mint> while queued shows 3s auto-refresh and pre-filled command
                    st_q, _, queued_html = request('GET', f'/contract-audit?mint={unknown_mint}', headers={'Host': f'127.0.0.1:{port}'})
                    self.assertEqual(st_q, 200)
                    self.assertIn('Queued for a worker', queued_html)
                    self.assertIn(expected_cmd, queued_html)
                    self.assertIn('setTimeout(() => location.reload(), 3000)', queued_html)
            finally:
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    unittest.main()
