"""Build LLM prompts and turn raw LLM answers into test files.

    python -m bt.generate prompts --arm B            # or C; writes prompts/B/<module>.md
    python -m bt.generate feedback --rep 1 --round 1 # arm D, needs the measured suite so far
    python -m bt.generate ingest --arm B --rep 1     # llm_raw/B/rep1/*.md -> arms/B/rep1/

The LLM itself is called outside this module: one fresh context per prompt
file, the whole answer saved unedited under llm_raw/. Arms:

    B  source of the target functions only
    C  B + the EP/BVA table
    D  C's tests, plus up to 3 rounds of surviving mutants
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from bt.mutation import located
from bt.targets import CORE_MODULES, load_targets

ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path(os.environ.get("BT_WORK", Path.home() / "boltons-testing-work")) / "boltons/boltons"
MAX_SURVIVORS = 60  # per module and round, to keep prompts bounded

TASK = """\
Write pytest tests for the functions below, from the Python library boltons
(module `boltons.{module}`). The goal is tests that detect bugs: each test must
fail if the function's behaviour changes.

Rules:
- Answer with one Python code block holding one complete test file, nothing else.
- Import from `boltons.{module}`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.
"""

TABLE = """
Each test must cover at least one row of this equivalence partitioning (EP) and
boundary value (BV) table. Put the row IDs in the test's docstring, e.g. \"\"\"DR-BV2\"\"\".
Cover every row, except rows marked 未載明 (undocumented), which must not be asserted.
"""

FEEDBACK = """\
Below are the functions under test, their EP/BVA table, the current pytest
suite, and mutants (small deliberate bugs) that the suite does not detect.

Write additional tests that fail on these mutants and pass on the original code.
Skip a mutant if no test can tell it from the original (an equivalent mutant).

Rules:
- Answer with one Python code block holding one complete new test file, nothing else.
- Use test names that do not appear in the current suite.
- Import from `boltons.{module}`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.
"""


def function_source(module: str, quals: list[str]) -> str:
    text = (SOURCE / f"{module}.py").read_text(encoding="utf-8")
    lines = text.splitlines()
    found = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = node
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef):
                    found[f"{node.name}.{sub.name}"] = sub
    out = []
    for qual in quals:
        node = found[qual]
        note = f"# method of class {qual.split('.')[0]}\n" if "." in qual else ""
        out.append(note + "\n".join(lines[node.lineno - 1:node.end_lineno]))
    return "\n\n".join(out)


def module_source(module: str) -> str:
    quals = [q for t in load_targets() if t["module"] == module for q in t["mutate"]]
    return f"\n## Functions\n\n```python\n{function_source(module, quals)}\n```\n"


def strategy_table(module: str) -> str:
    return "\n## EP/BVA table\n\n" + (ROOT / f"strategy/ep_bva/{module}.md").read_text(encoding="utf-8")


def build_prompt(arm: str, module: str) -> str:
    prompt = TASK.format(module=module)
    if arm == "C":
        return prompt + TABLE + module_source(module) + strategy_table(module)
    return prompt + module_source(module)


def extract_code(answer: str) -> str:
    """The longest fenced code block, or the whole answer when there is no fence.

    A block whose closing fence the model forgot runs to the end of the answer.
    """
    blocks = re.findall(r"^```(?:python|py)?[ \t]*\n(.*?)(?:^```|\Z)", answer, re.S | re.M)
    code = max(blocks, key=len) if blocks else answer
    return code.strip() + "\n"


def ingest(arm: str, rep: int) -> None:
    raw = ROOT / f"llm_raw/{arm}/rep{rep}"
    dest = ROOT / f"arms/{arm}/rep{rep}"
    dest.mkdir(parents=True, exist_ok=True)
    for answer in sorted(raw.glob("*.md")):
        code = extract_code(answer.read_text(encoding="utf-8"))
        (dest / f"test_{answer.stem}.py").write_text(code, encoding="utf-8")
        try:
            ast.parse(code)
            print(f"{arm} rep{rep} {answer.stem}: {code.count('def test_')} test functions")
        except SyntaxError as exc:
            print(f"{arm} rep{rep} {answer.stem}: SYNTAX ERROR {exc}")


def feedback_prompt(rep: int, round_no: int, module: str) -> str | None:
    suite = f"D/rep{rep}_round{round_no - 1}" if round_no > 1 else f"C/rep{rep}"
    result = json.loads((ROOT / f"results/arms/{suite}.json").read_text(encoding="utf-8"))
    mutation = result["mutation"]
    survivors = [m for m in mutation["survivors"] if m.startswith(f"boltons.{module}.")]
    if not survivors:
        return None
    diffs = []
    for name in survivors[:MAX_SURVIVORS]:
        shown = subprocess.run([str(Path(sys.executable).parent / "mutmut"), "show", name],
                               cwd=located(mutation["run_dir"]), text=True, capture_output=True).stdout
        diffs.append("\n".join(line for line in shown.splitlines()
                               if not line.startswith(("---", "+++"))))
    tests = "\n\n".join(p.read_text(encoding="utf-8")
                        for p in suite_files(suite) if p.name.startswith(f"test_{module}"))
    return (FEEDBACK.format(module=module) + module_source(module) + strategy_table(module)
            + f"\n## Current suite\n\n```python\n{tests}\n```\n"
            + f"\n## Undetected mutants ({len(diffs)} of {len(survivors)})\n\n```diff\n"
            + "\n\n".join(diffs) + "\n```\n")


def suite_files(suite: str) -> list[Path]:
    """Test files of a suite id: 'B/rep1', 'A/human', or 'D/rep1_round2' (cumulative)."""
    m = re.fullmatch(r"D/rep(\d+)_round(\d+)", suite)
    if not m:
        return sorted((ROOT / "arms" / suite).glob("test_*.py"))
    rep, rounds = int(m[1]), int(m[2])
    files = suite_files(f"C/rep{rep}")
    for r in range(1, rounds + 1):
        files += sorted((ROOT / f"arms/D/rep{rep}").glob(f"test_*_r{r}.py"))
    return files


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompts")
    p.add_argument("--arm", choices=["B", "C"], required=True)
    p = sub.add_parser("feedback")
    p.add_argument("--rep", type=int, required=True)
    p.add_argument("--round", type=int, required=True)
    p = sub.add_parser("ingest")
    p.add_argument("--arm", choices=["B", "C", "D"], required=True)
    p.add_argument("--rep", type=int, required=True)
    args = ap.parse_args(argv)

    if args.cmd == "ingest":
        return ingest(args.arm, args.rep)
    for module in CORE_MODULES:
        if args.cmd == "prompts":
            path, text = ROOT / f"prompts/{args.arm}/{module}.md", build_prompt(args.arm, module)
        else:
            path = ROOT / f"prompts/D/rep{args.rep}/{module}_r{args.round}.md"
            text = feedback_prompt(args.rep, args.round, module)
        if text is None:
            print(f"{module}: no survivors, nothing to ask")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {len(text)} characters")


if __name__ == "__main__":
    main()
