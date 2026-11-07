#!/bin/zsh
set -e

cd "$(dirname "$0")"
export SOLANA_RESEARCH_WORK="$PWD/work"

echo "================================================================================"
echo "  SOLANA LAUNCH RESEARCH — LIVE / NEW COIN INSPECTOR"
echo "================================================================================"
echo "  TIMING TIP:  For a full 30s/60s scorecard and outcome check, the coin should"
echo "               be at least 1–4 minutes old."
echo "  BUDGET CAP:  Uses up to 270 Helius credits (max 36–38 RPC operations)."
echo "================================================================================"
echo ""

if [ -n "$1" ]; then
  MINT="$1"
else
  printf "Paste the Solana token mint address to audit (uses up to 270 Helius credits): "
  read -r MINT
fi

MINT="${MINT//[[:space:]]/}"
if [ -z "$MINT" ]; then
  echo "No mint address entered. Exiting (0 credits used)."
  exit 1
fi

echo ""
echo "[1/3] Queuing bounded single-contract audit for: $MINT ..."
.venv/bin/python -c "
import sys
from suite import audit_jobs
mint = sys.argv[1]
code = audit_jobs.queue(mint, audit_jobs.token(), True)
if code != 303:
    sys.exit(f'Failed to queue mint (HTTP status {code}). Check that the address is a valid 32-byte base58 Solana mint.')
" "$MINT"

echo "[2/3] Running authorized Helius history collection for $MINT ..."
.venv/bin/python -m suite.audit_jobs run "$MINT" --authorize-provider

URL="http://127.0.0.1:8767/contract-audit?mint=$MINT"
echo "[3/3] Opening audit scorecard at: $URL"
if lsof -iTCP:8767 -sTCP:LISTEN >/dev/null 2>&1; then
  open "$URL"
else
  echo "Starting local dashboard server on http://127.0.0.1:8767 ..."
  (sleep 1 && open "$URL") &
  exec .venv/bin/python -m suite serve --port 8767 --seconds 14400
fi
