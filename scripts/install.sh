#!/usr/bin/env bash
# Project V — G0 installation script.
# Creates a local virtualenv and installs the package in editable mode with
# dev extras. Idempotent: re-running reuses the existing .venv.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-python3}"
VENV="${VENV:-.venv}"

echo "[project-v] using $("$PYTHON" --version) at $(command -v "$PYTHON")"

if [ ! -d "$VENV" ]; then
    echo "[project-v] creating virtualenv at $VENV"
    "$PYTHON" -m venv "$VENV"
fi

# shellcheck disable=SC1091
source "$VENV/bin/activate"

python -m pip install --upgrade pip >/dev/null
echo "[project-v] installing package (editable) with dev extras"
pip install -e ".[dev]"

echo "[project-v] running G0 check"
python scripts/g0_check.py

echo "[project-v] install complete. Activate with: source $VENV/bin/activate"
