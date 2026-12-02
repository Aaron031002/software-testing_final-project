```python
import socket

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
    resolve_path_parts,
    unquote,
    unquote_to_bytes,
)


@pytest.fixture
def scheme_state():
    """Snapshot and restore the global scheme tables."""
    saved_map = dict(SCHEME_PORT_MAP)
    saved_no = set(NO_NETLOC_SCHEMES)
    yield
    SCHEME_PORT_MAP.clear()
    SCHEME_PORT_MAP.update(saved_map)
    NO_NETLOC_SCHEMES.clear()
    NO_NETLOC_SCHEMES.update(saved_no)


# ---------------------------------------------------------------- parse_host

def test_parse_host_domain():
    """PH-EP1"""
    assert parse_host('googlewebsite.com') == (None, 'googlewebsite.com')


def test_parse_host_ipv4():
    """PH-EP2"""
    assert parse_host('192.168.1.1') == (socket.AF_INET, '192.168.1.1')


def test_parse_host_ipv6_brackets():
    """PH-EP3"""
    assert parse_host('[::1]') == (socket.AF_INET6, '::1')
    assert parse_host('[2001:db8::1]') == (socket.AF_INET6, '2001:db8::1')


def test_parse_host_invalid_ipv6():
    """PH-EP4"""
    with pytest.raises(URLParseError):
        parse_host('[::zz]')


def test_parse_host_empty_and_none():
    """PH-BV1"""
    assert parse_host('') == (None, '')
    assert parse_host(None) == (None, '')


def test_parse_host_ipv4_bounds():
    """PH-BV2"""
    assert parse_host('255.255.255.255') == (socket.AF_INET, '255.255.255.255')
    assert parse_host('256.0.0.1') == (None, '256.0.0.1')


def test_parse_host_shortest_ipv6():
    """PH-BV3"""
    assert parse_host('[::]') == (socket.AF_INET6, '::')


# ----------------------------------------------------------------- parse_url

def test_parse_url_full():
    """PU-EP1"""
    res = parse_url('http://user:pw@example.com:8080/a/b?x=1#frag')
    assert res['scheme'] == 'http'
    assert res['username'] == 'user'
    assert res['password'] == 'pw'
    assert res['host'] == 'example.com'
    assert res['port'] == 8080
    assert res['family'] is None
    assert res['path'] == '/a/b'
    assert res['query'] == 'x=1'
    assert res['fragment'] == 'frag'


def test_parse_url_relative_path():
    """PU-EP2"""
    res = parse_url('a/b/c')
    assert res['path'] == 'a/b/c'
    assert not res['scheme']
    assert not res['host']
    assert not res['authority']
    assert res['port'] is None
    assert not res['query']
    assert not res['fragment']


def test_parse_url_ipv6_host():
    """PU-EP3"""
    res = parse_url('http://[::1]:8080/')
    assert res['host'] == '::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] == 8080
    res = parse_url('http://[::1]/')
    assert res['host'] == '::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] is None


def test_parse_url_bad_port():
    """PU-EP4"""
    with pytest.raises(URLParseError):
        parse_url('http://example.com:abc/')


def test_parse_url_username_only():
    """PU-EP5"""
    res = parse_url('http://bob@example.com/')
    assert res['username'] == 'bob'
    assert res['host'] == 'example.com'


@pytest.mark.parametrize('port', [0, 1, 65535])
def test_parse_url_port_values(port):
    """PU-BV1"""
    res = parse_url('http://example.com:%d/' % port)
    assert res['port'] == port
    assert res['port'] is not None
    assert res['host'] == 'example.com'


def test_parse_url_empty_port():
    """PU-BV2"""
    res = parse_url('http://example.com:/')
    assert res['port'] is None
    assert res['host'] == 'example.com'


def test_parse_url_empty_string():
    """PU-BV3"""
    res = parse_url('')
    assert not res['host']
    assert res['port'] is None
    assert not res['path']


def test_parse_url_password_with_at_and_colon():
    """PU-BV4"""
    res = parse_url('http://user:p@ss:w@example.com/')
    assert res['username'] == 'user'
    assert res['password'] == 'p@ss:w'
    assert res['host'] == 'example.com'
    assert res['port'] is None


# ----------------------------------------------------------------- parse_qsl

def test_parse_qsl_basic():
    """QS-EP1"""
    assert parse_qsl('a=1&b=2') == [('a', '1'), ('b', '2')]


def test_parse_qsl_semicolon():
    """QS-EP2"""
    assert parse_qsl('a=1;b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1;b=2&c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_plus_and_percent_space():
    """QS-EP3"""
    assert parse_qsl('a+b=c%20d') == [('a b', 'c d')]
    assert parse_qsl('k=x+y') == [('k', 'x y')]


def test_parse_qsl_duplicate_keys():
    """QS-EP4"""
    assert parse_qsl('a=1&a=2&b=3&a=1') == [
        ('a', '1'), ('a', '2'), ('b', '3'), ('a', '1')]


def test_parse_qsl_empty():
    """QS-BV1"""
    assert parse_qsl('') == []
    assert parse_qsl('&&') == []


def test_parse_qsl_blank_values_kept():
    """QS-BV2"""
    assert parse_qsl('a=') == [('a', None)]
    assert parse_qsl('a') == [('a', None)]
    assert parse_qsl('a=&b', keep_blank_values=True) == [('a', None), ('b', None)]


def test_parse_qsl_blank_values_dropped():
    """QS-BV3"""
    assert parse_qsl('a=', keep_blank_values=False) == []
    assert parse_qsl('a', keep_blank_values=False) == []
    assert parse_qsl('a=1&b=&c', keep_blank_values=False) == [('a', '1')]


def test_parse_qsl_equals_in_value():
    """QS-BV4"""
    assert parse_qsl('a=b=c') == [('a', 'b=c')]


# ---------------------------------------------------------- resolve_path_parts

def test_resolve_path_parts_no_dots():
    """RP-EP1"""
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_single_dot():
    """RP-EP2"""
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_double_dot():
    """RP-EP3"""
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']


def test_resolve_path_parts_empty():
    """RP-BV1"""
    assert resolve_path_parts([]) == []


def test_resolve_path_parts_trailing_dots():
    """RP-BV2"""
    assert resolve_path_parts(['', 'a', '.']) == ['', 'a', '']
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']


def test_resolve_path_parts_cannot_unroot():
    """RP-BV3"""
    assert resolve_path_parts(['', 'a', '..', '..', 'b']) == ['', 'b']
    assert resolve_path_parts(['', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', '..']) == ['', '']


# ------------------------------------------------------------ find_all_links

def test_find_all_links_one_and_many():
    """FL-EP1"""
    res = find_all_links('Visit https://boltons.rtfd.org!')
    assert [u.to_text() for u in res] == ['https://boltons.rtfd.org']
    assert all(isinstance(u, URL) for u in res)
    res = find_all_links('first https://a.example.com/x then http://b.example.org/y end')
    assert [u.to_text() for u in res] == [
        'https://a.example.com/x', 'http://b.example.org/y']


def test_find_all_links_with_text():
    """FL-EP2"""
    text = 'Visit https://boltons.rtfd.org!'
    res = find_all_links(text, with_text=True)
    assert len(res) == 3
    assert res[0] == 'Visit '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'https://boltons.rtfd.org'
    assert res[2] == '!'
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


def test_find_all_links_default_scheme():
    """FL-EP3"""
    res = find_all_links('see www.example.com now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'www.example.com'
    res = find_all_links('see www.example.com now', default_scheme='http')
    assert len(res) == 1
    assert res[0].scheme == 'http'


def test_find_all_links_no_default_scheme():
    """FL-EP4"""
    text = 'see www.example.com now'
    assert find_all_links(text, default_scheme=False) == []
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert all(isinstance(x, str) for x in res)
    assert ''.join(res) == text
    # explicit scheme still found
    res = find_all_links('go http://a.example.com ok', default_scheme=False)
    assert [u.to_text() for u in res] == ['http://a.example.com']


def test_find_all_links_schemes_filter():
    """FL-EP5"""
    text = 'http://a.example.com https://b.example.com'
    res = find_all_links(text, schemes=['https'])
    assert [u.to_text() for u in res] == ['https://b.example.com']
    res = find_all_links(text, schemes=['https'], with_text=True)
    assert sum(1 for x in res if isinstance(x, URL)) == 1
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text
    assert 'http://a.example.com' in [x for x in res if isinstance(x, str)][0]


def test_find_all_links_bad_port_no_error():
    """FL-EP6"""
    res = find_all_links('bad http://example.com:abc/path here')
    assert not any('abc' in u.to_text() for u in res)


def test_find_all_links_empty():
    """FL-BV1"""
    assert find_all_links('') == []
    assert find_all_links('', with_text=True) == []


def test_find_all_links_whole_text_is_link():
    """FL-BV2"""
    res = find_all_links('https://boltons.rtfd.org', with_text=True)
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].to_text() == 'https://boltons.rtfd.org'
    assert '' not in res


def test_find_all_links_trailing_punctuation():
    """FL-BV3"""
    res = find_all_links('https://example.com/path!')
    assert [u.to_text() for u in res] == ['https://example.com/path']
    res = find_all_links('see https://example.com/path, next')
    assert [u.to_text() for u in res] == ['https://example.com/path']


# ------------------------------------------------------------------- unquote

def test_unquote_no_percent():
    """UQ-EP1"""
    assert unquote('abc def') == 'abc def'
    assert unquote('plain') == 'plain'


def test_unquote_basic_and_multibyte():
    """UQ-EP2"""
    assert unquote('abc%20def') == 'abc def'
    assert unquote('%E2%82%AC') == '€'
    assert unquote('a%20b%20c') == 'a b c'


def test_unquote_latin1():
    """UQ-EP3"""
    assert unquote('%e4', encoding='latin-1') == '\xe4'
    assert unquote('%e4', encoding='utf-8') == '�'


def test_unquote_invalid_utf8():
    """UQ-EP4"""
    assert unquote('%ff') == '�'
    assert unquote('%ff', errors='replace') == '�'
    with pytest.raises(UnicodeDecodeError):
        unquote('%ff', errors='strict')


def test_unquote_empty():
    """UQ-BV1"""
    assert unquote('') == ''


def test_unquote_incomplete_escape():
    """UQ-BV2"""
    assert unquote('a%') == 'a%'
    assert unquote('a%2') == 'a%2'
    assert unquote('%') == '%'


def test_unquote_none_defaults():
    """UQ-BV3"""
    assert unquote('%E2%82%AC', encoding=None, errors=None) == '€'
    assert unquote('%ff', encoding=None, errors=None) == '�'


# ----------------------------------------------------------- unquote_to_bytes

def test_unquote_to_bytes_str_and_bytes():
    """UB-EP1"""
    assert unquote_to_bytes('a%20b') == b'a b'
    assert unquote_to_bytes(b'a%20b') == b'a b'
    assert unquote_to_bytes('plain') == b'plain'


def test_unquote_to_bytes_hex_case():
    """UB-EP2"""
    assert unquote_to_bytes('%4A') == b'J'
    assert unquote_to_bytes('%4a') == b'J'
    assert unquote_to_bytes('%2F%2f') == b'//'


def test_unquote_to_bytes_non_hex():
    """UB-EP3"""
    assert unquote_to_bytes('%zz') == b'%zz'
    assert unquote_to_bytes('a%zzb%20c') == b'a%zzb c'


def test_unquote_to_bytes_empty():
    """UB-BV1"""
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_extremes():
    """UB-BV2"""
    assert unquote_to_bytes('%00') == b'\x00'
    assert unquote_to_bytes('%ff') == b'\xff'
    assert unquote_to_bytes('%FF') == b'\xff'


def test_unquote_to_bytes_incomplete():
    """UB-BV3"""
    assert unquote_to_bytes('a%') == b'a%'
    assert unquote_to_bytes('a%4') == b'a%4'


# ------------------------------------------------------------ register_scheme

def test_register_scheme_netloc_with_port(scheme_state):
    """RS-EP1"""
    register_scheme('zzproto1', uses_netloc=True, default_port=4242)
    u = URL('zzproto1://host.example/')
    assert u.default_port == 4242
    assert u.uses_netloc is True
    assert SCHEME_PORT_MAP['zzproto1'] == 4242
    assert 'zzproto1' not in NO_NETLOC_SCHEMES


def test_register_scheme_no_netloc(scheme_state):
    """RS-EP2"""
    register_scheme('zzproto2', uses_netloc=False)
    u = URL('zzproto2:abc')
    assert u.uses_netloc is False
    assert 'zzproto2' in NO_NETLOC_SCHEMES
    assert 'zzproto2' not in SCHEME_PORT_MAP


def test_register_scheme_no_netloc_with_port_rejected(scheme_state):
    """RS-EP3"""
    with pytest.raises(ValueError):
        register_scheme('zzproto3', uses_netloc=False, default_port=80)
    assert 'zzproto3' not in NO_NETLOC_SCHEMES
    assert 'zzproto3' not in SCHEME_PORT_MAP


def test_register_scheme_bad_port(scheme_state):
    """RS-EP4"""
    with pytest.raises(ValueError):
        register_scheme('zzproto4', uses_netloc=True, default_port='abc')
    assert 'zzproto4' not in SCHEME_PORT_MAP


def test_register_scheme_bad_uses_netloc(scheme_state):
    """RS-EP5"""
    with pytest.raises(ValueError):
        register_scheme('zzproto5', uses_netloc='yes')
    with pytest.raises(ValueError):
        register_scheme('zzproto5', uses_netloc=1)
    assert 'zzproto5' not in SCHEME_PORT_MAP
    assert 'zzproto5' not in NO_NETLOC_SCHEMES


def test_register_scheme_port_zero_and_string(scheme_state):
    """RS-BV1"""
    register_scheme('zzproto6', uses_netloc=True, default_port=0)
    assert SCHEME_PORT_MAP['zzproto6'] == 0
    assert SCHEME_PORT_MAP['zzproto6'] is not None
    assert URL('zzproto6://h.example/').default_port == 0
    register_scheme('zzproto7', uses_netloc=True, default_port='8080')
    assert SCHEME_PORT_MAP['zzproto7'] == 8080
    assert isinstance(SCHEME_PORT_MAP['zzproto7'], int)


def test_register_scheme_flip_flop(scheme_state):
    """RS-BV2"""
    register_scheme('zzproto8', uses_netloc=True, default_port=99)
    assert URL('zzproto8://h.example/').uses_netloc is True
    register_scheme('zzproto8', uses_netloc=False)
    assert URL('zzproto8:abc').uses_netloc is False
    assert 'zzproto8' not in SCHEME_PORT_MAP
    register_scheme('zzproto8', uses_netloc=True, default_port=77)
    assert URL('zzproto8://h.example/').uses_netloc is True
    assert URL('zzproto8://h.example/').default_port == 77
    assert 'zzproto8' not in NO_NETLOC_SCHEMES


def test_register_scheme_lowercases(scheme_state):
    """RS-BV3"""
    register_scheme('ZZProto9', uses_netloc=True, default_port=5555)
    assert SCHEME_PORT_MAP['zzproto9'] == 5555
    assert 'ZZProto9' not in SCHEME_PORT_MAP


# ------------------------------------------------------------ URL.to_text

def test_to_text_roundtrip_full():
    """UT-EP1"""
    text = 'http://user:pw@example.com:8080/a/b?x=1#frag'
    assert URL(text).to_text() == text
    text2 = 'https://example.com/path/to/page?a=1&b=2'
    assert URL(text2).to_text() == text2


def test_to_text_no_netloc_scheme():
    """UT-EP2"""
    out = URL('mailto:alice').to_text()
    assert out == 'mailto:alice'
    assert '//' not in out


def test_to_text_full_quote_non_ascii_path():
    """UT-EP3"""
    out = URL('http://example.com/caf\xe9').to_text(full_quote=True)
    assert out.isascii()
    assert '%C3%A9' in out
    assert out.startswith('http://example.com/caf')


def test_to_text_fragment_set():
    """UT-EP4"""
    url = URL('http://listen.hatnote.com')
    url.fragment = 'en'
    assert url.to_text() == 'http://listen.hatnote.com#en'
    assert url.to_text().endswith('#en')


def test_to_text_empty_url():
    """UT-BV1"""
    assert URL('').to_text() == ''


def test_to_text_no_path_vs_root_path():
    """UT-BV2"""
    a = URL('http://example.com').to_text()
    b = URL('http://example.com/').to_text()
    assert a == 'http://example.com'
    assert b == 'http://example.com/'
    assert a != b


def test_to_text_relative_path_gets_slash():
    """UT-BV3"""
    url = URL('http://example.com')
    url.path_parts = ['a', 'b']
    assert url.to_text() == 'http://example.com/a/b'


# --------------------------------------------------------- URL.get_authority

def test_get_authority_non_default_port():
    """GA-EP1"""
    assert URL('http://example.com:8080/').get_authority() == 'example.com:8080'


def test_get_authority_userinfo():
    """GA-EP2"""
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'
    url2 = URL('http://user:pw@example.com/')
    assert url2.get_authority(with_userinfo=True) == 'user:pw@example.com'
    assert url2.get_authority() == 'example.com'


def test_get_authority_ipv6():
    """GA-EP3"""
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'


def test_get_authority_idna():
    """GA-EP4"""
    url = URL('http://b\xfccher.example/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.example'
    assert url.get_authority(full_quote=False) == 'b\xfccher.example'


def test_get_authority_default_port_boundary():
    """GA-BV1"""
    assert URL('http://example.com:80/').get_authority() == 'example.com'
    assert URL('http://example.com:81/').get_authority() == 'example.com:81'


def test_get_authority_port_zero():
    """GA-BV2"""
    assert URL('http://example.com:0/').get_authority() == 'example.com:0'


def test_get_authority_no_host():
    """GA-BV3"""
    assert URL('/just/a/path').get_authority() == ''
    assert URL('/just/a/path').get_authority(with_userinfo=True) == ''
```
