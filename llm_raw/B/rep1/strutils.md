```python
import re
from collections import OrderedDict

import pytest

from boltons.strutils import (
    MultiReplace,
    _match_case,
    args2cmd,
    bytes2human,
    complement_int_list,
    ellipsize,
    format_int_list,
    int_ranges_from_int_list,
    iter_splitlines,
    parse_int_list,
    pluralize,
    singularize,
    slugify,
    unwrap_text,
)

BS = '\\'
Q = '"'


# --------------------------------------------------------------------------
# _match_case
# --------------------------------------------------------------------------

@pytest.mark.parametrize('master, disciple, expected', [
    ('hello', 'WORLD', 'world'),
    ('HELLO', 'world', 'WORLD'),
    ('Hello', 'wORLD', 'World'),
    ('hELLO', 'world', 'world'),      # mixed case: disciple untouched
    ('hELLO', 'WoRlD', 'WoRlD'),
    ('Hello World', 'x y', 'X Y'),    # title case applies to every word
    ('123', 'ABC', 'abc'),            # no cased chars: lower() == master
    ('  ', 'Abc', 'Abc'),             # blank master leaves disciple alone
    ('', 'aBc', 'aBc'),
])
def test_match_case(master, disciple, expected):
    assert _match_case(master, disciple) == expected


# --------------------------------------------------------------------------
# singularize
# --------------------------------------------------------------------------

@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('Activities', 'Activity'),
    ('Glasses', 'Glass'),
    ('FEET', 'FOOT'),
    ('feet', 'foot'),
    ('Feet', 'Foot'),
    ('children', 'child'),
    ('Children', 'Child'),
    ('cats', 'cat'),
    ('Cats', 'Cat'),
    ('CATS', 'CAT'),
    ('dogs', 'dog'),
    ('cities', 'city'),
    ('Cities', 'City'),
    ('CITIES', 'CITY'),
    ('days', 'day'),
    ('keys', 'key'),
    ('foies', 'foie'),         # 'ies' after a vowel is not turned into 'y'
    ('classes', 'class'),
    ('CLASSES', 'CLASS'),
    ('bosses', 'boss'),
    ('buses', 'bus'),
    ('glasses', 'glass'),
    ('is', 'i'),               # two-letter words just drop the 's'
    ('Is', 'I'),
])
def test_singularize_plurals(word, expected):
    assert singularize(word) == expected


@pytest.mark.parametrize('word', [
    'glass', 'Glass', 'GLASS', 'boss', 'Boss', 'kiss', 'Kiss', 'KISS',
    'class', 'cat', 'Cat', 'CAT', 'dog', 'foot', 'Foot', 'child', 'Sheep',
    'sheep',
])
def test_singularize_already_singular_is_unchanged(word):
    assert singularize(word) == word


def test_singularize_empty_and_blank_returned_as_is():
    assert singularize('') == ''
    assert singularize('   ') == '   '


def test_singularize_strips_whitespace_for_lookup():
    assert singularize(' cats ') == 'cat'


def test_singularize_is_idempotent_on_glass():
    once = singularize('Glasses')
    assert once == 'Glass'
    assert singularize(once) == 'Glass'


def test_singularize_mixed_case_pattern_is_not_preserved():
    # not lower, not upper, not title: the disciple is returned as computed
    assert singularize('ChAnces') == 'chance'


# --------------------------------------------------------------------------
# pluralize
# --------------------------------------------------------------------------

@pytest.mark.parametrize('word, expected', [
    ('friend', 'friends'),
    ('enemy', 'enemies'),
    ('Enemy', 'Enemies'),
    ('ENEMY', 'ENEMIES'),
    ('city', 'cities'),
    ('party', 'parties'),
    ('day', 'days'),
    ('boy', 'boys'),
    ('key', 'keys'),
    ('toy', 'toys'),
    ('cat', 'cats'),
    ('Cat', 'Cats'),
    ('CAT', 'CATS'),
    ('bus', 'buses'),
    ('BUS', 'BUSES'),
    ('fox', 'foxes'),
    ('buzz', 'buzzes'),
    ('church', 'churches'),
    ('Church', 'Churches'),
    ('watch', 'watches'),
    ('dish', 'dishes'),
    ('wish', 'wishes'),
    ('glass', 'glasses'),
    ('foot', 'feet'),
    ('Foot', 'Feet'),
    ('FOOT', 'FEET'),
    ('child', 'children'),
    ('Child', 'Children'),
])
def test_pluralize(word, expected):
    assert pluralize(word) == expected


@pytest.mark.parametrize('word', ['Sheep', 'sheep', 'SHEEP', 'feet', 'Feet',
                                  'children'])
def test_pluralize_already_plural_irregular_is_unchanged(word):
    assert pluralize(word) == word


@pytest.mark.parametrize('word', ['buses', 'dishes', 'boxes', 'churches'])
def test_pluralize_words_already_ending_in_es_are_unchanged(word):
    assert pluralize(word) == word


def test_pluralize_empty_and_blank():
    assert pluralize('') == ''
    assert pluralize('  ') == '  '


def test_pluralize_strips_whitespace_for_lookup():
    assert pluralize(' cat ') == 'cats'


@pytest.mark.parametrize('word', ['city', 'cat', 'class', 'foot', 'party',
                                  'church', 'City', 'FOOT'])
def test_pluralize_then_singularize_round_trip(word):
    assert singularize(pluralize(word)) == word


# --------------------------------------------------------------------------
# args2cmd
# --------------------------------------------------------------------------

def test_args2cmd_doc_example():
    result = args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd'])
    assert result == 'aa [bb] ' + "cc'cc" + ' dd' + BS + Q + 'dd'


def test_args2cmd_empty_list():
    assert args2cmd([]) == ''


def test_args2cmd_single_plain_arg():
    assert args2cmd(['a']) == 'a'


def test_args2cmd_joins_with_default_space():
    assert args2cmd(['a', 'b', 'c']) == 'a b c'


def test_args2cmd_custom_separator():
    assert args2cmd(['a', 'b', 'c'], sep='|') == 'a|b|c'
    assert args2cmd(['a', 'b'], sep='') == 'ab'
    assert args2cmd(['a b', 'c'], sep=', ') == Q + 'a b' + Q + ', c'


def test_args2cmd_space_forces_quotes():
    assert args2cmd(['a b']) == Q + 'a b' + Q


def test_args2cmd_tab_forces_quotes():
    assert args2cmd(['a\tb']) == Q + 'a\tb' + Q


def test_args2cmd_empty_arg_becomes_empty_quotes():
    assert args2cmd(['']) == Q + Q
    assert args2cmd(['a', '', 'b']) == 'a ' + Q + Q + ' b'


def test_args2cmd_first_empty_arg_then_more_args():
    assert args2cmd(['', 'a']) == Q + Q + ' a'


def test_args2cmd_quoted_arg_among_plain_ones():
    assert args2cmd(['x', 'a b', 'y']) == 'x ' + Q + 'a b' + Q + ' y'


def test_args2cmd_double_quote_is_backslash_escaped():
    assert args2cmd(['a"b']) == 'a' + BS + Q + 'b'
    assert args2cmd([Q]) == BS + Q
    assert args2cmd([Q + Q]) == BS + Q + BS + Q


def test_args2cmd_backslashes_not_before_quote_are_literal():
    assert args2cmd(['a' + BS + 'b']) == 'a' + BS + 'b'
    assert args2cmd([BS + BS + 'a']) == BS + BS + 'a'


def test_args2cmd_trailing_backslash_unquoted_is_kept_single():
    assert args2cmd(['a' + BS]) == 'a' + BS
    assert args2cmd(['a' + BS + BS]) == 'a' + BS + BS


def test_args2cmd_backslash_before_quote_is_doubled():
    # one backslash + quote -> two backslashes + backslash + quote
    assert args2cmd(['a' + BS + Q + 'b']) == 'a' + BS * 3 + Q + 'b'
    # two backslashes + quote -> four backslashes + backslash + quote
    assert args2cmd([BS + BS + Q]) == BS * 5 + Q


def test_args2cmd_backslash_run_then_other_char_then_quote():
    assert args2cmd([BS + 'a' + BS + Q]) == BS + 'a' + BS * 3 + Q


def test_args2cmd_trailing_backslash_in_quoted_arg_is_doubled():
    assert args2cmd(['a b' + BS]) == Q + 'a b' + BS * 2 + Q
    assert args2cmd(['a b' + BS + BS]) == Q + 'a b' + BS * 4 + Q


def test_args2cmd_backslash_in_middle_of_quoted_arg_is_literal():
    assert args2cmd(['a b' + BS + 'c']) == Q + 'a b' + BS + 'c' + Q


def test_args2cmd_quote_and_space_together():
    assert args2cmd(['a b' + Q + 'c']) == Q + 'a b' + BS + Q + 'c' + Q
    assert args2cmd(['a b' + BS + Q + 'c']) == (
        Q + 'a b' + BS * 3 + Q + 'c' + Q)


def test_args2cmd_quote_at_end_of_spaced_arg():
    assert args2cmd(['a b' + Q]) == Q + 'a b' + BS + Q + Q


def test_args2cmd_other_special_chars_untouched():
    assert args2cmd(["it's", '[x]', '$HOME', '*.py']) == "it's [x] $HOME *.py"


# --------------------------------------------------------------------------
# ellipsize
# --------------------------------------------------------------------------

def test_ellipsize_short_text_unchanged():
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'


def test_ellipsize_text_exactly_max_len_unchanged():
    assert ellipsize('abcdef ghi', 10) == 'abcdef ghi'
    assert ellipsize('Hello, World!', 13) == 'Hello, World!'


def test_ellipsize_one_over_max_len_is_truncated():
    assert ellipsize('abcdef ghi', 9) == 'abcdef…'


def test_ellipsize_empty_text():
    assert ellipsize('', 5) == ''


def test_ellipsize_doc_sentence_example():
    text = 'Beautiful is better than ugly. Explicit is better.'
    assert ellipsize(text, 31) == 'Beautiful is better than ugly…'


def test_ellipsize_doc_decimal_example():
    assert ellipsize('rates around 6.5% this week', 20) == (
        'rates around 6.5%…')


def test_ellipsize_doc_hard_cut_example():
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'


def test_ellipsize_space_exactly_at_limit_is_used():
    # the space sits at index == limit; it must still be a valid cut point
    assert ellipsize('ab cde fghij', 7) == 'ab cde…'


def test_ellipsize_cuts_at_last_space_before_limit():
    assert ellipsize('one two three four', 12) == 'one two…'


def test_ellipsize_never_cuts_mid_word_when_space_available():
    result = ellipsize('hello wonderful world', 15)
    assert result == 'hello…' or result == 'hello wonderful…'
    assert result == 'hello wonderful…'


def test_ellipsize_hard_cut_when_no_space_in_range():
    assert ellipsize('abcdefghij klm', 6) == 'abcde…'


def test_ellipsize_hard_cut_when_only_space_at_index_zero():
    assert ellipsize(' abcdefghijklmnop', 8) == ' abcdef…'


def test_ellipsize_strips_trailing_comma():
    assert ellipsize('hello, world foo', 9) == 'hello…'


def test_ellipsize_strips_multiple_trailing_punctuation():
    assert ellipsize('wait!? now go away', 9) == 'wait…'


@pytest.mark.parametrize('punct', [',', ';', ':', '!', '?', '.'])
def test_ellipsize_strips_each_trailing_punctuation_kind(punct):
    text = 'word' + punct + ' nextwordhere'
    assert ellipsize(text, 10) == 'word…'


def test_ellipsize_strips_trailing_period_after_letter():
    assert ellipsize('end. nextwordhere', 10) == 'end…'


def test_ellipsize_strips_trailing_period_after_digit_at_space():
    assert ellipsize('version 2. nextwordhere', 12) == 'version 2…'


def test_ellipsize_strips_repeated_spaces_at_cut():
    assert ellipsize('foo  bar baz', 8) == 'foo…'


def test_ellipsize_does_not_strip_other_punctuation():
    assert ellipsize('foo) bar baz quux', 8) == 'foo)…'
    assert ellipsize('foo- bar baz quux', 8) == 'foo-…'


def test_ellipsize_all_stripped_falls_back_to_hard_cut():
    assert ellipsize('!!! abcdefgh', 6) == '!!! a…'


def test_ellipsize_custom_ellipsis():
    assert ellipsize('hello world foo', 10, ellipsis='...') == 'hello...'


def test_ellipsize_empty_ellipsis():
    assert ellipsize('abcdef', 3, ellipsis='') == 'abc'
    assert ellipsize('ab cdef', 4, ellipsis='') == 'ab'


def test_ellipsize_ellipsis_is_keyword_only():
    with pytest.raises(TypeError):
        ellipsize('abc def ghi', 8, '...')


def test_ellipsize_default_max_len_is_160():
    assert ellipsize('a' * 160) == 'a' * 160
    assert ellipsize('a' * 161) == 'a' * 159 + '…'


@pytest.mark.parametrize('max_len, ellipsis', [
    (1, '…'), (0, '…'), (-3, '…'),
    (3, '...'), (2, '...'), (0, ''),
])
def test_ellipsize_rejects_max_len_not_above_ellipsis_length(max_len,
                                                             ellipsis):
    with pytest.raises(ValueError):
        ellipsize('some text that is long', max_len, ellipsis=ellipsis)


def test_ellipsize_validates_max_len_even_for_short_text():
    with pytest.raises(ValueError):
        ellipsize('a', 1)


def test_ellipsize_accepts_max_len_just_above_ellipsis_length():
    assert ellipsize('abcdef', 2) == 'a…'
    assert ellipsize('abcdef', 4, ellipsis='...') == 'a...'


@pytest.mark.parametrize('text', [
    'The quick brown fox jumps over the lazy dog',
    'Beautiful is better than ugly. Explicit is better than implicit.',
    'rates around 6.5% this week, maybe 7.25% next',
    'supercalifragilisticexpialidocious and more',
    'a, b, c, d, e, f, g, h',
    '    leading spaces then text that goes on',
])
@pytest.mark.parametrize('max_len', [2, 3, 5, 8, 13, 21, 30])
def test_ellipsize_result_never_exceeds_max_len(text, max_len):
    result = ellipsize(text, max_len)
    assert len(result) <= max_len
    assert result.endswith('…')


# --------------------------------------------------------------------------
# format_int_list
# --------------------------------------------------------------------------

@pytest.mark.parametrize('ints, expected', [
    ([1, 3, 5, 6, 7, 8, 10, 11, 15], '1,3,5-8,10-11,15'),
    ([], ''),
    ([5], '5'),
    ([0], '0'),
    ([1, 2], '1-2'),
    ([1, 2, 3], '1-3'),
    ([1, 3], '1,3'),
    ([1, 3, 5], '1,3,5'),
    ([3, 1, 2], '1-3'),
    ([9, 7, 8, 1], '1,7-9'),
    ([1, 1], '1'),
    ([1, 1, 2, 2, 3], '1-3'),
    ([1, 2, 2, 3], '1-3'),
    ([1, 2, 4, 4, 5], '1-2,4-5'),
    ([1, 2, 3, 5], '1-3,5'),
    ([1, 2, 4, 5], '1-2,4-5'),
    ([1, 3, 4], '1,3-4'),
    ([10, 11, 12, 13, 14], '10-14'),
    ([0, 1, 2], '0-2'),
    ([1, 2, 3, 10, 20, 21], '1-3,10,20-21'),
    ([100, 101, 102, 200], '100-102,200'),
])
def test_format_int_list(ints, expected):
    assert format_int_list(ints) == expected


def test_format_int_list_accepts_set_and_generator():
    assert format_int_list({3, 1, 2, 7}) == '1-3,7'
    assert format_int_list(x for x in (4, 5, 9)) == '4-5,9'


def test_format_int_list_custom_delimiters():
    assert format_int_list([1, 3, 5, 6], delim=';', range_delim=':') == (
        '1;3;5:6')
    assert format_int_list([1, 2, 3], range_delim='..') == '1..3'


def test_format_int_list_delim_space():
    assert format_int_list([1, 3, 5, 6], delim_space=True) == '1, 3, 5-6'
    assert format_int_list([1, 3, 5], delim=';', delim_space=True) == (
        '1; 3; 5')
    assert format_int_list([7], delim_space=True) == '7'
    assert format_int_list([], delim_space=True) == ''


def test_format_int_list_does_not_mutate_input():
    data = [5, 3, 4, 1]
    format_int_list(data)
    assert data == [5, 3, 4, 1]


# --------------------------------------------------------------------------
# parse_int_list
# --------------------------------------------------------------------------

@pytest.mark.parametrize('text, expected', [
    ('1,3,5-8,10-11,15', [1, 3, 5, 6, 7, 8, 10, 11, 15]),
    ('', []),
    ('3', [3]),
    ('0', [0]),
    ('5-8', [5, 6, 7, 8]),
    ('8-5', [5, 6, 7, 8]),
    ('2-2', [2]),
    ('0-2', [0, 1, 2]),
    ('3,1,2', [1, 2, 3]),
    ('1,1', [1, 1]),
    ('1-3,2-4', [1, 2, 2, 3, 3, 4]),
    ('1,2,', [1, 2]),
    (',1', [1]),
    ('1,,2', [1, 2]),
    ('  1,2  ', [1, 2]),
    ('1, 2', [1, 2]),
    ('10-12,1', [1, 10, 11, 12]),
])
def test_parse_int_list(text, expected):
    assert parse_int_list(text) == expected


def test_parse_int_list_custom_delimiters():
    assert parse_int_list('1;3:5', ';', ':') == [1, 3, 4, 5]
    assert parse_int_list('1;3:5', delim=';', range_delim=':') == [1, 3, 4, 5]


def test_parse_int_list_custom_delim_leaves_default_ones_alone():
    # with ';' as delim a ',' is not a separator and cannot be parsed
    with pytest.raises(ValueError):
        parse_int_list('1,2', delim=';')


@pytest.mark.parametrize('text', ['a', '1-', '1,x', '1.5', '-'])
def test_parse_int_list_rejects_garbage(text):
    with pytest.raises(ValueError):
        parse_int_list(text)


def test_parse_int_list_returns_list_of_ints():
    result = parse_int_list('1-3')
    assert isinstance(result, list)
    assert all(isinstance(x, int) for x in result)


@pytest.mark.parametrize('ints', [
    [1, 3, 5, 6, 7, 8, 10, 11, 15],
    [0, 1, 2],
    [4],
    [],
    [1, 2, 4, 5, 9],
])
def test_format_then_parse_round_trip(ints):
    assert parse_int_list(format_int_list(ints)) == ints


# --------------------------------------------------------------------------
# complement_int_list
# --------------------------------------------------------------------------

@pytest.mark.parametrize('args, kwargs, expected', [
    (('1,3,5-8,10-11,15',), {}, '0,2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_start': 0}, '0,2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_start': 1}, '2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_start': 2}, '2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_start': 3}, '4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_end': 15}, '0,2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_end': 14}, '0,2,4,9,12-13'),
    (('1,3,5-8,10-11,15',), {'range_end': 13}, '0,2,4,9,12'),
    (('1,3,5-8,10-11,15',), {'range_end': 20}, '0,2,4,9,12-14,16-19'),
    (('1,3,5-8,10-11,15',), {'range_end': 0}, ''),
    (('1,3,5-8,10-11,15',), {'range_start': -1}, '0,2,4,9,12-14'),
    (('1,3,5-8,10-11,15',), {'range_end': -1}, ''),
    (('1,3,5-8',), {'range_start': 1, 'range_end': 1}, ''),
    (('1,3,5-8',), {'range_start': 2, 'range_end': 2}, ''),
    (('1,3,5-8',), {'range_start': 2, 'range_end': 3}, '2'),
    (('1,3,5-8',), {'range_start': -10, 'range_end': -5}, ''),
    (('1,3,5-8',), {'range_start': 20, 'range_end': 10}, ''),
    (('',), {}, ''),
])
def test_complement_int_list_documented_cases(args, kwargs, expected):
    assert complement_int_list(*args, **kwargs) == expected


def test_complement_int_list_empty_string_with_explicit_range():
    assert complement_int_list('', range_end=3) == '0-2'
    assert complement_int_list('', range_start=1, range_end=3) == '1-2'


def test_complement_int_list_empty_string_start_without_end_is_empty():
    assert complement_int_list('', range_start=5) == ''


def test_complement_int_list_full_cover_is_empty():
    assert complement_int_list('0-5') == ''
    assert complement_int_list('0-5', range_end=6) == ''


def test_complement_int_list_custom_delimiters():
    assert complement_int_list('1;3;5:8', delim=';', range_delim=':') == (
        '0;2;4')
    assert complement_int_list('1;3;5:8', range_end=12, delim=';',
                               range_delim=':') == '0;2;4;9:11'


def test_complement_int_list_complement_of_complement():
    first = complement_int_list('1,3,5-8', range_end=10)
    assert first == '0,2,4,9'
    assert complement_int_list(first, range_end=10) == '1,3,5-8'


# --------------------------------------------------------------------------
# int_ranges_from_int_list
# --------------------------------------------------------------------------

@pytest.mark.parametrize('text, expected', [
    ('1,3,5-8,10-11,15', ((1, 1), (3, 3), (5, 8), (10, 11), (15, 15))),
    ('1', ((1, 1),)),
    ('', ()),
    ('1-3', ((1, 3),)),
    ('5,1,2', ((1, 2), (5, 5))),
    ('1,2,3', ((1, 3),)),
    ('1-3,2-5', ((1, 5),)),
    ('1,1', ((1, 1),)),
    ('0', ((0, 0),)),
    ('8-5', ((5, 8),)),
    ('3,4,10', ((3, 4), (10, 10))),
])
def test_int_ranges_from_int_list(text, expected):
    result = int_ranges_from_int_list(text)
    assert result == expected
    assert isinstance(result, tuple)
    assert all(isinstance(t, tuple) for t in result)


def test_int_ranges_from_int_list_custom_delimiters():
    assert int_ranges_from_int_list('1;3:5', ';', ':') == ((1, 1), (3, 5))
    assert int_ranges_from_int_list('1;3:5', delim=';', range_delim=':') == (
        (1, 1), (3, 5))


# --------------------------------------------------------------------------
# MultiReplace
# --------------------------------------------------------------------------

def test_multireplace_simple_dict():
    assert MultiReplace({'a': '1', 'b': '2'}).sub('aabbc') == '1122c'


def test_multireplace_no_match_returns_text():
    assert MultiReplace({'x': 'y'}).sub('abc') == 'abc'


def test_multireplace_empty_map_returns_text_unchanged():
    assert MultiReplace({}).sub('abc') == 'abc'
    assert MultiReplace([]).sub('') == ''


def test_multireplace_empty_text():
    assert MultiReplace({'a': 'b'}).sub('') == ''


def test_multireplace_literal_strings_are_escaped_by_default():
    mr = MultiReplace({'.': '!'})
    assert mr.sub('a.b') == 'a!b'
    assert mr.sub('axb') == 'axb'


def test_multireplace_special_chars_literal():
    mr = MultiReplace({'(': '[', ')': ']', '+': 'plus', '*': 'star'})
    assert mr.sub('(1+2)*3') == '[1plus2]star3'


def test_multireplace_regex_option():
    mr = MultiReplace({r'\d+': '#'}, regex=True)
    assert mr.sub('a12b3') == 'a#b#'


def test_multireplace_regex_false_explicit():
    mr = MultiReplace({r'\d+': '#'}, regex=False)
    assert mr.sub('a12b') == 'a12b'
    assert mr.sub(r'a\d+b') == 'a#b'


def test_multireplace_accepts_list_of_pairs():
    mr = MultiReplace([('cat', 'dog'), ('dog', 'cat')])
    assert mr.sub('cat dog') == 'dog cat'


def test_multireplace_accepts_ordered_mapping():
    mr = MultiReplace(OrderedDict([('ab', 'X'), ('a', 'Y')]))
    assert mr.sub('ab a') == 'X Y'


def test_multireplace_substitution_is_single_pass():
    mr = MultiReplace({'a': 'b', 'b': 'c'})
    assert mr.sub('ab') == 'bc'


def test_multireplace_first_alternative_wins():
    assert MultiReplace([('ab', 'X'), ('a', 'Y')]).sub('ab a') == 'X Y'
    assert MultiReplace([('a', 'Y'), ('ab', 'X')]).sub('ab a') == 'Yb Y'


def test_multireplace_replacement_is_literal_not_template():
    mr = MultiReplace({'a': r'\1', 'b': r'\g<0>'})
    assert mr.sub('ab') == r'\1\g<0>'


def test_multireplace_replacement_may_be_empty():
    assert MultiReplace({'a': ''}).sub('banana') == 'bnn'


def test_multireplace_flags_option():
    assert MultiReplace({'a': 'x'}, regex=True).sub('aA') == 'xA'
    mr = MultiReplace({'a': 'x'}, regex=True, flags=re.IGNORECASE)
    assert mr.sub('aA') == 'xx'


def test_multireplace_many_groups():
    pairs = [(chr(ord('a') + i), str(i)) for i in range(12)]
    assert MultiReplace(pairs).sub('abcdefghijkl') == '01234567891011'


def test_multireplace_reusable():
    mr = MultiReplace({'a': 'b'})
    assert mr.sub('aaa') == 'bbb'
    assert mr.sub('aaa') == 'bbb'


def test_multireplace_compiled_pattern():
    mr = MultiReplace([(re.compile(r'\d+'), '#')])
    assert mr.sub('a12b3') == 'a#b#'


def test_multireplace_compiled_pattern_with_ignorecase_is_scoped():
    mr = MultiReplace([(re.compile('a', re.IGNORECASE), 'x'), ('b', 'y')])
    # 'a' matches case-insensitively, but 'b' stays case-sensitive
    assert mr.sub('aAbB') == 'xxyB'


def test_multireplace_compiled_pattern_flags_survive_without_global_flags():
    mr = MultiReplace([(re.compile('hello', re.I), 'bye')])
    assert mr.sub('Hello HELLO hello') == 'bye bye bye'


def test_multireplace_compiled_dotall_is_scoped():
    mr = MultiReplace([(re.compile('a.b', re.DOTALL), 'X'),
                       (re.compile('c.d'), 'Y')])
    assert mr.sub('a\nb c\nd') == 'X c\nd'


def test_multireplace_compiled_multiline_is_scoped():
    mr = MultiReplace([(re.compile('^b', re.MULTILINE), 'X')])
    assert mr.sub('a\nb') == 'a\nX'


def test_multireplace_compiled_verbose_with_comment():
    mr = MultiReplace([(re.compile('a b  # a then b', re.VERBOSE), 'X'),
                       ('q', 'Y')])
    assert mr.sub('zabz abq') == 'zXz XY'


def test_multireplace_mixed_string_and_compiled():
    mr = MultiReplace([('x', '1'), (re.compile(r'[0-9]+'), 'N')])
    assert mr.sub('x42x') == '1N1'


# --------------------------------------------------------------------------
# slugify
# --------------------------------------------------------------------------

def test_slugify_doc_example():
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'


def test_slugify_ascii_doc_example():
    result = slugify("Kurt Gödel's pretty cool.", ascii=True)
    assert result == b'kurt_goedel_s_pretty_cool'
    assert isinstance(result, bytes)


def test_slugify_ascii_plain_text_returns_bytes():
    result = slugify('Hello World', ascii=True)
    assert result == b'hello_world'
    assert isinstance(result, bytes)


def test_slugify_empty_text():
    assert slugify('') == ''
    assert slugify('', delim='-') == ''


def test_slugify_only_punctuation_gives_delim():
    assert slugify('!!!') == '_'
    assert slugify('!!!', delim='-') == '-'
    assert slugify('   ') == '_'


def test_slugify_basic():
    assert slugify('Hello World') == 'hello_world'
    assert slugify('abc123') == 'abc123'


def test_slugify_custom_delim():
    assert slugify('Hello World', delim='-') == 'hello-world'
    assert slugify('a b c', delim='') == 'abc'
    assert slugify('a b', delim='--') == 'a--b'


def test_slugify_lower_false_keeps_case():
    assert slugify('Hello World', lower=False) == 'Hello_World'
    assert slugify('Hello World') == 'hello_world'


def test_slugify_collapses_runs_of_separators():
    assert slugify('a--b') == 'a_b'
    assert slugify('a  \t\n b') == 'a_b'
    assert slugify('a, b; c') == 'a_b_c'


def test_slugify_strips_leading_and_trailing_separators():
    assert slugify('  hi  ') == 'hi'
    assert slugify('--hi--') == 'hi'
    assert slugify('...hi!!!') == 'hi'


def test_slugify_underscore_in_text_is_a_separator():
    assert slugify('a_b c') == 'a_b_c'
    assert slugify('a_b c', delim='-') == 'a-b-c'


def test_slugify_non_ascii_letters_kept_without_ascii_flag():
    assert slugify('Café au lait') == 'café_au_lait'


def test_slugify_returns_str_by_default():
    assert isinstance(slugify('abc'), str)


# --------------------------------------------------------------------------
# iter_splitlines
# --------------------------------------------------------------------------

@pytest.mark.parametrize('text, expected', [
    ('\nhi\nbye\n', ['', 'hi', 'bye', '']),
    ('\r\nhi\rbye\r\n', ['', 'hi', 'bye', '']),
    ('', []),
    ('a', ['a']),
    ('a\nb', ['a', 'b']),
    ('a\n', ['a', '']),
    ('\n', ['', '']),
    ('a\n\nb', ['a', '', 'b']),
    ('a\r\nb', ['a', 'b']),
    ('a\rb', ['a', 'b']),
    ('a\r\n', ['a', '']),
    ('a\r', ['a', '']),
    ('one\ntwo\nthree', ['one', 'two', 'three']),
    ('one\r\ntwo\r\nthree', ['one', 'two', 'three']),
    ('\n\n', ['', '', '']),
])
def test_iter_splitlines(text, expected):
    assert list(iter_splitlines(text)) == expected


def test_iter_splitlines_is_lazy_iterator():
    it = iter_splitlines('a\nb\nc')
    assert iter(it) is it
    assert not isinstance(it, (list, tuple))
    assert next(it) == 'a'
    assert next(it) == 'b'
    assert next(it) == 'c'
    with pytest.raises(StopIteration):
        next(it)


def test_iter_splitlines_crlf_is_one_break():
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']


# --------------------------------------------------------------------------
# unwrap_text
# --------------------------------------------------------------------------

def test_unwrap_text_doc_example():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == (
        'Short lines wrapped small.\n\nAnother paragraph.')


def test_unwrap_text_ending_none_returns_list():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']


def test_unwrap_text_custom_ending():
    text = 'a\nb\n\nc\nd'
    assert unwrap_text(text, ending=' | ') == 'a b | c d'
    assert unwrap_text(text, ending='\n') == 'a b\nc d'
    assert unwrap_text(text, ending='') == 'a bc d'


def test_unwrap_text_empty():
    assert unwrap_text('') == ''
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_single_line():
    assert unwrap_text('hello') == 'hello'
    assert unwrap_text('  hello  ') == 'hello'


def test_unwrap_text_single_paragraph():
    assert unwrap_text('a\nb\nc') == 'a b c'


def test_unwrap_text_keeps_internal_spacing_of_a_line():
    assert unwrap_text('a  b\nc') == 'a  b c'


def test_unwrap_text_whitespace_only_line_separates_paragraphs():
    assert unwrap_text('a\n   \nb', ending=None) == ['a', 'b']
    assert unwrap_text('a\n\t\nb') == 'a\n\nb'


def test_unwrap_text_trailing_blank_lines_add_no_paragraph():
    assert unwrap_text('a\n\n', ending=None) == ['a']
    assert unwrap_text('a\nb\n', ending=None) == ['a b']


def test_unwrap_text_multiple_blank_lines_yield_empty_paragraph():
    assert unwrap_text('a\n\n\nb', ending=None) == ['a', '', 'b']


def test_unwrap_text_leading_blank_line_yields_empty_paragraph():
    assert unwrap_text('\na', ending=None) == ['', 'a']


def test_unwrap_text_crlf_line_endings():
    assert unwrap_text('a\r\nb\r\n\r\nc', ending=None) == ['a b', 'c']


def test_unwrap_text_three_paragraphs():
    text = 'p1 l1\np1 l2\n\np2 l1\n\np3 l1\np3 l2\np3 l3'
    assert unwrap_text(text, ending=None) == [
        'p1 l1 p1 l2', 'p2 l1', 'p3 l1 p3 l2 p3 l3']


# --------------------------------------------------------------------------
# bytes2human
# --------------------------------------------------------------------------

@pytest.mark.parametrize('nbytes, ndigits, expected', [
    (128991, 0, '126K'),
    (100001221, 0, '95M'),
    (0, 2, '0.00B'),
    (1024, 0, '1K'),
    (1024 ** 8, 0, '1Y'),
    (0, 0, '0B'),
    (1, 0, '1B'),
    (512, 0, '512B'),
    (512, 1, '512.0B'),
    (999, 0, '999B'),
    (1000, 0, '1000B'),
    (1023, 0, '1023B'),
    (1024 ** 2, 0, '1M'),
    (1024 ** 3, 0, '1G'),
    (1024 ** 4, 0, '1T'),
    (1024 ** 5, 0, '1P'),
    (1024 ** 6, 0, '1E'),
    (1024 ** 7, 0, '1Z'),
    (1536, 1, '1.5K'),
    (1536, 0, '2K'),
    (128991, 2, '125.97K'),
    (1047552, 0, '1023K'),
    (3 * 1024 ** 2, 0, '3M'),
    (5 * 1024 ** 3, 0, '5G'),
    (1024.0, 0, '1K'),
])
def test_bytes2human(nbytes, ndigits, expected):
    assert bytes2human(nbytes, ndigits) == expected


def test_bytes2human_default_ndigits_is_zero():
    assert bytes2human(128991) == '126K'
    assert bytes2human(1536, 0) == bytes2human(1536)


def test_bytes2human_picks_unit_after_rounding():
    # 1023.999 K rounds to 1024 K, so it must be shown as 1M
    assert bytes2human(1024 ** 2 - 1) == '1M'
    assert bytes2human(1024 ** 2 - 1, 1) == '1.0M'
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    assert bytes2human(1024 ** 3 - 1) == '1G'


def test_bytes2human_just_below_rounding_boundary_keeps_unit():
    assert bytes2human(1024 * 1023, 0) == '1023K'
    assert bytes2human(1024 * 1023 + 512, 2) == '1023.50K'


def test_bytes2human_negative_values():
    assert bytes2human(-1024) == '-1K'
    assert bytes2human(-1) == '-1B'
    assert bytes2human(-1536, 1) == '-1.5K'
    assert bytes2human(-(1024 ** 2)) == '-1M'


@pytest.mark.parametrize('bad', [float('inf'), float('-inf'), float('nan')])
def test_bytes2human_rejects_non_finite_floats(bad):
    with pytest.raises(ValueError):
        bytes2human(bad)


def test_bytes2human_float_input():
    assert bytes2human(2048.0, 1) == '2.0K'
    assert bytes2human(1.5 * 1024 ** 2, 1) == '1.5M'
```
