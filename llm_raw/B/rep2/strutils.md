```python
import re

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

ELL = '…'


# --------------------------------------------------------------------------
# singularize
# --------------------------------------------------------------------------

@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('cats', 'cat'),
    ('days', 'day'),
    ('Activities', 'Activity'),
    ('cities', 'city'),
    ('Cities', 'City'),
    ('CITIES', 'CITY'),
    ('Glasses', 'Glass'),
    ('glasses', 'glass'),
    ('buses', 'bus'),
    ('FEET', 'FOOT'),
    ('feet', 'foot'),
    ('Feet', 'Foot'),
])
def test_singularize_basic(word, expected):
    assert singularize(word) == expected


@pytest.mark.parametrize('word', ['Glass', 'glass', 'boss', 'kiss', 'GLASS', 'cat', 'Cat', 'foot'])
def test_singularize_already_singular_unchanged(word):
    assert singularize(word) == word


def test_singularize_empty_and_blank():
    assert singularize('') == ''
    assert singularize('   ') == '   '


def test_singularize_case_patterns():
    assert singularize('CATS') == 'CAT'
    assert singularize('Cats') == 'Cat'
    assert singularize('cats') == 'cat'
    # mixed case that is neither lower, upper nor title -> lowercase result
    assert singularize('cAts') == 'cat'


def test_singularize_two_letter_word_strips_s():
    assert singularize('us') == 'u'
    assert singularize('as') == 'a'
    # the length-2 rule precedes the double-s rule
    assert singularize('ss') == 's'


def test_singularize_idempotent_on_results():
    for w in ['glasses', 'chances', 'cities', 'buses']:
        once = singularize(w)
        assert singularize(once) == once


# --------------------------------------------------------------------------
# pluralize
# --------------------------------------------------------------------------

@pytest.mark.parametrize('word, expected', [
    ('friend', 'friends'),
    ('cat', 'cats'),
    ('enemy', 'enemies'),
    ('Enemy', 'Enemies'),
    ('ENEMY', 'ENEMIES'),
    ('day', 'days'),
    ('boy', 'boys'),
    ('bus', 'buses'),
    ('box', 'boxes'),
    ('quiz', 'quizes'),
    ('church', 'churches'),
    ('dish', 'dishes'),
    ('buzz', 'buzzes'),
    ('glass', 'glasses'),
    ('foot', 'feet'),
    ('Foot', 'Feet'),
    ('FOOT', 'FEET'),
])
def test_pluralize_basic(word, expected):
    assert pluralize(word) == expected


def test_pluralize_already_plural_irregular_unchanged():
    assert pluralize('Sheep') == 'Sheep'
    assert pluralize('feet') == 'feet'


def test_pluralize_ending_es_not_doubled():
    assert pluralize('dishes') == 'dishes'
    assert pluralize('boxes') == 'boxes'


def test_pluralize_empty_and_blank():
    assert pluralize('') == ''
    assert pluralize('  ') == '  '


def test_pluralize_singularize_roundtrip():
    for w in ['friend', 'enemy', 'foot', 'church', 'dish']:
        assert singularize(pluralize(w)) == w


# --------------------------------------------------------------------------
# args2cmd
# --------------------------------------------------------------------------

def test_args2cmd_docstring_example():
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == 'aa [bb] cc\'cc dd\\"dd'


def test_args2cmd_empty_list():
    assert args2cmd([]) == ''


def test_args2cmd_single_plain():
    assert args2cmd(['abc']) == 'abc'


def test_args2cmd_separator_between_args_only():
    assert args2cmd(['a', 'b', 'c']) == 'a b c'
    assert args2cmd(['a', 'b', 'c'], sep='\t') == 'a\tb\tc'
    assert args2cmd(['a', 'b'], sep=',') == 'a,b'
    assert args2cmd(['a']) == 'a'


def test_args2cmd_space_and_tab_args_quoted():
    assert args2cmd(['a b']) == '"a b"'
    assert args2cmd(['a\tb']) == '"a\tb"'


def test_args2cmd_empty_arg_quoted():
    assert args2cmd(['']) == '""'
    assert args2cmd(['a', '', 'b']) == 'a "" b'


def test_args2cmd_backslashes_literal_when_not_before_quote():
    assert args2cmd(['a\\b']) == 'a\\b'
    assert args2cmd(['a\\\\b']) == 'a\\\\b'
    # trailing backslashes with no quoting needed stay as-is
    assert args2cmd(['a\\']) == 'a\\'
    assert args2cmd(['a\\\\']) == 'a\\\\'


def test_args2cmd_backslash_before_quote_is_doubled():
    # one backslash + quote -> 2 backslashes + escaped quote (3 backslashes + ")
    assert args2cmd(['a\\"b']) == 'a' + '\\' * 3 + '"b'
    # two backslashes + quote -> 4 backslashes + escaped quote
    assert args2cmd(['a\\\\"b']) == 'a' + '\\' * 5 + '"b'
    # bare quote
    assert args2cmd(['"']) == '\\"'


def test_args2cmd_trailing_backslash_in_quoted_arg_doubled():
    assert args2cmd(['a b\\']) == '"a b' + '\\' * 2 + '"'
    assert args2cmd(['a b\\\\']) == '"a b' + '\\' * 4 + '"'


def test_args2cmd_quoted_arg_with_inner_quote():
    assert args2cmd(['a "b"']) == '"a \\"b\\""'


# --------------------------------------------------------------------------
# ellipsize
# --------------------------------------------------------------------------

def test_ellipsize_short_text_unchanged():
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'
    assert ellipsize('', 5) == ''


def test_ellipsize_exactly_max_len_unchanged():
    assert ellipsize('abcde', 5) == 'abcde'
    assert ellipsize('ab cd', 5) == 'ab cd'


def test_ellipsize_one_over_max_len_truncates():
    assert ellipsize('abcdef', 5) == 'abcd' + ELL


def test_ellipsize_docstring_sentence():
    text = 'Beautiful is better than ugly. Explicit is better.'
    assert ellipsize(text, 31) == 'Beautiful is better than ugly' + ELL


def test_ellipsize_docstring_decimal():
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%' + ELL


def test_ellipsize_hard_cut_long_token():
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises' + ELL


def test_ellipsize_space_exactly_at_limit_index_is_used():
    # space sits at index == max_len - len(ellipsis); it must be usable
    assert ellipsize('ab cd efghij', 6) == 'ab cd' + ELL


def test_ellipsize_space_before_limit():
    assert ellipsize('abcd efghijkl', 6) == 'abcd' + ELL


def test_ellipsize_cuts_at_last_space_not_first():
    assert ellipsize('one two three four five', 15) == 'one two three' + ELL


def test_ellipsize_strips_trailing_comma():
    assert ellipsize('hello, world foo bar', 10) == 'hello' + ELL


def test_ellipsize_strips_multiple_trailing_punct():
    assert ellipsize('hi!? there friend', 9) == 'hi' + ELL


def test_ellipsize_strips_semicolon_and_colon():
    assert ellipsize('abc; def ghijklmnop', 9) == 'abc' + ELL
    assert ellipsize('abc: def ghijklmnop', 9) == 'abc' + ELL


def test_ellipsize_strips_repeated_spaces():
    assert ellipsize('hello   world again', 12) == 'hello' + ELL


def test_ellipsize_sentence_period_after_digit_stripped():
    assert ellipsize('version 3. next release soon', 12) == 'version 3' + ELL


def test_ellipsize_only_one_char_before_space():
    assert ellipsize('a bcdefghijkl', 6) == 'a' + ELL


def test_ellipsize_leading_space_falls_back_to_hard_cut():
    # the only space is at index 0 -> no usable boundary
    assert ellipsize(' hello world', 8) == ' hello ' + ELL


def test_ellipsize_all_stripped_falls_back_to_hard_cut():
    assert ellipsize('. abcdefghi', 5) == '. ab' + ELL


def test_ellipsize_default_max_len_160():
    text = ' '.join(['word'] * 50)
    out = ellipsize(text)
    assert out == ' '.join(['word'] * 32) + ELL
    assert len(out) == 160


def test_ellipsize_custom_ellipsis():
    assert ellipsize('hello world foo', 12, ellipsis='...') == 'hello...'
    assert ellipsize('abcdefghij', 6, ellipsis='..') == 'abcd..'


def test_ellipsize_empty_ellipsis():
    assert ellipsize('hello world', 8, ellipsis='') == 'hello'


def test_ellipsize_never_longer_than_max_len():
    text = 'The quick brown fox, jumps over the lazy dog. Again and again; once more!'
    for n in range(2, len(text) + 3):
        out = ellipsize(text, n)
        assert len(out) <= n
        if len(text) > n:
            assert out.endswith(ELL)
        else:
            assert out == text


def test_ellipsize_custom_ellipsis_never_longer():
    text = 'alpha beta gamma delta epsilon zeta eta theta'
    for n in range(4, len(text) + 2):
        assert len(ellipsize(text, n, ellipsis='...')) <= n


@pytest.mark.parametrize('max_len', [0, 1, -3])
def test_ellipsize_max_len_too_small_raises(max_len):
    with pytest.raises(ValueError):
        ellipsize('abcdef', max_len)


def test_ellipsize_max_len_equal_to_ellipsis_len_raises():
    with pytest.raises(ValueError):
        ellipsize('abcdef', 3, ellipsis='...')


def test_ellipsize_max_len_just_above_ellipsis_len_ok():
    assert ellipsize('abcdef', 2) == 'a' + ELL
    assert ellipsize('abcdef', 4, ellipsis='...') == 'a...'


def test_ellipsize_error_raised_even_for_short_text():
    with pytest.raises(ValueError):
        ellipsize('a', 1)


# --------------------------------------------------------------------------
# format_int_list
# --------------------------------------------------------------------------

def test_format_int_list_docstring():
    assert format_int_list([1, 3, 5, 6, 7, 8, 10, 11, 15]) == '1,3,5-8,10-11,15'


def test_format_int_list_empty():
    assert format_int_list([]) == ''


def test_format_int_list_single():
    assert format_int_list([5]) == '5'


def test_format_int_list_pair_is_range():
    assert format_int_list([1, 2]) == '1-2'


def test_format_int_list_two_non_contiguous():
    assert format_int_list([1, 3]) == '1,3'


def test_format_int_list_all_contiguous():
    assert format_int_list([1, 2, 3, 4, 5]) == '1-5'


def test_format_int_list_all_isolated():
    assert format_int_list([1, 3, 5, 7]) == '1,3,5,7'


def test_format_int_list_mixed_ends():
    assert format_int_list([1, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 4, 6]) == '1,3-4,6'
    assert format_int_list([1, 2, 3, 5, 6, 7]) == '1-3,5-7'


def test_format_int_list_unsorted_input():
    assert format_int_list([3, 1, 2]) == '1-3'
    assert format_int_list([10, 1, 5, 2, 6]) == '1-2,5-6,10'


def test_format_int_list_duplicates():
    assert format_int_list([1, 1]) == '1'
    assert format_int_list([1, 1, 2, 2, 3]) == '1-3'
    assert format_int_list([1, 2, 2, 3]) == '1-3'
    assert format_int_list([1, 1, 3, 3]) == '1,3'


def test_format_int_list_accepts_set_and_range():
    assert format_int_list({3, 1, 2}) == '1-3'
    assert format_int_list(range(4, 9)) == '4-8'


def test_format_int_list_custom_delim():
    assert format_int_list([1, 3, 5, 6], delim=';') == '1;3;5-6'


def test_format_int_list_custom_range_delim():
    assert format_int_list([1, 2, 3, 7], range_delim='..') == '1..3,7'


def test_format_int_list_delim_space():
    assert format_int_list([1, 3, 5, 6, 7], delim_space=True) == '1, 3, 5-7'
    assert format_int_list([1, 3], delim=';', delim_space=True) == '1; 3'
    # single item: no delimiter at all
    assert format_int_list([4], delim_space=True) == '4'


def test_format_int_list_zero_and_large():
    assert format_int_list([0, 1, 2]) == '0-2'
    assert format_int_list([100, 101, 1000]) == '100-101,1000'


# --------------------------------------------------------------------------
# parse_int_list
# --------------------------------------------------------------------------

def test_parse_int_list_docstring():
    assert parse_int_list('1,3,5-8,10-11,15') == [1, 3, 5, 6, 7, 8, 10, 11, 15]


def test_parse_int_list_empty():
    assert parse_int_list('') == []
    assert parse_int_list('   ') == []


def test_parse_int_list_single():
    assert parse_int_list('7') == [7]
    assert parse_int_list('3-3') == [3]


def test_parse_int_list_sorted_output():
    assert parse_int_list('5,1,3') == [1, 3, 5]
    assert parse_int_list('10-12,1') == [1, 10, 11, 12]


def test_parse_int_list_reversed_range():
    assert parse_int_list('8-5') == [5, 6, 7, 8]


def test_parse_int_list_duplicates_kept():
    assert parse_int_list('1,1') == [1, 1]
    assert parse_int_list('1-3,2') == [1, 2, 2, 3]


def test_parse_int_list_trailing_and_double_delim():
    assert parse_int_list('1,2,') == [1, 2]
    assert parse_int_list('1,,2') == [1, 2]
    assert parse_int_list(',1') == [1]


def test_parse_int_list_whitespace_around_items():
    assert parse_int_list(' 1, 2 ,3 ') == [1, 2, 3]


def test_parse_int_list_custom_delims():
    assert parse_int_list('1;3-4', delim=';') == [1, 3, 4]
    assert parse_int_list('1..3,7', range_delim='..') == [1, 2, 3, 7]
    assert parse_int_list('1:3|7', delim='|', range_delim=':') == [1, 2, 3, 7]


def test_parse_int_list_invalid_raises():
    with pytest.raises(ValueError):
        parse_int_list('a')
    with pytest.raises(ValueError):
        parse_int_list('1,b,3')


def test_parse_format_roundtrip():
    nums = [1, 2, 3, 5, 8, 9, 10, 20]
    assert parse_int_list(format_int_list(nums)) == nums


# --------------------------------------------------------------------------
# complement_int_list
# --------------------------------------------------------------------------

@pytest.mark.parametrize('kwargs, expected', [
    ({}, '0,2,4,9,12-14'),
    ({'range_start': 0}, '0,2,4,9,12-14'),
    ({'range_start': 1}, '2,4,9,12-14'),
    ({'range_start': 2}, '2,4,9,12-14'),
    ({'range_start': 3}, '4,9,12-14'),
    ({'range_end': 15}, '0,2,4,9,12-14'),
    ({'range_end': 14}, '0,2,4,9,12-13'),
    ({'range_end': 13}, '0,2,4,9,12'),
    ({'range_end': 20}, '0,2,4,9,12-14,16-19'),
    ({'range_end': 0}, ''),
    ({'range_start': -1}, '0,2,4,9,12-14'),
    ({'range_end': -1}, ''),
])
def test_complement_int_list_docstring(kwargs, expected):
    assert complement_int_list('1,3,5-8,10-11,15', **kwargs) == expected


@pytest.mark.parametrize('rs, kwargs, expected', [
    ('1,3,5-8', {'range_start': 1, 'range_end': 1}, ''),
    ('1,3,5-8', {'range_start': 2, 'range_end': 2}, ''),
    ('1,3,5-8', {'range_start': 2, 'range_end': 3}, '2'),
    ('1,3,5-8', {'range_start': -10, 'range_end': -5}, ''),
    ('1,3,5-8', {'range_start': 20, 'range_end': 10}, ''),
    ('', {}, ''),
])
def test_complement_int_list_edge_cases(rs, kwargs, expected):
    assert complement_int_list(rs, **kwargs) == expected


def test_complement_int_list_empty_with_range():
    assert complement_int_list('', range_start=0, range_end=4) == '0-3'
    assert complement_int_list('', range_start=2, range_end=5) == '2-4'
    assert complement_int_list('', range_start=5) == ''


def test_complement_int_list_default_end_is_max_plus_one():
    # max is 5 -> universe 0..5
    assert complement_int_list('1,5') == '0,2-4'


def test_complement_int_list_full_coverage():
    assert complement_int_list('0-3') == ''
    assert complement_int_list('0-3', range_end=6) == '4-5'


def test_complement_int_list_custom_delims():
    assert complement_int_list('1;3', delim=';') == '0;2'
    assert complement_int_list('1~2,5', range_delim='~') == '0,3~4'
    assert complement_int_list('1~2;5', delim=';', range_delim='~') == '0;3~4'


def test_complement_is_involutive_on_window():
    first = complement_int_list('1,3,5-8', range_end=10)
    assert first == '0,2,4,9'
    assert complement_int_list(first, range_end=10) == '1,3,5-8'


# --------------------------------------------------------------------------
# int_ranges_from_int_list
# --------------------------------------------------------------------------

def test_int_ranges_docstring():
    assert int_ranges_from_int_list('1,3,5-8,10-11,15') == (
        (1, 1), (3, 3), (5, 8), (10, 11), (15, 15))
    assert int_ranges_from_int_list('1') == ((1, 1),)
    assert int_ranges_from_int_list('') == ()


def test_int_ranges_returns_tuple_of_tuples():
    out = int_ranges_from_int_list('1-2,5')
    assert isinstance(out, tuple)
    assert all(isinstance(t, tuple) for t in out)


def test_int_ranges_normalizes_unsorted_and_overlapping():
    assert int_ranges_from_int_list('5-8,1,2') == ((1, 2), (5, 8))
    assert int_ranges_from_int_list('1-3,2-5') == ((1, 5),)
    assert int_ranges_from_int_list('3,1,2') == ((1, 3),)
    assert int_ranges_from_int_list('1,1') == ((1, 1),)


def test_int_ranges_adjacent_merged():
    assert int_ranges_from_int_list('1-2,3-4') == ((1, 4),)


def test_int_ranges_custom_delims():
    assert int_ranges_from_int_list('1;2;5', delim=';') == ((1, 2), (5, 5))
    assert int_ranges_from_int_list('1..3,7', range_delim='..') == ((1, 3), (7, 7))


# --------------------------------------------------------------------------
# MultiReplace
# --------------------------------------------------------------------------

def test_multireplace_basic_mapping():
    mr = MultiReplace({'cat': 'dog', 'a': 'b'})
    assert mr.sub('a cat') == 'b dog'


def test_multireplace_sequence_of_pairs():
    mr = MultiReplace([('x', '1'), ('y', '2')])
    assert mr.sub('xyzxy') == '12z12'


def test_multireplace_no_match_returns_input():
    assert MultiReplace({'x': 'y'}).sub('abc') == 'abc'


def test_multireplace_empty_text():
    assert MultiReplace({'x': 'y'}).sub('') == ''


def test_multireplace_empty_map_returns_text():
    assert MultiReplace({}).sub('abc') == 'abc'
    assert MultiReplace([]).sub('') == ''


def test_multireplace_order_of_alternatives_matters():
    assert MultiReplace([('ab', 'X'), ('a', 'Y')]).sub('ab a') == 'X Y'
    assert MultiReplace([('a', 'Y'), ('ab', 'X')]).sub('ab') == 'Yb'


def test_multireplace_single_pass_no_rechaining():
    # replacements are not re-scanned
    assert MultiReplace([('a', 'b'), ('b', 'c')]).sub('ab') == 'bc'


def test_multireplace_literal_by_default():
    assert MultiReplace({'.': '!'}).sub('a.b') == 'a!b'
    assert MultiReplace({'a+': 'X'}).sub('aa a+') == 'aa X'


def test_multireplace_regex_option():
    assert MultiReplace({'.': '!'}, regex=True).sub('ab') == '!!'
    assert MultiReplace({r'\d+': 'N'}, regex=True).sub('a12b3') == 'aNbN'


def test_multireplace_flags_option():
    assert MultiReplace({'a': 'X'}, flags=re.IGNORECASE).sub('aA') == 'XX'
    assert MultiReplace({'a': 'X'}).sub('aA') == 'XA'


def test_multireplace_replacement_is_literal_not_template():
    assert MultiReplace({'a': r'\1'}).sub('a') == '\\1'
    assert MultiReplace({'a': r'\n'}).sub('a') == '\\n'


def test_multireplace_empty_string_replacement():
    assert MultiReplace({'a': ''}).sub('banana') == 'bnn'


def test_multireplace_compiled_pattern():
    mr = MultiReplace([(re.compile(r'\d+'), 'N')])
    assert mr.sub('a12b3') == 'aNbN'


def test_multireplace_compiled_ignorecase_scoped_to_own_group():
    mr = MultiReplace([(re.compile('a', re.I), 'X'), ('b', 'Y')])
    assert mr.sub('aAbB') == 'XXYB'


def test_multireplace_compiled_case_sensitive_not_affected_by_other_group():
    mr = MultiReplace([(re.compile('b'), 'Y'), (re.compile('a', re.I), 'X')])
    assert mr.sub('aAbB') == 'XXYB'


def test_multireplace_compiled_multiline_flag():
    mr = MultiReplace([(re.compile('^a', re.M), 'X')])
    assert mr.sub('a\na') == 'X\nX'
    assert MultiReplace([(re.compile('^a'), 'X')]).sub('a\na') == 'X\na'


def test_multireplace_compiled_dotall_flag():
    mr = MultiReplace([(re.compile('a.b', re.S), 'X')])
    assert mr.sub('a\nb') == 'X'
    assert MultiReplace([(re.compile('a.b'), 'X')]).sub('a\nb') == 'a\nb'


def test_multireplace_compiled_verbose_with_trailing_comment():
    mr = MultiReplace([(re.compile('a # trailing comment', re.X), 'X'), ('b', 'Y')])
    assert mr.sub('a b') == 'X Y'


def test_multireplace_mixed_str_and_compiled():
    mr = MultiReplace([('cat', 'dog'), (re.compile(r'\d'), '#')])
    assert mr.sub('cat7') == 'dog#'


# --------------------------------------------------------------------------
# slugify
# --------------------------------------------------------------------------

def test_slugify_docstring_basic():
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'


def test_slugify_docstring_ascii():
    assert slugify("Kurt Gödel's pretty cool.", ascii=True) == b'kurt_goedel_s_pretty_cool'


def test_slugify_empty():
    assert slugify('') == ''


def test_slugify_custom_delim():
    assert slugify('Hello World', delim='-') == 'hello-world'
    assert slugify('a  b   c', delim='.') == 'a.b.c'


def test_slugify_lower_false_preserves_case():
    assert slugify('Hello World', lower=False) == 'Hello_World'


def test_slugify_lower_default_lowercases():
    assert slugify('HELLO') == 'hello'


def test_slugify_only_punctuation_returns_delim():
    assert slugify('!!!') == '_'
    assert slugify('!!!', delim='-') == '-'
    assert slugify('   ') == '_'


def test_slugify_collapses_runs_and_strips_ends():
    assert slugify('  a -- b  ') == 'a_b'


def test_slugify_ascii_returns_bytes():
    out = slugify('Hello World', ascii=True)
    assert isinstance(out, bytes)
    assert out == b'hello_world'


def test_slugify_non_ascii_kept_without_flag():
    assert slugify('café au lait') == 'café_au_lait'


# --------------------------------------------------------------------------
# iter_splitlines
# --------------------------------------------------------------------------

def test_iter_splitlines_docstring():
    assert list(iter_splitlines('\nhi\nbye\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('\r\nhi\rbye\r\n')) == ['', 'hi', 'bye', '']
    assert list(iter_splitlines('')) == []


def test_iter_splitlines_no_newline():
    assert list(iter_splitlines('hi')) == ['hi']


def test_iter_splitlines_simple():
    assert list(iter_splitlines('a\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\nb\nc')) == ['a', 'b', 'c']


def test_iter_splitlines_trailing_newline_yields_empty():
    assert list(iter_splitlines('a\n')) == ['a', '']


def test_iter_splitlines_blank_lines():
    assert list(iter_splitlines('a\n\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('\n\n')) == ['', '', '']


def test_iter_splitlines_only_newline():
    assert list(iter_splitlines('\n')) == ['', '']


def test_iter_splitlines_crlf_is_one_break():
    assert list(iter_splitlines('a\r\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']


def test_iter_splitlines_cr_only():
    assert list(iter_splitlines('a\rb')) == ['a', 'b']


def test_iter_splitlines_is_lazy_iterator():
    it = iter_splitlines('a\nb\nc')
    assert iter(it) is it
    assert next(it) == 'a'
    assert next(it) == 'b'
    assert next(it) == 'c'
    with pytest.raises(StopIteration):
        next(it)


# --------------------------------------------------------------------------
# unwrap_text
# --------------------------------------------------------------------------

def test_unwrap_text_docstring():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == 'Short lines wrapped small.\n\nAnother paragraph.'


def test_unwrap_text_ending_none_returns_list():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']


def test_unwrap_text_custom_ending():
    assert unwrap_text('a\nb\n\nc', ending='|') == 'a b|c'
    assert unwrap_text('a\n\nb', ending='') == 'ab'


def test_unwrap_text_empty():
    assert unwrap_text('') == ''
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_single_line():
    assert unwrap_text('hello') == 'hello'
    assert unwrap_text('  hello  ') == 'hello'


def test_unwrap_text_single_paragraph():
    assert unwrap_text('a\nb\nc') == 'a b c'
    assert unwrap_text('a\nb\nc', ending=None) == ['a b c']


def test_unwrap_text_trailing_blank_line_no_extra_paragraph():
    assert unwrap_text('a\nb\n\n', ending=None) == ['a b']
    assert unwrap_text('a\n', ending=None) == ['a']


def test_unwrap_text_multiple_blank_lines_yield_empty_paragraph():
    assert unwrap_text('a\n\n\nb', ending=None) == ['a', '', 'b']


def test_unwrap_text_leading_blank_line():
    assert unwrap_text('\na', ending=None) == ['', 'a']


def test_unwrap_text_strips_each_line():
    assert unwrap_text('  a  \n\t b \t', ending=None) == ['a b']


def test_unwrap_text_whitespace_only_line_is_paragraph_break():
    assert unwrap_text('a\n   \nb', ending=None) == ['a', 'b']


def test_unwrap_text_three_paragraphs():
    assert unwrap_text('a\nb\n\nc\n\nd\ne') == 'a b\n\nc\n\nd e'


# --------------------------------------------------------------------------
# bytes2human
# --------------------------------------------------------------------------

def test_bytes2human_docstring():
    assert bytes2human(128991) == '126K'
    assert bytes2human(100001221) == '95M'
    assert bytes2human(0, 2) == '0.00B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1024 ** 8) == '1Y'


@pytest.mark.parametrize('nbytes, expected', [
    (0, '0B'),
    (1, '1B'),
    (1023, '1023B'),
    (1024, '1K'),
    (1024 ** 2, '1M'),
    (1024 ** 3, '1G'),
    (1536, '2K'),
    (2048, '2K'),
    (10 * 1024, '10K'),
])
def test_bytes2human_units(nbytes, expected):
    assert bytes2human(nbytes) == expected


def test_bytes2human_ndigits():
    assert bytes2human(1536, 1) == '1.5K'
    assert bytes2human(1536, 2) == '1.50K'
    assert bytes2human(1, 3) == '1.000B'
    assert bytes2human(1024, 2) == '1.00K'


def test_bytes2human_unit_chosen_after_rounding():
    # 1023.99K rounds up to 1024K at 0 digits -> shown as 1M
    assert bytes2human(1048565) == '1M'
    assert bytes2human(1048575) == '1M'
    # with 2 digits it still fits in K
    assert bytes2human(1048565, 2) == '1023.99K'


def test_bytes2human_just_below_boundary():
    assert bytes2human(1047552) == '1023K'  # 1023 * 1024


def test_bytes2human_negative():
    assert bytes2human(-2048) == '-2K'
    assert bytes2human(-1) == '-1B'
    assert bytes2human(-1536, 1) == '-1.5K'


def test_bytes2human_float_input():
    assert bytes2human(2048.0) == '2K'
    assert bytes2human(1536.0, 1) == '1.5K'


@pytest.mark.parametrize('bad', [float('inf'), float('-inf'), float('nan')])
def test_bytes2human_non_finite_raises(bad):
    with pytest.raises(ValueError):
        bytes2human(bad)
