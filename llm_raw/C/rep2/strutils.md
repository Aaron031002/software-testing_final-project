```python
import re
import subprocess
from collections.abc import Iterator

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
    assert singularize('monkeys') == 'monkey'


def test_singularize_consonant_ies():
    """SG-EP2"""
    assert singularize('activities') == 'activity'
    assert singularize('Activities') == 'Activity'
    assert singularize('stories') == 'story'


def test_singularize_sses():
    """SG-EP3"""
    assert singularize('glasses') == 'glass'
    assert singularize('Glasses') == 'Glass'
    assert singularize('bosses') == 'boss'


def test_singularize_irregular():
    """SG-EP4"""
    assert singularize('feet') == 'foot'
    assert singularize('FEET') == 'FOOT'


def test_singularize_already_singular():
    """SG-EP5"""
    assert singularize('glass') == 'glass'
    assert singularize('foot') == 'foot'
    assert singularize('Glass') == 'Glass'
    assert singularize('cat') == 'cat'


def test_singularize_case_patterns():
    """SG-EP6"""
    assert singularize('cats') == 'cat'
    assert singularize('CATS') == 'CAT'
    assert singularize('Cats') == 'Cat'
    assert singularize('CHANCES') == 'CHANCE'
    assert singularize('Chances') == 'Chance'


def test_singularize_empty_and_blank():
    """SG-BV1"""
    assert singularize('') == ''
    assert singularize('   ') == '   '


def test_singularize_vowel_ys():
    """SG-BV2"""
    assert singularize('monkeys') == 'monkey'
    assert singularize('days') == 'day'
    assert singularize('boys') == 'boy'


# ------------------------------------------------------------------ pluralize

def test_pluralize_regular():
    """PL-EP1"""
    assert pluralize('friend') == 'friends'
    assert pluralize('cat') == 'cats'
    assert pluralize('book') == 'books'


def test_pluralize_consonant_y():
    """PL-EP2"""
    assert pluralize('enemy') == 'enemies'
    assert pluralize('story') == 'stories'
    assert pluralize('city') == 'cities'


def test_pluralize_sibilant_endings():
    """PL-EP3"""
    assert pluralize('bus') == 'buses'
    assert pluralize('box') == 'boxes'
    assert pluralize('buzz') == 'buzzes'
    assert pluralize('church') == 'churches'
    assert pluralize('dish') == 'dishes'


def test_pluralize_irregular_and_invariant():
    """PL-EP4"""
    assert pluralize('foot') == 'feet'
    assert pluralize('sheep') == 'sheep'
    assert pluralize('Sheep') == 'Sheep'


def test_pluralize_case_patterns():
    """PL-EP5"""
    assert pluralize('dog') == 'dogs'
    assert pluralize('Dog') == 'Dogs'
    assert pluralize('DOG') == 'DOGS'
    assert pluralize('Enemy') == 'Enemies'
    assert pluralize('ENEMY') == 'ENEMIES'
    assert pluralize('FOOT') == 'FEET'


def test_pluralize_empty():
    """PL-BV1"""
    assert pluralize('') == ''


def test_pluralize_vowel_y():
    """PL-BV2"""
    assert pluralize('day') == 'days'
    assert pluralize('boy') == 'boys'
    assert pluralize('key') == 'keys'


# ------------------------------------------------------------------- args2cmd

def test_args2cmd_plain_arguments():
    """AC-EP1"""
    assert args2cmd(['a', 'b', 'c']) == 'a b c'
    assert args2cmd(['a', 'b', 'c'], sep='|') == 'a|b|c'
    assert args2cmd(['a', 'b'], sep=', ') == 'a, b'
    assert args2cmd(['abc']) == 'abc'
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == 'aa [bb] cc\'cc dd\\"dd'


def test_args2cmd_whitespace_is_quoted():
    """AC-EP2"""
    assert args2cmd(['a b']) == '"a b"'
    assert args2cmd(['a\tb']) == '"a\tb"'
    assert args2cmd(['x', 'a b', 'y']) == 'x "a b" y'
    for args in (['a b'], ['a\tb'], ['x', 'a b', 'y c']):
        assert args2cmd(args) == subprocess.list2cmdline(args)


def test_args2cmd_double_quote_escaped():
    """AC-EP3"""
    assert args2cmd(['dd"dd']) == 'dd\\"dd'
    assert args2cmd(['"']) == '\\"'
    assert args2cmd(['a b"c']) == '"a b\\"c"'
    for args in (['dd"dd'], ['"'], ['a b"c'], ['"a"', 'b']):
        assert args2cmd(args) == subprocess.list2cmdline(args)


def test_args2cmd_backslash_not_before_quote():
    """AC-EP4"""
    assert args2cmd(['a\\b']) == 'a\\b'
    assert args2cmd(['a\\\\b']) == 'a\\\\b'
    assert args2cmd(['a\\']) == 'a\\'
    assert args2cmd(['C:\\dir\\file']) == 'C:\\dir\\file'
    for args in (['a\\b'], ['a\\'], ['C:\\dir\\file']):
        assert args2cmd(args) == subprocess.list2cmdline(args)


def test_args2cmd_empty_list_and_empty_string():
    """AC-BV1"""
    assert args2cmd([]) == ''
    assert args2cmd(['']) == '""'
    assert args2cmd(['a', '']) == 'a ""'
    assert args2cmd(['', 'a']) == '"" a'


def test_args2cmd_backslashes_before_quote():
    """AC-BV2"""
    bs = '\\'
    # one backslash before a quote: doubled, then the escaping backslash
    assert args2cmd(['a' + bs + '"b']) == 'a' + bs * 3 + '"b'
    # two backslashes before a quote: doubled, then the escaping backslash
    assert args2cmd(['a' + bs * 2 + '"b']) == 'a' + bs * 5 + '"b'
    for n in (1, 2, 3):
        args = ['a' + bs * n + '"b']
        assert args2cmd(args) == subprocess.list2cmdline(args)


def test_args2cmd_trailing_backslash_when_quoted():
    """AC-BV3"""
    bs = '\\'
    assert args2cmd(['a b' + bs]) == '"a b' + bs * 2 + '"'
    assert args2cmd(['a b' + bs * 2]) == '"a b' + bs * 4 + '"'
    for n in (1, 2, 3):
        args = ['a b' + bs * n]
        assert args2cmd(args) == subprocess.list2cmdline(args)


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_short_text_unchanged():
    """EL-EP1"""
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'
    assert ellipsize('short') == 'short'
    assert ellipsize('') == ''


def test_ellipsize_cuts_at_space():
    """EL-EP2"""
    text = 'Beautiful is better than ugly. Explicit is better.'
    assert ellipsize(text, 31) == 'Beautiful is better than ugly…'
    assert ellipsize('one two three four', 10) == 'one two…'
    assert ellipsize('hello world foo', 10, ellipsis='...') == 'hello...'


def test_ellipsize_strips_trailing_punctuation():
    """EL-EP3"""
    assert ellipsize('hello, world foo', 10) == 'hello…'
    assert ellipsize('Hello world. Next sentence here', 14) == 'Hello world…'
    assert ellipsize('Beautiful is better than ugly. Explicit is better.',
                     31) == 'Beautiful is better than ugly…'


def test_ellipsize_hard_cut_single_long_word():
    """EL-EP4"""
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'
    assert ellipsize('abcdefghijk', 10) == 'abcdefghi…'


def test_ellipsize_keeps_decimal_numbers_whole():
    """EL-EP5"""
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%…'


def test_ellipsize_invalid_max_len():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('hello world', 1)
    with pytest.raises(ValueError):
        ellipsize('hello world', 0)
    with pytest.raises(ValueError):
        ellipsize('hello world', -5)
    with pytest.raises(ValueError):
        ellipsize('hello world', 3, ellipsis='...')
    with pytest.raises(ValueError):
        ellipsize('hi', 1)


def test_ellipsize_length_boundary():
    """EL-BV1"""
    assert ellipsize('abcdefghij', 10) == 'abcdefghij'
    assert ellipsize('abcdefghijk', 10) == 'abcdefghi…'
    assert ellipsize('abcd efgh', 9) == 'abcd efgh'
    assert ellipsize('abcd efghi', 9) == 'abcd…'


def test_ellipsize_min_max_len():
    """EL-BV2"""
    r = ellipsize('abcdef', 2)
    assert r == 'a…'
    assert len(r) <= 2
    r = ellipsize('a bcdef', 2)
    assert r == 'a…'
    r = ellipsize('abcdef', 4, ellipsis='...')
    assert r == 'a...'
    assert len(r) <= 4


def test_ellipsize_space_at_limit_position():
    """EL-BV3"""
    assert ellipsize('hello world foo', 6) == 'hello…'
    # the space sits exactly at index max_len - len(ellipsis)
    assert ellipsize('ab cd efg', 6) == 'ab cd…'


def test_ellipsize_never_exceeds_max_len():
    """EL-BV4"""
    text = 'The quick brown fox jumps over the lazy dog. Again, and again; more!'
    for max_len in range(2, len(text) + 3):
        result = ellipsize(text, max_len)
        assert len(result) <= max_len
        if max_len >= len(text):
            assert result == text
    for max_len in range(4, len(text) + 3):
        assert len(ellipsize(text, max_len, ellipsis='...')) <= max_len
    long_word = 'x' * 50
    for max_len in range(2, 52):
        assert len(ellipsize(long_word, max_len)) <= max_len


# ------------------------------------------------------------- format_int_list

def test_format_int_list_non_contiguous():
    """FI-EP1"""
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([2, 10, 20]) == '2,10,20'


def test_format_int_list_contiguous():
    """FI-EP2"""
    assert format_int_list([1, 2, 3, 4]) == '1-4'
    assert format_int_list([1, 3, 5, 6, 7, 8, 10, 11, 15]) == '1,3,5-8,10-11,15'


def test_format_int_list_unsorted_and_duplicates():
    """FI-EP3"""
    assert format_int_list([5, 3, 3, 1, 2]) == '1-3,5'
    assert format_int_list([3, 1, 2]) == '1-3'
    assert format_int_list([9, 1, 9, 1]) == '1,9'


def test_format_int_list_custom_delimiters():
    """FI-EP4"""
    assert format_int_list([1, 2, 3, 5], delim=';', range_delim=':') == '1:3;5'
    assert format_int_list([1, 2, 3, 5, 7], delim_space=True) == '1-3, 5, 7'
    assert format_int_list([1, 2, 3, 5], delim=';', range_delim=':',
                           delim_space=True) == '1:3; 5'
    assert format_int_list([1, 3], delim_space=False) == '1,3'


def test_format_int_list_empty_and_single():
    """FI-BV1"""
    assert format_int_list([]) == ''
    assert format_int_list([7]) == '7'
    assert format_int_list([0]) == '0'


def test_format_int_list_shortest_range():
    """FI-BV2"""
    assert format_int_list([1, 2]) == '1-2'
    assert format_int_list([1, 3]) == '1,3'
    assert format_int_list([1, 2, 4]) == '1-2,4'


def test_format_int_list_last_item():
    """FI-BV3"""
    assert format_int_list([1, 2, 3, 7]) == '1-3,7'
    assert format_int_list([1, 5, 6]) == '1,5-6'
    assert format_int_list([1, 3, 4, 5]) == '1,3-5'
    assert format_int_list([1, 3, 5]) == '1,3,5'


def test_format_int_list_repeated_values():
    """FI-BV4"""
    assert format_int_list([1, 1, 2]) == '1-2'
    assert format_int_list([1, 2, 2, 3]) == '1-3'
    assert format_int_list([1, 2, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 3]) == '1,3'
    assert format_int_list([1, 1]) == '1'
    assert format_int_list([1, 2, 3, 3]) == '1-3'


# --------------------------------------------------------- complement_int_list

def test_complement_int_list_default():
    """CI-EP1"""
    assert complement_int_list('1,3,5-8,10-11,15') == '0,2,4,9,12-14'
    assert complement_int_list('1,3,5-8,10-11,15', range_start=0) == '0,2,4,9,12-14'
    assert complement_int_list('0,2') == '1'


def test_complement_int_list_range_start():
    """CI-EP2"""
    assert complement_int_list('1,3,5-8,10-11,15', range_start=1) == '2,4,9,12-14'
    assert complement_int_list('1,3,5-8,10-11,15', range_start=2) == '2,4,9,12-14'
    assert complement_int_list('1,3,5-8,10-11,15', range_start=3) == '4,9,12-14'


def test_complement_int_list_range_end():
    """CI-EP3"""
    assert complement_int_list('1,3,5-8,10-11,15', range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list('1,3,5-8,10-11,15', range_end=20) == '0,2,4,9,12-14,16-19'
    assert complement_int_list('1,3,5-8,10-11,15', range_end=14) == '0,2,4,9,12-13'


def test_complement_int_list_custom_delimiters():
    """CI-EP4"""
    assert complement_int_list('1;3;5:8;10:11;15', delim=';',
                               range_delim=':') == '0;2;4;9;12:14'
    assert complement_int_list('1;3;5:8', range_end=12, delim=';',
                               range_delim=':') == '0;2;4;9:11'


def test_complement_int_list_empty_string():
    """CI-BV1"""
    assert complement_int_list('') == ''


def test_complement_int_list_range_end_around_max():
    """CI-BV2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=16) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=13) == '0,2,4,9,12'


def test_complement_int_list_start_end_relation():
    """CI-BV3"""
    assert complement_int_list('1,3,5-8', range_start=1, range_end=1) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=3) == '2'
    assert complement_int_list('1,3,5-8', range_start=20, range_end=10) == ''


def test_complement_int_list_nonpositive_end():
    """CI-BV4"""
    assert complement_int_list('1,3,5-8,10-11,15', range_end=0) == ''
    assert complement_int_list('1,3,5-8,10-11,15', range_end=-1) == ''
    assert complement_int_list('1,3,5-8', range_start=-10, range_end=-5) == ''


# --------------------------------------------------------------- MultiReplace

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


def test_multireplace_literal_strings_by_default():
    """MR-EP3"""
    assert MultiReplace({'a.c': 'X'}).sub('abc a.c') == 'abc X'
    assert MultiReplace({'(x)': 'Y'}).sub('x (x)') == 'x Y'
    assert MultiReplace({'a+': 'Z'}).sub('aaa a+') == 'aaa Z'


def test_multireplace_regex_true():
    """MR-EP4"""
    assert MultiReplace({r'\d+': 'N'}, regex=True).sub('a12b3') == 'aNbN'
    assert MultiReplace({'a.c': 'X'}, regex=True).sub('abc a.c') == 'X X'


def test_multireplace_compiled_pattern_flags_scoped():
    """MR-EP5"""
    mr = MultiReplace([(re.compile('abc', re.IGNORECASE), 'X'), ('def', 'Y')])
    assert mr.sub('ABC abc DEF def') == 'X X DEF Y'
    mr2 = MultiReplace([('def', 'Y'), (re.compile('abc', re.IGNORECASE), 'X')])
    assert mr2.sub('Abc DEF def') == 'X DEF Y'


def test_multireplace_empty_map():
    """MR-BV1"""
    assert MultiReplace({}).sub('text stays') == 'text stays'
    assert MultiReplace([]).sub('text stays') == 'text stays'


def test_multireplace_empty_text():
    """MR-BV2"""
    assert MultiReplace({'a': 'b'}).sub('') == ''


def test_multireplace_swap_is_single_pass():
    """MR-BV3"""
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('aabb') == 'bbaa'
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('ab') == 'ba'


# -------------------------------------------------------------- parse_int_list

def test_parse_int_list_mixed():
    """PI-EP1"""
    assert parse_int_list('1,3,5-8,10-11,15') == [1, 3, 5, 6, 7, 8, 10, 11, 15]
    assert parse_int_list('4') == [4]
    assert parse_int_list('2-4') == [2, 3, 4]


def test_parse_int_list_sorted_output():
    """PI-EP2"""
    assert parse_int_list('5,1,3') == [1, 3, 5]
    assert parse_int_list('10-12,1') == [1, 10, 11, 12]


def test_parse_int_list_custom_delimiters():
    """PI-EP3"""
    assert parse_int_list('1;3;5:8', delim=';', range_delim=':') == [1, 3, 5, 6, 7, 8]
    assert parse_int_list('1 3 5~7', delim=' ', range_delim='~') == [1, 3, 5, 6, 7]


def test_parse_int_list_non_numeric():
    """PI-EP4"""
    with pytest.raises(ValueError):
        parse_int_list('a')
    with pytest.raises(ValueError):
        parse_int_list('1,x')
    with pytest.raises(ValueError):
        parse_int_list('1-b')


def test_parse_int_list_empty_and_trailing_delim():
    """PI-BV1"""
    assert parse_int_list('') == []
    assert parse_int_list('1,2,') == [1, 2]
    assert parse_int_list('1,,2') == [1, 2]


def test_parse_int_list_single_value_range():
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
    result = int_ranges_from_int_list('1,3,5-8,10-11,15')
    assert result == ((1, 1), (3, 3), (5, 8), (10, 11), (15, 15))
    assert isinstance(result, tuple)
    assert all(isinstance(t, tuple) for t in result)


def test_int_ranges_custom_delimiters():
    """IR-EP2"""
    result = int_ranges_from_int_list('1;3;5:8;10:11;15', delim=';', range_delim=':')
    assert result == ((1, 1), (3, 3), (5, 8), (10, 11), (15, 15))


def test_int_ranges_empty_and_single():
    """IR-BV1"""
    assert int_ranges_from_int_list('') == ()
    assert int_ranges_from_int_list('1') == ((1, 1),)


def test_int_ranges_adjacent_ranges_merge():
    """IR-BV2"""
    assert int_ranges_from_int_list('1-2,3-4') == ((1, 4),)
    assert int_ranges_from_int_list('1-2,4-5') == ((1, 2), (4, 5))


# -------------------------------------------------------------------- slugify

def test_slugify_punctuation_and_whitespace():
    """SL-EP1"""
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'
    assert slugify('a b  c') == 'a_b_c'
    assert slugify('hello,world') == 'hello_world'


def test_slugify_lower_false_keeps_case():
    """SL-EP2"""
    assert slugify('First Post!', lower=False) == 'First_Post'
    assert slugify('First Post!') == 'first_post'


def test_slugify_ascii_returns_bytes():
    """SL-EP3"""
    result = slugify("Kurt Gödel's pretty cool.", ascii=True)
    assert isinstance(result, bytes)
    assert result == b'kurt_goedel_s_pretty_cool'
    assert slugify('Hello World', ascii=True) == b'hello_world'


def test_slugify_custom_delim():
    """SL-EP4"""
    assert slugify('a b c', delim='-') == 'a-b-c'
    assert slugify('First post! Hi', delim='.') == 'first.post.hi'


def test_slugify_empty_string():
    """SL-BV1"""
    assert slugify('') == ''


def test_slugify_surrounding_punctuation():
    """SL-BV2"""
    assert slugify('!!hello world!!') == 'hello_world'
    assert slugify('  hello  ') == 'hello'
    assert slugify('...a-b...', delim='-') == 'a-b'


# ------------------------------------------------------------- iter_splitlines

def test_iter_splitlines_basic_line_endings():
    """IS-EP1"""
    assert list(iter_splitlines('\nhi\nbye\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('\r\nhi\rbye\r\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('a\rb')) == ['a', 'b']
    assert list(iter_splitlines('a\r\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\nb')) == ['a', 'b']


@pytest.mark.parametrize('ending', ['\x0b', '\f', '\x85', '\u2028', '\u2029'])
def test_iter_splitlines_other_line_endings(ending):
    """IS-EP2"""
    assert list(iter_splitlines('a' + ending + 'b')) == ['a', 'b']
    assert list(iter_splitlines('a' + ending)) == ['a', '']


def test_iter_splitlines_returns_iterator():
    """IS-EP3"""
    result = iter_splitlines('a\nb')
    assert not isinstance(result, (list, tuple))
    assert isinstance(result, Iterator)
    assert iter(result) is result
    assert next(result) == 'a'
    assert next(result) == 'b'
    with pytest.raises(StopIteration):
        next(result)


def test_iter_splitlines_empty_string():
    """IS-BV1"""
    assert list(iter_splitlines('')) == []


def test_iter_splitlines_trailing_line_ending():
    """IS-BV2"""
    assert list(iter_splitlines('a\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\nb\n')) == ['a', 'b', '']
    assert list(iter_splitlines('hi')) == ['hi']
    assert list(iter_splitlines('hi\n')) == ['hi', '']
    assert list(iter_splitlines('hi\r\n')) == ['hi', '']


def test_iter_splitlines_consecutive_line_endings():
    """IS-BV3"""
    assert list(iter_splitlines('a\n\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\n\n\nb')) == ['a', '', '', 'b']


# ---------------------------------------------------------------- unwrap_text

def test_unwrap_text_single_paragraph():
    """UW-EP1"""
    assert unwrap_text('a\nb\nc') == 'a b c'
    assert unwrap_text('Short \n lines  \nwrapped') == 'Short lines wrapped'


def test_unwrap_text_multiple_paragraphs_ending():
    """UW-EP2"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == 'Short lines wrapped small.\n\nAnother paragraph.'
    assert unwrap_text('a\nb\n\nc\nd', ending='|') == 'a b|c d'
    assert unwrap_text('a\n\nb\n\nc', ending='') == 'abc'


def test_unwrap_text_ending_none_returns_list():
    """UW-EP3"""
    assert unwrap_text('a\nb\n\nc\nd', ending=None) == ['a b', 'c d']
    assert unwrap_text('one', ending=None) == ['one']
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_empty_string():
    """UW-BV1"""
    assert unwrap_text('') == ''


def test_unwrap_text_last_paragraph_trailing_newline():
    """UW-BV2"""
    assert unwrap_text('a\n\nb') == 'a\n\nb'
    assert unwrap_text('a\n\nb\n') == 'a\n\nb'
    assert unwrap_text('a\nb') == 'a b'
    assert unwrap_text('a\nb\n') == 'a b'


# ----------------------------------------------------------------- bytes2human

def test_bytes2human_units():
    """BH-EP1"""
    assert bytes2human(128991) == '126K'
    assert bytes2human(100001221) == '95M'
    assert bytes2human(500) == '500B'
    assert bytes2human(2048) == '2K'
    assert bytes2human(1024 ** 2) == '1M'
    assert bytes2human(1024 ** 3) == '1G'
    assert bytes2human(1024 ** 4) == '1T'
    assert bytes2human(1024 ** 5) == '1P'
    assert bytes2human(1024 ** 6) == '1E'
    assert bytes2human(1024 ** 7) == '1Z'
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(3 * 1024 ** 3) == '3G'


def test_bytes2human_ndigits():
    """BH-EP2"""
    assert bytes2human(0, 2) == '0.00B'
    assert bytes2human(1536, 2) == '1.50K'
    assert bytes2human(128991, 2) == '125.97K'
    assert bytes2human(1024, 1) == '1.0K'
    assert bytes2human(1536, 1) == '1.5K'


def test_bytes2human_negative():
    """BH-EP3"""
    assert bytes2human(-2048) == '-2K'
    assert bytes2human(-1023) == '-1023B'
    assert bytes2human(-1024) == '-1K'
    assert bytes2human(-128991) == '-126K'
    assert bytes2human(-(1024 ** 2)) == '-1M'


@pytest.mark.parametrize('bad', [float('inf'), float('-inf'), float('nan')])
def test_bytes2human_non_finite(bad):
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(bad)


def test_bytes2human_unit_boundaries():
    """BH-BV1"""
    assert bytes2human(0) == '0B'
    assert bytes2human(1023) == '1023B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1025) == '1K'


def test_bytes2human_rounds_up_to_next_unit():
    """BH-BV2"""
    assert bytes2human(1024 ** 2 - 1) == '1M'
    assert bytes2human(1024 ** 3 - 1) == '1G'
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    assert bytes2human(1048000, 2) == '1023.44K'


def test_bytes2human_largest_unit():
    """BH-BV3"""
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(1024 ** 9) == '1024Y'
    assert bytes2human(2 * 1024 ** 8) == '2Y'
```
