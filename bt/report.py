"""Turn results/arms/**/*.json into results/summary.md (no hand-typed numbers)."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from bt.targets import CORE_MODULES

ROOT = Path(__file__).resolve().parent.parent
ARMS = ROOT / "results/arms"
GROUPS = [("上游原有測試", ["baseline"])] + [
    (label, [f"{arm}/rep{r}{suffix}" for r in (1, 2, 3)])
    for label, arm, suffix in [
        ("B 只給原始碼", "B", ""), ("C ＋EP/BVA 表", "C", ""),
        ("D 第 1 輪", "D", "_round1"), ("D 第 2 輪", "D", "_round2"), ("D 第 3 輪", "D", "_round3"),
    ]]


def spread(values: list[float], digits: int = 1) -> str:
    if len(values) == 1:
        return f"{values[0]:.{digits}f}"
    return f"{mean(values):.{digits}f}（{min(values):.{digits}f}–{max(values):.{digits}f}）"


def main() -> None:
    lines = ["# 結果總表", "", "由 `python -m bt.report` 從 `results/arms/` 產生。"
             "LLM 各組是 3 次重複的平均（最小–最大）。", "",
             "| 組別 | 重複 | 測試數 | 無效測試 % | 分支覆蓋率 % | 突變分數 % |",
             "| --- | --- | --- | --- | --- | --- |"]
    modules = ["", "## 各模組突變分數 %", "", "| 組別 | " + " | ".join(CORE_MODULES) + " |",
               "| --- |" + " --- |" * len(CORE_MODULES)]
    for label, suites in GROUPS:
        found = [json.loads((ARMS / f"{s}.json").read_text(encoding="utf-8"))
                 for s in suites if (ARMS / f"{s}.json").exists()]
        if not found:
            continue
        lines.append("| " + " | ".join([
            label, str(len(found)),
            spread([r["tests"] for r in found], 0),
            spread([100 * r["invalid_rate"] for r in found]),
            spread([r["coverage"]["overall"]["percent"] for r in found]),
            spread([100 * r["mutation"]["overall"]["score"] for r in found]),
        ]) + " |")
        modules.append(f"| {label} | " + " | ".join(
            spread([100 * r["mutation"]["modules"][m]["score"] for r in found])
            for m in CORE_MODULES) + " |")
    text = "\n".join(lines + modules) + "\n"
    (ROOT / "results/summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
