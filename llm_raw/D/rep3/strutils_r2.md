```python
import re

from boltons.strutils import MultiReplace


def test_multireplace_default_flags_add_no_extra_bits():
    baseline = re.compile('a').flags
    mr = MultiReplace({'a': 'b'})
    assert mr.combined_pattern.flags == baseline
    assert not (mr.combined_pattern.flags & 1)
    assert mr.sub('aaa') == 'bbb'


def test_multireplace_default_flags_match_plain_compile_for_regex_and_compiled():
    baseline = re.compile('(?P<g>a)').flags
    mr = MultiReplace([('a+', 'X'), ('b', 'Y')], regex=True)
    assert mr.combined_pattern.flags == baseline
    mr2 = MultiReplace([(re.compile('a'), 'X')])
    assert mr2.combined_pattern.flags == baseline


def test_multireplace_explicit_flags_are_passed_through():
    mr = MultiReplace({'abc': 'X'}, regex=True, flags=re.IGNORECASE)
    expected = re.compile('(?P<g>abc)', re.IGNORECASE).flags
    assert mr.combined_pattern.flags == expected
    assert mr.sub('ABC') == 'X'
```
