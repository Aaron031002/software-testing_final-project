"""INV-09: arms/B/rep2/test_strutils.py::test_pluralize_singularize_roundtrip"""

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

def test_pluralize_singularize_roundtrip():
    for w in ['friend', 'enemy', 'foot', 'church', 'dish']:
        assert singularize(pluralize(w)) == w
