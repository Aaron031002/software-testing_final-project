All 15 surviving mutants are equivalent (no test can tell them from the original), so the file below only adds a few extra regression checks that pass on the original code.

```python
from boltons.strutils import (
    args2cmd,
    ellipsize,
    format_int_list,
    pluralize,
    singularize,
)


def test_args2cmd_mixed_quoted_and_empty_r3():
    assert args2cmd(['a b', '', 'c']) == '"a b" "" c'
    assert args2cmd(['x', 'y z'], sep='|') == 'x|"y z"'


def test_ellipsize_leading_space_hard_cut_r3():
    assert ellipsize(' abcdefghij', 6) == ' abcd…'


def test_format_int_list_descending_input_r3():
    assert format_int_list([9, 8, 7, 1]) == '1,7-9'


def test_pluralize_vowel_y_and_sibilants_r3():
    assert pluralize('toy') == 'toys'
    assert pluralize('quiz') == 'quizes'
    assert pluralize('wish') == 'wishes'


def test_singularize_plain_plural_r3():
    assert singularize('dogs') == 'dog'
    assert singularize('DOGS') == 'DOG'
```
