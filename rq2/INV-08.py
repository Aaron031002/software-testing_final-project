"""INV-08: arms/B/rep2/test_strutils.py::test_pluralize_basic[quiz-quizes]"""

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
