"""INV-30: arms/D/rep3/test_urlutils_r2.py::test_y_get_authority_full_quote_uses_exact_codec_names"""

from boltons.urlutils import (
    URL,
    URLParseError,
    find_all_links,
    parse_url,
    unquote,
    unquote_to_bytes,
)

class _RecIdnaBytes(bytes):
    seen = None

    def decode(self, encoding='utf-8', errors='strict'):
        type(self).seen.append(('decode', encoding))
        return bytes.decode(self, encoding, errors)

class _RecHost(str):
    seen = None
    bytes_cls = None

    def encode(self, encoding='utf-8', errors='strict'):
        type(self).seen.append(('encode', encoding))
        return type(self).bytes_cls(str.encode(self, encoding, errors))

def test_y_get_authority_full_quote_uses_exact_codec_names():
    seen = []

    class B(_RecIdnaBytes):
        pass

    class H(_RecHost):
        pass

    B.seen = seen
    H.seen = seen
    H.bytes_cls = B

    url = URL('http://example.com/')
    url.host = H('example.com')
    assert url.get_authority(full_quote=True) == 'example.com'
    assert seen == [('encode', 'idna'), ('decode', 'ascii')]
