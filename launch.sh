#!/usr/bin/env bash
# One-command launcher: checkpoint server (separate process) + DroneGuard interface.
cd "$(dirname "${BASH_SOURCE[0]}")"
[ -x .venv/bin/python ] || bash scripts/setup_v5_env.sh
PORT="${DG_APP_PORT:-8000}"
( sleep 3; command -v explorer.exe >/dev/null 2>&1 && explorer.exe "http://localhost:${PORT}" >/dev/null 2>&1 || true ) &
exec .venv/bin/python -m droneguard.app
