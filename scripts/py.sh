#!/bin/bash
# Run a Python command in the measurement environment: bash scripts/py.sh -m bt.mutation ...
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
exec "${BT_VENV:-$HOME/boltons-testing-venv}/bin/python" "$@"
