#!/usr/bin/env bash
set -euo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"
WORK="${HOME}/DroneGuard_gryphon_repro"
ENV_NAME="gryphon_a3_repro"
COMMIT="d42bbfd7cf96ab4c079471851e563ec4ff963529"

echo "===== PLATFORM CHECK ====="
if [ "$(uname -s)" != "Darwin" ]; then
    echo "This installer is for macOS only."
    exit 1
fi

ARCH="$(awk '/^Architecture:/{getline; print; exit}' "$BASE/environment-info.txt")"

if [ "$(uname -m)" != "$ARCH" ]; then
    echo "Architecture differs from the recorded environment."
    exit 1
fi

if [ -e "$WORK" ]; then
    echo "Working directory already exists. Stop."
    exit 1
fi

echo "===== CREATE PYTHON ENVIRONMENT ====="
conda env create -n "$ENV_NAME" -f "$BASE/environment-macos.yml"

echo "===== CLONE GRYPHON ====="
git clone https://github.com/emantas/gryphon_dft.git "$WORK"

git -C "$WORK" checkout --detach "$COMMIT"

echo "===== APPLY COMPATIBILITY PATCH ====="
git -C "$WORK" apply --check "$BASE/gryphon_compatibility.patch"
git -C "$WORK" apply "$BASE/gryphon_compatibility.patch"

echo "===== VERIFY INSTALLATION ====="
conda run -n "$ENV_NAME" python --version
conda run -n "$ENV_NAME" python -m pip check
git -C "$WORK" rev-parse HEAD
git -C "$WORK" diff --stat

echo "===== SETUP COMPLETED ====="
