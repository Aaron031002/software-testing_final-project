```python
import re

import pytest

from boltons.strutils import (
    MultiReplace,
    bytes2human,
    ellipsize,
    pluralize,
    singularize,
)


# ---------------------------------------------------------------- bytes2human

def test_bytes2human_unit_choice_uses_ndigits_rounding_extra():
    # 1048166 / 1024 = 1023.5996..., rounds to 1023.6 (< 1024) with one digit
    assert bytes2human(1048166, 1) == '1023.6K'
    assert bytes2human(1048166, 2) == '1023.6K'.replace('.6K', '.60K')


def test_bytes2human_finite_float_accepted_extra():
    assert bytes2human(1024.0) == '1K'
    assert bytes2human(2048.0) == '2K'
    assert bytes2human(-2048.0) == '-2K'


def test_bytes2human_non_finite_message_extra():
    with pytest.raises(ValueError, match='expected a finite number of bytes, not inf'):
        bytes2human(float('inf'))
    with pytest.raises(ValueError, match='expected a finite number of bytes, not nan'):
        bytes2human(float('nan'))


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_default_max_len_is_160_extra():
    assert ellipsize('x' * 160) == 'x' * 160
    assert ellipsize('x' * 161) == 'x' * 159 + '…'


def test_ellipsize_space_at_index_one_extra():
    assert ellipsize('a bcdefghijkl', 10) == 'a…'


def test_ellipsize_only_punctuation_before_cut_hard_cuts_extra():
    assert ellipsize(', abcdefghijkl', 10) == ', abcdefg…'
    assert ellipsize(', abcdefghijk!', 10) == ', abcdefg…'


def test_ellipsize_letter_x_is_not_punctuation_extra():
    assert ellipsize('abcX defghijklmn', 10) == 'abcX…'


def test_ellipsize_period_after_non_digit_at_limit_extra():
    # the space sits at the last index before the limit; text is one longer
    assert ellipsize('abcd. x', 6) == 'abcd…'


def test_ellipsize_period_after_digit_is_stripped_extra():
    assert ellipsize('rate 5. abcdefghijklmnop', 12) == 'rate 5…'


def test_ellipsize_invalid_max_len_message_extra():
    with pytest.raises(ValueError) as exc:
        ellipsize('hello world', 3, ellipsis='...')
    assert str(exc.value) == ("expected max_len greater than length of"
                              " ellipsis '...', not 3")
    with pytest.raises(ValueError) as exc:
        ellipsize('hello world', 1)
    assert str(exc.value) == ("expected max_len greater than length of"
                              " ellipsis '…', not 1")


# ------------------------------------------------------------------ pluralize

def test_pluralize_consonant_y_after_single_letter_extra():
    assert pluralize('sky') == 'skies'
    assert pluralize('fly') == 'flies'
    assert pluralize('Sky') == 'Skies'


def test_pluralize_mixed_case_returns_lowercase_suffix_extra():
    assert pluralize('eNemy') == 'enemies'
    assert pluralize('bUs') == 'buses'
    assert pluralize('cAt') == 'cats'


def test_pluralize_word_already_ending_es_extra():
    assert pluralize('axes') == 'axes'
    assert pluralize('glasses') == 'glasses'


# ---------------------------------------------------------------- singularize

def test_singularize_two_letter_words_extra():
    assert singularize('xs') == 'x'
    assert singularize('XS') == 'X'
    assert singularize('es') == 'e'


def test_singularize_three_letter_double_s_extra():
    assert singularize('ess') == 'ess'
    assert singularize('sss') == 'sss'


def test_singularize_vowel_before_ies_extra():
    assert singularize('baies') == 'baie'


def test_singularize_ies_mixed_case_extra():
    assert singularize('aCtivities') == 'activity'


def test_singularize_es_after_s_position_extra():
    assert singularize('buses') == 'bus'
    assert singularize('Buses') == 'Bus'


# --------------------------------------------------------------- MultiReplace

def test_multireplace_flags_kwarg_applied_extra():
    mr = MultiReplace({'abc': 'X'}, flags=re.IGNORECASE)
    assert mr.sub('ABC abc') == 'X X'


def test_multireplace_compiled_two_flags_extra():
    pat = re.compile('a b', re.IGNORECASE | re.VERBOSE)
    mr = MultiReplace([(pat, 'X')])
    assert mr.sub('AB ab a b') == 'X X a b'


def test_multireplace_compiled_verbose_trailing_comment_extra():
    pat = re.compile('ab # note', re.VERBOSE)
    mr = MultiReplace([(pat, 'X'), ('zz', 'Y')])
    assert mr.sub('ab AB zz') == 'X AB Y'


def test_multireplace_compiled_without_flags_stays_literal_extra():
    mr = MultiReplace([(re.compile('a b'), 'X')])
    assert mr.sub('ab a b') == 'ab X'


def test_multireplace_compiled_ignorecase_does_not_enable_dotall_extra():
    mr = MultiReplace([(re.compile('a.c', re.IGNORECASE), 'X')])
    assert mr.sub('a\nc abc') == 'a\nc X'
```

