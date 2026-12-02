```python
import re

from boltons import strutils
from boltons.strutils import MultiReplace, singularize


def test_singularize_every_irregular_singular_key_is_unchanged_r2():
    """Kills x_singularize__mutmut_3 (``or`` changed to ``and``).

    A word that is already a known irregular singular (a key of
    _IRR_S2P) must be returned untouched, in any case pattern, even if
    it ends in 's' or also appears in the plural-to-singular table.
    """
    s2p = getattr(strutils, '_IRR_S2P', {})
    for key in s2p:
        assert singularize(key) == key
        assert singularize(key.upper()) == key.upper()
        assert singularize(key.title()) == key.title()
        assert singularize('  ' + key + '  ') == '  ' + key + '  '


def test_singularize_invariant_words_are_unchanged_r2():
    """Companion to the test above for the invariant word from the docs."""
    for w in ('sheep', 'Sheep', 'SHEEP', 'foot', 'Foot', 'FOOT'):
        assert singularize(w) == w


def test_multireplace_default_flags_are_zero_r2():
    """Kills xǁMultiReplaceǁ__init____mutmut_7 (default flags 0 -> 1).

    With no flags given, the combined pattern must carry exactly the
    flags of an ordinary str pattern compiled with no flags.
    """
    mr = MultiReplace({'a': 'b'})
    assert mr.combined_pattern.flags == re.compile('x').flags
    mr_regex = MultiReplace({r'a+': 'b'}, regex=True)
    assert mr_regex.combined_pattern.flags == re.compile('x').flags
    assert mr_regex.sub('caaat') == 'cbt'


def test_multireplace_explicit_flags_are_used_exactly_r2():
    """Explicit flags replace the default and are the only ones added."""
    mr = MultiReplace({'abc': 'X'}, flags=re.IGNORECASE)
    assert mr.combined_pattern.flags == re.compile('x', re.IGNORECASE).flags
    assert mr.sub('ABC abc') == 'X X'
```
