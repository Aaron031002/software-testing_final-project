#!/bin/bash
# Run the Hypothesis suite against the pinned boltons.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${BT_WORK:-$HOME/boltons-testing-work}/boltons"
cd "$WORK" || exit 1
PYTHONPATH="$WORK" PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY=/tmp/hyp \
  exec "${BT_VENV:-$HOME/boltons-testing-venv}/bin/python" -m pytest -q -p no:cacheprovider \
  --rootdir "$ROOT/tests_property" "$ROOT/tests_property" "$@"
