from bt.doctests import docstrings, write
from bt.measure import run_once
from bt.mutation import WORK
from bt.targets import CORE_MODULES
import shutil


def test_docstrings_with_examples_are_found():
    names = {n for _, n, _ in docstrings("timeutils")}
    assert {"daterange", "parse_timedelta"} <= names


def test_generated_doctests_pass_on_the_original(tmp_path):
    shutil.copytree(WORK / "boltons/boltons", tmp_path / "boltons")
    (tmp_path / "tests").mkdir()
    write(tmp_path / "tests/test_upstream_doctests.py", CORE_MODULES)
    outcomes = run_once(tmp_path, [])
    assert len(outcomes) == 47  # what pytest --doctest-modules collects for these modules
    assert set(outcomes.values()) == {"passed"}, {k: v for k, v in outcomes.items() if v != "passed"}
