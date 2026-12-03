"""INV-13: arms/B/rep2/test_urlutils.py::test_parse_url_relative_path"""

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

def test_parse_url_relative_path():
    res = parse_url('url')
    assert res['path'] == 'url'
    assert res['host'] is None
    assert res['port'] is None
    assert not res['scheme']
