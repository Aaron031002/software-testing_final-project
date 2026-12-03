"""INV-14: arms/B/rep2/test_urlutils.py::test_to_text_percent_encoded_path_roundtrip"""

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

def test_to_text_percent_encoded_path_roundtrip():
    assert URL('http://example.com/a%20b').to_text() == \
        'http://example.com/a%20b'
