"""Write the empty arm A files: one comment per EP/BVA row, no test code.

Arm A is the human control group, so nothing here may contain a test body.
Existing files are never overwritten.
"""

import re
from pathlib import Path

from bt.targets import CORE_MODULES

ROOT = Path(__file__).resolve().parent.parent


def skeleton(module: str, table: str) -> str:
    out = [f'"""Arm A: written by hand, without AI. Module boltons.{module}."""\n',
           "import pytest\n", f"from boltons import {module}\n"]
    for line in table.splitlines():
        if line.startswith("## "):
            out.append(f"\n\n# ===== {line[3:]} =====")
        elif m := re.match(r"\| ([A-Z]{2}-(?:EP|BV)\d+) \| [^|]+\| (.+) \| (.+) \|$", line):
            out.append(f"# {m[1]}: {m[2].strip()} -> {m[3].strip()}")
    return "\n".join(out) + "\n"


def main() -> None:
    dest = ROOT / "arms/A/human"
    dest.mkdir(parents=True, exist_ok=True)
    for module in CORE_MODULES:
        path = dest / f"test_{module}.py"
        if path.exists():
            print(f"kept {path.name}")
            continue
        table = (ROOT / f"strategy/ep_bva/{module}.md").read_text(encoding="utf-8")
        path.write_text(skeleton(module, table), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
