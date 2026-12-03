"""INV-10: arms/B/rep2/test_strutils.py::test_singularize_idempotent_on_results"""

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

def test_singularize_idempotent_on_results():
    for w in ['glasses', 'chances', 'cities', 'buses']:
        once = singularize(w)
        assert singularize(once) == once
