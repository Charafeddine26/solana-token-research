"""Offline unit tests for Instant Live Coin Auditing (`suite/live_coin_audit.py`) and 1-Click Browser Execution.

Verifies (with 0 real RPC calls and 0 Helius credits):
1. Auditing a brand-new 40-second-old coin via `run_instant_audit(mint, ...)` completes immediately (< 1s)
   without the 291-second wait wall, and populates:
   - `live_snapshot` (`Age: 40s`) Red-Flag Scorecard
   - `age_30` (`verified`) Red-Flag Scorecard
   - `age_60` (`unavailable` with `observed_window_not_yet_elapsed_40s` since coin is only 40s old)
   - `live_snapshot_simulations` (`0s -> 40s (latest)` and `30s -> 40s (latest)` 0.05 SOL net-of-friction rows)
2. Smart URL & address input normalization (`https://pump.fun/coin/<MINT>`, `https://pump.fun/<MINT>`,
   `https://solscan.io/token/<MINT>`, whitespace, and query strings) extracts `<MINT>` automatically.
3. `POST /contract-audit/run-live` (and `GET /contract-audit?mint=<MINT>&auto_fetch=1&token=<CSRF>`) executes
   the instant audit and redirects to the rendered scorecard without needing any Terminal command.
4. Page layout order when `mint` is selected on `/contract-audit?mint=<MINT>`:
   - `#microstructure-risk-card` (when found) or `#live-coin-audit-helper` / `#run-instant-live-audit-btn`
     (when not yet fetched) appears *before* `#preset-examples-panel` in the HTML.
   - `#preset-examples-panel` and `#saved-coin-browser` are collapsed `<details>` accordions below the result.
"""

from contextlib import closing
from copy import deepcopy
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from suite import audit_jobs, dashboard, knowledge, knowledge_dashboard, live_coin_audit
from suite.decode import b58e, sig
from suite.reference import CURVE, MINT
from suite.store import ROOT


RAW_TXS = json.loads((ROOT / 'fixtures/pump10-opening.json').read_text())['response']['result']['data']
CREATION_TX = RAW_TXS[0]
BORN_TIME = int(CREATION_TX['blockTime'])


def _build_40s_coin_txs():
    """Return continuous opening transactions spanning 0s..35s for a 40-second-old coin."""
    txs = [deepcopy(tx) for tx in RAW_TXS]
    # Place the final real continuous curve transaction at born + 35s so both 0..30s and 30..40s have verified trades
    if len(txs) >= 2:
        txs[-1]['blockTime'] = BORN_TIME + 35
        txs[-1]['slot'] = max(int(txs[-1]['slot']), int(CREATION_TX['slot']) + 85)
    return txs


LIVE_40S_TXS = _build_40s_coin_txs()


class LiveCoinAuditTests(unittest.TestCase):

    def test_smart_url_and_mint_normalization(self):
        """Verify pasting pump.fun, solscan.io, or whitespace-padded URLs extracts the base58 mint cleanly."""
        target = '7C8Up3xn1S5AHngdBjY3CRF3tezbe9rR37UvtpRopump'
        cases = [
            target,
            f'  {target}  \n',
            f'https://pump.fun/coin/{target}',
            f'https://pump.fun/coin/{target}?include-nsfw=true#trades',
            f'https://pump.fun/{target}',
            f'https://solscan.io/token/{target}',
            f'https://dexscreener.com/solana/{target}',
        ]
        for raw in cases:
            with self.subTest(raw=raw):
                self.assertEqual(live_coin_audit.normalize_mint_input(raw), target)

        # Also verify knowledge_dashboard.data() accepts a full pump.fun URL directly
        payload = knowledge_dashboard.data(f'https://pump.fun/coin/{target}?ref=test')
        self.assertEqual(payload['mint'], target)
        self.assertTrue(payload['found'])
        self.assertEqual(
            payload['microstructure_risk_card']['cohort_track_classification'],
            'Track 2 Graduated AMM Pool',
        )

    def test_instant_audit_40s_old_coin_completes_immediately_without_291s_wait_wall(self):
        """Verify auditing a 40-second-old coin finishes in < 1s and populates Live Snapshot + 30s scorecard."""
        clock_now = float(BORN_TIME + 40)

        async def mock_transport(method, params):
            self.assertEqual(method, 'getTransactionsForAddress')
            return 200, None, {'result': {'data': LIVE_40S_TXS}}

        with TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            jobs_root = tmp_path / 'contract-audits'
            index_path = tmp_path / 'index.sqlite'

            t0 = time.monotonic()
            res = live_coin_audit.run_instant_audit(
                MINT,
                root=jobs_root,
                index_path=index_path,
                transport=mock_transport,
                clock=lambda: clock_now,
            )
            elapsed = time.monotonic() - t0

            # Must complete in well under 2 seconds (no 291s sleep wall)
            self.assertLess(elapsed, 2.0)
            self.assertEqual(res['status'], 'ok')
            self.assertEqual(res['mint'], MINT)
            self.assertEqual(res['observed_age_seconds'], 40)
            self.assertEqual(res['effective_age_limit'], 40)
            self.assertEqual(res['operations_used'], 4)
            self.assertEqual(res['credits_used'], 40)

            # Verify offline_contract_audit and knowledge_dashboard.data on the newly audited 40s coin
            with patch.object(audit_jobs, 'ROOT', jobs_root), \
                 patch.object(knowledge, 'DB', index_path), \
                 patch.object(knowledge_dashboard, 'STATE', tmp_path / 'empty_state'), \
                 patch.object(knowledge_dashboard, 'ROOT', tmp_path / 'empty_root'):
                payload = knowledge_dashboard.data(MINT)
                self.assertTrue(payload['found'])
                self.assertIn('microstructure_risk_card', payload)

                card = payload['microstructure_risk_card']
                self.assertIsNone(card['predictive_buy_recommendation'])
                self.assertFalse(card['live_scoring_enabled'])
                self.assertFalse(card['positive_ev_claim'])

                # 30s window is verified; 60s window is unavailable because coin is only 40s old;
                # live_snapshot window is verified at age 40s!
                w30 = card['windows']['age_30']
                w60 = card['windows']['age_60']
                w_live = card['windows']['live_snapshot']

                self.assertEqual(w30['status'], 'verified')
                self.assertEqual(w60['status'], 'unavailable')
                self.assertIn('40', w60['reason'])
                self.assertIsNotNone(w_live)
                self.assertEqual(w_live['status'], 'verified')
                self.assertEqual(w_live['age'], 40)
                self.assertGreater(w_live['metrics']['total_trades'], w30['metrics']['total_trades'])

                # Verify Live Entry -> Latest Observed Trade (40s) 0.05 SOL simulations are populated
                pe = payload['parameterized_execution_005_sol']
                live_sims = pe.get('live_snapshot_simulations') or []
                self.assertGreater(len(live_sims), 0)
                horizons_present = {s['horizon_label'] for s in live_sims}
                self.assertIn('0s -> 40s (Launch -> Latest Observed Trade)', horizons_present)
                self.assertIn('30s -> 40s (Live Entry -> Latest Observed Trade)', horizons_present)
                supported_live = [s for s in live_sims if s['status'] == 'supported' and s['regime'] == 'realistic']
                self.assertGreater(len(supported_live), 0)

                # Verify rendered HTML contains Live Snapshot scorecard, Refresh button, and Live Entry table
                html = knowledge_dashboard.view(payload, queue_token='test-tok', controls=True)
                self.assertIn('Current Live Snapshot (Age: 40s) Red-Flag Scorecard', html)
                self.assertIn('Live Snapshot (40s) Diagnostic', html)
                self.assertIn('Live Entry -&gt; Latest Observed Trade (0.05 SOL Net-of-Friction Snapshot)', html)
                self.assertIn('0s -&gt; 40s (Launch -&gt; Latest Observed Trade)', html)
                self.assertIn('30s -&gt; 40s (Live Entry -&gt; Latest Observed Trade)', html)

    def test_post_run_live_and_url_redirect_in_browser(self):
        """Verify POST /contract-audit/run-live and URL query normalization work over HTTP without Terminal."""
        clock_now = float(BORN_TIME + 40)

        async def mock_transport(method, params):
            return 200, None, {'result': {'data': LIVE_40S_TXS}}

        with TemporaryDirectory() as folder, ThreadingHTTPServer(('127.0.0.1', 0), dashboard.Handler) as server:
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

            orig_run_instant = audit_jobs.run_instant

            def run_instant_with_mock(mint, supplied_token, confirmed=True, **kwargs):
                return orig_run_instant(
                    mint,
                    supplied_token,
                    confirmed,
                    root=jobs_root,
                    index_path=index_path,
                    transport=mock_transport,
                    key='mock-key',
                    clock=lambda: clock_now,
                    **kwargs,
                )

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(audit_jobs, 'ROOT', jobs_root), \
                     patch.object(knowledge, 'DB', index_path), \
                     patch.object(knowledge_dashboard, 'STATE', directory / 'empty_state'), \
                     patch.object(knowledge_dashboard, 'ROOT', directory / 'empty_root'), \
                     patch.object(audit_jobs, 'key_available', return_value=True), \
                     patch.object(audit_jobs, 'workspace_lock_free', return_value=True), \
                     patch.object(audit_jobs, 'run_instant', side_effect=run_instant_with_mock):

                    # 1. GET /contract-audit with a full pump.fun URL normalizes the mint and shows the 1-click button at the top
                    pump_url = f'https://pump.fun/coin/{MINT}'
                    st_get, _, html_before = request(
                        'GET',
                        f'/contract-audit?' + urlencode({'mint': pump_url}),
                        headers={'Host': f'127.0.0.1:{port}'},
                    )
                    self.assertEqual(st_get, 200)
                    self.assertIn(f'value="{MINT}"', html_before)
                    self.assertIn('action="/contract-audit/run-live"', html_before)
                    self.assertIn('⚡ Run Instant Live Audit Now (2–4 Seconds · Uses ~15–60 Helius Credits)', html_before)

                    # Verify layout order before fetch: #live-coin-audit-helper appears BEFORE #preset-examples-panel
                    self.assertLess(
                        html_before.index('id="live-coin-audit-helper"'),
                        html_before.index('id="preset-examples-panel"'),
                    )

                    # 2. POST /contract-audit/run-live with a full URL executes instant audit and redirects 303 to /contract-audit?mint=<MINT>
                    form_body = urlencode({
                        'mint': pump_url,
                        'token': audit_jobs.token(),
                        'confirm': 'yes',
                    })
                    st_post, loc_post, _ = request(
                        'POST',
                        '/contract-audit/run-live',
                        form_body,
                        {
                            'Host': f'127.0.0.1:{port}',
                            'Origin': origin,
                            'Content-Type': 'application/x-www-form-urlencoded',
                        },
                    )
                    self.assertEqual(st_post, 303)
                    self.assertEqual(loc_post, f'/contract-audit?mint={MINT}')

                    # 3. Follow redirect to /contract-audit?mint=<MINT> and verify full scorecard is rendered at the top
                    st_after, _, html_after = request(
                        'GET',
                        loc_post,
                        headers={'Host': f'127.0.0.1:{port}'},
                    )
                    self.assertEqual(st_after, 200)
                    self.assertIn('id="microstructure-risk-card"', html_after)
                    self.assertIn('id="executive-verdict-banner"', html_after)
                    self.assertIn('Current Live Snapshot (Age: 40s) Red-Flag Scorecard', html_after)
                    self.assertIn('id="parameterized-execution"', html_after)

                    # Verify layout order after fetch: #microstructure-risk-card and #parameterized-execution
                    # appear BEFORE #preset-examples-panel
                    self.assertLess(
                        html_after.index('id="microstructure-risk-card"'),
                        html_after.index('id="preset-examples-panel"'),
                    )
                    self.assertLess(
                        html_after.index('id="parameterized-execution"'),
                        html_after.index('id="preset-examples-panel"'),
                    )
                    self.assertIn('<details class="panel" id="preset-examples-panel">', html_after)
            finally:
                server.shutdown()
                thread.join()

    def test_real_world_live_audit_87CQtouHSb6YCXaPZ1pp8jD56VudRMXBVqU3oDMD1UJT_page_cap_and_rug_dump(self):
        """Verify real-world burst coin 87CQtouHSb6YCXaPZ1pp8jD56VudRMXBVqU3oDMD1UJT with 0 RPC calls."""
        mint = '87CQtouHSb6YCXaPZ1pp8jD56VudRMXBVqU3oDMD1UJT'
        payload = knowledge_dashboard.data(mint)
        self.assertTrue(payload['found'])

        offline = payload.get('offline_audit')
        self.assertIsNotNone(offline)
        card = offline['risk_card']

        # Verify safety guardrails
        self.assertIsNone(card['predictive_buy_recommendation'])
        self.assertFalse(card['live_scoring_enabled'])
        self.assertFalse(card['positive_ev_claim'])

        # Executive verdict banner renders RED with rug-dump detection
        ev = card['executive_verdict']
        self.assertEqual(ev['level'], 'red')
        self.assertEqual(ev['badge'], 'HIGH TRAP RISK — Creator & Sniper Rug-Dump Detected in 0s–7s')
        self.assertIn('Creator dumped 22.99 SOL net', ev['takeaway'])

        # Window scorecard verification
        windows = card['windows']
        w30 = windows['age_30']
        w60 = windows['age_60']
        w_live = windows['live_snapshot']

        self.assertEqual(w30['status'], 'unavailable')
        self.assertEqual(w60['status'], 'unavailable')
        self.assertEqual(w_live['status'], 'verified_live_snapshot')
        self.assertEqual(w_live['age'], 7)
        self.assertEqual(w_live['label'], 'Verified Opening Snapshot (0s–7s · 400-Tx Page Cap Reached)')

        # Metrics verification across all 205 burst trades
        metrics = w_live['metrics']
        self.assertEqual(metrics['total_trades'], 205)
        self.assertEqual(metrics['buys'], 108)
        self.assertEqual(metrics['sells'], 97)
        self.assertAlmostEqual(metrics['buy_volume_sol'], 127.36, delta=0.01)
        self.assertAlmostEqual(metrics['sell_volume_sol'], 97.11, delta=0.01)
        self.assertAlmostEqual(metrics['creator_net_sol'], -22.99, delta=0.01)
        self.assertGreater(metrics['prior_buyer_sell_sol'], 90.0)
        self.assertGreater(metrics['prior_buyer_sell_pct_of_buy_volume'], 70.0)

        # Red flags: Creator outflow, sniper distribution, failed slot-0 graduation all TRIGGERED
        rfs = w_live['red_flags']
        self.assertTrue(rfs['failed_slot0_graduation']['flagged'])
        self.assertTrue(rfs['creator_selling_outflow']['flagged'])
        self.assertTrue(rfs['prior_buyer_selling']['flagged'])
        self.assertFalse(rfs['buyer_concentration']['flagged'])
        self.assertFalse(rfs['inactivity_or_stalling_momentum']['flagged'])

        # Rendered HTML includes high trap risk verdict, snapshot label, and extend page cap button
        html = knowledge_dashboard.view(payload, queue_token='test-tok', controls=True)
        self.assertIn('HIGH TRAP RISK — Creator &amp; Sniper Rug-Dump Detected in 0s–7s', html)
        self.assertIn('Verified Opening Snapshot (0s–7s · 400-Tx Page Cap Reached)', html)
        self.assertIn('⚡ Fetch More Pages (Extend Page Cap 4 -&gt; 12 · Up to ~120 Credits)', html)


if __name__ == '__main__':
    unittest.main()
