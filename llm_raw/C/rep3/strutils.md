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

@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('dogs', 'dog'),
    ('cars', 'car'),
    ('trees', 'tree'),
])
def test_singularize_regular_s(word, expected):
    """SG-EP1"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('activities', 'activity'),
    ('cities', 'city'),
    ('babies', 'baby'),
    ('Activities', 'Activity'),
])
def test_singularize_consonant_ies(word, expected):
    """SG-EP2"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('glasses', 'glass'),
    ('classes', 'class'),
    ('kisses', 'kiss'),
    ('bosses', 'boss'),
    ('Glasses', 'Glass'),
])
def test_singularize_sses(word, expected):
    """SG-EP3"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('feet', 'foot'),
    ('Feet', 'Foot'),
    ('FEET', 'FOOT'),
])
def test_singularize_irregular(word, expected):
    """SG-EP4"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word', [
    'glass', 'Glass', 'GLASS', 'class', 'kiss', 'boss', 'foot', 'dog',
])
def test_singularize_already_singular(word):
    """SG-EP5"""
    assert singularize(word) == word


def test_singularize_idempotent_on_double_s():
    """SG-EP5"""
    once = singularize('Glasses')
    assert once == 'Glass'
    assert singularize(once) == 'Glass'


@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('CHANCES', 'CHANCE'),
    ('Chances', 'Chance'),
    ('activities', 'activity'),
    ('ACTIVITIES', 'ACTIVITY'),
    ('Activities', 'Activity'),
    ('glasses', 'glass'),
    ('GLASSES', 'GLASS'),
    ('Glasses', 'Glass'),
])
def test_singularize_case_pattern(word, expected):
    """SG-EP6"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word', ['', ' ', '   ', '\t'])
def test_singularize_empty_and_blank(word):
    """SG-BV1"""
    assert singularize(word) == word


@pytest.mark.parametrize('word, expected', [
    ('monkeys', 'monkey'),
    ('days', 'day'),
    ('boys', 'boy'),
    ('keys', 'key'),
    ('cookies', 'cookie'),
])
def test_singularize_vowel_before_ys_or_ies(word, expected):
    """SG-BV2"""
    assert singularize(word) == expected


# ------------------------------------------------------------------ pluralize

@pytest.mark.parametrize('word, expected', [
    ('friend', 'friends'),
    ('cat', 'cats'),
    ('tree', 'trees'),
    ('car', 'cars'),
])
def test_pluralize_regular(word, expected):
    """PL-EP1"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('enemy', 'enemies'),
    ('city', 'cities'),
    ('baby', 'babies'),
    ('activity', 'activities'),
])
def test_pluralize_consonant_y(word, expected):
    """PL-EP2"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('bus', 'buses'),
    ('glass', 'glasses'),
    ('box', 'boxes'),
    ('buzz', 'buzzes'),
    ('church', 'churches'),
    ('dish', 'dishes'),
])
def test_pluralize_sibilant_endings(word, expected):
    """PL-EP3"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('foot', 'feet'),
    ('Sheep', 'Sheep'),
    ('sheep', 'sheep'),
])
def test_pluralize_irregular_and_invariant(word, expected):
    """PL-EP4"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('dog', 'dogs'),
    ('Dog', 'Dogs'),
    ('DOG', 'DOGS'),
    ('enemy', 'enemies'),
    ('Enemy', 'Enemies'),
    ('ENEMY', 'ENEMIES'),
    ('foot', 'feet'),
    ('Foot', 'Feet'),
    ('FOOT', 'FEET'),
    ('Box', 'Boxes'),
    ('BOX', 'BOXES'),
])
def test_pluralize_case_pattern(word, expected):
    """PL-EP5"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word', ['', ' ', '   '])
def test_pluralize_empty_and_blank(word):
    """PL-BV1"""
    assert pluralize(word) == word


@pytest.mark.parametrize('word, expected', [
    ('day', 'days'),
    ('boy', 'boys'),
    ('key', 'keys'),
    ('toy', 'toys'),
])
def test_pluralize_vowel_before_y(word, expected):
    """PL-BV2"""
    assert pluralize(word) == expected


# ------------------------------------------------------------------- args2cmd

def test_args2cmd_plain_args_joined_by_sep():
    """AC-EP1"""
    assert args2cmd(['a', 'b', 'c']) == 'a b c'
    assert args2cmd(['a', 'b', 'c'], sep=',') == 'a,b,c'
    assert args2cmd(['a', 'b'], sep='--') == 'a--b'
    assert args2cmd(['solo']) == 'solo'
    assert args2cmd(['solo'], sep=',') == 'solo'


def test_args2cmd_docstring_example():
    """AC-EP1 AC-EP3"""
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == 'aa [bb] cc\'cc dd\\"dd'


@pytest.mark.parametrize('args, expected', [
    (['a b'], '"a b"'),
    (['a\tb'], '"a\tb"'),
    (['x', 'a b', 'y'], 'x "a b" y'),
    ([' lead'], '" lead"'),
    (['trail '], '"trail "'),
])
def test_args2cmd_whitespace_gets_quoted(args, expected):
    """AC-EP2"""
    assert args2cmd(args) == expected


@pytest.mark.parametrize('args, expected', [
    (['a"b'], 'a\\"b'),
    (['"'], '\\"'),
    (['"a"'], '\\"a\\"'),
    (['x', 'a"b'], 'x a\\"b'),
])
def test_args2cmd_double_quote_escaped(args, expected):
    """AC-EP3"""
    assert args2cmd(args) == expected


@pytest.mark.parametrize('args, expected', [
    (['a\\b'], 'a\\b'),
    (['a\\\\b'], 'a\\\\b'),
    (['\\a'], '\\a'),
    (['ab\\'], 'ab\\'),
    (["cc'cc", '[bb]'], "cc'cc [bb]"),
])
def test_args2cmd_backslash_not_before_quote_unchanged(args, expected):
    """AC-EP4"""
    assert args2cmd(args) == expected


def test_args2cmd_empty_list_and_empty_string_arg():
    """AC-BV1"""
    assert args2cmd([]) == ''
    assert args2cmd(['']) == '""'
    assert args2cmd(['a', '']) == 'a ""'
    assert args2cmd(['', 'a']) == '"" a'
    assert args2cmd(['', '']) == '"" ""'


def test_args2cmd_backslashes_before_quote_doubled():
    """AC-BV2"""
    # one backslash before the quote -> 2 (doubled) + 1 (escape) + quote
    assert args2cmd(['a' + '\\' * 1 + '"' + 'b']) == 'a' + '\\' * 3 + '"' + 'b'
    # two backslashes before the quote -> 4 (doubled) + 1 (escape) + quote
    assert args2cmd(['a' + '\\' * 2 + '"' + 'b']) == 'a' + '\\' * 5 + '"' + 'b'
    # three backslashes
    assert args2cmd(['a' + '\\' * 3 + '"']) == 'a' + '\\' * 7 + '"'
    # zero backslashes
    assert args2cmd(['a"']) == 'a' + '\\' + '"'


def test_args2cmd_trailing_backslash_doubled_when_quoted():
    """AC-BV3"""
    assert args2cmd(['a b\\']) == '"a b' + '\\' * 2 + '"'
    assert args2cmd(['a b\\\\']) == '"a b' + '\\' * 4 + '"'
    assert args2cmd(['a b\\', 'c']) == '"a b' + '\\' * 2 + '" c'
    # not quoted: trailing backslash stays single
    assert args2cmd(['ab\\']) == 'ab\\'


@pytest.mark.parametrize('args', [
    [],
    [''],
    ['a'],
    ['a', 'b c', 'd"e'],
    ['a b\\'],
    ['a b\\\\'],
    ['a\\"b'],
    ['a\\\\"b'],
    ['tab\there', '"quoted"', ''],
    ['C:\\Program Files\\x\\', 'y'],
    ['a\\b', 'c\\\\'],
])
def test_args2cmd_matches_subprocess_list2cmdline(args):
    """AC-EP1 AC-EP2 AC-EP3 AC-EP4 AC-BV1 AC-BV2 AC-BV3"""
    assert args2cmd(args) == subprocess.list2cmdline(args)


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_short_text_unchanged():
    """EL-EP1"""
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'
    assert ellipsize('short') == 'short'
    assert ellipsize('') == ''


def test_ellipsize_cuts_at_last_space():
    """EL-EP2"""
    assert ellipsize('The quick brown fox jumps', 15) == 'The quick…'
    assert ellipsize('hello world foo', 10, ellipsis='...') == 'hello...'
    assert ellipsize('one two three four five', 14) == 'one two three…'


def test_ellipsize_strips_trailing_punctuation_at_cut():
    """EL-EP3"""
    assert ellipsize('Beautiful is better than ugly. Explicit is better.',
                     31) == 'Beautiful is better than ugly…'
    assert ellipsize('one two, three four', 10) == 'one two…'
    assert ellipsize('say what?! more words here', 12) == 'say what…'
    assert ellipsize('ab  cdefgh', 5) == 'ab…'
    assert ellipsize('alpha; beta gamma delta', 9) == 'alpha…'
    assert ellipsize('alpha: beta gamma delta', 9) == 'alpha…'


def test_ellipsize_single_long_word_hard_cut():
    """EL-EP4"""
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'
    assert ellipsize('abcdefghij', 5) == 'abcd…'


def test_ellipsize_default_max_len_is_160():
    """EL-EP4 EL-BV1"""
    assert ellipsize('a' * 160) == 'a' * 160
    assert ellipsize('a' * 161) == 'a' * 159 + '…'


def test_ellipsize_keeps_decimal_numbers_whole():
    """EL-EP5"""
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%…'
    assert ellipsize('v 3.14 then more text', 8) == 'v 3.14…'
    assert ellipsize('pi is 3.14159 roughly', 14) == 'pi is 3.14159…'


@pytest.mark.parametrize('max_len', [1, 0, -1, -10])
def test_ellipsize_invalid_max_len_raises(max_len):
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('some text that is long', max_len)


def test_ellipsize_invalid_max_len_raises_even_for_short_text():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('a', 1)
    with pytest.raises(ValueError):
        ellipsize('', 1)


def test_ellipsize_invalid_max_len_with_custom_ellipsis():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('hello world', 3, ellipsis='...')
    with pytest.raises(ValueError):
        ellipsize('hello world', 2, ellipsis='...')
    assert ellipsize('hello world', 4, ellipsis='...') == 'h...'


def test_ellipsize_length_boundary():
    """EL-BV1"""
    text = 'abcde fghi'
    assert len(text) == 10
    assert ellipsize(text, 10) == text
    assert ellipsize(text, 11) == text
    assert ellipsize(text, 9) == 'abcde…'
    assert ellipsize('abcdefghij', 10) == 'abcdefghij'
    assert ellipsize('abcdefghijk', 10) == 'abcdefghi…'


def test_ellipsize_min_max_len_is_ellipsis_len_plus_one():
    """EL-BV2"""
    r = ellipsize('abc def', 2)
    assert r == 'a…'
    assert len(r) == 2
    r = ellipsize('a bcd', 2)
    assert r == 'a…'
    assert len(r) == 2
    r = ellipsize('abcdef', 4, ellipsis='...')
    assert r == 'a...'
    assert len(r) == 4


def test_ellipsize_space_exactly_at_limit_keeps_previous_word():
    """EL-BV3"""
    # limit = 8 - 1 = 7, and index 7 is a space: 'ab cdef' fits fully
    assert ellipsize('ab cdef ghij', 8) == 'ab cdef…'
    assert ellipsize('abcdefg hij', 8) == 'abcdefg…'


def test_ellipsize_space_just_past_limit_is_not_used():
    """EL-BV3"""
    # the space at index 8 would make the result 9 characters long
    r = ellipsize('ab cdefg hij', 8)
    assert r == 'ab…'
    assert len(r) <= 8


_PROPERTY_TEXTS = [
    'The quick brown fox jumps over the lazy dog. 3.14 is pi, ok? yes!',
    'antidisestablishmentarianism is a long word',
    '. . . . abcdef ghijkl',
    'a b c d e f g h i j k l m n o p',
    'word,   ;;; spaced   out!!! text...',
    '    leading spaces and more words here',
    'x' * 50,
]


@pytest.mark.parametrize('text', _PROPERTY_TEXTS)
def test_ellipsize_result_never_longer_than_max_len(text):
    """EL-BV4 EL-BV2"""
    for max_len in range(2, len(text) + 5):
        r = ellipsize(text, max_len)
        assert len(r) <= max_len
        if len(text) <= max_len:
            assert r == text
        else:
            assert r.endswith('…')


@pytest.mark.parametrize('text', _PROPERTY_TEXTS)
def test_ellipsize_result_never_longer_with_custom_ellipsis(text):
    """EL-BV4 EL-BV2"""
    for max_len in range(4, len(text) + 5):
        r = ellipsize(text, max_len, ellipsis='...')
        assert len(r) <= max_len
        if len(text) <= max_len:
            assert r == text
        else:
            assert r.endswith('...')


# ------------------------------------------------------------- format_int_list

def test_format_int_list_non_contiguous():
    """FI-EP1"""
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([2, 4, 6, 8]) == '2,4,6,8'
    assert format_int_list([10, 20, 30]) == '10,20,30'


def test_format_int_list_contiguous_collapsed():
    """FI-EP2"""
    assert format_int_list([1, 2, 3, 4, 5]) == '1-5'
    assert format_int_list([5, 6, 7, 8]) == '5-8'
    assert format_int_list(range(10, 14)) == '10-13'


def test_format_int_list_docstring_example():
    """FI-EP1 FI-EP2"""
    assert format_int_list([1, 3, 5, 6, 7, 8, 10, 11, 15]) == '1,3,5-8,10-11,15'


def test_format_int_list_sorts_and_dedupes():
    """FI-EP3"""
    assert format_int_list([5, 3, 1, 2, 4, 4]) == '1-5'
    assert format_int_list([3, 1, 2, 10, 9, 8, 20, 20]) == '1-3,8-10,20'
    assert format_int_list([9, 9, 9]) == '9'
    assert format_int_list([15, 1, 11, 3, 10, 8, 7, 6, 5]) == '1,3,5-8,10-11,15'


def test_format_int_list_custom_delimiters():
    """FI-EP4"""
    assert format_int_list([1, 2, 3, 5, 7, 8], delim=';',
                           range_delim='~') == '1~3;5;7~8'
    assert format_int_list([1, 2, 3, 5, 7, 8], delim=';', range_delim='~',
                           delim_space=True) == '1~3; 5; 7~8'
    assert format_int_list([1, 3, 5], delim_space=True) == '1, 3, 5'
    assert format_int_list([1, 3, 5], delim_space=False) == '1,3,5'
    assert format_int_list([1, 2, 3], range_delim=':') == '1:3'
    assert format_int_list([1, 2, 4], delim=';', range_delim='~',
                           delim_space=True) == '1~2; 4'
    assert format_int_list([1, 3], delim='|') == '1|3'


def test_format_int_list_empty_and_single():
    """FI-BV1"""
    assert format_int_list([]) == ''
    assert format_int_list([7]) == '7'
    assert format_int_list([0]) == '0'
    assert format_int_list([7, 7]) == '7'


def test_format_int_list_shortest_range_and_gap_of_two():
    """FI-BV2"""
    assert format_int_list([1, 2]) == '1-2'
    assert format_int_list([1, 3]) == '1,3'
    assert format_int_list([1, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 4]) == '1,3-4'
    assert format_int_list([1, 3, 5]) == '1,3,5'


def test_format_int_list_last_item():
    """FI-BV3"""
    assert format_int_list([1, 3, 4, 5]) == '1,3-5'
    assert format_int_list([1, 2, 3, 7]) == '1-3,7'
    assert format_int_list([1, 2, 5, 6]) == '1-2,5-6'
    assert format_int_list([1, 5]) == '1,5'
    assert format_int_list([1, 5, 6]) == '1,5-6'


def test_format_int_list_duplicates_do_not_change_result():
    """FI-BV4"""
    assert format_int_list([1, 1, 2, 2, 3]) == '1-3'
    assert format_int_list([5, 5, 9, 9]) == '5,9'
    assert format_int_list([1, 2, 2, 4, 4]) == '1-2,4'
    assert format_int_list([1, 1, 3, 3, 4, 4, 4, 9]) == '1,3-4,9'
    assert format_int_list([1, 2, 3, 3]) == '1-3'
    assert format_int_list([2, 2, 4]) == '2,4'


# --------------------------------------------------------- complement_int_list

def test_complement_default_end_is_max():
    """CI-EP1"""
    assert complement_int_list('1,3,5-8,10-11,15') == '0,2,4,9,12-14'
    assert complement_int_list('2,4') == '0-1,3'
    assert complement_int_list('0,1,2') == ''


def test_complement_range_start_inclusive():
    """CI-EP2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_start=0) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_start=1) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=2) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=3) == '4,9,12-14'
    assert complement_int_list(s, range_start=4) == '4,9,12-14'
    assert complement_int_list(s, range_start=5) == '9,12-14'


def test_complement_range_end_exclusive():
    """CI-EP3"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=13) == '0,2,4,9,12'
    assert complement_int_list(s, range_end=20) == '0,2,4,9,12-14,16-19'
    assert complement_int_list(s, range_end=5) == '0,2,4'


def test_complement_custom_delimiters():
    """CI-EP4"""
    assert complement_int_list('1;3;5~8;10~11;15', delim=';',
                               range_delim='~') == '0;2;4;9;12~14'
    assert complement_int_list('1;3;5~8', delim=';',
                               range_delim='~') == '0;2;4'
    assert complement_int_list('1|3', delim='|', range_end=6) == '0|2|4-5' \
        or complement_int_list('1|3', delim='|', range_end=6) == '0|2|4-5'


def test_complement_empty_string():
    """CI-BV1"""
    assert complement_int_list('') == ''


def test_complement_range_end_around_max():
    """CI-BV2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=16) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=17) == '0,2,4,9,12-14,16'


def test_complement_start_equals_end_or_differs_by_one():
    """CI-BV3"""
    assert complement_int_list('1,3,5-8', range_start=1, range_end=1) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=0, range_end=0) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=3) == '2'
    assert complement_int_list('1,3,5-8', range_start=4, range_end=5) == '4'
    assert complement_int_list('1,3,5-8', range_start=0, range_end=1) == '0'
    assert complement_int_list('1,3,5-8', range_start=1, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=20, range_end=10) == ''


def test_complement_end_zero_or_negative():
    """CI-BV4"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=0) == ''
    assert complement_int_list(s, range_end=-1) == ''
    assert complement_int_list(s, range_end=-5) == ''
    assert complement_int_list('1,3,5-8', range_start=-10, range_end=-5) == ''
    assert complement_int_list(s, range_start=-1) == '0,2,4,9,12-14'


# --------------------------------------------------------------- MultiReplace

def test_multireplace_dict_replaces_all():
    """MR-EP1"""
    mr = MultiReplace({'cat': 'dog', 'red': 'blue'})
    assert mr.sub('red cat') == 'blue dog'
    assert mr.sub('cat cat red') == 'dog dog blue'
    assert mr.sub('no match here') == 'no match here'
    mr = MultiReplace({'a': '1', 'b': '2', 'c': '3'})
    assert mr.sub('abcabc') == '123123'


def test_multireplace_many_entries():
    """MR-EP1"""
    sub_map = {'w%02d' % i: 'v%02d' % i for i in range(15)}
    mr = MultiReplace(sub_map)
    assert mr.sub('w00 w01 w10 w14') == 'v00 v01 v10 v14'


def test_multireplace_sequence_order_priority():
    """MR-EP2"""
    assert MultiReplace([('ab', 'X'), ('abc', 'Y')]).sub('abc') == 'Xc'
    assert MultiReplace([('abc', 'Y'), ('ab', 'X')]).sub('abc') == 'Y'
    assert MultiReplace([('a', '1'), ('b', '2')]).sub('ab') == '12'


def test_multireplace_strings_are_literal_by_default():
    """MR-EP3"""
    mr = MultiReplace({'a.c': 'X'})
    assert mr.sub('abc a.c') == 'abc X'
    mr = MultiReplace({'1+1': 'two'})
    assert mr.sub('1+1 and 11') == 'two and 11'
    mr = MultiReplace({'(x)': 'Y', '[z]': 'W'})
    assert mr.sub('(x) x [z] z') == 'Y x W z'
    mr = MultiReplace({'a|b': 'X'})
    assert mr.sub('a b a|b') == 'a b X'


def test_multireplace_regex_true_uses_patterns():
    """MR-EP4"""
    mr = MultiReplace({r'a.c': 'X'}, regex=True)
    assert mr.sub('abc a.c axc') == 'X X X'
    mr = MultiReplace({r'\d+': 'N'}, regex=True)
    assert mr.sub('a1 b22 c333') == 'aN bN cN'
    mr = MultiReplace({'cat|dog': 'pet'}, regex=True)
    assert mr.sub('cat dog bird') == 'pet pet bird'


def test_multireplace_regex_flags_option():
    """MR-EP4"""
    mr = MultiReplace({'abc': 'X'}, regex=True, flags=re.IGNORECASE)
    assert mr.sub('ABC abc') == 'X X'


def test_multireplace_compiled_pattern_ignorecase_scoped():
    """MR-EP5"""
    mr = MultiReplace([(re.compile('abc', re.I), 'X'), ('def', 'Y')])
    assert mr.sub('ABC DEF def') == 'X DEF Y'
    assert mr.sub('abc') == 'X'
    assert mr.sub('aBc') == 'X'


def test_multireplace_flag_does_not_leak_to_other_patterns():
    """MR-EP5"""
    mr = MultiReplace([('abc', 'X'), (re.compile('def', re.I), 'Y')])
    assert mr.sub('ABC DEF') == 'ABC Y'
    mr = MultiReplace([(re.compile('abc'), 'X'), (re.compile('def', re.I), 'Y')])
    assert mr.sub('ABC abc DEF') == 'ABC X Y'


def test_multireplace_empty_sub_map_returns_text():
    """MR-BV1"""
    assert MultiReplace({}).sub('hello') == 'hello'
    assert MultiReplace([]).sub('hello world') == 'hello world'
    assert MultiReplace({}).sub('') == ''


def test_multireplace_empty_text():
    """MR-BV2"""
    assert MultiReplace({'a': 'b'}).sub('') == ''
    assert MultiReplace([('a', 'b')]).sub('') == ''
    assert MultiReplace({'a': 'b'}, regex=True).sub('') == ''


def test_multireplace_swap_is_single_pass():
    """MR-BV3"""
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('abba') == 'baab'
    assert MultiReplace([('a', 'b'), ('b', 'a')]).sub('ab') == 'ba'
    assert MultiReplace({'x': 'y', 'y': 'z', 'z': 'x'}).sub('xyz') == 'yzx'


# -------------------------------------------------------------- parse_int_list

def test_parse_int_list_mixed():
    """PI-EP1"""
    assert parse_int_list('1,3,5-8,10-11,15') == [1, 3, 5, 6, 7, 8, 10, 11, 15]
    assert parse_int_list('1') == [1]
    assert parse_int_list('2-4') == [2, 3, 4]
    assert parse_int_list('1,2,4-6,8') == [1, 2, 4, 5, 6, 8]


def test_parse_int_list_sorted_output():
    """PI-EP2"""
    assert parse_int_list('5,1,3') == [1, 3, 5]
    assert parse_int_list('10-12,1,5-6') == [1, 5, 6, 10, 11, 12]
    assert parse_int_list('9,8,7') == [7, 8, 9]


def test_parse_int_list_custom_delimiters():
    """PI-EP3"""
    assert parse_int_list('1;3;5~8', ';', '~') == [1, 3, 5, 6, 7, 8]
    assert parse_int_list('1;3;5~8', delim=';', range_delim='~') == [
        1, 3, 5, 6, 7, 8]
    assert parse_int_list('1 3 5:7', delim=' ', range_delim=':') == [
        1, 3, 5, 6, 7]
    assert parse_int_list('4|2', delim='|') == [2, 4]


@pytest.mark.parametrize('bad', ['a', '1,b', '1-x', '1.5', 'abc', 'x-y'])
def test_parse_int_list_non_numeric_raises(bad):
    """PI-EP4"""
    with pytest.raises(ValueError):
        parse_int_list(bad)


def test_parse_int_list_empty_and_trailing_delim():
    """PI-BV1"""
    assert parse_int_list('') == []
    assert parse_int_list('1,2,') == [1, 2]
    assert parse_int_list(',') == []
    assert parse_int_list('1,,2') == [1, 2]
    assert parse_int_list('5,') == [5]


def test_parse_int_list_range_same_start_and_end():
    """PI-BV2"""
    assert parse_int_list('5-5') == [5]
    assert parse_int_list('1,5-5,9') == [1, 5, 9]


def test_parse_int_list_reversed_range():
    """PI-BV3"""
    assert parse_int_list('8-5') == [5, 6, 7, 8]
    assert parse_int_list('3-1') == [1, 2, 3]
    assert parse_int_list('10-9,1') == [1, 9, 10]


# ------------------------------------------------------ int_ranges_from_int_list

def test_int_ranges_mixed():
    """IR-EP1"""
    assert int_ranges_from_int_list('1,3,5-8,10-11,15') == (
        (1, 1), (3, 3), (5, 8), (10, 11), (15, 15))
    r = int_ranges_from_int_list('1,3,5-8,10-11,15')
    assert isinstance(r, tuple)
    assert all(isinstance(t, tuple) for t in r)
    assert int_ranges_from_int_list('2-4') == ((2, 4),)
    assert int_ranges_from_int_list('9,1,2') == ((1, 2), (9, 9))


def test_int_ranges_custom_delimiters():
    """IR-EP2"""
    assert int_ranges_from_int_list('1;3;5~8', ';', '~') == (
        (1, 1), (3, 3), (5, 8))
    assert int_ranges_from_int_list('1;3;5~8', delim=';',
                                    range_delim='~') == ((1, 1), (3, 3), (5, 8))
    assert int_ranges_from_int_list('2:4 9', delim=' ',
                                    range_delim=':') == ((2, 4), (9, 9))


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
    assert int_ranges_from_int_list('1-2;3-4', ';', '-') == ((1, 4),)


# -------------------------------------------------------------------- slugify

def test_slugify_punctuation_and_whitespace_joined():
    """SL-EP1"""
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'
    assert slugify('hello world') == 'hello_world'
    assert slugify('a!!  b') == 'a_b'
    assert slugify('a\tb\nc') == 'a_b_c'
    assert slugify('one, two; three.') == 'one_two_three'


def test_slugify_lower_false_keeps_case():
    """SL-EP2"""
    assert slugify('Hello World', lower=False) == 'Hello_World'
    assert slugify('Hello World', lower=True) == 'hello_world'
    assert slugify('ABC def', lower=False) == 'ABC_def'


def test_slugify_ascii_returns_bytes():
    """SL-EP3"""
    r = slugify("Kurt Gödel's pretty cool.", ascii=True)
    assert isinstance(r, bytes)
    assert r == b'kurt_goedel_s_pretty_cool'
    r = slugify('plain text', ascii=True)
    assert isinstance(r, bytes)
    assert r == b'plain_text'
    assert isinstance(slugify('plain text'), str)


def test_slugify_custom_delim():
    """SL-EP4"""
    assert slugify('Hello World', delim='-') == 'hello-world'
    assert slugify('a b c', delim='.') == 'a.b.c'
    assert slugify('a b c', delim='--') == 'a--b--c'
    assert slugify('First post! Hi!!!!~1    ', delim='-') == 'first-post-hi-1'


def test_slugify_empty_string():
    """SL-BV1"""
    assert slugify('') == ''
    assert slugify('', delim='-') == ''


def test_slugify_no_leading_or_trailing_delim():
    """SL-BV2"""
    assert slugify('!!hello world!!') == 'hello_world'
    assert slugify('  hello  ') == 'hello'
    assert slugify('...a...') == 'a'
    assert slugify('!!hello world!!', delim='-') == 'hello-world'
    assert not slugify('?! x y !?').startswith('_')
    assert not slugify('?! x y !?').endswith('_')


# ------------------------------------------------------------- iter_splitlines

@pytest.mark.parametrize('text, expected', [
    ('\nhi\nbye\n', ['', 'hi', 'bye', '']),
    ('\r\nhi\rbye\r\n', ['', 'hi', 'bye', '']),
    ('a\nb', ['a', 'b']),
    ('a\rb', ['a', 'b']),
    ('a\r\nb', ['a', 'b']),
    ('a\nb\rc\r\nd', ['a', 'b', 'c', 'd']),
])
def test_iter_splitlines_basic_endings(text, expected):
    """IS-EP1"""
    assert list(iter_splitlines(text)) == expected


@pytest.mark.parametrize('ending', [
    '\x0b', '\x0c', '\x85', '\u2028', '\u2029',
])
def test_iter_splitlines_other_endings(ending):
    """IS-EP2"""
    assert list(iter_splitlines('a' + ending + 'b')) == ['a', 'b']


def test_iter_splitlines_all_other_endings_together():
    """IS-EP2"""
    text = 'a\x0bb\x0cc\x85d\u2028e\u2029f'
    assert list(iter_splitlines(text)) == ['a', 'b', 'c', 'd', 'e', 'f']


def test_iter_splitlines_returns_iterator_not_list():
    """IS-EP3"""
    r = iter_splitlines('a\nb\nc')
    assert not isinstance(r, (list, tuple))
    assert iter(r) is r
    assert hasattr(r, '__next__')
    assert next(r) == 'a'
    assert next(r) == 'b'
    assert next(r) == 'c'
    with pytest.raises(StopIteration):
        next(r)


def test_iter_splitlines_empty_text():
    """IS-BV1"""
    assert list(iter_splitlines('')) == []


def test_iter_splitlines_trailing_line_ending():
    """IS-BV2"""
    assert list(iter_splitlines('a\n')) == ['a', '']
    assert list(iter_splitlines('a')) == ['a']
    assert list(iter_splitlines('a\nb\n')) == ['a', 'b', '']
    assert list(iter_splitlines('a\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\r\n')) == ['a', '']
    assert list(iter_splitlines('a\r')) == ['a', '']
    assert list(iter_splitlines('\n')) == ['', '']


def test_iter_splitlines_consecutive_endings():
    """IS-BV3"""
    assert list(iter_splitlines('a\n\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\n\n\nb')) == ['a', '', '', 'b']
    assert list(iter_splitlines('a\r\rb')) == ['a', '', 'b']


# ---------------------------------------------------------------- unwrap_text

def test_unwrap_text_single_paragraph_joined_with_spaces():
    """UW-EP1"""
    assert unwrap_text('a\nb\nc') == 'a b c'
    assert unwrap_text('a\n  b  \n c') == 'a b c'
    assert unwrap_text('hello') == 'hello'
    assert unwrap_text('Short \n lines  \nwrapped') == 'Short lines wrapped'


def test_unwrap_text_paragraphs_joined_with_ending():
    """UW-EP2"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == (
        'Short lines wrapped small.\n\nAnother paragraph.')
    assert unwrap_text('a\nb\n\nc') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc', ending='|') == 'a b|c'
    assert unwrap_text('a\n\nb\n\nc', ending='') == 'abc'
    assert unwrap_text('a\n\nb\n\nc') == 'a\n\nb\n\nc'


def test_unwrap_text_ending_none_returns_list():
    """UW-EP3"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']
    assert unwrap_text('a\nb', ending=None) == ['a b']
    assert unwrap_text('a\n\nb', ending=None) == ['a', 'b']


def test_unwrap_text_empty_string():
    """UW-BV1"""
    assert unwrap_text('') == ''
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_last_paragraph_kept_with_or_without_newline():
    """UW-BV2"""
    assert unwrap_text('a\nb\n\nc') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc\n') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc\nd') == 'a b\n\nc d'
    assert unwrap_text('a\nb\n\nc\nd\n') == 'a b\n\nc d'
    assert unwrap_text('a\n\nb', ending=None) == ['a', 'b']
    assert unwrap_text('a\n\nb\n', ending=None) == ['a', 'b']
    assert unwrap_text('only\n') == 'only'


# ----------------------------------------------------------------- bytes2human

@pytest.mark.parametrize('nbytes, expected', [
    (128991, '126K'),
    (100001221, '95M'),
    (512, '512B'),
    (2048, '2K'),
    (5 * 1024 ** 2, '5M'),
    (3 * 1024 ** 3, '3G'),
    (1024 ** 4, '1T'),
    (2 * 1024 ** 5, '2P'),
    (1024 ** 6, '1E'),
    (1024 ** 7, '1Z'),
    (1, '1B'),
])
def test_bytes2human_typical_values(nbytes, expected):
    """BH-EP1"""
    assert bytes2human(nbytes) == expected


@pytest.mark.parametrize('nbytes, ndigits, expected', [
    (0, 2, '0.00B'),
    (1536, 2, '1.50K'),
    (128991, 2, '125.97K'),
    (1023, 1, '1023.0B'),
    (1024, 2, '1.00K'),
    (5 * 1024 ** 2, 3, '5.000M'),
    (1048575, 2, '1.00M'),
])
def test_bytes2human_ndigits(nbytes, ndigits, expected):
    """BH-EP2"""
    assert bytes2human(nbytes, ndigits) == expected


def test_bytes2human_ndigits_keyword():
    """BH-EP2"""
    assert bytes2human(1536, ndigits=2) == '1.50K'
    assert bytes2human(1536, ndigits=1) == '1.5K'


@pytest.mark.parametrize('nbytes, expected', [
    (-2048, '-2K'),
    (-100001221, '-95M'),
    (-1023, '-1023B'),
    (-1024, '-1K'),
    (-1025, '-1K'),
    (-(1024 ** 2 - 1), '-1M'),
    (-512, '-512B'),
])
def test_bytes2human_negative(nbytes, expected):
    """BH-EP3"""
    assert bytes2human(nbytes) == expected


def test_bytes2human_negative_with_ndigits():
    """BH-EP3"""
    assert bytes2human(-1536, 2) == '-1.50K'
    assert bytes2human(-1048575, 2) == '-1.00M'


@pytest.mark.parametrize('value', [
    float('inf'), float('-inf'), float('nan'),
])
def test_bytes2human_non_finite_raises(value):
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(value)


def test_bytes2human_non_finite_raises_with_ndigits():
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(float('inf'), 2)
    with pytest.raises(ValueError):
        bytes2human(float('nan'), 2)


def test_bytes2human_unit_boundaries():
    """BH-BV1"""
    assert bytes2human(0) == '0B'
    assert bytes2human(1023) == '1023B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1025) == '1K'
    assert bytes2human(1) == '1B'
    assert bytes2human(1024 ** 2) == '1M'
    assert bytes2human(1024 ** 2 + 1) == '1M'
    assert bytes2human(1024 ** 3) == '1G'


def test_bytes2human_unit_boundaries_with_ndigits():
    """BH-BV1"""
    assert bytes2human(0, 2) == '0.00B'
    assert bytes2human(1023, 2) == '1023.00B'
    assert bytes2human(1024, 2) == '1.00K'
    assert bytes2human(1025, 2) == '1.00K'


@pytest.mark.parametrize('power, expected', [
    (2, '1M'),
    (3, '1G'),
    (4, '1T'),
    (5, '1P'),
    (6, '1E'),
    (7, '1Z'),
])
def test_bytes2human_rounds_up_into_next_unit(power, expected):
    """BH-BV2"""
    assert bytes2human(1024 ** power - 1) == expected


def test_bytes2human_just_below_next_unit_is_not_1024_of_previous():
    """BH-BV2"""
    r = bytes2human(1024 ** 2 - 1)
    assert r == '1M'
    assert r != '1024K'
    # not rounded up when digits keep it below 1024
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    assert bytes2human(1024 ** 2 - 1024, 0) == '1023K'


def test_bytes2human_yotta_boundary():
    """BH-BV3"""
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(1024 ** 9) == '1024Y'
    assert bytes2human(1024 ** 8, 2) == '1.00Y'
    assert bytes2human(2 * 1024 ** 8) == '2Y'
```
