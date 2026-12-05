#!/usr/bin/env bash
# DroneGuard V5 - Gazebo Harmonic backend setup for the benchmark PC (Ubuntu 24.04 on WSL2).
#
# What it does (nothing else):
#   1. adds the official OSRF package source and installs Gazebo Harmonic (gz-harmonic),
#      the Gazebo Python bindings used by the camera bridge, and the build dependencies of
#      the ArduPilot Gazebo plugin (the list in the plugin's own README for Harmonic);
#   2. clones ArduPilot/ardupilot_gazebo at the pinned commit into ~/DroneGuard-V5-Gazebo and builds it;
#   3. installs Pillow into the DroneGuard V5 virtual environment (.venv of this checkout).
# What it does NOT touch: ~/ardupilot (version and build stay as they are), ~/venv-ardupilot,
#   ~/venv-gryphon, ~/DroneGuard-Demo, ~/DroneGuard-A3, the A3 evidence, any DroneGuard data folder.
#
# Run it yourself in a WSL terminal (it asks for your sudo password once):
#     bash scripts/setup_gazebo_harmonic.sh            # install and build
#     bash scripts/setup_gazebo_harmonic.sh --check    # only report what is present / missing
# STATUS: the application code that uses this installation was exercised in the development
# workspace with Gazebo Harmonic 8.10 from another package source; THIS script itself has not
# been run on the benchmark PC yet. Read the summary it prints at the end.
set -euo pipefail

PLUGIN_COMMIT="f116b03552d05c8d0b0bed5ed67033a1183121d1"     # ArduPilot/ardupilot_gazebo main, 2026-10-29
GZ_HOME="${DG_GAZEBO_HOME:-$HOME/DroneGuard-V5-Gazebo}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export GALLIUM_DRIVER="${GALLIUM_DRIVER:-d3d12}" MESA_D3D12_DEFAULT_ADAPTER_NAME="${MESA_D3D12_DEFAULT_ADAPTER_NAME:-NVIDIA}"

check() {
  echo "== DroneGuard Gazebo backend check =="
  local ok=0
  item() { if eval "$2" >/dev/null 2>&1; then echo "  [ok]      $1"; else echo "  [MISSING] $1"; ok=1; fi; }
  item "Gazebo Harmonic command (gz sim 8.x)"            "gz sim --versions | grep -q '^8\.'"
  item "Gazebo Python bindings (python3-gz-transport13)" "/usr/bin/python3 -c 'import gz.transport13, gz.msgs10.image_pb2'"
  item "ArduPilot plugin built"                          "test -f '$GZ_HOME/ardupilot_gazebo/build/libArduPilotPlugin.so'"
  item "World iris_runway.sdf"                           "test -f '$GZ_HOME/ardupilot_gazebo/worlds/iris_runway.sdf'"
  item "ArduCopter SITL binary (unchanged ~/ardupilot)"   "test -x '$HOME/ardupilot/build/sitl/bin/arducopter'"
  item "Pillow in the DroneGuard environment"            "'$REPO/.venv/bin/python' -c 'import PIL'"
  item "OpenGL through the GPU (D3D12)"                  "glxinfo -B | grep -qi 'D3D12'"
  echo "  plugin commit: $(git -C "$GZ_HOME/ardupilot_gazebo" rev-parse HEAD 2>/dev/null || echo 'not cloned') (pinned: $PLUGIN_COMMIT)"
  echo "  gz sim versions: $(gz sim --versions 2>/dev/null | tr '\n' ' ' || true)"
  return $ok
}

if [ "${1:-}" = "--check" ]; then check; exit $?; fi

echo "== 1/3 Gazebo Harmonic packages (sudo) =="
sudo apt-get update
sudo apt-get install -y curl lsb-release gnupg git cmake build-essential pkg-config mesa-utils
sudo curl -fsSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/gazebo-stable.list >/dev/null
sudo apt-get update
sudo apt-get install -y gz-harmonic python3-gz-transport13 python3-gz-msgs10 \
  libgz-sim8-dev rapidjson-dev libopencv-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
  gstreamer1.0-plugins-bad gstreamer1.0-plugins-ugly gstreamer1.0-libav gstreamer1.0-gl

echo "== 2/3 ArduPilot Gazebo plugin at $PLUGIN_COMMIT =="
mkdir -p "$GZ_HOME"
if [ ! -d "$GZ_HOME/ardupilot_gazebo/.git" ]; then
  git clone https://github.com/ArduPilot/ardupilot_gazebo.git "$GZ_HOME/ardupilot_gazebo"
fi
git -C "$GZ_HOME/ardupilot_gazebo" fetch --quiet origin
git -C "$GZ_HOME/ardupilot_gazebo" checkout --quiet "$PLUGIN_COMMIT"
export GZ_VERSION=harmonic
cmake -S "$GZ_HOME/ardupilot_gazebo" -B "$GZ_HOME/ardupilot_gazebo/build" -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build "$GZ_HOME/ardupilot_gazebo/build" -j"$(nproc)"

echo "== 3/3 DroneGuard environment =="
[ -x "$REPO/.venv/bin/python" ] || bash "$REPO/scripts/setup_v5_env.sh"
"$REPO/.venv/bin/pip" install -q -r "$REPO/requirements-v5.txt"

echo
check || { echo "Some items are missing - see above."; exit 1; }
echo
echo "Ready. In the DroneGuard interface choose 'Gazebo 3D + camera' as the simulation backend,"
echo "or make it the default with:  echo 'export DG_BACKEND=gazebo' >> ~/.bashrc"
