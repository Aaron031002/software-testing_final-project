#!/bin/bash
# Create the Linux environment used for every measurement (mutmut needs Linux).
#
# Usage: bash scripts/setup_wsl.sh [path/to/pip-*.whl]
# The optional wheel bootstraps pip where the distro ships no ensurepip.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${BT_VENV:-$HOME/boltons-testing-venv}"
PIP_WHEEL="${1:-}"

if [ ! -x "$VENV/bin/python" ]; then
  if [ -n "$PIP_WHEEL" ]; then
    python3 -m venv --without-pip "$VENV"
    "$VENV/bin/python" "$PIP_WHEEL/pip" install --no-index "$PIP_WHEEL"
  else
    python3 -m venv "$VENV"
  fi
fi

if [ -f "$ROOT/requirements.lock" ]; then
  "$VENV/bin/python" -m pip install -q -r "$ROOT/requirements.lock"
else
  "$VENV/bin/python" -m pip install -q -r "$ROOT/requirements.in"
  "$VENV/bin/python" -m pip freeze --exclude pip > "$ROOT/requirements.lock"
fi
"$VENV/bin/python" --version
"$VENV/bin/python" -m pip freeze | grep -iE '^(pytest|pytest-cov|coverage|mutmut|hypothesis)=='
