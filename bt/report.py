"""Turn the measured JSON files into results/summary.md (no hand-typed numbers)."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import mean

from bt.classified import equivalent
from bt.targets import CORE_MODULES

ROOT = Path(__file__).resolve().parent.parent
GROUPS = [("A 上游官方測試（含 doctest）", ["baseline_doctest"], None),
          ("（參考）上游，不含 doctest", ["baseline"], None)] + [
    (label, [f"{arm}/rep{r}{suffix}" for r in (1, 2, 3)], key)
    for label, arm, suffix, key in [
        ("B 只給原始碼", "B", "", "B"), ("C ＋EP/BVA 表", "C", "", "C"),
        ("D 第 1 輪", "D", "_round1", "r1"), ("D 第 2 輪", "D", "_round2", "r2"),
        ("D 第 3 輪", "D", "_round3", "r3"),
    ]]


def spread(values: list[float], digits: int = 1) -> str:
    if len(values) == 1:
        return f"{values[0]:.{digits}f}"
    return f"{mean(values):.{digits}f}（{min(values):.{digits}f}–{max(values):.{digits}f}）"


def load(kind: str, suites: list[str]) -> list[dict]:
    paths = [ROOT / f"results/{kind}/{s}.json" for s in suites]
    return [json.loads(p.read_text(encoding="utf-8")) for p in paths if p.exists()]


def llm_cost() -> dict[str, tuple[int, int]]:
    """(calls, output tokens) per step, over the three repetitions; reruns excluded."""
    cost: dict[str, tuple[int, int]] = {}
    with (ROOT / "llm_raw/audit.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["violation"] == "yes":
                continue
            name = row["answer"]
            key = name.rsplit("_", 1)[-1] if name.startswith("D") else name[0]
            calls, tokens = cost.get(key, (0, 0))
            cost[key] = (calls + 1, tokens + int(row["output_tokens"]))
    return cost


def killable_score(result: dict, equal: set[str]) -> float:
    """Percent killed of the mutants not classified as equivalent."""
    m = result["mutation"]
    alive = [x for x in m["survivors"] if x not in equal]
    total = m["overall"]["total"] - len(equal)
    return 100 * (total - len(alive)) / total


def main() -> None:
    equal = equivalent()
    cost = llm_cost()
    head = ("| 組別 | 測試數 | 無效測試 % | 分支覆蓋率 % | 突變分數 % | 綁死實作的測試數 "
            "| 排除後突變分數 % | 再去除等價突變 % | LLM 呼叫 | 輸出 token（約） |")
    lines = ["# 結果總表", "",
             "由 `python -m bt.report` 產生。LLM 各組是 3 次重複的平均（最小–最大）。"
             "D 各輪的測試是累積的；呼叫次數與 token 是該步驟本身、3 次重複合計（D 另需先有 C）。", "",
             head, "| --- |" + " --- |" * 9]
    modules = ["", "## 各模組突變分數 %（排除綁死實作的測試）", "",
               "| 組別 | " + " | ".join(CORE_MODULES) + " |", "| --- |" + " --- |" * len(CORE_MODULES)]
    for label, suites, key in GROUPS:
        full, fair = load("arms", suites), load("decoupled", suites)
        if not full or len(full) != len(fair):
            continue
        calls, tokens = cost.get(key, (0, 0))
        lines.append("| " + " | ".join([
            label,
            spread([r["tests"] for r in full], 0),
            spread([100 * r["invalid_rate"] for r in full]),
            spread([r["coverage"]["overall"]["percent"] for r in full]),
            spread([100 * r["mutation"]["overall"]["score"] for r in full]),
            spread([r["coupled"] for r in fair], 0),
            spread([100 * r["mutation"]["overall"]["score"] for r in fair]),
            spread([killable_score(r, equal) for r in fair]),
            str(calls) if key else "–", f"{tokens:,}" if key else "–",
        ]) + " |")
        modules.append(f"| {label} | " + " | ".join(
            spread([100 * r["mutation"]["modules"][m]["score"] for r in fair]) for m in CORE_MODULES) + " |")
    text = "\n".join(lines + modules) + "\n"
    (ROOT / "results/summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
