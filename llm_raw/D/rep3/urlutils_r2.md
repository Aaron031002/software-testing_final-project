```python
import inspect
import re

import pytest

from boltons import urlutils
from boltons.urlutils import (
    URL,
    URLParseError,
    find_all_links,
    parse_url,
    unquote,
    unquote_to_bytes,
)


# ---------------------------------------------------------------- parse_url

def test_y_parse_url_unparseable_raises_with_exact_message(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as ei:
        parse_url('some text')
    assert str(ei.value) == "could not parse url: 'some text'"


def test_y_parse_url_unparseable_message_uses_repr_of_text(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as ei:
        parse_url('a b')
    msg = str(ei.value)
    assert msg.startswith('could not parse url: ')
    assert msg.endswith("'a b'")
    assert msg == msg.lower() or "'a b'" in msg
    assert 'XX' not in msg
    assert 'COULD' not in msg


# ---------------------------------------------------------------- unquote

def test_y_unquote_default_encoding_is_lowercase_utf8():
    sig = inspect.signature(unquote)
    assert sig.parameters['encoding'].default == 'utf-8'
    assert sig.parameters['errors'].default == 'replace'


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


def test_y_unquote_passes_given_encoding_and_errors_through(monkeypatch):
    calls = []

    class Rec(_RecBytes):
        pass

    Rec.calls = calls

    monkeypatch.setattr(urlutils, 'unquote_to_bytes',
                        lambda s: Rec(b'abc'))
    unquote('%61', encoding='latin-1', errors='ignore')
    assert calls == [('latin-1', 'ignore')]


# ---------------------------------------------------------------- unquote_to_bytes

class _RecStr(str):
    seen = None

    def encode(self, encoding='utf-8', errors='strict'):
        type(self).seen.append(encoding)
        return str.encode(self, encoding, errors)


def test_y_unquote_to_bytes_encodes_str_with_exact_utf8_name():
    seen = []

    class S(_RecStr):
        pass

    S.seen = seen
    assert unquote_to_bytes(S('a%20b')) == b'a b'
    assert seen == ['utf-8']


# ---------------------------------------------------------------- get_authority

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


# ---------------------------------------------------------------- find_all_links

@pytest.mark.parametrize('text, expected', [
    ('see http://a.com/x, then', 'http://a.com/x'),
    ('see http://a.com/x; then', 'http://a.com/x'),
    ('see http://a.com/x? then', 'http://a.com/x'),
    ('(http://a.com/x) then', 'http://a.com/x'),
    ('"http://a.com/x" then', 'http://a.com/x'),
])
def test_y_find_all_links_url_text_matches_surrounding_text(text, expected):
    res = find_all_links(text)
    assert len(res) == 1
    assert res[0].host == 'a.com'
    assert res[0].scheme == 'http'
    assert res[0].to_text().startswith('http://a.com/x')
    assert not res[0].to_text().startswith('(')
    assert not res[0].to_text().startswith('"')


def test_y_find_all_links_with_text_roundtrips_around_punctuation():
    text = 'x (http://a.com/x) and "www.b.com/y" end.'
    res = find_all_links(text, with_text=True)
    strings = [x for x in res if isinstance(x, str)]
    urls = [x for x in res if isinstance(x, URL)]
    assert [u.host for u in urls] == ['a.com', 'www.b.com']
    assert strings[0] == 'x ('
    assert strings[-1].endswith('end.')
    assert urls[0].scheme == 'http'
    assert urls[1].scheme == 'https'
```
