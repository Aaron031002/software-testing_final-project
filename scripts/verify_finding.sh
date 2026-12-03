#!/bin/bash
# Usage: bash scripts/verify_finding.sh F8_parse_timedelta.patch test_F8.py
# The regression test must fail on the pinned boltons and pass with the patch,
# and the whole boltons suite (with doctests) must still pass.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${BT_VENV:-$HOME/boltons-testing-venv}/bin/python"
DEST="$(mktemp -d)/boltons"
bash "$ROOT/scripts/fetch_upstream.sh" "$DEST"
cp "$ROOT/findings/$2" "$DEST/tests/test_finding_regression.py"
cd "$DEST" || exit 1
run() { PYTHONPATH="$DEST" "$PY" -m pytest -q -p no:cacheprovider "$@" 2>&1 | tail -n 4; }
echo "== before the patch (must fail)"; run tests/test_finding_regression.py
tr -d '\r' < "$ROOT/findings/$1" | git apply --recount - || exit 1
git diff --stat
echo "== after the patch (must pass)"; run tests/test_finding_regression.py
echo "== full boltons suite with the patch (must pass)"; run --doctest-modules boltons tests
