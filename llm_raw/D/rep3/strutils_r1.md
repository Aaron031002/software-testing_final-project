```python
import re

import pytest

import boltons.strutils as strutils
from boltons.strutils import (
    MultiReplace,
    bytes2human,
    ellipsize,
    pluralize,
    singularize,
)


# ---------------------------------------------------------------- bytes2human

def test_bytes2human_finite_float_is_accepted():
    assert bytes2human(2048.0) == '2K'
    assert bytes2human(512.0) == '512B'


@pytest.mark.parametrize('value, text', [
    (float('inf'), 'inf'),
    (float('-inf'), '-inf'),
    (float('nan'), 'nan'),
])
def test_bytes2human_non_finite_error_message(value, text):
    with pytest.raises(ValueError) as excinfo:
        bytes2human(value)
    assert str(excinfo.value) == (
        'expected a finite number of bytes, not ' + text)


def test_bytes2human_unit_choice_uses_ndigits_when_rounding():
    # 1048064 bytes is exactly 1023.5K; with 2 digits it stays in K
    assert bytes2human(1048064, 2) == '1023.50K'
    assert bytes2human(1048064, 1) == '1023.5K'
    assert bytes2human(-1048064, 2) == '-1023.50K'


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_error_message_default_ellipsis():
    with pytest.raises(ValueError) as excinfo:
        ellipsize('abc', 1)
    assert str(excinfo.value) == (
        "expected max_len greater than length of ellipsis '…', not 1")


def test_ellipsize_error_message_custom_ellipsis():
    with pytest.raises(ValueError) as excinfo:
        ellipsize('abcdef', 3, ellipsis='...')
    assert str(excinfo.value) == (
        "expected max_len greater than length of ellipsis '...', not 3")


def test_ellipsize_space_at_index_one_is_a_valid_cut():
    # the only space is at index 1, so the cut keeps just the first word
    assert ellipsize('a bcdefghij', 8) == 'a…'


def test_ellipsize_all_punctuation_before_cut_falls_back_to_hard_cut():
    text = ', abcdefgh!'
    r = ellipsize(text, 6)
    assert r == ', abc…'
    assert len(r) <= 6


def test_ellipsize_only_listed_punctuation_is_stripped():
    # 'X' before the cut is an ordinary character and must be kept
    assert ellipsize('ABX cdefghij', 6) == 'ABX…'


def test_ellipsize_period_after_digit_but_not_before_digit_is_stripped():
    # "3." is followed by a space, so the period is sentence punctuation
    assert ellipsize('v 3. more words', 5) == 'v 3…'


def test_ellipsize_period_before_cut_at_end_of_limit():
    # space exactly at the limit index, period right before it
    r = ellipsize('ab. c', 4)
    assert r == 'ab…'
    assert len(r) <= 4


# ------------------------------------------------------------------ pluralize

@pytest.mark.parametrize('word, expected', [
    ('fly', 'flies'),
    ('try', 'tries'),
    ('cry', 'cries'),
    ('spy', 'spies'),
])
def test_pluralize_short_consonant_y_words(word, expected):
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('dishes', 'dishes'),
    ('boxes', 'boxes'),
    ('buses', 'buses'),
    ('yes', 'yes'),
    ('Boxes', 'Boxes'),
    ('DISHES', 'DISHES'),
])
def test_pluralize_word_already_ending_in_es_is_kept(word, expected):
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('eNemy', 'enemies'),
    ('bOx', 'boxes'),
    ('dOg', 'dogs'),
    ('cHurch', 'churches'),
])
def test_pluralize_mixed_case_input_gives_lowercase_plural(word, expected):
    assert pluralize(word) == expected


# ---------------------------------------------------------------- singularize

@pytest.mark.parametrize('word, expected', [
    ('as', 'a'),
    ('is', 'i'),
    ('us', 'u'),
    ('ss', 's'),
    ('es', 'e'),
    ('As', 'A'),
    ('AS', 'A'),
])
def test_singularize_two_letter_words_drop_the_s(word, expected):
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('tuies', 'tuie'),
    ('zoies', 'zoie'),
    ('Tuies', 'Tuie'),
])
def test_singularize_vowel_before_ies_keeps_ie(word, expected):
    assert singularize(word) == expected


def test_singularize_mixed_case_gives_lowercase_singular():
    assert singularize('aCtivities') == 'activity'


@pytest.mark.parametrize('word, expected', [
    ('buses', 'bus'),
    ('Buses', 'Bus'),
    ('cassettes', 'cassette'),
    ('pastes', 'paste'),
])
def test_singularize_es_endings_depend_on_the_third_last_letter(word, expected):
    assert singularize(word) == expected


def test_singularize_irregular_singular_ending_in_s_is_unchanged(monkeypatch):
    monkeypatch.setitem(strutils._IRR_S2P, 'bonus', 'bonuses')
    assert singularize('bonus') == 'bonus'
    assert singularize('Bonus') == 'Bonus'


def test_singularize_known_singular_irregulars_are_unchanged():
    for key in list(strutils._IRR_S2P):
        assert singularize(key) == key


# --------------------------------------------------------------- MultiReplace

def test_multireplace_compiled_pattern_with_two_flags():
    pat = re.compile('a.c', re.I | re.S)
    mr = MultiReplace([(pat, 'X')])
    assert mr.sub('A\nC a\nc abc') == 'X X X'


def test_multireplace_two_flag_pattern_does_not_leak_flags():
    mr = MultiReplace([(re.compile('a.c', re.I | re.S), 'X'), ('def', 'Y')])
    assert mr.sub('A\nC DEF def') == 'X DEF Y'


def test_multireplace_verbose_compiled_pattern():
    pat = re.compile('abc  # trailing comment', re.VERBOSE)
    mr = MultiReplace([(pat, 'X'), ('def', 'Y')])
    assert mr.sub('abc def') == 'X Y'
    assert mr.sub('abc') == 'X'
    assert mr.sub('') == ''


def test_multireplace_verbose_pattern_is_not_empty_match():
    pat = re.compile('abc  # comment', re.VERBOSE)
    assert MultiReplace([(pat, 'X')]).sub('xabcx') == 'xXx'
```
