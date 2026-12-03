```python
import inspect
import socket

import pytest

from boltons import urlutils
from boltons.urlutils import URL, find_all_links, unquote


# ---------------------------------------------------------------- unquote

class _DecodeRecorder(bytes):
    log = None

    def decode(self, *args, **kwargs):
        type(self).log.append((args, kwargs))
        return bytes.decode(self, *args, **kwargs)


def _recording_bytes(log, payload):
    class Rec(_DecodeRecorder):
        pass

    Rec.log = log
    return Rec(payload)


def _decode_args(log):
    """Normalize recorded decode calls to (encoding, errors) pairs."""
    out = []
    for args, kwargs in log:
        enc = args[0] if args else kwargs.get('encoding', 'utf-8')
        err = args[1] if len(args) > 1 else kwargs.get('errors', 'strict')
        out.append((enc, err))
    return out


def test_z_unquote_signature_defaults_are_exact_strings():
    params = inspect.signature(unquote).parameters
    assert params['encoding'].default == 'utf-8'
    assert params['encoding'].default != 'UTF-8'
    assert params['errors'].default == 'replace'


def test_z_unquote_default_encoding_reaches_decode_unchanged(monkeypatch):
    log = []
    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: _recording_bytes(log, b'\xe2\x82\xac'))
    assert unquote('%E2%82%AC') == '€'
    assert _decode_args(log) == [('utf-8', 'replace')]


def test_z_unquote_none_encoding_becomes_lowercase_utf8(monkeypatch):
    log = []
    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: _recording_bytes(log, b'abc'))
    assert unquote('%61', encoding=None) == 'abc'
    assert _decode_args(log) == [('utf-8', 'replace')]
    assert _decode_args(log)[0][0] != 'UTF-8'


def test_z_unquote_none_encoding_and_none_errors_exact(monkeypatch):
    log = []
    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: _recording_bytes(log, b'abc'))
    unquote('x%61y', encoding=None, errors=None)
    assert _decode_args(log) == [('utf-8', 'replace')]


# ---------------------------------------------------------------- get_authority

class _FakeBytes(bytes):
    log = None

    def decode(self, *args, **kwargs):
        type(self).log.append(('decode', args, kwargs))
        return bytes.decode(self, *args, **kwargs)


class _FakeHost(str):
    log = None
    bytes_cls = None

    def encode(self, *args, **kwargs):
        type(self).log.append(('encode', args, kwargs))
        return type(self).bytes_cls(str.encode(self, *args, **kwargs))


class _FakeURL:
    username = None
    password = None
    family = None
    port = None
    default_port = None


def _names(entry):
    kind, args, kwargs = entry
    return kind, (args[0] if args else next(iter(kwargs.values())))


def test_z_get_authority_full_quote_codec_names_are_exact():
    log = []

    class B(_FakeBytes):
        pass

    class H(_FakeHost):
        pass

    B.log = log
    H.log = log
    H.bytes_cls = B

    fake = _FakeURL()
    fake.host = H('example.com')
    res = URL.get_authority(fake, full_quote=True)
    assert res == 'example.com'
    assert [_names(e) for e in log] == [('encode', 'idna'),
                                        ('decode', 'ascii')]


def test_z_get_authority_full_quote_with_port_and_idna_host():
    fake = _FakeURL()
    fake.host = 'bücher.example'
    fake.port = 8080
    fake.default_port = 80
    assert URL.get_authority(fake, full_quote=True) == \
        'xn--bcher-kva.example:8080'
    assert URL.get_authority(fake, full_quote=False) == \
        'bücher.example:8080'


def test_z_get_authority_full_quote_ipv6_skips_idna():
    fake = _FakeURL()
    fake.host = '::1'
    fake.family = socket.AF_INET6
    assert URL.get_authority(fake, full_quote=True) == '[::1]'


# ---------------------------------------------------------------- find_all_links

def _urls_to_text(res):
    return [u.to_text() for u in res if isinstance(u, URL)]


@pytest.mark.parametrize('text, expected', [
    ('see http://a.com/x then', 'http://a.com/x'),
    ('Visit https://boltons.rtfd.org!', 'https://boltons.rtfd.org'),
    ('Go to http://example.com/a. Then stop', 'http://example.com/a'),
    ('http://a.com/x', 'http://a.com/x'),
    ('x http://a.com/x?q=1&r=2#f y', 'http://a.com/x?q=1&r=2#f'),
])
def test_z_find_all_links_url_text_is_exact_link(text, expected):
    res = find_all_links(text)
    assert _urls_to_text(res) == [expected]
    res = find_all_links(text, with_text=True)
    assert _urls_to_text(res) == [expected]


@pytest.mark.parametrize('text', [
    'see http://a.com/x, then',
    'see http://a.com/x; then',
    '(http://a.com/x) then',
    '"http://a.com/x" then',
    '<http://a.com/x> then',
    "'http://a.com/x' then",
    '[http://a.com/x] then',
    'see http://a.com/x? then',
    'see http://a.com/x: then',
])
def test_z_find_all_links_link_text_stays_inside_source_text(text):
    res = find_all_links(text, with_text=True)
    urls = [x for x in res if isinstance(x, URL)]
    assert len(urls) == 1
    link = urls[0].to_text()
    assert link in text
    assert link.startswith('http://a.com/x')
    # nothing from outside the matched span leaks into the URL object
    assert urls[0].host == 'a.com'
    assert urls[0].path == '/x' or urls[0].path.startswith('/x')
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


def test_z_find_all_links_schemeless_text_is_prefixed_exactly():
    res = find_all_links('see www.example.com/a, ok', with_text=True)
    urls = [x for x in res if isinstance(x, URL)]
    assert len(urls) == 1
    assert urls[0].scheme == 'https'
    assert urls[0].host == 'www.example.com'
    assert urls[0].to_text().startswith('https://www.example.com/a')
    assert urls[0].to_text().count('://') == 1


def test_z_find_all_links_scheme_filter_with_text_keeps_exact_slice():
    text = 'pre http://a.com/x, mid https://b.com/y post'
    res = find_all_links(text, with_text=True, schemes=['https'])
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text
    assert [u.host for u in res if isinstance(u, URL)] == ['b.com']
```
