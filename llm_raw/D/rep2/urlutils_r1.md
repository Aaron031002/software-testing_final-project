```python
import re

import pytest

from boltons.urlutils import (
    NO_NETLOC_SCHEMES,
    SCHEME_PORT_MAP,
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
def scheme_tables_restored():
    saved_map = dict(SCHEME_PORT_MAP)
    saved_no = set(NO_NETLOC_SCHEMES)
    yield
    SCHEME_PORT_MAP.clear()
    SCHEME_PORT_MAP.update(saved_map)
    NO_NETLOC_SCHEMES.clear()
    NO_NETLOC_SCHEMES.update(saved_no)


# ---------------------------------------------------------------- parse_host

def test_parse_host_invalid_ipv6_message():
    with pytest.raises(URLParseError, match=r"invalid IPv6 host: '::zz'"):
        parse_host('[::zz]')


def test_parse_host_trailing_bracket_only_is_a_name():
    assert parse_host('abc]') == (None, 'abc]')
    assert parse_host('a:b]') == (None, 'a:b]')


def test_parse_host_colon_without_brackets_is_a_name():
    assert parse_host('a:b') == (None, 'a:b')
    assert parse_host('::1') == (None, '::1')


# ----------------------------------------------------------------- parse_url

def test_parse_url_bad_port_message():
    with pytest.raises(URLParseError,
                       match=r"expected integer for port, not 'abc'"):
        parse_url('http://example.com:abc/')


def test_parse_url_stray_bracket_in_port_is_error():
    with pytest.raises(URLParseError,
                       match=r"expected integer for port, not '80\]'"):
        parse_url('http://host:80]/')


def test_parse_url_ipv6_extra_bracket_port_error():
    with pytest.raises(URLParseError,
                       match=r"expected integer for port, not '80\]'"):
        parse_url('http://[::1]:80]/')


# ----------------------------------------------------------------- parse_qsl

def test_parse_qsl_blank_value_dropped_keeps_later_pairs():
    assert parse_qsl('a=&b=2', keep_blank_values=False) == [('b', '2')]
    assert parse_qsl('a&b=2&c=', keep_blank_values=False) == [('b', '2')]


def test_parse_qsl_empty_segments_do_not_stop_parsing():
    assert parse_qsl('a=1&&b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('&a=1') == [('a', '1')]
    assert parse_qsl('a=1;;b=2') == [('a', '1'), ('b', '2')]


def test_parse_qsl_key_uses_given_encoding():
    assert parse_qsl('%e4=1', encoding='latin-1') == [('\xe4', '1')]


def test_parse_qsl_value_uses_given_encoding():
    assert parse_qsl('k=%e4', encoding='latin-1') == [('k', '\xe4')]


# ------------------------------------------------------------ find_all_links

def test_find_all_links_schemeless_skipped_but_later_links_found():
    text = 'see www.a.example.com then http://b.example.org/y end'
    res = find_all_links(text, default_scheme=False)
    assert [u.to_text() for u in res] == ['http://b.example.org/y']


def test_find_all_links_bad_port_kept_as_text():
    text = 'bad http://example.com:abc/path here'
    res = find_all_links(text, with_text=True)
    assert all(x is not None for x in res)
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert 'abc' in joined
    assert all(isinstance(x, str) for x in res) or any(
        isinstance(x, URL) for x in res)


def test_find_all_links_bad_port_text_is_preserved_in_order():
    text = 'a http://example.com:zzz/p b'
    res = find_all_links(text, with_text=True)
    assert not any(x is None for x in res)
    strs = [x for x in res if isinstance(x, str)]
    assert strs
    assert strs[0].startswith('a ')


# ------------------------------------------------------------------- unquote

def test_unquote_multiple_ascii_runs_split_by_non_ascii():
    assert unquote('a%20b\xe9c%20d') == 'a b\xe9c d'
    assert unquote('a%20b\xe9c%20d\xe9e%20f') == 'a b\xe9c d\xe9e f'


def test_unquote_non_ascii_before_escape():
    assert unquote('\xe9%20') == '\xe9 '
    assert unquote('x\xe9%41') == 'x\xe9A'


# ------------------------------------------------------------ register_scheme

def test_register_scheme_bad_port_message(scheme_tables_restored):
    with pytest.raises(
            ValueError,
            match=re.escape("default_port expected integer or None, not 'abc'")):
        register_scheme('zzqproto1', uses_netloc=True, default_port='abc')


def test_register_scheme_non_netloc_port_message(scheme_tables_restored):
    with pytest.raises(
            ValueError,
            match=re.escape('unexpected default port while specifying'
                            ' non-netloc scheme: 80')):
        register_scheme('zzqproto2', uses_netloc=False, default_port=80)


def test_register_scheme_bad_uses_netloc_message(scheme_tables_restored):
    with pytest.raises(
            ValueError,
            match=re.escape('uses_netloc expected True, False, or None')):
        register_scheme('zzqproto3', uses_netloc='yes')


# ------------------------------------------------------------ URL.get_authority

def test_get_authority_default_is_not_idna_encoded():
    url = URL('http://b\xfccher.example/')
    assert url.get_authority() == 'b\xfccher.example'
    assert url.get_authority(with_userinfo=True) == 'b\xfccher.example'


# ------------------------------------------------------------ URL.to_text

def test_to_text_default_is_minimally_quoted():
    url = URL('http://example.com/caf\xe9')
    assert url.to_text() == url.to_text(full_quote=False)
    assert url.to_text() != url.to_text(full_quote=True)
    assert url.to_text() == 'http://example.com/caf\xe9'


def test_to_text_full_quote_idna_host():
    url = URL('http://b\xfccher.example/')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.example/'
    assert url.to_text() == 'http://b\xfccher.example/'


def test_to_text_full_quote_query_non_ascii():
    url = URL('http://example.com/?q=caf\xe9')
    full = url.to_text(full_quote=True)
    assert full.isascii()
    assert '%C3%A9' in full
    assert url.to_text() != full


def test_to_text_fragment_default_unquoted_full_quote_quoted():
    url = URL('http://example.com/#caf\xe9')
    assert url.to_text() == 'http://example.com/#caf\xe9'
    full = url.to_text(full_quote=True)
    assert full.isascii()
    assert '%C3%A9' in full


def test_to_text_netloc_scheme_without_authority_gets_slashes():
    assert URL('http:').to_text() == 'http://'
    assert URL('http://').to_text() == 'http://'


def test_to_text_path_starting_with_double_slash_no_extra_slashes():
    url = URL('http:')
    url.path_parts = ['', '', 'x']
    assert url.to_text() == 'http://x'
```
