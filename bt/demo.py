"""Live demo: one injected bug, judged by two test suites.

    bash scripts/demo.sh              # the default mutant, ready-made results needed
    python -m bt.demo [mutant name]

Shows the bug, then runs boltons' own tests (doctests included) and the LLM tests (arm C, rep 1)
of that module against the original and against the broken code.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bt import doctests, mutation
from bt.generate import suite_files

ROOT = Path(__file__).resolve().parent.parent
MUTANT = "boltons.timeutils.x_daterange__mutmut_74"
CHECK = """\
import boltons.strutils
assert "/mutants/" in boltons.strutils.__file__, "not the mutated copy"
"""


def mutant_dir() -> str:
    """A run directory on this machine that holds the mutated boltons."""
    data = json.loads((ROOT / "results/arms/C/rep1.json").read_text(encoding="utf-8"))
    path = mutation.located(data["mutation"]["run_dir"])
    if Path(path, "mutants/boltons").is_dir():
        return path
    print("Creating the mutants first (about 30 seconds) ...", flush=True)
    files = suite_files("C/rep1")
    patterns = mutation.mutant_patterns(mutation.load_targets())
    run_dir, _ = mutation.run(files, mutation.CORE_MODULES, patterns)
    return str(run_dir)


def run_tests(files: list[Path], run_dir: str, mutant: str) -> tuple[int, int, list[str]]:
    """(passed, failed, names of failed tests) with the given mutant active."""
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            shutil.copy(f, tmp)
        Path(tmp, "conftest.py").write_text(CHECK, encoding="utf-8")
        env = dict(os.environ, MUTANT_UNDER_TEST=mutant, PYTHONPATH=f"{run_dir}/mutants",
                   PYTHONDONTWRITEBYTECODE="1")
        out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                              "--tb=no", "--rootdir", tmp, tmp], env=env, cwd=f"{run_dir}/mutants",
                             capture_output=True, text=True).stdout
    counts = {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|error)", out)}
    if not counts or "error" in counts:
        raise RuntimeError(out[-2000:])
    return counts.get("passed", 0), counts.get("failed", 0), re.findall(r"^FAILED \S*?::(\S+)", out, re.M)


def main() -> None:
    mutant = sys.argv[1] if len(sys.argv) > 1 else MUTANT
    module = mutation.split_mutant(mutant)[0]
    run_dir = mutant_dir()
    shown = subprocess.run([str(Path(sys.executable).parent / "mutmut"), "show", mutant],
                           cwd=run_dir, capture_output=True, text=True).stdout
    print(f"\n1. The injected bug ({mutant.split('.')[-1]})\n")
    for line in shown.splitlines():
        if line[:1] in "+-" and line[:3] not in ("+++", "---"):
            print("   " + line)
    generated = doctests.write(Path(tempfile.mkdtemp()) / "test_upstream_doctests.py", [module])
    suites = [("boltons' tests + doctests", [mutation.WORK / f"boltons/tests/test_{module}.py", generated]),
              ("LLM tests + EP/BVA table", [f for f in suite_files("C/rep1") if f.name == f"test_{module}.py"])]
    print("\n2. Do the tests notice?\n")
    for label, files in suites:
        good = run_tests(files, run_dir, "")
        bad = run_tests(files, run_dir, mutant)
        verdict = "BUG CAUGHT" if bad[1] > good[1] else "bug missed"
        print(f"   {label:26} original: {good[0]:3} passed, {good[1]} failed"
              f"   with the bug: {bad[0]:3} passed, {bad[1]} failed   -> {verdict}")
        for name in bad[2][:5]:
            print(f"      caught by {name}")
    print("\n3. All 1145 mutants, all suites: results/summary.md\n")


if __name__ == "__main__":
    main()
