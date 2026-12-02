```python
import re
import subprocess

import pytest

from boltons.strutils import (
    MultiReplace,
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


# ---------------------------------------------------------------- singularize

def test_singularize_regular_s():
    """SG-EP1"""
    assert singularize('chances') == 'chance'
    assert singularize('cats') == 'cat'
    assert singularize('friends') == 'friend'


def test_singularize_consonant_ies():
    """SG-EP2"""
    assert singularize('Activities') == 'Activity'
    assert singularize('cities') == 'city'
    assert singularize('babies') == 'baby'


def test_singularize_sses():
    """SG-EP3"""
    assert singularize('Glasses') == 'Glass'
    assert singularize('glasses') == 'glass'
    assert singularize('bosses') == 'boss'


def test_singularize_irregular():
    """SG-EP4"""
    assert singularize('feet') == 'foot'
    assert singularize('FEET') == 'FOOT'
    assert singularize('Feet') == 'Foot'


def test_singularize_already_singular():
    """SG-EP5"""
    assert singularize('glass') == 'glass'
    assert singularize('Glass') == 'Glass'
    assert singularize('boss') == 'boss'
    assert singularize('kiss') == 'kiss'
    assert singularize('foot') == 'foot'
    assert singularize('FOOT') == 'FOOT'
    # idempotent
    assert singularize(singularize('Glasses')) == 'Glass'


def test_singularize_case_preserved():
    """SG-EP6"""
    assert singularize('chances') == 'chance'
    assert singularize('CHANCES') == 'CHANCE'
    assert singularize('Chances') == 'Chance'
    assert singularize('ACTIVITIES') == 'ACTIVITY'
    assert singularize('activities') == 'activity'


def test_singularize_empty_and_blank():
    """SG-BV1"""
    assert singularize('') == ''
    assert singularize('   ') == '   '
    assert singularize(' ') == ' '


def test_singularize_vowel_ys():
    """SG-BV2"""
    assert singularize('monkeys') == 'monkey'
    assert singularize('days') == 'day'
    assert singularize('keys') == 'key'
    assert singularize('Monkeys') == 'Monkey'


# ------------------------------------------------------------------ pluralize

def test_pluralize_regular():
    """PL-EP1"""
    assert pluralize('friend') == 'friends'
    assert pluralize('cat') == 'cats'
    assert pluralize('dog') == 'dogs'


def test_pluralize_consonant_y():
    """PL-EP2"""
    assert pluralize('enemy') == 'enemies'
    assert pluralize('city') == 'cities'
    assert pluralize('baby') == 'babies'


def test_pluralize_sibilant_endings():
    """PL-EP3"""
    assert pluralize('bus') == 'buses'
    assert pluralize('box') == 'boxes'
    assert pluralize('buzz') == 'buzzes'
    assert pluralize('topaz') == 'topazes'
    assert pluralize('church') == 'churches'
    assert pluralize('dish') == 'dishes'
    assert pluralize('glass') == 'glasses'


def test_pluralize_irregular_and_invariant():
    """PL-EP4"""
    assert pluralize('foot') == 'feet'
    assert pluralize('sheep') == 'sheep'
    assert pluralize('Sheep') == 'Sheep'


def test_pluralize_case_preserved():
    """PL-EP5"""
    assert pluralize('friend') == 'friends'
    assert pluralize('Friend') == 'Friends'
    assert pluralize('FRIEND') == 'FRIENDS'
    assert pluralize('Enemy') == 'Enemies'
    assert pluralize('ENEMY') == 'ENEMIES'
    assert pluralize('FOOT') == 'FEET'
    assert pluralize('Foot') == 'Feet'


def test_pluralize_empty():
    """PL-BV1"""
    assert pluralize('') == ''


def test_pluralize_vowel_y():
    """PL-BV2"""
    assert pluralize('day') == 'days'
    assert pluralize('key') == 'keys'
    assert pluralize('boy') == 'boys'


# ------------------------------------------------------------------- args2cmd

def test_args2cmd_plain():
    """AC-EP1"""
    assert args2cmd(['aa', '[bb]', "cc'cc"]) == "aa [bb] cc'cc"
    assert args2cmd(['a', 'b', 'c'], sep='|') == 'a|b|c'
    assert args2cmd(['a', 'b'], sep='') == 'ab'
    assert args2cmd(['solo']) == 'solo'


def test_args2cmd_whitespace_quoted():
    """AC-EP2"""
    assert args2cmd(['a b']) == '"a b"'
    assert args2cmd(['a\tb']) == '"a\tb"'
    assert args2cmd(['x', 'a b', 'y']) == 'x "a b" y'
    assert args2cmd([' a']) == '" a"'


def test_args2cmd_double_quote_escaped():
    """AC-EP3"""
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == "aa [bb] cc'cc dd\\\"dd"
    assert args2cmd(['a"b']) == 'a\\"b'
    assert args2cmd(['"']) == '\\"'
    assert args2cmd(['a b"c']) == '"a b\\"c"'


def test_args2cmd_backslash_literal():
    """AC-EP4"""
    assert args2cmd(['a\\b']) == 'a\\b'
    assert args2cmd(['C:\\dir\\file']) == 'C:\\dir\\file'
    assert args2cmd(['ab\\']) == 'ab\\'
    assert args2cmd(['\\a']) == '\\a'


def test_args2cmd_empty_cases():
    """AC-BV1"""
    assert args2cmd([]) == ''
    assert args2cmd(['']) == '""'
    assert args2cmd(['a', '', 'b']) == 'a "" b'
    assert args2cmd(['', 'a']) == '"" a'


def test_args2cmd_backslashes_before_quote():
    """AC-BV2"""
    # one backslash before a quote: doubled, then escaped quote
    assert args2cmd(['a\\"b']) == 'a\\\\\\"b'
    # two backslashes before a quote: doubled (4), then escaped quote
    assert args2cmd(['a\\\\"b']) == 'a\\\\\\\\\\"b'
    # zero backslashes
    assert args2cmd(['a"b']) == 'a\\"b'


def test_args2cmd_trailing_backslash_when_quoted():
    """AC-BV3"""
    assert args2cmd(['a b\\']) == '"a b\\\\"'
    assert args2cmd(['a b\\\\']) == '"a b\\\\\\\\"'
    # not quoted: trailing backslash stays single
    assert args2cmd(['ab\\']) == 'ab\\'
    assert args2cmd(['', 'a b\\']) == '"" "a b\\\\"'


def test_args2cmd_matches_list2cmdline():
    """AC-EP1 AC-EP2 AC-EP3 AC-EP4 AC-BV1 AC-BV2 AC-BV3"""
    cases = [
        [],
        [''],
        ['a'],
        ['a', 'b c', 'd"e', 'f\\', 'g\\"h', ''],
        ['a b\\'],
        ['a b\\\\'],
        ['a\\\\"b'],
        ['a\\"b'],
        ['\\', '\\\\', '\\\\\\'],
        ['\t', ' ', 'x\ty'],
        ['"', '""', '"a b"'],
        ['C:\\Program Files\\x\\', 'y'],
        ['say "hi there"', 'ok'],
    ]
    for args in cases:
        assert args2cmd(args) == subprocess.list2cmdline(args), args


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_short_text_unchanged():
    """EL-EP1"""
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'
    assert ellipsize('') == ''
    assert ellipsize('short') == 'short'


def test_ellipsize_cut_at_space():
    """EL-EP2"""
    text = 'Beautiful is better than ugly. Explicit is better.'
    assert ellipsize(text, 31) == 'Beautiful is better than ugly…'
    assert ellipsize('one two three four five', 15) == 'one two three…'
    assert ellipsize('hello world again', 12, ellipsis='...') == 'hello...'


def test_ellipsize_strips_trailing_punctuation():
    """EL-EP3"""
    assert ellipsize('hello, world foo', 8) == 'hello…'
    assert ellipsize('wow! amazing stuff', 8) == 'wow…'
    assert ellipsize('Done. Next thing here', 10) == 'Done…'
    assert ellipsize('one; two three four', 8) == 'one…'
    assert ellipsize('what? yes please ok', 8) == 'what…'
    assert ellipsize('note: here we go now', 9) == 'note…'
    assert ellipsize('version 2. next up', 12) == 'version 2…'


def test_ellipsize_single_long_token_hard_cut():
    """EL-EP4"""
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'
    assert ellipsize('abcdefghij', 5) == 'abcd…'
    assert ellipsize('abcdefghij', 5, ellipsis='..') == 'abc..'


def test_ellipsize_keeps_decimal_numbers_whole():
    """EL-EP5"""
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%…'
    assert ellipsize('pi is 3.14 roughly and more', 12) == 'pi is 3.14…'


def test_ellipsize_invalid_max_len():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('hello world', 1)
    with pytest.raises(ValueError):
        ellipsize('hello world', 0)
    with pytest.raises(ValueError):
        ellipsize('hello world', -5)
    with pytest.raises(ValueError):
        ellipsize('hello', 3, ellipsis='...')
    with pytest.raises(ValueError):
        ellipsize('hello', 2, ellipsis='...')
    # raised even when the text would fit
    with pytest.raises(ValueError):
        ellipsize('', 1)


def test_ellipsize_length_boundary():
    """EL-BV1"""
    assert ellipsize('abcde', 5) == 'abcde'
    assert ellipsize('abcdef', 5) == 'abcd…'
    assert ellipsize('hello world', 11) == 'hello world'
    assert ellipsize('hello worlds', 11) == 'hello…'
    assert ellipsize('a' * 160) == 'a' * 160
    assert ellipsize('a' * 161) == 'a' * 159 + '…'


def test_ellipsize_minimum_max_len():
    """EL-BV2"""
    result = ellipsize('abc def', 2)
    assert result == 'a…'
    assert len(result) <= 2
    assert ellipsize('abc', 2) == 'a…'
    assert ellipsize('ab', 2) == 'ab'
    result = ellipsize('abcdef', 4, ellipsis='...')
    assert result == 'a...'
    assert len(result) <= 4


def test_ellipsize_space_exactly_at_limit():
    """EL-BV3"""
    # limit = 6, the space is at index 6: the full previous word is kept
    assert ellipsize('abcdef ghij', 7) == 'abcdef…'
    # space at index 13 == limit
    assert ellipsize('one two three four', 14) == 'one two three…'
    # space one past the limit must not be used (result would be too long)
    result = ellipsize('abcdefg hij', 7)
    assert result == 'abcdef…'
    assert len(result) <= 7


def test_ellipsize_never_longer_than_max_len():
    """EL-BV4"""
    texts = [
        'Beautiful is better than ugly. Explicit is better.',
        'rates around 6.5% this week',
        'antidisestablishmentarianism',
        'a b c d e f g h i j k l m n o p',
        'hello, world; foo! bar? baz. qux',
        'x' * 50,
        'one  two   three    four',
    ]
    for text in texts:
        for max_len in range(2, 60):
            result = ellipsize(text, max_len)
            assert len(result) <= max_len, (text, max_len, result)
            if len(text) <= max_len:
                assert result == text
            else:
                assert result.endswith('…')
                assert text.startswith(result[:-1])
    for text in texts:
        for max_len in range(4, 60):
            result = ellipsize(text, max_len, ellipsis='...')
            assert len(result) <= max_len, (text, max_len, result)


# -------------------------------------------------------------- format_int_list

def test_format_int_list_non_contiguous():
    """FI-EP1"""
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([2, 10, 20]) == '2,10,20'


def test_format_int_list_contiguous():
    """FI-EP2"""
    assert format_int_list([1, 3, 5, 6, 7, 8, 10, 11, 15]) == '1,3,5-8,10-11,15'
    assert format_int_list([1, 2, 3, 4, 5]) == '1-5'
    assert format_int_list([4, 5, 6, 10, 11, 12]) == '4-6,10-12'


def test_format_int_list_unsorted_and_duplicates():
    """FI-EP3"""
    assert format_int_list([5, 3, 1, 2]) == '1-3,5'
    assert format_int_list([3, 1, 2, 2, 5, 5]) == '1-3,5'
    assert format_int_list([8, 7, 6, 5, 1, 3, 15, 11, 10]) == '1,3,5-8,10-11,15'
    assert format_int_list([set([4, 2, 3])][0]) == '2-4'


def test_format_int_list_custom_delimiters():
    """FI-EP4"""
    assert format_int_list([1, 2, 3, 5], delim=';', range_delim='..') == '1..3;5'
    assert format_int_list([1, 2, 3, 5, 7], delim_space=True) == '1-3, 5, 7'
    assert format_int_list([1, 3], delim=';', delim_space=True) == '1; 3'
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([1, 2, 3], range_delim=':') == '1:3'
    assert format_int_list([7], delim_space=True) == '7'


def test_format_int_list_empty_and_single():
    """FI-BV1"""
    assert format_int_list([]) == ''
    assert format_int_list([5]) == '5'
    assert format_int_list([0]) == '0'
    assert format_int_list([10]) == '10'


def test_format_int_list_minimal_range_and_gap():
    """FI-BV2"""
    assert format_int_list([1, 2]) == '1-2'
    assert format_int_list([1, 3]) == '1,3'
    assert format_int_list([1, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 4]) == '1,3-4'
    assert format_int_list([1, 2, 4, 5]) == '1-2,4-5'


def test_format_int_list_last_item():
    """FI-BV3"""
    assert format_int_list([1, 3, 4, 5]) == '1,3-5'
    assert format_int_list([1, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([1, 2, 3]) == '1-3'
    assert format_int_list([5, 6, 9]) == '5-6,9'


def test_format_int_list_duplicates_in_range_and_after_single():
    """FI-BV4"""
    assert format_int_list([1, 2, 2, 3]) == '1-3'
    assert format_int_list([1, 2, 3, 3]) == '1-3'
    assert format_int_list([1, 1, 3]) == '1,3'
    assert format_int_list([1, 1]) == '1'
    assert format_int_list([1, 1, 2]) == '1-2'
    assert format_int_list([1, 3, 3, 4]) == '1,3-4'
    assert format_int_list([2, 2, 2, 2]) == '2'


# ------------------------------------------------------------ complement_int_list

def test_complement_int_list_basic():
    """CI-EP1"""
    assert complement_int_list('1,3,5-8,10-11,15') == '0,2,4,9,12-14'
    assert complement_int_list('1,3,5-8,10-11,15', range_start=0) == '0,2,4,9,12-14'
    assert complement_int_list('0-3') == ''
    assert complement_int_list('2') == '0-1'


def test_complement_int_list_range_start():
    """CI-EP2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_start=1) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=2) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=3) == '4,9,12-14'
    assert complement_int_list(s, range_start=-1) == '0,2,4,9,12-14'


def test_complement_int_list_range_end():
    """CI-EP3"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=13) == '0,2,4,9,12'
    assert complement_int_list(s, range_end=20) == '0,2,4,9,12-14,16-19'


def test_complement_int_list_custom_delimiters():
    """CI-EP4"""
    assert complement_int_list('1;3;5~8', delim=';', range_delim='~') == '0;2;4'
    assert complement_int_list(
        '1;3', range_end=8, delim=';', range_delim='~') == '0;2;4~7'
    assert complement_int_list('1;3', range_end=8, delim=';') == '0;2;4-7'


def test_complement_int_list_empty_string():
    """CI-BV1"""
    assert complement_int_list('') == ''
    assert complement_int_list('', range_start=0) == ''


def test_complement_int_list_range_end_around_max():
    """CI-BV2"""
    s = '1,3,5-8,10-11,15'
    # maximum is 15
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=16) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=17) == '0,2,4,9,12-14,16'


def test_complement_int_list_start_equals_end():
    """CI-BV3"""
    assert complement_int_list('1,3,5-8', range_start=1, range_end=1) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=3) == '2'
    assert complement_int_list('1,3,5-8', range_start=4, range_end=5) == '4'
    assert complement_int_list('1,3,5-8', range_start=1, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=20, range_end=10) == ''


def test_complement_int_list_zero_or_negative_end():
    """CI-BV4"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=0) == ''
    assert complement_int_list(s, range_end=-1) == ''
    assert complement_int_list('1,3,5-8', range_start=-10, range_end=-5) == ''


# ---------------------------------------------------------------- MultiReplace

def test_multireplace_dict():
    """MR-EP1"""
    mr = MultiReplace({'cat': 'dog', 'red': 'blue'})
    assert mr.sub('red cat') == 'blue dog'
    assert mr.sub('cat cat red') == 'dog dog blue'
    assert mr.sub('nothing here') == 'nothing here'


def test_multireplace_sequence_order_priority():
    """MR-EP2"""
    assert MultiReplace([('ab', 'X'), ('a', 'Y')]).sub('ab a') == 'X Y'
    assert MultiReplace([('a', 'Y'), ('ab', 'X')]).sub('ab a') == 'Yb Y'
    assert MultiReplace((('x', '1'), ('y', '2'))).sub('xyx') == '121'


def test_multireplace_default_is_literal():
    """MR-EP3"""
    assert MultiReplace({'a.c': 'X'}).sub('abc a.c') == 'abc X'
    assert MultiReplace({'(x)': 'Y'}).sub('(x) x') == 'Y x'
    assert MultiReplace({'1+1': 'two'}).sub('1+1 11') == 'two 11'
    assert MultiReplace({'a|b': 'Z'}).sub('a b a|b') == 'a b Z'


def test_multireplace_regex_true():
    """MR-EP4"""
    assert MultiReplace({r'\d+': 'N'}, regex=True).sub('a12b3') == 'aNbN'
    assert MultiReplace({'a.c': 'X'}, regex=True).sub('abc a.c') == 'X X'
    assert MultiReplace({'a': 'X'}, regex=True, flags=re.IGNORECASE).sub('aA') == 'XX'
    assert MultiReplace({'a': 'X'}).sub('aA') == 'XA'


def test_multireplace_compiled_pattern_flags_scoped():
    """MR-EP5"""
    mr = MultiReplace([(re.compile('abc', re.IGNORECASE), 'X'), ('def', 'Y')])
    assert mr.sub('ABC DEF def') == 'X DEF Y'
    assert mr.sub('abc Abc aBC') == 'X X X'
    # flag of the first pattern does not leak to the second one
    mr2 = MultiReplace([('def', 'Y'), (re.compile('abc', re.IGNORECASE), 'X')])
    assert mr2.sub('DEF def ABC') == 'DEF Y X'


def test_multireplace_empty_map():
    """MR-BV1"""
    assert MultiReplace({}).sub('abc') == 'abc'
    assert MultiReplace([]).sub('abc') == 'abc'
    assert MultiReplace({}).sub('') == ''


def test_multireplace_empty_text():
    """MR-BV2"""
    assert MultiReplace({'a': 'b'}).sub('') == ''
    assert MultiReplace({r'\d': 'N'}, regex=True).sub('') == ''


def test_multireplace_swap_single_pass():
    """MR-BV3"""
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('abba') == 'baab'
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('ab') == 'ba'
    assert MultiReplace([('a', 'b'), ('b', 'a')]).sub('aabb') == 'bbaa'


# --------------------------------------------------------------- parse_int_list

def test_parse_int_list_mixed():
    """PI-EP1"""
    assert parse_int_list('1,3,5-8,10-11,15') == [1, 3, 5, 6, 7, 8, 10, 11, 15]
    assert parse_int_list('1-3') == [1, 2, 3]
    assert parse_int_list('7') == [7]
    assert parse_int_list('2,4') == [2, 4]


def test_parse_int_list_sorted_output():
    """PI-EP2"""
    assert parse_int_list('5,1,3-4') == [1, 3, 4, 5]
    assert parse_int_list('10,2,6-7') == [2, 6, 7, 10]
    assert parse_int_list('9-10,1') == [1, 9, 10]


def test_parse_int_list_custom_delimiters():
    """PI-EP3"""
    assert parse_int_list('1;3~5', ';', '~') == [1, 3, 4, 5]
    assert parse_int_list('1;3~5', delim=';', range_delim='~') == [1, 3, 4, 5]
    assert parse_int_list('1:2..4', delim=':', range_delim='..') == [1, 2, 3, 4]
    assert parse_int_list('2 3', delim=' ') == [2, 3]


def test_parse_int_list_invalid():
    """PI-EP4"""
    with pytest.raises(ValueError):
        parse_int_list('a,b')
    with pytest.raises(ValueError):
        parse_int_list('1,x')
    with pytest.raises(ValueError):
        parse_int_list('1-a')
    with pytest.raises(ValueError):
        parse_int_list('abc')


def test_parse_int_list_empty_and_trailing_delim():
    """PI-BV1"""
    assert parse_int_list('') == []
    assert parse_int_list('1,2,') == [1, 2]
    assert parse_int_list('1,,2') == [1, 2]
    assert parse_int_list('3,') == [3]


def test_parse_int_list_same_endpoints():
    """PI-BV2"""
    assert parse_int_list('5-5') == [5]
    assert parse_int_list('1,5-5,9') == [1, 5, 9]


def test_parse_int_list_reversed_range():
    """PI-BV3"""
    assert parse_int_list('8-5') == [5, 6, 7, 8]
    assert parse_int_list('3-1,10') == [1, 2, 3, 10]


# ------------------------------------------------------ int_ranges_from_int_list

def test_int_ranges_mixed():
    """IR-EP1"""
    assert int_ranges_from_int_list('1,3,5-8,10-11,15') == (
        (1, 1), (3, 3), (5, 8), (10, 11), (15, 15))
    result = int_ranges_from_int_list('1,3,5-8')
    assert isinstance(result, tuple)
    assert all(isinstance(t, tuple) for t in result)
    assert result == ((1, 1), (3, 3), (5, 8))
    assert int_ranges_from_int_list('5,1') == ((1, 1), (5, 5))


def test_int_ranges_custom_delimiters():
    """IR-EP2"""
    assert int_ranges_from_int_list('1;3~5', ';', '~') == ((1, 1), (3, 5))
    assert int_ranges_from_int_list(
        '1;3~5;9', delim=';', range_delim='~') == ((1, 1), (3, 5), (9, 9))


def test_int_ranges_empty_and_single():
    """IR-BV1"""
    assert int_ranges_from_int_list('') == ()
    assert int_ranges_from_int_list('1') == ((1, 1),)
    assert int_ranges_from_int_list('7') == ((7, 7),)


def test_int_ranges_adjacent_ranges_merge():
    """IR-BV2"""
    assert int_ranges_from_int_list('1-2,3-4') == ((1, 4),)
    assert int_ranges_from_int_list('1-2,4-5') == ((1, 2), (4, 5))
    assert int_ranges_from_int_list('1,2,3') == ((1, 3),)


# --------------------------------------------------------------------- slugify

def test_slugify_punctuation_and_whitespace():
    """SL-EP1"""
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'
    assert slugify('hello world') == 'hello_world'
    assert slugify('a, b; c') == 'a_b_c'


def test_slugify_lower_false():
    """SL-EP2"""
    assert slugify('Hello World!', lower=False) == 'Hello_World'
    assert slugify('Hello World!') == 'hello_world'
    assert slugify('ABC def') == 'abc_def'


def test_slugify_ascii():
    """SL-EP3"""
    result = slugify("Kurt Gödel's pretty cool.", ascii=True)
    assert isinstance(result, bytes)
    assert result == b'kurt_goedel_s_pretty_cool'


def test_slugify_custom_delim():
    """SL-EP4"""
    assert slugify('a b c', delim='-') == 'a-b-c'
    assert slugify('First post! Hi!!!!~1    ', delim='.') == 'first.post.hi.1'
    assert slugify('Hello World', delim='+') == 'hello+world'


def test_slugify_empty():
    """SL-BV1"""
    assert slugify('') == ''
    assert slugify('', delim='-') == ''


def test_slugify_leading_trailing_punctuation():
    """SL-BV2"""
    assert slugify('...Hello, World...') == 'hello_world'
    assert slugify('!!hello world!!') == 'hello_world'
    assert slugify('  spaced out  ') == 'spaced_out'
    assert slugify('--a b--', delim='-') == 'a-b'


# -------------------------------------------------------------- iter_splitlines

def test_iter_splitlines_common_endings():
    """IS-EP1"""
    assert list(iter_splitlines('\nhi\nbye\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('\r\nhi\rbye\r\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('a\nb\rc\r\nd')) == ['a', 'b', 'c', 'd']
    assert list(iter_splitlines('a\r\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\rb')) == ['a', 'b']


def test_iter_splitlines_other_endings():
    """IS-EP2"""
    assert list(iter_splitlines('a\x0bb')) == ['a', 'b']
    assert list(iter_splitlines('a\x0cb')) == ['a', 'b']
    assert list(iter_splitlines('a\x85b')) == ['a', 'b']
    assert list(iter_splitlines('a\u2028b')) == ['a', 'b']
    assert list(iter_splitlines('a\u2029b')) == ['a', 'b']
    assert list(iter_splitlines('a\x0bb\x0cc\x85d\u2028e\u2029f')) == [
        'a', 'b', 'c', 'd', 'e', 'f']


def test_iter_splitlines_returns_iterator():
    """IS-EP3"""
    it = iter_splitlines('a\nb')
    assert not isinstance(it, (list, tuple, str))
    assert iter(it) is it
    assert hasattr(it, '__next__')
    assert next(it) == 'a'
    assert next(it) == 'b'
    with pytest.raises(StopIteration):
        next(it)


def test_iter_splitlines_empty():
    """IS-BV1"""
    assert list(iter_splitlines('')) == []


def test_iter_splitlines_trailing_ending():
    """IS-BV2"""
    assert list(iter_splitlines('a\nb\n')) == ['a', 'b', '']
    assert list(iter_splitlines('a\nb')) == ['a', 'b']
    assert list(iter_splitlines('a')) == ['a']
    assert list(iter_splitlines('a\n')) == ['a', '']
    assert list(iter_splitlines('a\r\n')) == ['a', '']
    assert list(iter_splitlines('\n')) == ['', '']


def test_iter_splitlines_consecutive_endings():
    """IS-BV3"""
    assert list(iter_splitlines('a\n\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\n\n\nb')) == ['a', '', '', 'b']
    assert list(iter_splitlines('a\r\rb')) == ['a', '', 'b']


# ------------------------------------------------------------------ unwrap_text

def test_unwrap_text_single_paragraph():
    """UW-EP1"""
    assert unwrap_text('one\ntwo\nthree') == 'one two three'
    assert unwrap_text('  one \n two  ') == 'one two'
    assert unwrap_text('single line') == 'single line'


def test_unwrap_text_multiple_paragraphs():
    """UW-EP2"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == 'Short lines wrapped small.\n\nAnother paragraph.'
    assert unwrap_text('a\nb\n\nc\nd', ending='|') == 'a b|c d'
    assert unwrap_text('a\n\nb\n\nc', ending=' // ') == 'a // b // c'


def test_unwrap_text_ending_none():
    """UW-EP3"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']
    assert unwrap_text('a\nb', ending=None) == ['a b']
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_empty():
    """UW-BV1"""
    assert unwrap_text('') == ''


def test_unwrap_text_last_paragraph_kept():
    """UW-BV2"""
    assert unwrap_text('a\nb\n\nc\nd') == 'a b\n\nc d'
    assert unwrap_text('a\nb\n\nc\nd\n') == 'a b\n\nc d'
    assert unwrap_text('one\ntwo\n') == 'one two'
    assert unwrap_text('one\ntwo') == 'one two'
    assert unwrap_text('p1\n\np2', ending=None) == ['p1', 'p2']
    assert unwrap_text('p1\n\np2\n', ending=None) == ['p1', 'p2']


# ------------------------------------------------------------------ bytes2human

def test_bytes2human_units():
    """BH-EP1"""
    assert bytes2human(128991) == '126K'
    assert bytes2human(100001221) == '95M'
    assert bytes2human(1) == '1B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1024 ** 2) == '1M'
    assert bytes2human(1024 ** 3) == '1G'
    assert bytes2human(1024 ** 4) == '1T'
    assert bytes2human(1024 ** 5) == '1P'
    assert bytes2human(1024 ** 6) == '1E'
    assert bytes2human(1024 ** 7) == '1Z'
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(5 * 1024 ** 3) == '5G'


def test_bytes2human_ndigits():
    """BH-EP2"""
    assert bytes2human(0, 2) == '0.00B'
    assert bytes2human(1536, 2) == '1.50K'
    assert bytes2human(128991, 2) == '125.97K'
    assert bytes2human(1536, 1) == '1.5K'
    assert bytes2human(1024, 3) == '1.000K'
    assert bytes2human(100, 2) == '100.00B'


def test_bytes2human_negative():
    """BH-EP3"""
    assert bytes2human(-1536, 1) == '-1.5K'
    assert bytes2human(-2048) == '-2K'
    assert bytes2human(-1024) == '-1K'
    assert bytes2human(-100) == '-100B'
    assert bytes2human(-(1024 ** 2)) == '-1M'
    assert bytes2human(-(1024 ** 2 - 1)) == '-1M'


def test_bytes2human_non_finite():
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(float('inf'))
    with pytest.raises(ValueError):
        bytes2human(float('-inf'))
    with pytest.raises(ValueError):
        bytes2human(float('nan'))
    with pytest.raises(ValueError):
        bytes2human(float('inf'), 2)


def test_bytes2human_k_boundary():
    """BH-BV1"""
    assert bytes2human(0) == '0B'
    assert bytes2human(1023) == '1023B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1025) == '1K'
    assert bytes2human(1023, 2) == '1023.00B'
    assert bytes2human(1025, 2) == '1.00K'


def test_bytes2human_rounds_up_to_next_unit():
    """BH-BV2"""
    assert bytes2human(1024 ** 2 - 1) == '1M'
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    assert bytes2human(1024 ** 3 - 1) == '1G'
    assert bytes2human(1024 ** 4 - 1) == '1T'
    assert bytes2human(1024 ** 2) == '1M'
    assert bytes2human(1024 ** 2 + 1) == '1M'


def test_bytes2human_largest_unit():
    """BH-BV3"""
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(1024 ** 9) == '1024Y'
    assert bytes2human(1024 ** 8 - 1) == '1Y'
    assert bytes2human(2 * 1024 ** 8) == '2Y'
    assert bytes2human(1024 ** 9, 1) == '1024.0Y'
```
