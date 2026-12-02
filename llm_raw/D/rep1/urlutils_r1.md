```python
import socket

import pytest

from boltons import urlutils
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


@pytest.fixture
def restore_schemes_r1():
    """Snapshot and restore the global scheme tables."""
    port_map = dict(urlutils.SCHEME_PORT_MAP)
    no_netloc = set(urlutils.NO_NETLOC_SCHEMES)
    try:
        yield
    finally:
        urlutils.SCHEME_PORT_MAP.clear()
        urlutils.SCHEME_PORT_MAP.update(port_map)
        urlutils.NO_NETLOC_SCHEMES.clear()
        urlutils.NO_NETLOC_SCHEMES.update(no_netloc)


# ------------------------------------------------------------ find_all_links

def test_find_all_links_no_default_scheme_keeps_text_r1():
    text = 'see www.example.com now'
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert res == [text]


def test_find_all_links_no_default_scheme_text_between_links_r1():
    text = 'a www.example.com b http://x.org/ c'
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert len(res) == 3
    assert res[0] == 'a www.example.com b '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'http://x.org/'
    assert res[2] == ' c'


def test_find_all_links_broken_port_with_text_keeps_text_r1():
    text = 'bad http://a.com:xyz/ tail'
    res = find_all_links(text, with_text=True)
    flat = ''.join(r if isinstance(r, str) else r.to_text() for r in res)
    assert flat == text


def test_find_all_links_schemeless_with_text_structure_r1():
    res = find_all_links('see www.example.com now', with_text=True)
    assert len(res) == 3
    assert res[0] == 'see '
    assert isinstance(res[1], URL)
    assert res[1].scheme == 'https'
    assert res[1].host == 'www.example.com'
    assert res[2] == ' now'


# ---------------------------------------------------------------- parse_host

def test_parse_host_invalid_ipv6_message_r1():
    with pytest.raises(URLParseError, match=r"^invalid IPv6 host: '::zz' \("):
        parse_host('[::zz]')


def test_parse_host_closing_bracket_only_is_name_r1():
    assert parse_host('a]') == (None, 'a]')
    assert parse_host('example.com]') == (None, 'example.com]')


def test_parse_host_brackets_without_colon_is_name_r1():
    assert parse_host('[abc]') == (None, '[abc]')


def test_parse_host_colon_without_brackets_is_name_r1():
    assert parse_host('a:b') == (None, 'a:b')


# ----------------------------------------------------------------- parse_url

def test_parse_url_port_error_message_r1():
    with pytest.raises(URLParseError,
                       match=r"^expected integer for port, not 'abc'$"):
        parse_url('http://example.com:abc/')


def test_parse_url_stray_closing_bracket_in_port_raises_r1():
    with pytest.raises(URLParseError,
                       match=r"^expected integer for port, not '1\]'$"):
        parse_url('http://a:1]/')


def test_parse_url_double_closing_bracket_reports_port_r1():
    with pytest.raises(URLParseError,
                       match=r"^expected integer for port, not "):
        parse_url('http://[::1]]/')


# ----------------------------------------------------------------- parse_qsl

def test_parse_qsl_empty_pair_does_not_stop_r1():
    assert parse_qsl('a=1&&b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1;;b=2&&c=3') == [('a', '1'), ('b', '2'), ('c', '3')]
    assert parse_qsl('&a=1') == [('a', '1')]


def test_parse_qsl_encoding_applies_to_key_r1():
    assert parse_qsl('k%E9=1', encoding='latin-1') == [('ké', '1')]


def test_parse_qsl_encoding_applies_to_value_r1():
    assert parse_qsl('a=v%E9', encoding='latin-1') == [('a', 'vé')]


def test_parse_qsl_encoding_key_and_value_r1():
    assert parse_qsl('k%E9=v%E9', encoding='latin-1') == [
        ('ké', 'vé')]
    assert parse_qsl('k%C3%A9=v%C3%A9') == [('ké', 'vé')]


# ------------------------------------------------------------------- unquote

def test_unquote_multiple_non_ascii_segments_r1():
    s = 'a%41é b%42ü c%43'
    assert unquote(s) == 'aAé bBü cC'


def test_unquote_non_ascii_between_escapes_r1():
    s = '%41é%42ü%43ñ%44'
    assert unquote(s) == 'AéBüCñD'


# ----------------------------------------------------------- register_scheme

def test_register_scheme_bad_port_message_r1(restore_schemes_r1):
    with pytest.raises(
            ValueError,
            match=r"^default_port expected integer or None, not 'abc'$"):
        register_scheme('zzmsg1', uses_netloc=True, default_port='abc')


def test_register_scheme_no_netloc_port_message_r1(restore_schemes_r1):
    with pytest.raises(
            ValueError,
            match=r"^unexpected default port while specifying "
                  r"non-netloc scheme: 80$"):
        register_scheme('zzmsg2', uses_netloc=False, default_port=80)


def test_register_scheme_bad_uses_netloc_message_r1(restore_schemes_r1):
    with pytest.raises(
            ValueError,
            match=r"^uses_netloc expected True, False, or None$"):
        register_scheme('zzmsg3', uses_netloc='yes')


# ------------------------------------------------------------------- to_text

def test_to_text_default_is_not_full_quote_r1():
    url = URL('http://example.com/café')
    assert url.to_text() == 'http://example.com/café'
    assert url.to_text(full_quote=False) == 'http://example.com/café'


def test_to_text_full_quote_idna_host_r1():
    url = URL('http://bücher.example/')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.example/'
    assert url.to_text() == 'http://bücher.example/'


def test_to_text_full_quote_query_r1():
    url = URL('http://a.com/?q=café')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert '%C3%A9' in quoted


def test_to_text_fragment_quoting_follows_flag_r1():
    url = URL('http://a.com/#café')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert quoted.endswith('#caf%C3%A9')
    assert url.to_text(full_quote=False).endswith('#café')
    assert url.to_text().endswith('#café')


def test_to_text_netloc_scheme_path_without_authority_r1():
    assert URL('http:/x').to_text() == 'http:///x'
    url = URL('http:')
    url.path_parts = ('', 'x')
    assert url.to_text() == 'http:///x'


def test_to_text_double_slash_path_without_authority_r1():
    url = URL('http:')
    url.path_parts = ('', '', 'x')
    assert url.to_text() == 'http://x'


# ------------------------------------------------------------- get_authority

def test_get_authority_default_is_not_idna_r1():
    url = URL('http://bücher.example/')
    assert url.get_authority() == 'bücher.example'
    assert url.get_authority(with_userinfo=True) == 'bücher.example'
```
