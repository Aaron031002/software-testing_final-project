"""INV-12: arms/B/rep2/test_urlutils.py::test_find_all_links_default_scheme_applied"""

from boltons.urlutils import (
    URL,
    URLParseError,
    find_all_links,
    parse_host,
    parse_qsl,
    parse_url,
    register_scheme,
    resolve_path_parts,
    unquote,
    unquote_to_bytes,
)

def test_find_all_links_default_scheme_applied():
    res = find_all_links('see example.com now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'example.com'
    res = find_all_links('see example.com now', default_scheme='ftp')
    assert len(res) == 1
    assert res[0].scheme == 'ftp'
