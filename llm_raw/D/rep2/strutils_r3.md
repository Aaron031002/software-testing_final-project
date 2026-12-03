All 15 surviving mutants are equivalent, so no test can tell them from the original code. The reasons:

- args2cmd mutmut_3 and mutmut_4: `needquote` is reassigned at the top of every loop iteration, and it is never read when `args` is empty.
- ellipsize mutmut_15: `rfind(' ', None, ...)` means the same as a start of 0.
- ellipsize mutmut_22 and mutmut_25: a space at index 0 only leads to the hard-cut path, which both versions take.
- ellipsize mutmut_46, mutmut_47 and mutmut_49: in the loop, `text[end]` is always the cut space or an already-stripped character, so `isdigit()` is never true and the decimal-point branch can't be reached.
- format_int_list mutmut_19, mutmut_41 and mutmut_49: `delta == 1` and `len == 1` are handled earlier, so `>=` behaves the same as `>`.
- pluralize mutmut_18 and mutmut_31, and singularize mutmut_27: the text is lowercased, so the added `X` characters never match.
- singularize mutmut_16: for a 2-character word, `word[:1]` equals `word[:-1]`.

The file below holds a few extra sanity tests that pass on the original code.

```python
from boltons.strutils import (
    args2cmd,
    format_int_list,
    pluralize,
    singularize,
)


def test_pluralize_lady_r3():
    assert pluralize('lady') == 'ladies'
    assert pluralize('Lady') == 'Ladies'


def test_singularize_ladies_r3():
    assert singularize('ladies') == 'lady'
    assert singularize('LADIES') == 'LADY'


def test_format_int_list_two_ranges_r3():
    assert format_int_list([1, 2, 4, 5]) == '1-2,4-5'
    assert format_int_list([1, 2, 4, 5], delim_space=True) == '1-2, 4-5'


def test_args2cmd_mixed_quoting_r3():
    assert args2cmd(['a', 'b c']) == 'a "b c"'
    assert args2cmd(['a', 'b c'], sep='|') == 'a|"b c"'
```
