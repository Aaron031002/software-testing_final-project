"""INV-07: arms/B/rep2/test_strutils.py::test_ellipsize_strips_semicolon_and_colon"""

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

def test_ellipsize_strips_semicolon_and_colon():
    assert ellipsize('abc; def ghijklmnop', 9) == 'abc' + ELL
    assert ellipsize('abc: def ghijklmnop', 9) == 'abc' + ELL
