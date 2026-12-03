"""Measure one test suite: invalid tests, branch coverage, mutation score.

    python -m bt.measure B/rep1 [C/rep1 ...]   # suite ids, see generate.suite_files
    python -m bt.measure --decoupled B/rep1 ...  # without tests tied to the implementation

Invalid tests (RQ2) are judged on the unmodified boltons, over three runs:
    error   the file does not import, so all its tests are lost
    failed  the test fails every time (wrong expectation or wrong API use)
    flaky   the outcome differs between runs
Invalid tests are deselected before coverage and mutation are measured, because
a mutation run needs a suite that passes on the original code.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from bt import doctests, mutation
from bt.coupled import coupled_tests
from bt.generate import suite_files
from bt.targets import CORE_MODULES, load_targets

ROOT = Path(__file__).resolve().parent.parent
RUNS = 3

DESELECT = '''\
import json, pathlib
_INVALID = set(json.loads(pathlib.Path(__file__).with_name("invalid.json").read_text()))

def pytest_collection_modifyitems(config, items):
    keep = [i for i in items if i.nodeid.split("tests/", 1)[-1] not in _INVALID]
    config.hook.pytest_deselected(items=[i for i in items if i not in keep])
    items[:] = keep
'''


def classify(outcomes: list[dict[str, str]]) -> dict[str, str]:
    """Combine {test: outcome} of several runs into {invalid test: reason}."""
    invalid = {}
    for test in set().union(*outcomes):
        seen = {run.get(test, "missing") for run in outcomes}
        if seen <= {"passed", "skipped"} and len(seen) == 1:
            continue
        invalid[test] = seen.pop() if len(seen) == 1 else "flaky"
    return invalid


def run_once(cwd: Path, extra: list[str]) -> dict[str, str]:
    report = cwd / "junit.xml"
    env = dict(os.environ, PYTHONPATH=str(cwd), PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    "--continue-on-collection-errors", f"--junitxml={report}", "tests", *extra],
                   cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
    outcomes = {}
    for case in ET.parse(report).getroot().iter("testcase"):
        cls, name = case.get("classname") or "", case.get("name")
        parts = cls.split(".")
        if not cls:  # a file that failed to import is reported under its module name
            outcomes[name.split(".")[-1] + ".py"] = "error"
            continue
        file = parts[1] + ".py" if parts[0] == "tests" else parts[0] + ".py"
        classes = parts[2:] if parts[0] == "tests" else parts[1:]
        node = "::".join([file, *classes, name])
        kinds = {child.tag for child in case}
        outcomes[node] = ("failed" if "failure" in kinds else "error" if "error" in kinds
                          else "skipped" if "skipped" in kinds else "passed")
    return outcomes


def coverage_of_targets(data: dict) -> dict:
    """Branch coverage inside the target functions only."""
    per_module = {}
    for t in load_targets():
        regions = data["files"][f"boltons/{t['module']}.py"]["functions"]
        block = per_module.setdefault(t["module"], {"covered": 0, "total": 0})
        for qual in t["mutate"]:
            block["covered"] += regions[qual]["summary"]["covered_branches"]
            block["total"] += regions[qual]["summary"]["num_branches"]
    total = {k: sum(b[k] for b in per_module.values()) for k in ("covered", "total")}
    for block in [total, *per_module.values()]:
        block["percent"] = round(100 * block["covered"] / block["total"], 1)
    return {"overall": total, "modules": per_module}


def measure(suite: str, files: list[Path], mutate: bool = True, decoupled: bool = False) -> dict:
    cwd = Path(tempfile.mkdtemp(prefix="suite-"))
    try:
        shutil.copytree(mutation.WORK / "boltons/boltons", cwd / "boltons",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (cwd / "tests").mkdir()
        for f in files:
            shutil.copy(f, cwd / "tests" / f.name)
        outcomes = [run_once(cwd, []) for _ in range(RUNS)]
        invalid = classify(outcomes)
        tests = set().union(*outcomes)
        broken_files = [t for t, why in invalid.items() if "::" not in t]
        for name in broken_files:
            (cwd / "tests" / name).unlink()
        coupled = set()
        for f in files:
            if f.name not in broken_files:
                names = coupled_tests(f.read_text(encoding="utf-8"))
                coupled |= {t for t in tests if t.split("[")[0] in {f"{f.name}::{n}" for n in names}}
        skip = set(invalid) | (coupled if decoupled else set())
        (cwd / "tests/invalid.json").write_text(json.dumps(sorted(skip)))
        (cwd / "tests/conftest.py").write_text(DESELECT)
        clean = run_once(cwd, ["--cov=boltons", "--cov-branch", "--cov-report=json:cov.json"])
        bad = {t: o for t, o in clean.items() if o not in ("passed", "skipped")}
        if bad:
            raise RuntimeError(f"{suite}: suite still not clean: {bad}")
        result = {
            "suite": suite,
            "tests": len(tests),
            "invalid": len(invalid),
            "invalid_rate": round(len(invalid) / len(tests), 4) if tests else None,
            "invalid_tests": dict(sorted(invalid.items())),
            "coupled": len(coupled),
            "coupled_excluded": decoupled,
            "coverage": coverage_of_targets(json.loads((cwd / "cov.json").read_text())),
        }
        if mutate:
            patterns = mutation.mutant_patterns(load_targets())
            run_dir, statuses = mutation.run([cwd / "tests"], CORE_MODULES, patterns)
            result["mutation"] = mutation.summarise(statuses)
            result["mutation"]["survivors"] = sorted(
                k for k, v in statuses.items() if v not in mutation.KILLED)
            result["mutation"]["run_dir"] = mutation.stored(run_dir)
        return result
    finally:
        shutil.rmtree(cwd, ignore_errors=True)


def main() -> None:
    args = sys.argv[1:]
    decoupled = "--decoupled" in args
    for suite in [a for a in args if a != "--decoupled"]:
        if suite.startswith("baseline"):
            files = sorted((mutation.WORK / "boltons/tests").glob("test_*.py"))
            files = [f for f in files if f.stem.removeprefix("test_") in CORE_MODULES]
            if suite == "baseline_doctest":  # boltons' official command includes doctests
                temp = Path(tempfile.mkdtemp(prefix="doctests-"))
                files.append(doctests.write(temp / "test_upstream_doctests.py", CORE_MODULES))
        else:
            files = suite_files(suite)
        if not files:
            raise SystemExit(f"{suite}: no test files")
        result = measure(suite, files, decoupled=decoupled)
        out = ROOT / f"results/{'decoupled' if decoupled else 'arms'}/{suite}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        m = result["mutation"]["overall"]
        print(f"{suite}: {result['tests']} tests, {result['invalid']} invalid, "
                  f"{result['coupled']} coupled, branches "
              f"{result['coverage']['overall']['percent']}%, mutants {m['killed']}/{m['total']} = {m['score']}")


if __name__ == "__main__":
    main()
