#!/bin/bash
# Baseline: boltons' own tests + doctests, branch coverage.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${BT_VENV:-$HOME/boltons-testing-venv}"
WORK="${BT_WORK:-$HOME/boltons-testing-work}/boltons"
OUT="$ROOT/results/baseline"

mkdir -p "$OUT"
bash "$ROOT/scripts/fetch_upstream.sh" "$WORK"
cd "$WORK"

run() {  # name, pytest args...
  local name="$1"; shift
  rm -f .coverage
  "$VENV/bin/python" -m pytest -q -p no:cacheprovider "$@" \
    --cov=boltons --cov-branch --cov-report=json:"$OUT/$name.json" --cov-report= \
    > "$OUT/$name.log" 2>&1 || echo "pytest exit $? ($name)"
  sed -i "s#$HOME#~#g" "$OUT/$name.log"
  tail -n 4 "$OUT/$name.log"
}

run tests_only tests
run tests_and_doctests --doctest-modules boltons tests
