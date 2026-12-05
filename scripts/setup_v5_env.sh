#!/usr/bin/env bash
# One-time setup of the separate DroneGuard V5 environment (.venv inside this checkout).
# Does not modify ~/venv-ardupilot, ~/venv-gryphon, ~/ardupilot or any A3 folder.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements-v5.txt
.venv/bin/python - <<'PY'
from droneguard.config import load_config, provision
cfg = load_config()
print("provisioning:", provision(cfg))
print("data folder :", cfg.home_path)
print("SITL binary :", cfg.sitl_binary, "(found)" if cfg.sitl_binary.is_file() else "(NOT FOUND - set DG_ARDUPILOT)")
PY
echo "Setup complete. Start DroneGuard with ./launch.sh"
