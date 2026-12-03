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


def _flatten(items):
    return ''.join(i if isinstance(i, str) else i.to_text() for i in items)


# ---------------------------------------------------------------- parse_host

def test_parse_host_domain_name():
    """PH-EP1"""
    assert parse_host('googlewebsite.com') == (None, 'googlewebsite.com')
    assert parse_host('localhost') == (None, 'localhost')


def test_parse_host_ipv4():
    """PH-EP2"""
    assert parse_host('192.168.1.1') == (socket.AF_INET, '192.168.1.1')


def test_parse_host_bracketed_ipv6():
    """PH-EP3"""
    assert parse_host('[::1]') == (socket.AF_INET6, '::1')
    assert parse_host('[2001:db8::1]') == (socket.AF_INET6, '2001:db8::1')


def test_parse_host_invalid_ipv6_raises():
    """PH-EP4"""
    with pytest.raises(URLParseError):
        parse_host('[::zz]')


@pytest.mark.parametrize('empty', ['', None])
def test_parse_host_empty(empty):
    """PH-BV1"""
    assert parse_host(empty) == (None, '')


def test_parse_host_ipv4_boundaries():
    """PH-BV2"""
    assert parse_host('255.255.255.255') == (socket.AF_INET, '255.255.255.255')
    assert parse_host('0.0.0.0') == (socket.AF_INET, '0.0.0.0')
    assert parse_host('256.0.0.1') == (None, '256.0.0.1')


def test_parse_host_shortest_ipv6():
    """PH-BV3"""
    assert parse_host('[::]') == (socket.AF_INET6, '::')


# ----------------------------------------------------------------- parse_url

def test_parse_url_full():
    """PU-EP1"""
    gs = parse_url('http://user:pw@example.com:8080/a/b?x=1&y=2#frag')
    assert gs['scheme'] == 'http'
    assert gs['username'] == 'user'
    assert gs['password'] == 'pw'
    assert gs['host'] == 'example.com'
    assert gs['port'] == 8080
    assert gs['path'] == '/a/b'
    assert gs['query'] == 'x=1&y=2'
    assert gs['fragment'] == 'frag'
    assert gs['family'] is None


def test_parse_url_relative_path():
    """PU-EP2"""
    gs = parse_url('a/b/c')
    assert gs['path'] == 'a/b/c'
    assert not gs['scheme']
    assert not gs['host']
    assert gs['port'] is None
    assert not gs['query']
    assert not gs['fragment']
    assert gs['username'] is None


def test_parse_url_ipv6_with_and_without_port():
    """PU-EP3"""
    gs = parse_url('http://[::1]:8080/p')
    assert gs['host'] == '::1'
    assert gs['port'] == 8080
    assert gs['family'] == socket.AF_INET6
    assert gs['path'] == '/p'

    gs = parse_url('http://[::1]/p')
    assert gs['host'] == '::1'
    assert gs['port'] is None
    assert gs['family'] == socket.AF_INET6


def test_parse_url_non_integer_port_raises():
    """PU-EP4"""
    with pytest.raises(URLParseError):
        parse_url('http://example.com:abc/')


def test_parse_url_username_only():
    """PU-EP5 (password unspecified, only username asserted)"""
    gs = parse_url('http://user@example.com/')
    assert gs['username'] == 'user'
    assert gs['host'] == 'example.com'


@pytest.mark.parametrize('port', [0, 1, 65535])
def test_parse_url_port_boundaries(port):
    """PU-BV1"""
    gs = parse_url('http://example.com:%d/' % port)
    assert gs['port'] == port
    assert gs['port'] is not None
    assert gs['host'] == 'example.com'


def test_parse_url_empty_port():
    """PU-BV2"""
    gs = parse_url('http://a:/')
    assert gs['port'] is None
    assert gs['host'] == 'a'
    assert gs['path'] == '/'


def test_parse_url_empty_string():
    """PU-BV3"""
    gs = parse_url('')
    assert not gs['host']
    assert gs['port'] is None
    assert not gs['path']


def test_parse_url_last_at_separates_userinfo():
    """PU-BV4"""
    gs = parse_url('http://us:p@ss:w@host.com/')
    assert gs['username'] == 'us'
    assert gs['password'] == 'p@ss:w'
    assert gs['host'] == 'host.com'
    assert gs['port'] is None


# ----------------------------------------------------------------- parse_qsl

def test_parse_qsl_basic():
    """QS-EP1"""
    assert parse_qsl('a=1&b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('b=2&a=1') == [('b', '2'), ('a', '1')]


def test_parse_qsl_semicolon():
    """QS-EP2"""
    assert parse_qsl('a=1;b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1;b=2&c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_plus_and_percent_space():
    """QS-EP3"""
    assert parse_qsl('a+b=c+d') == [('a b', 'c d')]
    assert parse_qsl('a%20b=c%20d') == [('a b', 'c d')]


def test_parse_qsl_duplicate_keys():
    """QS-EP4"""
    assert parse_qsl('a=1&a=2&b=3&a=1') == [
        ('a', '1'), ('a', '2'), ('b', '3'), ('a', '1')]


@pytest.mark.parametrize('qs', ['', '&&', ';;', '&;&'])
def test_parse_qsl_empty(qs):
    """QS-BV1"""
    assert parse_qsl(qs) == []


def test_parse_qsl_blank_values_kept():
    """QS-BV2"""
    assert parse_qsl('a=', keep_blank_values=True) == [('a', None)]
    assert parse_qsl('a', keep_blank_values=True) == [('a', None)]
    assert parse_qsl('a=&b') == [('a', None), ('b', None)]


def test_parse_qsl_blank_values_dropped():
    """QS-BV3"""
    assert parse_qsl('a=', keep_blank_values=False) == []
    assert parse_qsl('a', keep_blank_values=False) == []
    assert parse_qsl('a=&b=1&c', keep_blank_values=False) == [('b', '1')]


def test_parse_qsl_equals_in_value():
    """QS-BV4"""
    assert parse_qsl('a=b=c') == [('a', 'b=c')]
    assert parse_qsl('a==') == [('a', '=')]


# ------------------------------------------------------- resolve_path_parts

def test_resolve_no_dot_segments():
    """RP-EP1"""
    assert resolve_path_parts(['', 'a', 'b', 'c']) == ['', 'a', 'b', 'c']
    assert resolve_path_parts(['a', 'b']) == ['a', 'b']


def test_resolve_single_dot_in_middle():
    """RP-EP2"""
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']
    assert resolve_path_parts(['', '.', 'a', '.', '.', 'b']) == ['', 'a', 'b']


def test_resolve_double_dot_in_middle():
    """RP-EP3"""
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']
    assert resolve_path_parts(['', 'a', 'b', 'c', '..', '..', 'd']) == [
        '', 'a', 'd']


def test_resolve_empty_sequence():
    """RP-BV1"""
    assert resolve_path_parts([]) == []
    assert resolve_path_parts(()) == []


def test_resolve_trailing_dot_keeps_slash():
    """RP-BV2"""
    assert resolve_path_parts(['', 'a', '.']) == ['', 'a', '']
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']
    # a normal trailing segment gets no extra empty string
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']


def test_resolve_does_not_unroot():
    """RP-BV3"""
    assert resolve_path_parts(['', '..']) == ['', '']
    assert resolve_path_parts(['', 'a', '..', '..']) == ['', '']
    assert resolve_path_parts(['', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', 'a', '..', '..', 'b']) == ['', 'b']


# ------------------------------------------------------------ find_all_links

def test_find_all_links_one_and_many():
    """FL-EP1"""
    res = find_all_links('Visit https://boltons.rtfd.org!')
    assert [u.to_text() for u in res] == ['https://boltons.rtfd.org']
    assert all(isinstance(u, URL) for u in res)

    res = find_all_links('a https://one.com b http://two.org/x c')
    assert [u.to_text() for u in res] == ['https://one.com', 'http://two.org/x']


def test_find_all_links_with_text():
    """FL-EP2"""
    text = 'Visit https://boltons.rtfd.org!'
    res = find_all_links(text, with_text=True)
    assert len(res) == 3
    assert res[0] == 'Visit '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'https://boltons.rtfd.org'
    assert res[2] == '!'
    assert _flatten(res) == text


def test_find_all_links_default_scheme_applied():
    """FL-EP3"""
    res = find_all_links('see www.example.com now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'www.example.com'

    res = find_all_links('see www.example.com now', default_scheme='http')
    assert len(res) == 1
    assert res[0].scheme == 'http'


def test_find_all_links_default_scheme_disabled():
    """FL-EP4"""
    assert find_all_links('see www.example.com now', default_scheme=False) == []
    res = find_all_links('see www.example.com and http://a.com/',
                         default_scheme=False)
    assert [u.to_text() for u in res] == ['http://a.com/']


def test_find_all_links_scheme_filter():
    """FL-EP5"""
    text = 'x http://a.com y https://b.com z'
    res = find_all_links(text, schemes=['https'])
    assert [u.to_text() for u in res] == ['https://b.com']

    res = find_all_links(text, schemes=['https'], with_text=True)
    urls = [r for r in res if isinstance(r, URL)]
    assert [u.to_text() for u in urls] == ['https://b.com']
    assert _flatten(res) == text
    assert 'http://a.com' in ''.join(r for r in res if isinstance(r, str))


def test_find_all_links_broken_port_no_error():
    """FL-EP6"""
    res = find_all_links('bad http://a.com:xyz/ tail')
    assert isinstance(res, list)
    assert all('xyz' not in u.to_text() for u in res)


def test_find_all_links_empty_text():
    """FL-BV1"""
    assert find_all_links('') == []
    assert find_all_links('', with_text=True) == []


def test_find_all_links_text_is_only_link():
    """FL-BV2"""
    res = find_all_links('https://boltons.rtfd.org', with_text=True)
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].to_text() == 'https://boltons.rtfd.org'
    assert '' not in res


def test_find_all_links_trailing_punctuation_excluded():
    """FL-BV3"""
    res = find_all_links('Look at https://boltons.rtfd.org!')
    assert [u.to_text() for u in res] == ['https://boltons.rtfd.org']
    res = find_all_links('See https://a.com/x, ok')
    assert [u.to_text() for u in res] == ['https://a.com/x']


# ------------------------------------------------------------------- unquote

def test_unquote_no_percent():
    """UQ-EP1"""
    assert unquote('abc def') == 'abc def'
    assert unquote('plain+text') == 'plain+text'


def test_unquote_space_and_utf8():
    """UQ-EP2"""
    assert unquote('abc%20def') == 'abc def'
    assert unquote('%E2%82%AC') == '\u20ac'
    assert unquote('caf%C3%A9 au lait') == 'caf\u00e9 au lait'


def test_unquote_latin1():
    """UQ-EP3"""
    assert unquote('%E9', encoding='latin-1') == '\u00e9'
    assert unquote('caf%E9', encoding='latin-1') == 'caf\u00e9'


def test_unquote_invalid_utf8():
    """UQ-EP4"""
    assert unquote('%FF') == '\ufffd'
    assert unquote('a%FFb', errors='replace') == 'a\ufffdb'
    with pytest.raises(UnicodeDecodeError):
        unquote('%FF', errors='strict')


def test_unquote_empty():
    """UQ-BV1"""
    assert unquote('') == ''


def test_unquote_incomplete_escape():
    """UQ-BV2"""
    assert unquote('abc%') == 'abc%'
    assert unquote('abc%2') == 'abc%2'
    assert unquote('%') == '%'
    assert unquote('a%2b%') == 'a+%'


def test_unquote_none_encoding_and_errors_use_defaults():
    """UQ-BV3"""
    assert unquote('%E2%82%AC', encoding=None) == '\u20ac'
    assert unquote('%FF', errors=None) == '\ufffd'
    assert unquote('%E2%82%AC%FF', encoding=None, errors=None) == '\u20ac\ufffd'


# ---------------------------------------------------------- unquote_to_bytes

def test_unquote_to_bytes_str_and_bytes():
    """UB-EP1"""
    assert unquote_to_bytes('abc%20def') == b'abc def'
    assert unquote_to_bytes(b'abc%20def') == b'abc def'
    assert unquote_to_bytes('%E2%82%AC') == b'\xe2\x82\xac'
    assert unquote_to_bytes(b'%E2%82%AC') == b'\xe2\x82\xac'
    assert unquote_to_bytes('plain') == b'plain'


def test_unquote_to_bytes_hex_case():
    """UB-EP2"""
    assert unquote_to_bytes('%2f') == b'/'
    assert unquote_to_bytes('%2F') == b'/'
    assert unquote_to_bytes('%e2%82%ac') == unquote_to_bytes('%E2%82%AC')
    assert unquote_to_bytes('%aB') == b'\xab'


def test_unquote_to_bytes_non_hex_kept():
    """UB-EP3"""
    assert unquote_to_bytes('%zz') == b'%zz'
    assert unquote_to_bytes('a%zzb') == b'a%zzb'
    assert unquote_to_bytes('%zz%20') == b'%zz '


def test_unquote_to_bytes_empty():
    """UB-BV1"""
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_byte_extremes():
    """UB-BV2"""
    assert unquote_to_bytes('%00') == b'\x00'
    assert unquote_to_bytes('%ff') == b'\xff'
    assert unquote_to_bytes('%FF') == b'\xff'
    assert unquote_to_bytes('a%00b') == b'a\x00b'


def test_unquote_to_bytes_trailing_percent():
    """UB-BV3"""
    assert unquote_to_bytes('abc%') == b'abc%'
    assert unquote_to_bytes('abc%4') == b'abc%4'
    assert unquote_to_bytes('%') == b'%'
    assert unquote_to_bytes(b'abc%4') == b'abc%4'


# ----------------------------------------------------------- register_scheme

def test_register_scheme_with_netloc_and_port(restore_schemes):
    """RS-EP1"""
    register_scheme('zzfoo', uses_netloc=True, default_port=4242)
    url = URL('zzfoo://example.com/x')
    assert url.default_port == 4242
    assert url.uses_netloc is True
    assert urlutils.SCHEME_PORT_MAP['zzfoo'] == 4242
    assert 'zzfoo' not in urlutils.NO_NETLOC_SCHEMES
    # the default port is omitted from the authority
    assert URL('zzfoo://example.com:4242/x').get_authority() == 'example.com'
    assert URL('zzfoo://example.com:4243/x').get_authority() == 'example.com:4243'


def test_register_scheme_without_netloc(restore_schemes):
    """RS-EP2"""
    register_scheme('zzbar', uses_netloc=False)
    url = URL('zzbar:some/path')
    assert url.uses_netloc is False
    assert 'zzbar' in urlutils.NO_NETLOC_SCHEMES
    assert 'zzbar' not in urlutils.SCHEME_PORT_MAP
    assert '//' not in url.to_text()


def test_register_scheme_no_netloc_with_port_raises(restore_schemes):
    """RS-EP3"""
    with pytest.raises(ValueError):
        register_scheme('zzbaz', uses_netloc=False, default_port=80)
    assert 'zzbaz' not in urlutils.NO_NETLOC_SCHEMES
    assert 'zzbaz' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_non_integer_port_raises(restore_schemes):
    """RS-EP4"""
    with pytest.raises(ValueError):
        register_scheme('zzqux', uses_netloc=True, default_port='abc')
    assert 'zzqux' not in urlutils.SCHEME_PORT_MAP


@pytest.mark.parametrize('bad', ['yes', 'maybe', 1.5, 'True'])
def test_register_scheme_bad_uses_netloc_raises(restore_schemes, bad):
    """RS-EP5"""
    with pytest.raises(ValueError):
        register_scheme('zzbad', uses_netloc=bad)
    assert 'zzbad' not in urlutils.SCHEME_PORT_MAP
    assert 'zzbad' not in urlutils.NO_NETLOC_SCHEMES


def test_register_scheme_port_zero_and_string(restore_schemes):
    """RS-BV1"""
    register_scheme('zzzero', uses_netloc=True, default_port=0)
    assert urlutils.SCHEME_PORT_MAP['zzzero'] == 0
    register_scheme('zzstr', uses_netloc=True, default_port='8080')
    assert urlutils.SCHEME_PORT_MAP['zzstr'] == 8080
    assert isinstance(urlutils.SCHEME_PORT_MAP['zzstr'], int)


def test_register_scheme_last_call_wins(restore_schemes):
    """RS-BV2"""
    register_scheme('zzflip', uses_netloc=True, default_port=5)
    assert urlutils.SCHEME_PORT_MAP['zzflip'] == 5
    register_scheme('zzflip', uses_netloc=False)
    assert 'zzflip' in urlutils.NO_NETLOC_SCHEMES
    assert 'zzflip' not in urlutils.SCHEME_PORT_MAP
    assert URL('zzflip:x').uses_netloc is False
    register_scheme('zzflip', uses_netloc=True, default_port=7)
    assert 'zzflip' not in urlutils.NO_NETLOC_SCHEMES
    assert urlutils.SCHEME_PORT_MAP['zzflip'] == 7
    assert URL('zzflip://h/').uses_netloc is True


def test_register_scheme_lowercases(restore_schemes):
    """RS-BV3"""
    register_scheme('ZzUpper', uses_netloc=True, default_port=99)
    assert urlutils.SCHEME_PORT_MAP['zzupper'] == 99
    assert 'ZzUpper' not in urlutils.SCHEME_PORT_MAP
    assert URL('zzupper://h/').default_port == 99
    register_scheme('ZZNONET', uses_netloc=False)
    assert 'zzJnonet'.lower() != 'zznonet' or 'zznonet' in urlutils.NO_NETLOC_SCHEMES
    assert 'zznonet' in urlutils.NO_NETLOC_SCHEMES
    assert 'ZZNONET' not in urlutils.NO_NETLOC_SCHEMES


# ------------------------------------------------------------------- to_text

def test_to_text_roundtrip_full_url():
    """UT-EP1"""
    text = 'http://user:pw@example.com:8080/a/b?x=1&y=2#frag'
    assert URL(text).to_text() == text
    text = 'https://example.com/path/to/page'
    assert URL(text).to_text() == text


def test_to_text_no_netloc_scheme():
    """UT-EP2"""
    out = URL('mailto:a@b.com').to_text()
    assert out == 'mailto:a@b.com'
    assert '//' not in out


def test_to_text_full_quote_non_ascii_path():
    """UT-EP3"""
    url = URL('http://example.com/caf\u00e9')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert '%C3%A9' in quoted
    assert quoted.startswith('http://example.com/caf')
    assert 'caf\u00e9' in url.to_text(full_quote=False)


def test_to_text_after_setting_fragment():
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
    no_path = URL('http://a.com').to_text()
    root = URL('http://a.com/').to_text()
    assert no_path == 'http://a.com'
    assert root == 'http://a.com/'
    assert no_path != root


def test_to_text_adds_slash_for_relative_path_with_host():
    """UT-BV3"""
    url = URL('http://a.com')
    url.path_parts = ('x', 'y')
    assert url.to_text() == 'http://a.com/x/y'


# ------------------------------------------------------------- get_authority

def test_get_authority_non_default_port():
    """GA-EP1"""
    assert URL('http://example.com:8080/').get_authority() == 'example.com:8080'
    assert URL('http://example.com/').get_authority() == 'example.com'


def test_get_authority_with_userinfo():
    """GA-EP2"""
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'
    url = URL('ftp://user:pw@ftp.debian.org:2121/debian/README')
    assert url.get_authority(with_userinfo=True) == 'user:pw@ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=False) == 'ftp.debian.org:2121'


def test_get_authority_ipv6_brackets():
    """GA-EP3"""
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'


def test_get_authority_idna():
    """GA-EP4"""
    url = URL('http://b\u00fccher.example/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.example'
    assert url.get_authority(full_quote=False) == 'b\u00fccher.example'


def test_get_authority_default_port_boundary():
    """GA-BV1"""
    assert URL('http://a.com:80/').get_authority() == 'a.com'
    assert URL('http://a.com:81/').get_authority() == 'a.com:81'
    assert URL('http://a.com:79/').get_authority() == 'a.com:79'


def test_get_authority_port_zero():
    """GA-BV2"""
    assert URL('http://a.com:0/').get_authority() == 'a.com:0'


def test_get_authority_no_host():
    """GA-BV3"""
    assert URL('/just/a/path').get_authority() == ''
    assert URL('').get_authority() == ''
```
