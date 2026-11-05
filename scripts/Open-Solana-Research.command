#!/bin/bash
# Finder shortcut for a dashboard-only, loopback session on this Mac.
set -eu
repo="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo"
if [[ ! -x .venv/bin/python ]]; then
    printf '%s\n' 'Dashboard setup is missing. Follow the setup steps in docs/OWNER-GUIDE.md.'
    exit 1
fi
export SOLANA_RESEARCH_WORK="${SOLANA_RESEARCH_WORK:-$repo/work}"
exec .venv/bin/python -m suite serve --port "${SOLANA_DASHBOARD_PORT:-8876}" --seconds 28800 --read-only --open-browser
