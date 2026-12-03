"""Map EP/BVA rows to tests through the row IDs in test docstrings.

    python -m bt.traceability    # writes results/traceability.md
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from bt.generate import suite_files
from bt.targets import CORE_MODULES

ROOT = Path(__file__).resolve().parent.parent
ROW = re.compile(r"\b[A-Z]{2}-(?:EP|BV)\d+\b")


def rows() -> list[tuple[str, str, bool]]:
    """(id, condition, documented) for every table row, in file order."""
    out = []
    for module in CORE_MODULES:
        for line in (ROOT / f"strategy/ep_bva/{module}.md").read_text(encoding="utf-8").splitlines():
            if m := re.match(r"\| ([A-Z]{2}-(?:EP|BV)\d+) \| [^|]+\| (.+?) \| (.+) \|$", line):
                out.append((m[1], m[2].strip(), not m[3].startswith("未載明")))
    return out


def ids_by_test(source: str) -> dict[str, set[str]]:
    found = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            found[node.name] = set(ROW.findall(ast.get_docstring(node) or ""))
    return found


def main() -> None:
    table = rows()
    need = {i for i, _, documented in table if documented}
    lines = ["# 可追溯矩陣", "", "由 `python -m bt.traceability` 產生：讀測試函式 docstring 裡的編號。",
             "無效測試（在原版 boltons 上會失敗）不算覆蓋。", "",
             "| 測試組 | 有對應測試的列 | 沒有對應測試的列 |", "| --- | --- | --- |"]
    matrix: dict[str, list[str]] = {}
    for suite in ("C/rep1", "C/rep2", "C/rep3"):
        data = json.loads((ROOT / f"results/arms/{suite}.json").read_text(encoding="utf-8"))
        invalid = {t.split("[")[0].split("::")[-1] for t in data["invalid_tests"]}
        covered = {}
        for f in suite_files(suite):
            for test, ids in ids_by_test(f.read_text(encoding="utf-8")).items():
                if test not in invalid:
                    for i in ids:
                        covered.setdefault(i, []).append(f"{f.stem}::{test}")
        missing = [i for i, _, _ in table if i in need and i not in covered]
        lines.append(f"| {suite} | {len(need & set(covered))}/{len(need)} | {'、'.join(missing) or '無'} |")
        if suite == "C/rep1":
            matrix = covered
    lines += ["", "## C/rep1 逐列對應", "", "| 編號 | 輸入條件 | 測試 |", "| --- | --- | --- |"]
    for i, condition, documented in table:
        tests = "<br>".join(f"`{t}`" for t in matrix.get(i, [])) or ("**沒有**" if documented else "未載明，不測")
        lines.append(f"| {i} | {condition} | {tests} |")
    (ROOT / "results/traceability.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:11]))


if __name__ == "__main__":
    main()
