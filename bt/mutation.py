"""Run mutmut on the pinned boltons with one chosen test suite.

    python -m bt.mutation --tests DIR_OR_FILE... --out results/x.json [--all-functions]

Each run builds a fresh directory holding the boltons package and only the
given tests, so suites never see each other. Doctests are not part of a run:
mutmut rewrites the docstring-bearing functions, and every arm is compared on
its own test files alone.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from bt.targets import CORE_MODULES, load_targets

ROOT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ.get("BT_WORK", Path.home() / "boltons-testing-work"))

# mutmut 3.9 exit codes that mean a test noticed the mutant.
KILLED = {"killed", "timeout", "suspicious", "segfault"}


def split_mutant(name: str) -> tuple[str, str]:
    """'boltons.urlutils.xǁURLǁto_text__mutmut_3' -> ('urlutils', 'URL.to_text')."""
    dotted = name.rsplit("__mutmut_", 1)[0]
    module, mangled = dotted.rsplit(".", 1)
    if mangled.startswith("xǁ"):
        _, cls, func = mangled.split("ǁ")
        qual = f"{cls}.{func}"
    else:
        qual = mangled.removeprefix("x_")
    return module.rsplit(".", 1)[-1], qual


def summarise(statuses: dict[str, str]) -> dict:
    """Mutation score = killed / all mutants; untested mutants count as alive."""
    def block(items):
        counts = Counter(items)
        total = sum(counts.values())
        killed = sum(n for s, n in counts.items() if s in KILLED)
        return {
            "total": total,
            "killed": killed,
            "score": round(killed / total, 4) if total else None,
            "by_status": dict(sorted(counts.items())),
        }

    modules: dict[str, list[str]] = {}
    functions: dict[str, list[str]] = {}
    for name, status in statuses.items():
        module, qual = split_mutant(name)
        modules.setdefault(module, []).append(status)
        functions.setdefault(f"{module}.{qual}", []).append(status)
    return {
        "overall": block(statuses.values()),
        "modules": {k: block(v) for k, v in sorted(modules.items())},
        "functions": {k: block(v) for k, v in sorted(functions.items())},
    }


def mutant_patterns(targets: list[dict]) -> list[str]:
    patterns = []
    for t in targets:
        for qual in t["mutate"]:
            mangled = "xǁ" + qual.replace(".", "ǁ") if "." in qual else f"x_{qual}"
            patterns.append(f"boltons.{t['module']}.{mangled}__mutmut_*")
    return patterns


def prepare(tests: list[Path], modules: list[str]) -> Path:
    runs = WORK / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="mut-", dir=runs))
    shutil.copytree(WORK / "boltons" / "boltons", run_dir / "boltons",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (run_dir / "tests").mkdir()
    for path in tests:
        files = path.rglob("*") if path.is_dir() else [path]
        for f in files:
            if f.is_file() and "__pycache__" not in f.parts:
                rel = f.relative_to(path) if path.is_dir() else f.name
                dest = run_dir / "tests" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, dest)
    only = ", ".join(json.dumps(f"boltons/{m}.py") for m in modules)
    (run_dir / "pyproject.toml").write_text(
        "[tool.mutmut]\n"
        'source_paths = ["boltons"]\n'
        f"only_mutate = [{only}]\n"
        'pytest_add_cli_args_test_selection = ["tests"]\n'
        'pytest_add_cli_args = ["-p", "no:cacheprovider", "-p", "no:randomly"]\n'
        "use_git_change_detection = false\n",
        encoding="utf-8",
    )
    return run_dir


def stored(run_dir: Path) -> str:
    """How result files name a run: relative, so no home directory gets published."""
    return Path(run_dir).relative_to(WORK).as_posix()


def located(name: str) -> str:
    """The absolute path of a stored run directory on this machine."""
    return str(WORK / name)


def read_statuses(run_dir: Path) -> dict[str, str]:
    from mutmut.stats import status_by_exit_code  # needs a configured cwd

    statuses = {}
    for meta in (run_dir / "mutants").rglob("*.meta"):
        data = json.loads(meta.read_text(encoding="utf-8"))
        for name, code in data["exit_code_by_key"].items():
            statuses[name] = status_by_exit_code[code]
    return statuses


def run(tests: list[Path], modules: list[str], patterns: list[str], keep: bool = False):
    run_dir = prepare(tests, modules)
    env = dict(os.environ, PYTHONPATH="", PYTHONHASHSEED="0")
    cmd = [str(Path(sys.executable).parent / "mutmut"), "run", *patterns]
    proc = subprocess.run(cmd, cwd=run_dir, env=env, text=True, errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (run_dir / "mutmut.log").write_text(proc.stdout, encoding="utf-8")
    old = os.getcwd()
    os.chdir(run_dir)
    try:
        statuses = read_statuses(run_dir)
    finally:
        os.chdir(old)
    if patterns:
        import fnmatch
        statuses = {k: v for k, v in statuses.items()
                    if any(fnmatch.fnmatchcase(k, p) for p in patterns)}
    if not statuses or all(s == "not checked" for s in statuses.values()):
        raise RuntimeError(f"mutmut produced no results; see {run_dir}/mutmut.log\n"
                           + proc.stdout[-3000:])
    return run_dir, statuses


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", nargs="+", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--modules", nargs="+", default=CORE_MODULES)
    ap.add_argument("--all-functions", action="store_true",
                    help="mutate whole modules instead of the target functions")
    args = ap.parse_args(argv)

    patterns = [] if args.all_functions else mutant_patterns(
        [t for t in load_targets() if t["module"] in args.modules])
    run_dir, statuses = run([p.resolve() for p in args.tests], args.modules, patterns)
    result = summarise(statuses)
    result["survivors"] = sorted(k for k, v in statuses.items() if v not in KILLED)
    result["run_dir"] = stored(run_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["overall"]))
    for name, block in result["modules"].items():
        print(f"{name:10} {block['killed']}/{block['total']} = {block['score']}")


if __name__ == "__main__":
    main()
