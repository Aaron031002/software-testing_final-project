```python
# All 15 surviving mutants were analysed and judged equivalent (no test can
# distinguish them from the original):
#  - args2cmd 3/4: `needquote` is reassigned on every loop pass and never read
#    after the loop.
#  - ellipsize 15/22/25: a lone space at index 0 gives a hard cut either way.
#  - ellipsize 46/47/49: text[end] is always whitespace or punctuation inside
#    the strip loop, so the decimal-point guard never fires.
#  - format_int_list 19/41/49: the delta == 1 / len == 1 cases are handled by
#    earlier branches, so `>` and `>=` behave the same.
#  - pluralize 18/31, singularize 27: the tested slice or character is a
#    single lowercase character, so the 'XX' padding changes nothing.
#  - singularize 16: for a 2-character word, word[:+1] == word[:-1].
# The tests below are extra sanity checks that pass on the original code.
from boltons.strutils import (
    args2cmd,
    ellipsize,
    format_int_list,
    pluralize,
    singularize,
)


def test_r3_args2cmd_two_args_one_quoted():
    assert args2cmd(['a', 'b c']) == 'a "b c"'


def test_r3_ellipsize_leading_space_only_space_hard_cuts():
    assert ellipsize(' abcdefghij', 6) == ' abcd…'


def test_r3_format_int_list_repeat_after_range():
    assert format_int_list([1, 2, 3, 3, 5]) == '1-3,5'


def test_r3_pluralize_single_letter_y():
    assert pluralize('y') == 'ys'


def test_r3_singularize_ies_three_letters():
    assert singularize('ies') == 'ie'
```
