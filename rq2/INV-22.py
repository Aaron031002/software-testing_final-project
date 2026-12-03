"""INV-22: arms/D/rep1/test_urlutils_r1.py::test_find_all_links_no_default_scheme_text_between_links_r1"""

from boltons.urlutils import (
    URL,
    URLParseError,
    find_all_links,
    parse_host,
    parse_qsl,
    parse_url,
    register_scheme,
    unquote,
)

def test_find_all_links_no_default_scheme_text_between_links_r1():
    text = 'a www.example.com b http://x.org/ c'
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert len(res) == 3
    assert res[0] == 'a www.example.com b '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'http://x.org/'
    assert res[2] == ' c'
