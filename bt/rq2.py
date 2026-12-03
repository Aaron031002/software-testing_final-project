"""Split every invalid test into its own small file for manual repair (RQ2).

    python -m bt.rq2    # writes rq2/INV-xx.py, rq2/README.md and rq2/log.csv

Nothing under arms/ is touched: those files stay exactly as the LLM wrote them.
Existing files in rq2/ are never overwritten, so repairs and times are safe.
"""

from __future__ import annotations

import ast
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "rq2"


def single_test(source: str, test: str) -> str:
    """The imports and helpers one test needs, plus the test itself."""
    lines = source.splitlines()
    nodes = ast.parse(source).body
    target = next(n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == test)

    def names(node):
        return {x.id for x in ast.walk(node) if isinstance(x, ast.Name)}

    def defines(node):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            return {node.name}
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return {(a.asname or a.name).split(".")[0] for a in node.names}
        if isinstance(node, ast.Assign):
            return {n for t in node.targets for n in names(t)}
        return set()

    keep, need = {id(target)}, names(target)
    while True:
        more = [n for n in nodes if id(n) not in keep and defines(n) & need]
        if not more:
            break
        for n in more:
            keep.add(id(n))
            need |= names(n)
    parts = []
    for n in nodes:
        if id(n) in keep:
            first = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
            parts.append("\n".join(lines[first - 1:n.end_lineno]))
    return "\n\n".join(parts) + "\n"


def invalid_tests():
    """(arm, rep, file, test id) of every invalid test, each counted once."""
    for arm in ("B", "C"):
        for rep in (1, 2, 3):
            data = json.loads((ROOT / f"results/arms/{arm}/rep{rep}.json").read_text(encoding="utf-8"))
            for node in data["invalid_tests"]:
                yield arm, rep, ROOT / f"arms/{arm}/rep{rep}/{node.split('::')[0]}", node
    for rep in (1, 2, 3):
        data = json.loads((ROOT / f"results/arms/D/rep{rep}_round3.json").read_text(encoding="utf-8"))
        for node in data["invalid_tests"]:
            path = ROOT / f"arms/D/rep{rep}/{node.split('::')[0]}"
            if path.exists():  # otherwise it comes from arm C and is already listed
                yield "D", rep, path, node


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rows = []
    for number, (arm, rep, path, node) in enumerate(invalid_tests(), 1):
        key = f"INV-{number:02}"
        test = node.split("::")[-1]
        rows.append([key, arm, rep, path.name, test, "", "", "", ""])
        file = OUT / f"{key}.py"
        if not file.exists():
            body = single_test(path.read_text(encoding="utf-8"), test.split("[")[0])
            file.write_text(f'"""{key}: {path.relative_to(ROOT).as_posix()}::{test}"""\n\n{body}', encoding="utf-8")
    log = OUT / "log.csv"
    if not log.exists():
        with log.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(["id", "arm", "rep", "file", "test", "judgement", "change", "minutes", "date"])
            writer.writerows(rows)
    print(f"{len(rows)} invalid tests: " + ", ".join(
        f"{a} {sum(r[1] == a for r in rows)}" for a in "BCD"))


if __name__ == "__main__":
    main()
