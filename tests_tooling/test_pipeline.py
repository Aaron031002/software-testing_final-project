from bt import measure
from bt.generate import build_prompt, extract_code


def test_extract_code_takes_the_longest_block():
    answer = "Sure:\n```python\nx = 1\n```\nand\n```python\ndef test_a():\n    assert True\n```\n"
    assert extract_code(answer) == "def test_a():\n    assert True\n"


def test_extract_code_without_fence_keeps_everything():
    assert extract_code("def test_a(): pass") == "def test_a(): pass\n"


def test_extract_code_with_unclosed_fence():
    assert extract_code("```python\ndef test_a():\n    pass\n") == "def test_a():\n    pass\n"


def test_arm_b_never_sees_the_strategy_and_arm_c_does():
    b, c = build_prompt("B", "timeutils"), build_prompt("C", "timeutils")
    assert "def daterange(" in b and "def daterange(" in c
    assert "DR-BV2" not in b and "EP/BVA" not in b
    assert "| DR-BV2 |" in c


def test_classify():
    runs = [
        {"a": "passed", "b": "failed", "c": "passed", "d.py": "error"},
        {"a": "passed", "b": "failed", "c": "failed", "d.py": "error"},
    ]
    assert measure.classify(runs) == {"b": "failed", "c": "flaky", "d.py": "error"}


def test_measure_drops_invalid_tests_and_keeps_good_ones(tmp_path):
    good = tmp_path / "test_good.py"
    good.write_text(
        "import pytest\n"
        "from boltons.strutils import cardinalize, pluralize\n"
        "def test_ok(): assert pluralize('friend') == 'friends'\n"
        "def test_wrong(): assert pluralize('friend') == 'friendz'\n"
        "class TestK:\n"
        "    @pytest.mark.parametrize('w', ['a b', 'x'])\n"
        "    def test_p(self, w): assert w != 'x'\n")
    (tmp_path / "test_broken.py").write_text("from boltons.strutils import no_such_name\n")
    r = measure.measure("t", sorted(tmp_path.glob("test_*.py")), mutate=False)
    assert r["invalid_tests"] == {
        "test_broken.py": "error",
        "test_good.py::TestK::test_p[x]": "failed",
        "test_good.py::test_wrong": "failed",
    }
    assert r["tests"] == 5
    assert r["coverage"]["modules"]["strutils"]["covered"] > 0
