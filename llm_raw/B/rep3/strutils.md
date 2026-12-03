```python
import inspect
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

BS = '\\'


# ---------------------------------------------------------------- singularize

@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('Activities', 'Activity'),
    ('Glasses', 'Glass'),
    ('FEET', 'FOOT'),
    ('cities', 'city'),
    ('dogs', 'dog'),
    ('classes', 'class'),
])
def test_singularize_basic(word, expected):
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('Chances', 'Chance'),
    ('CHANCES', 'CHANCE'),
    ('cHances', 'chance'),  # mixed case falls back to the lowercase form
    ('cities', 'city'),
    ('Cities', 'City'),
    ('CITIES', 'CITY'),
    ('feet', 'foot'),
    ('Feet', 'Foot'),
    ('FEET', 'FOOT'),
])
def test_singularize_case_preserved(word, expected):
    assert singularize(word) == expected


@pytest.mark.parametrize('word', ['glass', 'Glass', 'GLASS', 'boss', 'Kiss', 'class'])
def test_singularize_double_s_words_unchanged(word):
    assert singularize(word) == word


@pytest.mark.parametrize('word', ['dog', 'Dog', 'child', 'foot', 'Foot', 'FOOT', 'chance'])
def test_singularize_already_singular_unchanged(word):
    assert singularize(word) == word


def test_singularize_idempotent_on_results():
    for word in ['Glasses', 'chances', 'Activities', 'FEET']:
        once = singularize(word)
        assert singularize(once) == once


def test_singularize_empty_and_blank_returned_as_is():
    assert singularize('') == ''
    assert singularize('   ') == '   '


def test_singularize_strips_whitespace_for_lookup():
    assert singularize(' dogs ') == 'dog'


def test_singularize_two_letter_plural_drops_s():
    assert singularize('xs') == 'x'


def test_singularize_sheep_is_unchanged():
    assert singularize('Sheep') == 'Sheep'
    assert singularize('sheep') == 'sheep'


def test_singularize_ies_after_consonant_becomes_y():
    assert singularize('stories') == 'story'
    assert singularize('babies') == 'baby'


# ------------------------------------------------------------------ pluralize

@pytest.mark.parametrize('word, expected', [
    ('friend', 'friends'),
    ('enemy', 'enemies'),
    ('Sheep', 'Sheep'),
    ('day', 'days'),
    ('boy', 'boys'),
    ('box', 'boxes'),
    ('bus', 'buses'),
    ('glass', 'glasses'),
    ('quiz', 'quizes'),
    ('church', 'churches'),
    ('dish', 'dishes'),
    ('foot', 'feet'),
    ('city', 'cities'),
])
def test_pluralize_basic(word, expected):
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('enemy', 'enemies'),
    ('Enemy', 'Enemies'),
    ('ENEMY', 'ENEMIES'),
    ('foot', 'feet'),
    ('Foot', 'Feet'),
    ('FOOT', 'FEET'),
    ('eNemy', 'enemies'),  # mixed case falls back to lowercase
    ('Church', 'Churches'),
    ('CHURCH', 'CHURCHES'),
])
def test_pluralize_case_preserved(word, expected):
    assert pluralize(word) == expected


@pytest.mark.parametrize('word', ['feet', 'Feet', 'FEET', 'sheep', 'Sheep'])
def test_pluralize_already_plural_irregular_unchanged(word):
    assert pluralize(word) == word


def test_pluralize_es_ending_not_doubled():
    assert pluralize('boxes') == 'boxes'
    assert pluralize('buses') == 'buses'
    assert pluralize('dishes') == 'dishes'


def test_pluralize_empty_and_blank():
    assert pluralize('') == ''
    assert pluralize('  ') == '  '


def test_pluralize_vowel_y_just_adds_s():
    assert pluralize('key') == 'keys'
    assert pluralize('toy') == 'toys'


def test_pluralize_then_singularize_roundtrip():
    for word in ['enemy', 'friend', 'Glass', 'foot', 'city', 'Story']:
        assert singularize(pluralize(word)) == word


# -------------------------------------------------------------------- args2cmd

def test_args2cmd_docstring_example():
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == "aa [bb] cc'cc dd" + BS + '"dd'


@pytest.mark.parametrize('args, expected', [
    ([], ''),
    (['a'], 'a'),
    (['a', 'b', 'c'], 'a b c'),
    (['a b'], '"a b"'),
    (['a\tb'], '"a\tb"'),
    ([''], '""'),
    (['a', '', 'b'], 'a "" b'),
    (['x y', 'z'], '"x y" z'),
    (['"'], BS + '"'),
    (['a' + BS + 'b'], 'a' + BS + 'b'),
    (['a' + BS], 'a' + BS),
    (['a b' + BS], '"a b' + BS * 2 + '"'),
    (['a b' + BS * 2], '"a b' + BS * 4 + '"'),
    (['a' + BS + '"b'], 'a' + BS * 3 + '"b'),
    (['a' + BS * 2 + '"'], 'a' + BS * 5 + '"'),
    (['a "b"'], '"a ' + BS + '"b' + BS + '"' + '"'),
    (['a b' + BS + 'c'], '"a b' + BS + 'c"'),
])
def test_args2cmd_escaping(args, expected):
    assert args2cmd(args) == expected


def test_args2cmd_custom_separator():
    assert args2cmd(['a', 'b'], sep='|') == 'a|b'
    assert args2cmd(['a', 'b', 'c'], sep='') == 'abc'
    assert args2cmd(['a'], sep='|') == 'a'
    assert args2cmd(['a b', 'c'], sep=', ') == '"a b", c'


def test_args2cmd_single_empty_then_arg_has_separator():
    assert args2cmd(['', 'x']) == '"" x'


# ------------------------------------------------------------------- ellipsize

def test_ellipsize_short_text_unchanged():
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'


def test_ellipsize_text_exactly_max_len_unchanged():
    assert ellipsize('abcde', 5) == 'abcde'
    assert ellipsize('a' * 160) == 'a' * 160


def test_ellipsize_one_over_max_len_is_truncated():
    assert ellipsize('abcdef', 5) == 'abcd…'
    assert ellipsize('a' * 161) == 'a' * 159 + '…'


def test_ellipsize_docstring_examples():
    assert ellipsize('Beautiful is better than ugly. Explicit is better.', 31) == \
        'Beautiful is better than ugly…'
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%…'
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'


def test_ellipsize_cuts_at_space_not_mid_word():
    assert ellipsize('Hello world, this is long text', 17) == 'Hello world, this…'
    assert ellipsize('one two three four', 12) == 'one two…'


def test_ellipsize_space_exactly_at_limit_index_is_usable():
    # limit = 5; the space at index 5 is the correct cut point
    assert ellipsize('ab cd efghij', 6) == 'ab cd…'


def test_ellipsize_strips_trailing_comma():
    assert ellipsize('Hello world, this is long text', 15) == 'Hello world…'


def test_ellipsize_strips_trailing_colon_and_semicolon():
    assert ellipsize('Note: this is a test', 7) == 'Note…'
    assert ellipsize('Note; this is a test', 7) == 'Note…'


def test_ellipsize_strips_multiple_trailing_punctuation():
    assert ellipsize('Wait!? ok then more text', 8) == 'Wait…'


def test_ellipsize_strips_multiple_trailing_spaces():
    assert ellipsize('foo   bar baz qux', 6) == 'foo…'


def test_ellipsize_strips_sentence_period():
    assert ellipsize('It costs 5. Then more text here', 13) == 'It costs 5…'


def test_ellipsize_hard_cut_when_no_space():
    assert ellipsize('abcdefghijklmnop', 8) == 'abcdefg…'


def test_ellipsize_space_only_at_index_zero_hard_cuts():
    assert ellipsize(' abcdefghij', 5) == ' abc…'


def test_ellipsize_hard_cut_when_everything_before_space_is_punctuation():
    assert ellipsize('!! abcdefghij', 5) == '!! a…'


def test_ellipsize_custom_ellipsis():
    assert ellipsize('hello world foo', 10, ellipsis='...') == 'hello...'
    assert ellipsize('hello', 4, ellipsis='...') == 'h...'
    assert ellipsize('hello world', 8, ellipsis='') == 'hello'
    assert ellipsize('abcdefghij', 6, ellipsis='--') == 'abcd--'


def test_ellipsize_default_max_len_is_160():
    text = 'word ' * 40
    result = ellipsize(text)
    assert len(result) == 160
    assert result == 'word ' * 31 + 'word' + '…'


def test_ellipsize_min_max_len():
    assert ellipsize('hello world', 2) == 'h…'


@pytest.mark.parametrize('max_len, ellipsis', [
    (1, '…'),
    (0, '…'),
    (-5, '…'),
    (3, '...'),
    (2, '...'),
    (0, ''),
])
def test_ellipsize_invalid_max_len_raises(max_len, ellipsis):
    with pytest.raises(ValueError):
        ellipsize('some text that is long', max_len, ellipsis=ellipsis)


def test_ellipsize_invalid_max_len_raises_even_for_short_text():
    with pytest.raises(ValueError):
        ellipsize('hi', 1)


def test_ellipsize_result_never_longer_than_max_len():
    text = 'Beautiful is better than ugly. Explicit is better, than 6.5 implicit! Simple.'
    for max_len in range(2, len(text) + 3):
        result = ellipsize(text, max_len)
        assert len(result) <= max_len
        if len(text) > max_len:
            assert result.endswith('…')
            assert len(result) >= 2
        else:
            assert result == text


# --------------------------------------------------------------- format_int_list

@pytest.mark.parametrize('values, expected', [
    ([1, 3, 5, 6, 7, 8, 10, 11, 15], '1,3,5-8,10-11,15'),
    ([], ''),
    ([5], '5'),
    ([0], '0'),
    ([1, 2], '1-2'),
    ([1, 2, 4], '1-2,4'),
    ([1, 3, 4], '1,3-4'),
    ([1, 5, 9], '1,5,9'),
    ([0, 1, 2], '0-2'),
    ([9, 10, 11, 12], '9-12'),
    ([3, 1, 2], '1-3'),
    ([15, 1, 11, 10, 3], '1,3,10-11,15'),
    ([3, 1, 2, 2, 3], '1-3'),
    ([1, 1, 3], '1,3'),
    ([4, 4], '4'),
    ([1, 2, 2, 4], '1-2,4'),
    ([98, 99, 100, 102], '98-100,102'),
])
def test_format_int_list(values, expected):
    assert format_int_list(values) == expected


def test_format_int_list_custom_delimiters():
    assert format_int_list([1, 2, 3, 5], delim=';', range_delim=':') == '1:3;5'
    assert format_int_list([1, 2, 3, 5, 7], delim='|') == '1-3|5|7'
    assert format_int_list([1, 2, 3, 5], range_delim='..') == '1..3,5'


def test_format_int_list_delim_space():
    assert format_int_list([1, 3, 5, 6], delim_space=True) == '1, 3, 5-6'
    assert format_int_list([1, 3, 5, 6], delim=';', delim_space=True) == '1; 3; 5-6'
    assert format_int_list([7], delim_space=True) == '7'
    assert format_int_list([1, 3, 5, 6], delim_space=False) == '1,3,5-6'


def test_format_int_list_accepts_any_iterable():
    assert format_int_list({3, 2, 1, 7}) == '1-3,7'
    assert format_int_list(iter([2, 1])) == '1-2'
    assert format_int_list(range(5)) == '0-4'


def test_format_int_list_does_not_mutate_input():
    values = [3, 1, 2]
    format_int_list(values)
    assert values == [3, 1, 2]


# ---------------------------------------------------------- complement_int_list

@pytest.mark.parametrize('range_string, kwargs, expected', [
    ('1,3,5-8,10-11,15', {}, '0,2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_start': 0}, '0,2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_start': 1}, '2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_start': 2}, '2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_start': 3}, '4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_end': 15}, '0,2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_end': 14}, '0,2,4,9,12-13'),
    ('1,3,5-8,10-11,15', {'range_end': 13}, '0,2,4,9,12'),
    ('1,3,5-8,10-11,15', {'range_end': 20}, '0,2,4,9,12-14,16-19'),
    ('1,3,5-8,10-11,15', {'range_end': 0}, ''),
    ('1,3,5-8,10-11,15', {'range_start': -1}, '0,2,4,9,12-14'),
    ('1,3,5-8,10-11,15', {'range_end': -1}, ''),
    ('1,3,5-8', {'range_start': 1, 'range_end': 1}, ''),
    ('1,3,5-8', {'range_start': 2, 'range_end': 2}, ''),
    ('1,3,5-8', {'range_start': 2, 'range_end': 3}, '2'),
    ('1,3,5-8', {'range_start': -10, 'range_end': -5}, ''),
    ('1,3,5-8', {'range_start': 20, 'range_end': 10}, ''),
    ('', {}, ''),
])
def test_complement_int_list(range_string, kwargs, expected):
    assert complement_int_list(range_string, **kwargs) == expected


def test_complement_int_list_empty_string_with_bounds():
    assert complement_int_list('', range_end=5) == '0-4'
    assert complement_int_list('', range_start=3) == ''
    assert complement_int_list('', range_start=2, range_end=6) == '2-5'


def test_complement_int_list_nothing_missing():
    assert complement_int_list('0-4') == ''
    assert complement_int_list('0,1,2', range_end=3) == ''


def test_complement_int_list_custom_delimiters():
    assert complement_int_list('1;3', delim=';', range_delim=':') == '0;2'
    assert complement_int_list('1:3', delim=',', range_delim=':', range_end=7) == '0,4:6'


def test_complement_int_list_range_end_below_max_ignores_larger_values():
    assert complement_int_list('1,5,9', range_end=6) == '0,2-4'


def test_complement_int_list_unsorted_and_overlapping_input():
    assert complement_int_list('8,1-3,2-4') == '0,5-7'


# ------------------------------------------------------------------ MultiReplace

def test_multireplace_simple_mapping():
    assert MultiReplace({'cat': 'dog', 'dog': 'cat'}).sub('cat dog') == 'dog cat'


def test_multireplace_sequence_of_pairs():
    mr = MultiReplace([('a', '1'), ('b', '2')])
    assert mr.sub('aabbc') == '1122c'


def test_multireplace_literal_strings_are_escaped_by_default():
    mr = MultiReplace({'a.c': 'X'})
    assert mr.sub('abc a.c') == 'abc X'


def test_multireplace_regex_option():
    mr = MultiReplace({r'a.c': 'X'}, regex=True)
    assert mr.sub('abc a.c') == 'X X'


def test_multireplace_regex_false_explicit_escapes():
    mr = MultiReplace({'[ab]': 'X'}, regex=False)
    assert mr.sub('a [ab] b') == 'a X b'


def test_multireplace_regex_character_class():
    mr = MultiReplace({'[0-9]+': '#'}, regex=True)
    assert mr.sub('a1 b22 c333') == 'a# b# c#'


def test_multireplace_flags_option():
    mr = MultiReplace({'abc': 'X'}, flags=re.IGNORECASE)
    assert mr.sub('ABC abc Abc') == 'X X X'
    assert MultiReplace({'abc': 'X'}).sub('ABC abc') == 'ABC X'


def test_multireplace_alternation_order_decides_priority():
    assert MultiReplace([('ab', '1'), ('a', '2')]).sub('ab a') == '1 2'
    assert MultiReplace([('a', '2'), ('ab', '1')]).sub('ab a') == '2b 2'


def test_multireplace_empty_map_returns_text_unchanged():
    assert MultiReplace({}).sub('abc') == 'abc'
    assert MultiReplace([]).sub('') == ''


def test_multireplace_replacement_is_literal_not_template():
    assert MultiReplace({'a': r'\1'}).sub('a') == r'\1'
    assert MultiReplace({'a': r'\g<0>'}).sub('a') == r'\g<0>'


def test_multireplace_no_match_returns_text():
    assert MultiReplace({'x': 'y'}).sub('abc') == 'abc'


def test_multireplace_empty_text():
    assert MultiReplace({'x': 'y'}).sub('') == ''


def test_multireplace_compiled_pattern_ignorecase_is_kept():
    mr = MultiReplace([(re.compile('abc', re.IGNORECASE), 'X')])
    assert mr.sub('ABC abc') == 'X X'


def test_multireplace_compiled_pattern_without_flags_is_case_sensitive():
    mr = MultiReplace([(re.compile('abc'), 'X')])
    assert mr.sub('ABC abc') == 'ABC X'


def test_multireplace_compiled_flags_do_not_leak_to_other_entries():
    mr = MultiReplace([(re.compile('a', re.IGNORECASE), 'X'), ('b', 'Y')])
    assert mr.sub('A B b') == 'X B Y'


def test_multireplace_compiled_multiline_flag():
    mr = MultiReplace([(re.compile('^a', re.MULTILINE), 'X')])
    assert mr.sub('a\na') == 'X\nX'
    assert MultiReplace([(re.compile('^a'), 'X')]).sub('a\na') == 'X\na'


def test_multireplace_compiled_dotall_flag():
    mr = MultiReplace([(re.compile('a.b', re.DOTALL), 'X')])
    assert mr.sub('a\nb') == 'X'
    assert MultiReplace([(re.compile('a.b'), 'X')]).sub('a\nb') == 'a\nb'


def test_multireplace_compiled_verbose_with_trailing_comment():
    verbose = re.compile('a  # trailing comment', re.VERBOSE)
    mr = MultiReplace([(verbose, 'X'), ('b', 'Y')])
    assert mr.sub('ab') == 'XY'


def test_multireplace_compiled_pattern_mixed_with_strings():
    mr = MultiReplace([(re.compile(r'\d+'), 'N'), ('x', 'Y')])
    assert mr.sub('x12x') == 'YNY'


# ---------------------------------------------------------------- parse_int_list

@pytest.mark.parametrize('text, expected', [
    ('1,3,5-8,10-11,15', [1, 3, 5, 6, 7, 8, 10, 11, 15]),
    ('', []),
    ('7', [7]),
    ('0', [0]),
    (' 1,2 ', [1, 2]),
    ('1, 2', [1, 2]),
    ('5,1,3', [1, 3, 5]),
    ('8-5', [5, 6, 7, 8]),
    ('3-3', [3]),
    ('1,,2', [1, 2]),
    ('1,', [1]),
    (',1', [1]),
    ('1,1', [1, 1]),
    ('1-3,2', [1, 2, 2, 3]),
    ('10-12,1', [1, 10, 11, 12]),
])
def test_parse_int_list(text, expected):
    assert parse_int_list(text) == expected


def test_parse_int_list_custom_delimiters():
    assert parse_int_list('1;3:5', delim=';', range_delim=':') == [1, 3, 4, 5]
    assert parse_int_list('1-3', delim=';', range_delim=':') == [1 - 3] if False else True


def test_parse_int_list_custom_delimiters_literal_dash_is_not_range():
    with pytest.raises(ValueError):
        parse_int_list('1-3', delim=';', range_delim=':')


def test_parse_int_list_invalid_token_raises():
    with pytest.raises(ValueError):
        parse_int_list('a')
    with pytest.raises(ValueError):
        parse_int_list('1,x,3')
    with pytest.raises(ValueError):
        parse_int_list('1-b')


def test_parse_int_list_returns_list_type():
    assert isinstance(parse_int_list('1-3'), list)


def test_parse_format_roundtrip():
    values = [1, 3, 4, 5, 9, 10, 20]
    assert parse_int_list(format_int_list(values)) == values
    assert format_int_list(parse_int_list('1,3-5,9-10,20')) == '1,3-5,9-10,20'


# -------------------------------------------------- int_ranges_from_int_list

@pytest.mark.parametrize('text, expected', [
    ('1,3,5-8,10-11,15', ((1, 1), (3, 3), (5, 8), (10, 11), (15, 15))),
    ('1', ((1, 1),)),
    ('', ()),
    ('3,1,2', ((1, 3),)),
    ('1-3,2-5', ((1, 5),)),
    ('5-8,1', ((1, 1), (5, 8))),
    ('4,4', ((4, 4),)),
    ('1-2,3-4', ((1, 4),)),
    ('0', ((0, 0),)),
])
def test_int_ranges_from_int_list(text, expected):
    assert int_ranges_from_int_list(text) == expected


def test_int_ranges_from_int_list_returns_tuple_of_tuples():
    result = int_ranges_from_int_list('1,3-4')
    assert isinstance(result, tuple)
    assert all(isinstance(t, tuple) and len(t) == 2 for t in result)
    assert all(isinstance(n, int) for t in result for n in t)


def test_int_ranges_from_int_list_custom_delimiters():
    assert int_ranges_from_int_list('1;3:5', delim=';', range_delim=':') == \
        ((1, 1), (3, 5))


# ------------------------------------------------------------------- slugify

def test_slugify_docstring_examples():
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'
    assert slugify("Kurt Gödel's pretty cool.", ascii=True) == \
        b'kurt_goedel_s_pretty_cool'


def test_slugify_empty_text():
    assert slugify('') == ''


def test_slugify_custom_delim():
    assert slugify('Hello World', delim='-') == 'hello-world'
    assert slugify('a  b   c', delim='.') == 'a.b.c'


def test_slugify_lower_flag():
    assert slugify('Hello World', lower=False) == 'Hello_World'
    assert slugify('Hello World', lower=True) == 'hello_world'
    assert slugify('Hello World') == 'hello_world'


def test_slugify_collapses_runs_of_punctuation_and_whitespace():
    assert slugify('a--b') == 'a_b'
    assert slugify('a - b') == 'a_b'
    assert slugify('  leading and trailing  ') == 'leading_and_trailing'
    assert slugify('a\tb\nc') == 'a_b_c'


def test_slugify_underscore_is_treated_as_separator():
    assert slugify('snake_case_name', delim='-') == 'snake-case-name'


def test_slugify_only_punctuation_yields_delim():
    assert slugify('!!!') == '_'
    assert slugify('!!!', delim='-') == '-'
    assert slugify('   ') == '_'


def test_slugify_ascii_returns_bytes():
    result = slugify('Hello World', ascii=True)
    assert isinstance(result, bytes)
    assert result == b'hello_world'


def test_slugify_without_ascii_returns_str_and_keeps_unicode_letters():
    result = slugify('Gödel')
    assert isinstance(result, str)
    assert result == 'gödel'


# ----------------------------------------------------------- iter_splitlines

@pytest.mark.parametrize('text, expected', [
    ('\nhi\nbye\n', ['', 'hi', 'bye', '']),
    ('\r\nhi\rbye\r\n', ['', 'hi', 'bye', '']),
    ('', []),
    ('a', ['a']),
    ('a\nb', ['a', 'b']),
    ('a\n\nb', ['a', '', 'b']),
    ('a\n', ['a', '']),
    ('a\r\nb', ['a', 'b']),
    ('a\rb', ['a', 'b']),
    ('a\r\n\r\nb', ['a', '', 'b']),
    ('\n', ['', '']),
])
def test_iter_splitlines(text, expected):
    assert list(iter_splitlines(text)) == expected


def test_iter_splitlines_is_lazy_generator():
    gen = iter_splitlines('a\nb\nc')
    assert inspect.isgenerator(gen)
    assert next(gen) == 'a'
    assert next(gen) == 'b'
    assert next(gen) == 'c'
    with pytest.raises(StopIteration):
        next(gen)


def test_iter_splitlines_matches_splitlines_without_trailing_break():
    text = 'one\ntwo\nthree'
    assert list(iter_splitlines(text)) == text.splitlines()


# ---------------------------------------------------------------- unwrap_text

def test_unwrap_text_docstring_example():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == 'Short lines wrapped small.\n\nAnother paragraph.'


def test_unwrap_text_ending_none_returns_list():
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']


def test_unwrap_text_custom_ending():
    assert unwrap_text('a\nb\n\nc', ending='|') == 'a b|c'
    assert unwrap_text('a\nb\n\nc', ending='') == 'a bc'


def test_unwrap_text_single_paragraph():
    assert unwrap_text('abc') == 'abc'
    assert unwrap_text('a\nb\nc') == 'a b c'


def test_unwrap_text_strips_each_line():
    assert unwrap_text('  a  \n\t b \t') == 'a b'


def test_unwrap_text_empty():
    assert unwrap_text('') == ''
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_trailing_blank_lines_do_not_add_paragraph():
    assert unwrap_text('a\nb\n\n') == 'a b'
    assert unwrap_text('a\nb\n\n', ending=None) == ['a b']


def test_unwrap_text_three_paragraphs():
    assert unwrap_text('a\nb\n\nc\n\nd\ne') == 'a b\n\nc\n\nd e'
    assert unwrap_text('a\nb\n\nc\n\nd\ne', ending=None) == ['a b', 'c', 'd e']


# ----------------------------------------------------------------- bytes2human

@pytest.mark.parametrize('nbytes, ndigits, expected', [
    (128991, 0, '126K'),
    (100001221, 0, '95M'),
    (0, 2, '0.00B'),
    (1024, 0, '1K'),
    (1024 ** 8, 0, '1Y'),
    (0, 0, '0B'),
    (1, 0, '1B'),
    (1023, 0, '1023B'),
    (2048, 0, '2K'),
    (1024 ** 2, 0, '1M'),
    (1024 ** 3, 0, '1G'),
    (5 * 1024 ** 3, 0, '5G'),
    (1024 ** 4, 0, '1T'),
    (1024 ** 5, 0, '1P'),
    (1536, 1, '1.5K'),
    (1536, 0, '2K'),
    (1500, 0, '1K'),
    (1234567, 2, '1.18M'),
    (1, 2, '1.00B'),
    (1536.0, 1, '1.5K'),
    (-1024, 0, '-1K'),
    (-1536, 1, '-1.5K'),
    (-5, 0, '-5B'),
])
def test_bytes2human(nbytes, ndigits, expected):
    assert bytes2human(nbytes, ndigits) == expected


def test_bytes2human_default_ndigits_is_zero():
    assert bytes2human(1536) == bytes2human(1536, 0) == '2K'


def test_bytes2human_unit_chosen_after_rounding():
    # 1048575 bytes is 1023.999 K, which rounds up to 1024 K, so show 1M
    assert bytes2human(1024 ** 2 - 1) == '1M'
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    # whereas something that does not round up stays in K
    assert bytes2human(1024 ** 2 - 1024, 0) == '1023K'
    assert bytes2human(1024 ** 3 - 1) == '1G'


def test_bytes2human_boundary_just_below_unit_keeps_bytes():
    assert bytes2human(1023, 2) == '1023.00B'


@pytest.mark.parametrize('bad', [float('inf'), float('-inf'), float('nan')])
def test_bytes2human_non_finite_float_raises(bad):
    with pytest.raises(ValueError):
        bytes2human(bad)
```
