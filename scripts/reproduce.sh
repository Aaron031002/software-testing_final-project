#!/bin/bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONPATH="${BT_WORK:-$HOME/boltons-testing-work}/boltons" PYTHONDONTWRITEBYTECODE=1 \
  exec "${BT_VENV:-$HOME/boltons-testing-venv}/bin/python" "$ROOT/findings/reproduce.py"
