"""The functions under test, loaded from strategy/targets.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE_MODULES = ["urlutils", "timeutils", "strutils"]


def load_targets() -> list[dict]:
    """Each entry: id, module, name, mutate (functions whose mutants count), risk."""
    return json.loads((ROOT / "strategy" / "targets.json").read_text(encoding="utf-8"))
