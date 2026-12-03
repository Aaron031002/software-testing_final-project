#!/bin/bash
# Run repaired tests on the pinned boltons: bash scripts/rq2.sh INV-01   (or: all)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${BT_WORK:-$HOME/boltons-testing-work}/boltons"
FILES=("$ROOT/rq2/$1.py")
[ "${1:-all}" = all ] && FILES=("$ROOT"/rq2/INV-*.py)
cd "$WORK" || exit 1
PYTHONPATH="$WORK" PYTHONDONTWRITEBYTECODE=1 exec "${BT_VENV:-$HOME/boltons-testing-venv}/bin/python" \
  -m pytest -q -p no:cacheprovider --import-mode=importlib --tb="${TB:-short}" --rootdir "$ROOT/rq2" "${FILES[@]}"
