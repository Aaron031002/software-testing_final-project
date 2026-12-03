"""INV-03: arms/B/rep1/test_strutils.py::test_pluralize_then_singularize_round_trip[church]"""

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

@pytest.mark.parametrize('word', ['city', 'cat', 'class', 'foot', 'party',
                                  'church', 'City', 'FOOT'])
def test_pluralize_then_singularize_round_trip(word):
    assert singularize(pluralize(word)) == word
