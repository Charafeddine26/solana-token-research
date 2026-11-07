#!/bin/zsh
set -e

cd "$(dirname "$0")"
export SOLANA_RESEARCH_WORK="$PWD/work"

echo "================================================================================"
echo "  SOLANA LAUNCH RESEARCH — OWNER DASHBOARD"
echo "================================================================================"
echo "  Dashboard URL:       http://127.0.0.1:8767/"
echo "  Coin Inspector URL:  http://127.0.0.1:8767/contract-audit"
echo "  Why Signals Fail:    http://127.0.0.1:8767/indicator"
echo "  Batch Summary:       http://127.0.0.1:8767/results?view=cumulative"
echo "--------------------------------------------------------------------------------"
echo "  CREDIT SAFETY:       Browsing all 203 saved coins uses 0 Helius credits."
echo "                       Live indicator experiments are permanently disabled."
echo "  HOW TO CLOSE:        Press Ctrl+C in this Terminal window at any time."
echo "================================================================================"
echo ""

exec .venv/bin/python -m suite serve --port 8767 --seconds 14400 --open-browser
