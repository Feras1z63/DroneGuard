#!/usr/bin/env bash

set -euo pipefail

SETUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="${DRONEGUARD_LAB_DIR:-$HOME/DroneGuard-Reproduction}"

ARDUPILOT_COMMIT="92b0cd788ec29406f26c6f9c31d5ceedbd1cc538"
GRYPHON_COMMIT="d42bbfd7cf96ab4c079471851e563ec4ff963529"

install_sitl() {
    sudo apt-get update
    sudo apt-get install -y git python3 python3-venv

    git clone https://github.com/ArduPilot/ardupilot.git \
        "$LAB_DIR/ardupilot"

    cd "$LAB_DIR/ardupilot"

    git checkout "$ARDUPILOT_COMMIT"
    git submodule update --init --recursive

    Tools/environment_install/install-prereqs-ubuntu.sh -y

    python3 -m venv --system-site-packages "$LAB_DIR/venv-sitl"

    source "$LAB_DIR/venv-sitl/bin/activate"

    python -m pip install -r "$SETUP_DIR/requirements-sitl.txt"

    ./waf configure --board sitl
    ./waf copter

    deactivate
}

install_gryphon() {
    sudo apt-get update
    sudo apt-get install -y git python3 python3-venv \
        python3-wxgtk4.0 libgtk-3-dev

    git clone https://github.com/emantas/GRYPHON_dft.git \
        "$LAB_DIR/gryphon"

    git -C "$LAB_DIR/gryphon" checkout "$GRYPHON_COMMIT"

    /usr/bin/python3 -m venv --system-site-packages \
        "$LAB_DIR/venv-gryphon"

    "$LAB_DIR/venv-gryphon/bin/python" -m pip install \
        -r "$SETUP_DIR/requirements-gryphon.txt"

    echo "GRYPHON installed."
    echo "Apply the documented compatibility patch before map analysis."
}

mkdir -p "$LAB_DIR"

case "${1:-}" in
    sitl)
        install_sitl
        ;;
    gryphon)
        install_gryphon
        ;;
    *)
        echo "Usage: bash setup/install.sh {sitl|gryphon}"
        exit 1
        ;;
esac

echo "Installation completed."
