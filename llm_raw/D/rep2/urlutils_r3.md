```python
import boltons.urlutils as urlutils
from boltons.urlutils import URL, unquote, unquote_to_bytes


class _SpyBytes(bytes):
    """bytes that records the codec name passed to decode()."""
    calls = None

    def decode(self, encoding='utf-8', errors='strict'):
        type(self).calls.append(encoding)
        return bytes.decode(bytes(self), encoding, errors)


class _SpyStr(str):
    """str that records the codec name passed to encode()."""
    enc_calls = None
    dec_calls = None

    def encode(self, encoding='utf-8', errors='strict'):
        type(self).enc_calls.append(encoding)
        real = str.encode(str(self), encoding, errors)
        return _SpyIdnaBytes(real)


class _SpyIdnaBytes(bytes):
    def decode(self, encoding='utf-8', errors='strict'):
        _SpyStr.dec_calls.append(encoding)
        return bytes.decode(bytes(self), encoding, errors)


def test_unquote_default_encoding_is_lowercase_utf8(monkeypatch):
    calls = []
    _SpyBytes.calls = calls
    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: _SpyBytes(b'A'))
    assert unquote('%41') == 'A'
    assert calls == ['utf-8']


def test_unquote_none_encoding_falls_back_to_lowercase_utf8(monkeypatch):
    calls = []
    _SpyBytes.calls = calls
    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: _SpyBytes(b'A'))
    assert unquote('%41', encoding=None) == 'A'
    assert calls == ['utf-8']


def test_unquote_to_bytes_encodes_str_with_lowercase_utf8():
    calls = []

    class Spy(str):
        def encode(self, encoding='utf-8', errors='strict'):
            calls.append(encoding)
            return str.encode(str(self), encoding, errors)

    assert unquote_to_bytes(Spy('a%20b')) == b'a b'
    assert calls == ['utf-8']


def test_get_authority_full_quote_uses_lowercase_idna_and_ascii():
    _SpyStr.enc_calls = []
    _SpyStr.dec_calls = []
    url = URL('http://example.com/')
    url.host = _SpyStr('example.com')
    assert url.get_authority(full_quote=True) == 'example.com'
    assert _SpyStr.enc_calls == ['idna']
    assert _SpyStr.dec_calls == ['ascii']
```
