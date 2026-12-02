from bt.coupled import coupled_tests

SOURCE = '''
import inspect
from datetime import tzinfo

class Spy(str):
    pass

class NoOffset(tzinfo):
    def utcoffset(self, dt): return None

def make_spy():
    return Spy("a")

def test_plain(): assert f("a") == "b"
def test_tzinfo_subclass_is_behaviour(): assert g(NoOffset()) == 0
def test_signature(): assert inspect.signature(f)
def test_patched(monkeypatch): pass
def test_helper(): assert f(make_spy())
def test_local_spy():
    class S(bytes): pass
    assert f(S())

class TestK:
    def test_good(self): assert f(1)
    def test_bad(self, monkeypatch): pass
'''


def test_coupled_tests():
    assert coupled_tests(SOURCE) == {
        "test_signature", "test_patched", "test_helper", "test_local_spy", "TestK::test_bad"}
