"""Split surviving mutants into 'inside a raise statement' and 'elsewhere'.

    python -m bt.survivor_kinds      # writes results/survivor_kinds.json

Mutants inside a raise statement mostly change the text of an error message.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from bt.generate import SOURCE
from bt.mutation import located, split_mutant

ROOT = Path(__file__).resolve().parent.parent


def raise_lines() -> dict[str, set[int]]:
    """{'module.qualname': line offsets (1 = def line) covered by raise statements}."""
    out = {}
    for module in ("urlutils", "timeutils", "strutils"):
        for node in ast.parse((SOURCE / f"{module}.py").read_text(encoding="utf-8")).body:
            funcs = [(node.name, node)] if isinstance(node, ast.FunctionDef) else [
                (f"{node.name}.{f.name}", f) for f in getattr(node, "body", [])
                if isinstance(node, ast.ClassDef) and isinstance(f, ast.FunctionDef)]
            for qual, f in funcs:
                out[f"{module}.{qual}"] = {
                    n - f.lineno + 1 for r in ast.walk(f) if isinstance(r, ast.Raise)
                    for n in range(r.lineno, r.end_lineno + 1)}
    return out


def changed_line(diff: str) -> int | None:
    """Offset, in the original function, of the first removed line."""
    line = None
    for text in diff.splitlines():
        if m := re.match(r"@@ -(\d+)", text):
            line = int(m[1])
        elif line is not None:
            if text.startswith("-"):
                return line
            if not text.startswith("+"):
                line += 1
    return None


def main() -> None:
    suites = {"A": ["baseline_doctest"], "B": [f"B/rep{r}" for r in (1, 2, 3)],
              "C": [f"C/rep{r}" for r in (1, 2, 3)], "D1": [f"D/rep{r}_round1" for r in (1, 2, 3)]}
    data = {s: json.loads((ROOT / f"results/arms/{s}.json").read_text(encoding="utf-8"))["mutation"]
            for group in suites.values() for s in group}
    where = {m: located(d["run_dir"]) for d in data.values() for m in d["survivors"]}
    raises = raise_lines()

    def kind(mutant: str) -> str:
        diff = subprocess.run([str(Path(sys.executable).parent / "mutmut"), "show", mutant],
                              cwd=where[mutant], capture_output=True, text=True).stdout
        line = changed_line(diff)
        return "raise" if line in raises[".".join(split_mutant(mutant))] else "other"

    with ThreadPoolExecutor(16) as pool:
        kinds = dict(zip(where, pool.map(kind, where)))
    result = {}
    for group, names in suites.items():
        counts = [Counter(kinds[m] for m in data[s]["survivors"]) for s in names]
        result[group] = {k: round(mean(c[k] for c in counts), 1) for k in ("raise", "other")}
        print(f"{group:9} survivors in raise statements {result[group]['raise']:6}   elsewhere {result[group]['other']:6}")
    (ROOT / "results/survivor_kinds.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
