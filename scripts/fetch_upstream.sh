#!/bin/bash
# Check out the pinned boltons commit into a work directory.
#
# Usage: bash scripts/fetch_upstream.sh [dest]
# Uses the local clone in upstream/ when it has the commit, else GitHub.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:-${BT_WORK:-$HOME/boltons-testing-work}/boltons}"
SHA="$(tr -d '[:space:]' < "$ROOT/UPSTREAM_COMMIT")"

SRC="https://github.com/mahmoud/boltons"
if git -c safe.directory='*' -C "$ROOT/upstream" cat-file -e "$SHA" 2>/dev/null; then
  SRC="$ROOT/upstream"
fi

rm -rf "$DEST"
mkdir -p "$(dirname "$DEST")"
git -c safe.directory='*' -c core.autocrlf=false clone -q --no-checkout "$SRC" "$DEST"
git -C "$DEST" -c core.autocrlf=false checkout -q "$SHA"
echo "boltons $(git -C "$DEST" rev-parse --short HEAD) -> $DEST"
