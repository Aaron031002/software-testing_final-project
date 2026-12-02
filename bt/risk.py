"""Score every function of the core modules: risk = likelihood x impact (1-3 each).

likelihood = 1 + (2 or more branches the existing tests and doctests miss)
               + (8 or more branches, or 3 or more parameters)
impact     = 1 + (name used from 2 or more other places in boltons)
               + (2 or more past bug-fix commits touching its lines)

Writes strategy/risk_scores.csv. Run after scripts/baseline_coverage.sh.
"""

from __future__ import annotations

import ast
import csv
import json
import os
import re
import subprocess
from pathlib import Path

from bt.targets import CORE_MODULES

ROOT = Path(__file__).resolve().parent.parent
REPO = Path(os.environ.get("BT_WORK", Path.home() / "boltons-testing-work")) / "boltons"
FIX = re.compile(r"\b(fix|fixes|fixed|bug|correct|incorrect|wrong|crash|edge)\b", re.I)


def likelihood(missing: int, branches: int, params: int) -> int:
    return 1 + (missing >= 2) + (branches >= 8 or params >= 3)


def impact(uses: int, fixes: int) -> int:
    return 1 + (uses >= 2) + (fixes >= 2)


def functions(tree: ast.Module):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            yield node.name, node
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef):
                    yield f"{node.name}.{sub.name}", sub


def fix_commits(path: str, start: int, end: int) -> int:
    out = subprocess.run(
        ["git", "log", f"-L{start},{end}:{path}", "-s", "--format=%s"],
        cwd=REPO, text=True, capture_output=True, check=True).stdout
    return sum(1 for line in out.splitlines() if FIX.search(line))


def main() -> None:
    cov = json.loads((ROOT / "results/baseline/tests_and_doctests.json").read_text())
    sources = {p.stem: p.read_text(encoding="utf-8") for p in (REPO / "boltons").glob("*.py")}
    rows = []
    for module in CORE_MODULES:
        path = f"boltons/{module}.py"
        regions = cov["files"][path]["functions"]
        for qual, node in functions(ast.parse(sources[module])):
            summary = regions.get(qual, {}).get("summary")
            if summary is None:
                continue
            short = qual.rsplit(".", 1)[-1]
            a = node.args
            params = len([x for x in a.posonlyargs + a.args + a.kwonlyargs
                          if x.arg not in ("self", "cls")])
            # Method names such as "get" are too common to count outside their class.
            pattern = re.compile(rf"\b{re.escape(short)}\(")
            scope = [sources[module]] if "." in qual else list(sources.values())
            uses = sum(len(pattern.findall(text)) for text in scope) - 1
            fixes = fix_commits(path, node.lineno, node.end_lineno)
            lik = likelihood(summary["missing_branches"], summary["num_branches"], params)
            imp = impact(uses, fixes)
            rows.append({
                "module": module, "function": qual, "line": node.lineno, "params": params,
                "branches": summary["num_branches"], "missing_branches": summary["missing_branches"],
                "uses": uses, "fix_commits": fixes,
                "likelihood": lik, "impact": imp, "risk": lik * imp,
            })
    rows.sort(key=lambda r: (-r["risk"], -r["missing_branches"], r["module"], r["line"]))
    out = ROOT / "strategy" / "risk_scores.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} functions scored, {sum(r['risk'] >= 6 for r in rows)} with risk >= 6")


if __name__ == "__main__":
    main()
