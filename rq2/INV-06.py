"""INV-06: arms/B/rep2/test_strutils.py::test_ellipsize_leading_space_falls_back_to_hard_cut"""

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

def test_ellipsize_leading_space_falls_back_to_hard_cut():
    # the only space is at index 0 -> no usable boundary
    assert ellipsize(' hello world', 8) == ' hello ' + ELL
