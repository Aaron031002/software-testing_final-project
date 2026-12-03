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
    resolve_path_parts,
    unquote,
    unquote_to_bytes,
)


@pytest.fixture
def restore_schemes():
    port_map = dict(urlutils.SCHEME_PORT_MAP)
    no_netloc = set(urlutils.NO_NETLOC_SCHEMES)
    yield
    urlutils.SCHEME_PORT_MAP.clear()
    urlutils.SCHEME_PORT_MAP.update(port_map)
    urlutils.NO_NETLOC_SCHEMES.clear()
    urlutils.NO_NETLOC_SCHEMES.update(no_netloc)


# ---------------------------------------------------------------- parse_host

def test_parse_host_empty():
    assert parse_host('') == (None, '')
    assert parse_host(None) == (None, '')


def test_parse_host_hostname():
    assert parse_host('googlewebsite.com') == (None, 'googlewebsite.com')


def test_parse_host_ipv4():
    assert parse_host('192.168.1.1') == (socket.AF_INET, '192.168.1.1')


def test_parse_host_invalid_ipv4_is_plain_host():
    assert parse_host('256.1.1.1') == (None, '256.1.1.1')
    assert parse_host('1.2.3') == (None, '1.2.3')


def test_parse_host_ipv6_strips_brackets():
    assert parse_host('[::1]') == (socket.AF_INET6, '::1')
    assert parse_host('[2001:db8::ff00:42:8329]') == (
        socket.AF_INET6, '2001:db8::ff00:42:8329')


def test_parse_host_invalid_ipv6_raises():
    with pytest.raises(URLParseError):
        parse_host('[::g]')
    with pytest.raises(URLParseError):
        parse_host('[1:2:3]')


def test_parse_host_unbracketed_ipv6_is_not_ip():
    assert parse_host('::1') == (None, '::1')


def test_parse_host_bracket_without_colon_is_plain_host():
    assert parse_host('[example.com]') == (None, '[example.com]')


def test_parse_host_half_bracketed_is_plain_host():
    assert parse_host('[::1') == (None, '[::1')
    assert parse_host('::1]') == (None, '::1]')


# ----------------------------------------------------------------- parse_url

def test_parse_url_full():
    res = parse_url('http://user:pw@example.com:8080/a/b?x=1#frag')
    assert res['scheme'] == 'http'
    assert res['username'] == 'user'
    assert res['password'] == 'pw'
    assert res['host'] == 'example.com'
    assert res['port'] == 8080
    assert isinstance(res['port'], int)
    assert res['family'] is None
    assert res['path'] == '/a/b'
    assert res['query'] == 'x=1'
    assert res['fragment'] == 'frag'
    assert res['authority'] == 'user:pw@example.com:8080'
    assert res['_netloc_sep'] == '//'


def test_parse_url_keys():
    res = parse_url('http://127.0.0.1:3000/?a=1')
    assert sorted(res.keys()) == [
        '_netloc_sep', 'authority', 'family', 'fragment', 'host',
        'password', 'path', 'port', 'query', 'scheme', 'username']
    assert res['family'] == socket.AF_INET
    assert res['host'] == '127.0.0.1'
    assert res['port'] == 3000


def test_parse_url_no_userinfo_no_port():
    res = parse_url('http://example.com/')
    assert res['username'] is None
    assert res['password'] is None
    assert res['port'] is None
    assert res['host'] == 'example.com'


def test_parse_url_username_only():
    res = parse_url('ftp://user@host/x')
    assert res['username'] == 'user'
    assert not res['password']
    assert res['host'] == 'host'


def test_parse_url_password_with_colon_and_at_in_userinfo():
    # rpartition on '@': everything before the last '@' is userinfo,
    # and the first ':' separates user from password
    res = parse_url('http://us:p:w@host/')
    assert res['username'] == 'us'
    assert res['password'] == 'p:w'
    assert res['host'] == 'host'
    res = parse_url('http://u:p@ss@host/')
    assert res['username'] == 'u'
    assert res['password'] == 'p@ss'
    assert res['host'] == 'host'


def test_parse_url_ipv6_with_port():
    res = parse_url('http://[::1]:8080/x')
    assert res['family'] == socket.AF_INET6
    assert res['host'] == '::1'
    assert res['port'] == 8080
    assert res['path'] == '/x'


def test_parse_url_ipv6_without_port():
    res = parse_url('http://[::1]/x')
    assert res['family'] == socket.AF_INET6
    assert res['host'] == '::1'
    assert res['port'] is None


def test_parse_url_empty_port_ok():
    res = parse_url('http://example.com:/x')
    assert res['host'] == 'example.com'
    assert res['port'] is None


def test_parse_url_non_integer_port_raises():
    with pytest.raises(URLParseError):
        parse_url('http://example.com:abc/')


def test_parse_url_ipv6_non_integer_port_raises():
    with pytest.raises(URLParseError):
        parse_url('http://[::1]:abc/')


def test_parse_url_invalid_ipv6_raises():
    with pytest.raises(URLParseError):
        parse_url('http://[::zz]/')


def test_parse_url_relative_path():
    res = parse_url('url')
    assert res['path'] == 'url'
    assert res['host'] is None
    assert res['port'] is None
    assert not res['scheme']


def test_parse_url_accepts_non_str_via_str():
    class Thing:
        def __str__(self):
            return 'http://example.com:81/p'
    res = parse_url(Thing())
    assert res['host'] == 'example.com'
    assert res['port'] == 81


# ------------------------------------------------------------------ parse_qsl

def test_parse_qsl_basic_order_and_duplicates():
    assert parse_qsl('a=1&b=2&a=3') == [('a', '1'), ('b', '2'), ('a', '3')]


def test_parse_qsl_semicolon_separator():
    assert parse_qsl('a=1;b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1&b=2;c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_blank_values_kept_as_none():
    assert parse_qsl('a') == [('a', None)]
    assert parse_qsl('a=') == [('a', None)]
    assert parse_qsl('a=&b=2') == [('a', None), ('b', '2')]


def test_parse_qsl_blank_values_dropped():
    assert parse_qsl('a&b=2&c=', keep_blank_values=False) == [('b', '2')]


def test_parse_qsl_empty_pairs_skipped():
    assert parse_qsl('') == []
    assert parse_qsl('&&a=1&;&') == [('a', '1')]


def test_parse_qsl_plus_and_percent_decoding():
    assert parse_qsl('a+b=c+d') == [('a b', 'c d')]
    assert parse_qsl('%41=%42') == [('A', 'B')]
    assert parse_qsl('a%2Bb=c%2Bd') == [('a+b', 'c+d')]
    assert parse_qsl('k=%E2%82%AC') == [('k', '€')]


def test_parse_qsl_value_keeps_extra_equals():
    assert parse_qsl('a=b=c') == [('a', 'b=c')]


def test_parse_qsl_empty_key():
    assert parse_qsl('=v') == [('', 'v')]


def test_parse_qsl_encoding():
    assert parse_qsl('a=%E9', encoding='latin-1') == [('a', '\xe9')]
    assert parse_qsl('a=%E9') == [('a', '�')]
    assert parse_qsl('%E9=1', encoding='latin-1') == [('\xe9', '1')]


# ---------------------------------------------------------- resolve_path_parts

def test_resolve_path_parts_no_dots_unchanged():
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_empty():
    assert resolve_path_parts([]) == []


def test_resolve_path_parts_single_dot_removed():
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_double_dot_pops():
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']
    assert resolve_path_parts(['', 'a', 'b', 'c', '..', '..', 'd']) == [
        '', 'a', 'd']


def test_resolve_path_parts_trailing_dot_adds_empty():
    assert resolve_path_parts(['', 'a', 'b', '.']) == ['', 'a', 'b', '']


def test_resolve_path_parts_trailing_double_dot_adds_empty():
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']
    assert resolve_path_parts(['', 'a', '..']) == ['', '']


def test_resolve_path_parts_cannot_unroot():
    assert resolve_path_parts(['', '..']) == ['', '']
    assert resolve_path_parts(['', '..', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', 'a', '..', '..', 'b']) == ['', 'b']


def test_resolve_path_parts_relative_path():
    assert resolve_path_parts(['a', '..']) == ['']
    assert resolve_path_parts(['a', '..', '..']) == ['']
    assert resolve_path_parts(['a', 'b', '..', 'c']) == ['a', 'c']


def test_resolve_path_parts_dot_only():
    assert resolve_path_parts(['.']) == ['']


def test_resolve_path_parts_does_not_mutate_input():
    parts = ['', 'a', '..', 'b']
    resolve_path_parts(parts)
    assert parts == ['', 'a', '..', 'b']


def test_resolve_path_parts_keeps_other_empty_segments():
    assert resolve_path_parts(['', 'a', '', 'b']) == ['', 'a', '', 'b']


# ------------------------------------------------------------- find_all_links

def test_find_all_links_basic():
    links = find_all_links('Visit https://boltons.rtfd.org!')
    assert len(links) == 1
    assert isinstance(links[0], URL)
    assert links[0].scheme == 'https'
    assert links[0].host == 'boltons.rtfd.org'
    assert links[0].to_text() == 'https://boltons.rtfd.org'


def test_find_all_links_none():
    assert find_all_links('nothing to see here') == []
    assert find_all_links('') == []


def test_find_all_links_with_text():
    res = find_all_links('Visit https://boltons.rtfd.org!', with_text=True)
    assert len(res) == 3
    assert res[0] == 'Visit '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'https://boltons.rtfd.org'
    assert res[2] == '!'


def test_find_all_links_with_text_no_links():
    assert find_all_links('plain text', with_text=True) == ['plain text']


def test_find_all_links_with_text_multiple():
    res = find_all_links('a http://x.com b http://y.com c', with_text=True)
    assert len(res) == 5
    assert res[0] == 'a '
    assert res[1].host == 'x.com'
    assert res[2] == ' b '
    assert res[3].host == 'y.com'
    assert res[4] == ' c'


def test_find_all_links_multiple_without_text():
    res = find_all_links('http://x.com and http://y.com')
    assert [u.host for u in res] == ['x.com', 'y.com']


def test_find_all_links_schemes_filter():
    text = 'http://a.com ftp://b.com'
    res = find_all_links(text, schemes=['http'])
    assert [u.scheme for u in res] == ['http']
    assert [u.host for u in res] == ['a.com']
    res = find_all_links(text, schemes=['ftp'])
    assert [u.host for u in res] == ['b.com']
    res = find_all_links(text, schemes=['gopher'])
    assert res == []


def test_find_all_links_schemes_filter_keeps_text():
    res = find_all_links('x http://a.com y ftp://b.com z',
                         with_text=True, schemes=['http'])
    assert len(res) == 3
    assert res[0] == 'x '
    assert isinstance(res[1], URL)
    assert res[1].host == 'a.com'
    assert res[2] == ' y ftp://b.com z'


def test_find_all_links_default_scheme_applied():
    res = find_all_links('see example.com now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'example.com'
    res = find_all_links('see example.com now', default_scheme='ftp')
    assert len(res) == 1
    assert res[0].scheme == 'ftp'


def test_find_all_links_default_scheme_disabled():
    assert find_all_links('see example.com now', default_scheme=False) == []
    res = find_all_links('see example.com now', default_scheme=False,
                         with_text=True)
    assert res == ['see example.com now']


def test_find_all_links_explicit_scheme_beats_default():
    res = find_all_links('http://example.com', default_scheme='ftp')
    assert len(res) == 1
    assert res[0].scheme == 'http'


# --------------------------------------------------------------------- unquote

def test_unquote_basic():
    assert unquote('abc%20def') == 'abc def'


def test_unquote_no_percent_returned_as_is():
    assert unquote('abc def') == 'abc def'
    assert unquote('') == ''
    assert unquote('\xe9') == '\xe9'


def test_unquote_multibyte_utf8():
    assert unquote('%E2%82%AC') == '€'
    assert unquote('%e2%82%ac') == '€'
    assert unquote('a%C3%A9b') == 'a\xe9b'


def test_unquote_case_insensitive_hex():
    assert unquote('%2f') == '/'
    assert unquote('%2F') == '/'


def test_unquote_malformed_left_alone():
    assert unquote('100%') == '100%'
    assert unquote('%zz') == '%zz'
    assert unquote('%4') == '%4'
    assert unquote('a%zz%41') == 'a%zzA'


def test_unquote_invalid_utf8_replaced():
    assert unquote('%ff') == '�'
    assert unquote('a%ffb') == 'a�b'


def test_unquote_errors_strict_raises():
    with pytest.raises(UnicodeDecodeError):
        unquote('%ff', errors='strict')


def test_unquote_errors_ignore():
    assert unquote('a%ffb', errors='ignore') == 'ab'


def test_unquote_encoding_param():
    assert unquote('%e9', encoding='latin-1') == '\xe9'
    assert unquote('%ff', encoding='latin-1') == '\xff'


def test_unquote_none_encoding_and_errors_default():
    assert unquote('%E2%82%AC', encoding=None) == '€'
    assert unquote('%ff', errors=None) == '�'


def test_unquote_non_ascii_text_mixed_with_escapes():
    assert unquote('\xe9%20x') == '\xe9 x'
    assert unquote('%41\xe9%42') == 'A\xe9B'


def test_unquote_multiple_sequences():
    assert unquote('%41%42%43') == 'ABC'
    assert unquote('a%20b%20c') == 'a b c'


def test_unquote_does_not_double_decode():
    assert unquote('%2541') == '%41'


# ------------------------------------------------------------ unquote_to_bytes

def test_unquote_to_bytes_basic():
    assert unquote_to_bytes('abc%20def') == b'abc def'


def test_unquote_to_bytes_empty():
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_no_percent():
    assert unquote_to_bytes('abc') == b'abc'
    assert unquote_to_bytes(b'abc') == b'abc'


def test_unquote_to_bytes_str_non_ascii_is_utf8():
    assert unquote_to_bytes('\xe9') == b'\xc3\xa9'
    assert unquote_to_bytes('\xe9%41') == b'\xc3\xa9A'


def test_unquote_to_bytes_bytes_input():
    assert unquote_to_bytes(b'a%41') == b'aA'
    assert unquote_to_bytes(b'%00%ff') == b'\x00\xff'


def test_unquote_to_bytes_malformed():
    assert unquote_to_bytes('%') == b'%'
    assert unquote_to_bytes('%zz%41') == b'%zzA'
    assert unquote_to_bytes('50%') == b'50%'
    assert unquote_to_bytes('%4') == b'%4'
    assert unquote_to_bytes('%4%41') == b'%4A'


def test_unquote_to_bytes_hex_case():
    assert unquote_to_bytes('%2f%2F') == b'//'


def test_unquote_to_bytes_trailing_text_after_escape():
    assert unquote_to_bytes('%41bc') == b'Abc'
    assert unquote_to_bytes('x%41bc%42') == b'xAbcB'


# --------------------------------------------------------------- register_scheme

def test_register_scheme_netloc_with_port(restore_schemes):
    register_scheme('FooProto', uses_netloc=True, default_port=99)
    assert urlutils.SCHEME_PORT_MAP['fooproto'] == 99
    assert 'FooProto' not in urlutils.SCHEME_PORT_MAP
    assert 'fooproto' not in urlutils.NO_NETLOC_SCHEMES


def test_register_scheme_port_string_converted(restore_schemes):
    register_scheme('fooproto', uses_netloc=True, default_port='99')
    assert urlutils.SCHEME_PORT_MAP['fooproto'] == 99
    assert isinstance(urlutils.SCHEME_PORT_MAP['fooproto'], int)


def test_register_scheme_netloc_no_port(restore_schemes):
    register_scheme('fooproto', uses_netloc=True)
    assert 'fooproto' in urlutils.SCHEME_PORT_MAP
    assert urlutils.SCHEME_PORT_MAP['fooproto'] is None


def test_register_scheme_affects_url_default_port(restore_schemes):
    register_scheme('fooproto', uses_netloc=True, default_port=99)
    assert URL('fooproto://host:99/x').to_text() == 'fooproto://host/x'
    assert URL('fooproto://host:100/x').to_text() == 'fooproto://host:100/x'
    assert URL('fooproto://host:99/x').get_authority() == 'host'
    assert URL('fooproto://host:100/x').get_authority() == 'host:100'


def test_register_scheme_no_netloc(restore_schemes):
    register_scheme('barproto', uses_netloc=False)
    assert 'barproto' in urlutils.NO_NETLOC_SCHEMES
    assert 'barproto' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_no_netloc_removes_port_entry(restore_schemes):
    register_scheme('barproto', uses_netloc=True, default_port=5)
    assert urlutils.SCHEME_PORT_MAP['barproto'] == 5
    register_scheme('barproto', uses_netloc=False)
    assert 'barproto' not in urlutils.SCHEME_PORT_MAP
    assert 'barproto' in urlutils.NO_NETLOC_SCHEMES


def test_register_scheme_netloc_true_removes_from_no_netloc(restore_schemes):
    register_scheme('barproto', uses_netloc=False)
    assert 'barproto' in urlutils.NO_NETLOC_SCHEMES
    register_scheme('barproto', uses_netloc=True, default_port=7)
    assert 'barproto' not in urlutils.NO_NETLOC_SCHEMES
    assert urlutils.SCHEME_PORT_MAP['barproto'] == 7


def test_register_scheme_no_netloc_with_port_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('barproto', uses_netloc=False, default_port=80)
    assert 'barproto' not in urlutils.NO_NETLOC_SCHEMES


def test_register_scheme_bad_port_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('fooproto', uses_netloc=True, default_port='abc')
    assert 'fooproto' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_bad_uses_netloc_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('fooproto', uses_netloc='yes')
    assert 'fooproto' not in urlutils.SCHEME_PORT_MAP
    assert 'fooproto' not in urlutils.NO_NETLOC_SCHEMES


def test_register_scheme_none_netloc_changes_nothing(restore_schemes):
    before_map = dict(urlutils.SCHEME_PORT_MAP)
    before_no = set(urlutils.NO_NETLOC_SCHEMES)
    register_scheme('fooproto')
    register_scheme('fooproto', default_port=42)
    assert urlutils.SCHEME_PORT_MAP == before_map
    assert urlutils.NO_NETLOC_SCHEMES == before_no


def test_register_scheme_returns_none(restore_schemes):
    assert register_scheme('fooproto', uses_netloc=True) is None


# ------------------------------------------------------------ URL.to_text

def test_to_text_docstring_fragment():
    url = URL('http://listen.hatnote.com')
    url.fragment = 'en'
    assert url.to_text() == 'http://listen.hatnote.com#en'


def test_to_text_roundtrip_full():
    text = 'http://user:pw@example.com:8080/a/b?x=1&y=2#frag'
    assert URL(text).to_text() == text


def test_to_text_simple_roundtrips():
    for text in ('http://example.com/', 'http://example.com/a/b',
                 'https://example.com/?a=1&b=2',
                 'http://example.com/#top'):
        assert URL(text).to_text() == text


def test_to_text_default_port_omitted():
    assert URL('http://example.com:80/a').to_text() == 'http://example.com/a'
    assert URL('https://example.com:443/a').to_text() == \
        'https://example.com/a'


def test_to_text_non_default_port_kept():
    assert URL('http://example.com:8080/a').to_text() == \
        'http://example.com:8080/a'
    assert URL('http://example.com:443/a').to_text() == \
        'http://example.com:443/a'
    assert URL('https://example.com:80/a').to_text() == \
        'https://example.com:80/a'


def test_to_text_userinfo():
    assert URL('http://user@example.com/').to_text() == \
        'http://user@example.com/'
    assert URL('http://user:pw@example.com/').to_text() == \
        'http://user:pw@example.com/'


def test_to_text_no_scheme_with_authority():
    assert URL('//example.com/x').to_text() == '//example.com/x'


def test_to_text_relative_path():
    assert URL('/a/b').to_text() == '/a/b'


def test_to_text_percent_encoded_path_roundtrip():
    assert URL('http://example.com/a%20b').to_text() == \
        'http://example.com/a%20b'


def test_to_text_ipv6():
    assert URL('http://[::1]:8080/x').to_text() == 'http://[::1]:8080/x'
    assert URL('http://[::1]/x').to_text() == 'http://[::1]/x'


def test_to_text_full_quote_idna_host():
    url = URL('http://b\xfccher.example/x')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.example/x'
    assert 'xn--' not in url.to_text(full_quote=False)
    assert url.to_text(full_quote=False).startswith('http://b\xfccher.example')


def test_to_text_fragment_and_query_combined():
    url = URL('http://example.com/p?a=1#f')
    assert url.to_text() == 'http://example.com/p?a=1#f'
    url.fragment = ''
    assert url.to_text() == 'http://example.com/p?a=1'


# ------------------------------------------------------- URL.get_authority

def test_get_authority_docstring_example():
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'


def test_get_authority_with_password():
    url = URL('http://user:secret@example.com:81/')
    assert url.get_authority() == 'example.com:81'
    assert url.get_authority(with_userinfo=True) == \
        'user:secret@example.com:81'


def test_get_authority_no_userinfo_flag_given_no_userinfo():
    url = URL('http://example.com:81/')
    assert url.get_authority(with_userinfo=True) == 'example.com:81'


def test_get_authority_default_port_omitted():
    assert URL('http://example.com:80/').get_authority() == 'example.com'
    assert URL('https://example.com:443/').get_authority() == 'example.com'
    assert URL('http://example.com/').get_authority() == 'example.com'


def test_get_authority_ipv6_bracketed():
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'


def test_get_authority_no_host():
    assert URL('/just/a/path').get_authority() == ''
    assert URL('/just/a/path').get_authority(with_userinfo=True) == ''


def test_get_authority_password_only():
    url = URL('http://:pw@example.com/')
    assert url.get_authority(with_userinfo=True) == ':pw@example.com'
    assert url.get_authority() == 'example.com'


def test_get_authority_full_quote_idna():
    url = URL('http://b\xfccher.example:81/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.example:81'
    assert url.get_authority(full_quote=False) == 'b\xfccher.example:81'
```
