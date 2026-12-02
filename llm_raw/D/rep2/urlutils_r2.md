```python
import re

import pytest

import boltons.urlutils as urlutils
from boltons.urlutils import (
    NO_NETLOC_SCHEMES,
    SCHEME_PORT_MAP,
    URL,
    URLParseError,
    find_all_links,
    parse_url,
    register_scheme,
)


@pytest.fixture
def scheme_tables_snapshot():
    saved_map = dict(SCHEME_PORT_MAP)
    saved_no = set(NO_NETLOC_SCHEMES)
    yield
    SCHEME_PORT_MAP.clear()
    SCHEME_PORT_MAP.update(saved_map)
    NO_NETLOC_SCHEMES.clear()
    NO_NETLOC_SCHEMES.update(saved_no)


# ------------------------------------------------------------ find_all_links

@pytest.mark.parametrize('text', [
    '(https://a.example.com/x)',
    '"http://b.example.org/y"',
    '<http://c.example.net/z>',
    'x\nhttp://d.example.com/\n',
    'see\thttp://e.example.com/p now',
    'a,http://f.example.com/q;b',
])
def test_find_all_links_url_text_matches_reported_span(text):
    res = find_all_links(text, with_text=True)
    urls = [x for x in res if isinstance(x, URL)]
    assert len(urls) == 1
    for u in urls:
        assert u.to_text() in text
        assert u.to_text() == u.to_text().strip()
        assert u.scheme in ('http', 'https')
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


@pytest.mark.parametrize('text', [
    '(https://a.example.com/x)',
    '"http://b.example.org/y"',
    '<http://c.example.net/z>',
])
def test_find_all_links_url_has_no_wrapping_characters(text):
    urls = find_all_links(text)
    assert len(urls) == 1
    out = urls[0].to_text()
    assert not out.startswith(('(', '"', '<'))
    assert not out.endswith((')', '"', '>'))


# ----------------------------------------------------------------- parse_url

def test_parse_url_regex_mismatch_message_exact(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as excinfo:
        parse_url('abc')
    assert str(excinfo.value) == "could not parse url: 'abc'"


def test_parse_url_regex_mismatch_message_includes_text(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as excinfo:
        parse_url('http://x.example/')
    assert str(excinfo.value) == "could not parse url: 'http://x.example/'"


def test_parse_url_bad_port_message_exact():
    with pytest.raises(URLParseError) as excinfo:
        parse_url('http://example.com:abc/')
    assert str(excinfo.value) == "expected integer for port, not 'abc'"


def test_parse_url_bad_port_message_exact_other_value():
    with pytest.raises(URLParseError) as excinfo:
        parse_url('http://example.com:12x/')
    assert str(excinfo.value) == "expected integer for port, not '12x'"


# ------------------------------------------------------------ register_scheme

def test_register_scheme_bad_port_message_exact(scheme_tables_snapshot):
    with pytest.raises(ValueError) as excinfo:
        register_scheme('zzrproto1', uses_netloc=True, default_port='abc')
    assert str(excinfo.value) == (
        "default_port expected integer or None, not 'abc'")


def test_register_scheme_bad_uses_netloc_message_exact(scheme_tables_snapshot):
    with pytest.raises(ValueError) as excinfo:
        register_scheme('zzrproto2', uses_netloc='yes')
    assert str(excinfo.value) == 'uses_netloc expected True, False, or None'
    assert 'zzrproto2' not in SCHEME_PORT_MAP
    assert 'zzrproto2' not in NO_NETLOC_SCHEMES
```
