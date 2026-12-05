#!/usr/bin/env bash
# One-command launcher: checkpoint server (separate process) + DroneGuard interface.
# The simulation backend (SITL only, or Gazebo 3D + camera) is chosen in the interface; ArduPilot SITL,
# Gazebo and the camera bridge are started and stopped by the application, not from a terminal.
cd "$(dirname "${BASH_SOURCE[0]}")"
[ -x .venv/bin/python ] || bash scripts/setup_v5_env.sh
# keep the environment in step with requirements-v5.txt (e.g. Pillow for video) without touching other environments
STAMP=".venv/.requirements.sha256"
NOW="$(sha256sum requirements-v5.txt | cut -d' ' -f1)"
if [ "$(cat "$STAMP" 2>/dev/null)" != "$NOW" ]; then
  .venv/bin/python -m pip install --disable-pip-version-check -q -r requirements-v5.txt && echo "$NOW" > "$STAMP"
fi
# GPU rendering for Gazebo under WSL2 (verified on the benchmark PC: D3D12, OpenGL 4.6, RTX 3060)
if grep -qi microsoft /proc/version 2>/dev/null; then
  export GALLIUM_DRIVER="${GALLIUM_DRIVER:-d3d12}" MESA_D3D12_DEFAULT_ADAPTER_NAME="${MESA_D3D12_DEFAULT_ADAPTER_NAME:-NVIDIA}"
fi
PORT="${DG_APP_PORT:-8000}"
if [ -z "${DG_NO_BROWSER:-}" ]; then
  ( sleep 3; command -v explorer.exe >/dev/null 2>&1 && explorer.exe "http://localhost:${PORT}" >/dev/null 2>&1 || true ) &
fi
mkdir -p "${DG_HOME:-$HOME/DroneGuard-V5-Data}"
echo "DroneGuard V5 -> http://localhost:${PORT}   (log: ${DG_HOME:-$HOME/DroneGuard-V5-Data}/app.log)"
exec .venv/bin/python -m droneguard.app >> "${DG_HOME:-$HOME/DroneGuard-V5-Data}/app.log" 2>&1
