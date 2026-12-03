"""INV-16: arms/B/rep3/test_strutils.py::test_pluralize_basic[quiz-quizes]"""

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
