"""INV-20: arms/C/rep3/test_strutils.py::test_singularize_vowel_before_ys_or_ies[cookies-cookie]"""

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
