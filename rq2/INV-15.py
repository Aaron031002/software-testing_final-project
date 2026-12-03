"""INV-15: arms/B/rep3/test_strutils.py::test_ellipsize_cuts_at_space_not_mid_word"""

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

def test_ellipsize_cuts_at_space_not_mid_word():
    assert ellipsize('Hello world, this is long text', 17) == 'Hello world, this…'
    assert ellipsize('one two three four', 12) == 'one two…'
