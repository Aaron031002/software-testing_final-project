"""INV-02: arms/B/rep1/test_strutils.py::test_ellipsize_result_never_exceeds_max_len[30-a, b, c, d, e, f, g, h]"""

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
