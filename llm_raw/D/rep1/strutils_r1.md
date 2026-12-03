```python
import re
import warnings

import pytest

from boltons.strutils import (
    MultiReplace,
    bytes2human,
    ellipsize,
    pluralize,
    singularize,
)


# ---------------------------------------------------------------- singularize

def test_singularize_two_letter_plurals_extra():
    assert singularize('as') == 'a'
    assert singularize('AS') == 'A'
    assert singularize('ss') == 's'
    assert singularize('es') == 'e'


def test_singularize_three_letter_double_s_unchanged_extra():
    assert singularize('ass') == 'ass'


def test_singularize_vowel_before_ies_extra():
    assert singularize('toies') == 'toie'
    assert singularize('TOIES') == 'TOIE'


def test_singularize_ies_mixed_case_extra():
    assert singularize('cItIes') == 'city'


def test_singularize_es_after_s_extra():
    assert singularize('gases') == 'gas'
    assert singularize('buses') == 'bus'
    assert singularize('Buses') == 'Bus'


# ------------------------------------------------------------------ pluralize

def test_pluralize_consonant_y_short_words_extra():
    assert pluralize('try') == 'tries'
    assert pluralize('fly') == 'flies'
    assert pluralize('cry') == 'cries'


def test_pluralize_mixed_case_uses_lowercase_suffix_extra():
    assert pluralize('eNemy') == 'enemies'
    assert pluralize('bOx') == 'boxes'
    assert pluralize('cAt') == 'cats'


def test_pluralize_word_already_ending_in_es_extra():
    assert pluralize('dishes') == 'dishes'
    assert pluralize('boxes') == 'boxes'
    assert pluralize('buses') == 'buses'
    assert pluralize('yes') == 'yes'


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_error_message_extra():
    with pytest.raises(ValueError) as excinfo:
        ellipsize('hello world', 1)
    assert str(excinfo.value) == (
        "expected max_len greater than length of ellipsis '…', not 1")
    with pytest.raises(ValueError) as excinfo:
        ellipsize('hello world', 2, ellipsis='...')
    assert str(excinfo.value) == (
        "expected max_len greater than length of ellipsis '...', not 2")


def test_ellipsize_space_at_index_one_extra():
    assert ellipsize('a bcdefghij', 5) == 'a…'


def test_ellipsize_only_punctuation_before_space_extra():
    assert ellipsize('. abcdefghij', 6) == '. abc…'
    assert ellipsize('.. abcdefghij', 6) == '.. ab…'


def test_ellipsize_strip_stops_at_start_with_trailing_space_extra():
    assert ellipsize('.. abcdefghij ', 6) == '.. ab…'


def test_ellipsize_letter_x_not_stripped_extra():
    assert ellipsize('fooX bar bazzz', 8) == 'fooX…'


def test_ellipsize_period_at_cut_end_of_text_extra():
    assert ellipsize('ab. x', 4) == 'ab…'


# ---------------------------------------------------------------- bytes2human

def test_bytes2human_float_input_extra():
    assert bytes2human(1024.0) == '1K'
    assert bytes2human(1536.0, 1) == '1.5K'
    assert bytes2human(0.0) == '0B'
    assert bytes2human(-2048.0) == '-2K'


def test_bytes2human_unit_choice_uses_ndigits_extra():
    # 1023.5 KiB: stays in K when rounding to 2 digits
    assert bytes2human(1023.5 * 1024, 2) == '1023.50K'
    assert bytes2human(1023.5 * 1024, 1) == '1023.5K'
    # but rounds up to M when no digits are kept
    assert bytes2human(1023.5 * 1024, 0) == '1M'


def test_bytes2human_non_finite_message_extra():
    with pytest.raises(ValueError) as excinfo:
        bytes2human(float('inf'))
    assert str(excinfo.value) == 'expected a finite number of bytes, not inf'
    with pytest.raises(ValueError) as excinfo:
        bytes2human(float('-inf'))
    assert str(excinfo.value) == 'expected a finite number of bytes, not -inf'
    with pytest.raises(ValueError) as excinfo:
        bytes2human(float('nan'))
    assert str(excinfo.value) == 'expected a finite number of bytes, not nan'


# ---------------------------------------------------------------- MultiReplace

def test_multireplace_default_flags_extra():
    mr = MultiReplace({'a': 'b'})
    assert mr.combined_pattern.flags == re.compile('a').flags
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        MultiReplace({'a': 'b'}).sub('a')


def test_multireplace_two_compiled_flags_extra():
    mr = MultiReplace(
        [(re.compile('a.b', re.IGNORECASE | re.DOTALL), 'X')])
    assert mr.sub('A\nB a\nb') == 'X X'


def test_multireplace_unflagged_compiled_not_scoped_extra():
    assert MultiReplace([(re.compile('a b'), 'X')]).sub('a b ab') == 'X ab'
    assert MultiReplace([(re.compile('a.b'), 'X')]).sub('a\nb axb') == 'a\nb X'
    assert MultiReplace(
        [(re.compile('a b', re.IGNORECASE), 'X')]).sub('A B ab') == 'X ab'
    assert MultiReplace(
        [(re.compile('a.b', re.IGNORECASE), 'X')]).sub('A\nB AxB') == 'A\nB X'


def test_multireplace_verbose_compiled_with_comment_extra():
    mr = MultiReplace([(re.compile('a # note', re.VERBOSE), 'X'), ('b', 'Y')])
    assert mr.sub('ab a b') == 'XY X Y'
    mr2 = MultiReplace([(re.compile('a b # note', re.VERBOSE), 'X')])
    assert mr2.sub('ab a b') == 'X a b'
```
