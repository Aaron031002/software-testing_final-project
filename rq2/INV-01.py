"""INV-01: arms/B/rep1/test_strutils.py::test_ellipsize_never_cuts_mid_word_when_space_available"""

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

def test_ellipsize_never_cuts_mid_word_when_space_available():
    result = ellipsize('hello wonderful world', 15)
    assert result == 'hello…' or result == 'hello wonderful…'
    assert result == 'hello wonderful…'
