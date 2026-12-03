from bt.rq2 import invalid_tests, single_test

SOURCE = '''import re
import pytest
from boltons.strutils import slugify

LIMIT = 3

def helper(x):
    return x * LIMIT

def unused(): pass

@pytest.mark.parametrize("n", [1, 2])
def test_wanted(n):
    assert helper(n) == slugify("a")

def test_other():
    assert re.match("a", "a")
'''


def test_single_test_keeps_only_what_it_needs():
    out = single_test(SOURCE, "test_wanted")
    assert out.startswith("import pytest") and "@pytest.mark.parametrize" in out
    assert "LIMIT = 3" in out and "def helper" in out
    assert "unused" not in out and "test_other" not in out and "import re" not in out


def test_every_invalid_test_is_listed_once():
    found = list(invalid_tests())
    assert [sum(f[0] == arm for f in found) for arm in "BCD"] == [18, 2, 12]
    assert len({(str(f[2]), f[3]) for f in found}) == 32
