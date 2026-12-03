"""INV-31: arms/D/rep3/test_urlutils_r2.py::test_y_unquote_none_encoding_falls_back_to_exact_utf8"""

from boltons import urlutils

from boltons.urlutils import (
    URL,
    URLParseError,
    find_all_links,
    parse_url,
    unquote,
    unquote_to_bytes,
)

class _RecBytes(bytes):
    calls = None

    def decode(self, encoding='utf-8', errors='strict'):
        type(self).calls.append((encoding, errors))
        return bytes.decode(self, encoding, errors)

def test_y_unquote_none_encoding_falls_back_to_exact_utf8(monkeypatch):
    calls = []

    class Rec(_RecBytes):
        pass

    Rec.calls = calls

    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: Rec(b'\xe2\x82\xac'))
    res = unquote('a%E2%82%AC', encoding=None, errors=None)
    assert res == 'a€'
    assert calls == [('utf-8', 'replace')]
