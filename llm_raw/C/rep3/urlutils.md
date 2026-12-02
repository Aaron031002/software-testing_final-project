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


# ---------------------------------------------------------------- fixtures

@pytest.fixture
def scheme_state():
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
    family, host = parse_host('[::1]')
    assert family == socket.AF_INET6
    assert host == '::1'
    family, host = parse_host('[2001:db8::ff00:42:8329]')
    assert family == socket.AF_INET6
    assert host == '2001:db8::ff00:42:8329'


def test_parse_host_invalid_ipv6_raises():
    """PH-EP4"""
    with pytest.raises(URLParseError):
        parse_host('[::zz]')


def test_parse_host_empty_and_none():
    """PH-BV1"""
    assert parse_host('') == (None, '')
    assert parse_host(None) == (None, '')


def test_parse_host_ipv4_octet_limits():
    """PH-BV2"""
    assert parse_host('255.255.255.255') == (socket.AF_INET, '255.255.255.255')
    assert parse_host('256.0.0.1') == (None, '256.0.0.1')
    assert parse_host('0.0.0.0') == (socket.AF_INET, '0.0.0.0')


def test_parse_host_shortest_ipv6():
    """PH-BV3"""
    family, host = parse_host('[::]')
    assert family == socket.AF_INET6
    assert host == '::'


# ---------------------------------------------------------------- parse_url

def test_parse_url_all_components():
    """PU-EP1"""
    res = parse_url('http://user:pw@example.com:8080/a/b?x=1&y=2#frag')
    assert res['scheme'] == 'http'
    assert res['_netloc_sep'] == '//'
    assert res['authority'] == 'user:pw@example.com:8080'
    assert res['username'] == 'user'
    assert res['password'] == 'pw'
    assert res['host'] == 'example.com'
    assert res['port'] == 8080
    assert res['family'] is None
    assert res['path'] == '/a/b'
    assert res['query'] == 'x=1&y=2'
    assert res['fragment'] == 'frag'


def test_parse_url_relative_path():
    """PU-EP2"""
    res = parse_url('a/b')
    assert res['path'] == 'a/b'
    assert res['scheme'] is None
    assert res['host'] == ''
    assert res['port'] is None
    assert res['username'] is None
    assert res['query'] is None
    assert res['fragment'] is None


def test_parse_url_ipv6_with_and_without_port():
    """PU-EP3"""
    res = parse_url('http://[::1]:8080/x')
    assert res['host'] == '::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] == 8080
    assert res['path'] == '/x'

    res = parse_url('http://[::1]/x')
    assert res['host'] == '::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] is None
    assert res['path'] == '/x'


@pytest.mark.parametrize('text', [
    'http://example.com:abc/',
    'http://example.com:80x/',
    'http://user@example.com:port/path',
])
def test_parse_url_non_integer_port_raises(text):
    """PU-EP4"""
    with pytest.raises(URLParseError):
        parse_url(text)


def test_parse_url_username_only():
    """PU-EP5"""
    res = parse_url('http://user@example.com/')
    assert res['username'] == 'user'
    assert res['host'] == 'example.com'


@pytest.mark.parametrize('port_text, port', [('0', 0), ('1', 1), ('65535', 65535)])
def test_parse_url_port_boundaries(port_text, port):
    """PU-BV1"""
    res = parse_url('http://example.com:%s/' % port_text)
    assert res['port'] == port
    assert res['port'] is not None
    assert res['host'] == 'example.com'


def test_parse_url_empty_port():
    """PU-BV2"""
    res = parse_url('http://a:/')
    assert res['port'] is None
    assert res['host'] == 'a'
    assert res['path'] == '/'


def test_parse_url_empty_string():
    """PU-BV3"""
    res = parse_url('')
    assert res['host'] == ''
    assert res['port'] is None
    assert res['path'] == ''


def test_parse_url_password_with_at_and_colon():
    """PU-BV4"""
    res = parse_url('http://user:p@ss:w@host:80/')
    assert res['username'] == 'user'
    assert res['password'] == 'p@ss:w'
    assert res['host'] == 'host'
    assert res['port'] == 80


# ---------------------------------------------------------------- parse_qsl

def test_parse_qsl_basic_pairs_in_order():
    """QS-EP1"""
    assert parse_qsl('a=1&b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('b=2&a=1&c=3') == [('b', '2'), ('a', '1'), ('c', '3')]


def test_parse_qsl_semicolon_separator():
    """QS-EP2"""
    assert parse_qsl('a=1;b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1;b=2') == parse_qsl('a=1&b=2')
    assert parse_qsl('a=1&b=2;c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_plus_and_percent_20():
    """QS-EP3"""
    assert parse_qsl('a=b+c%20d') == [('a', 'b c d')]
    assert parse_qsl('k+e%20y=v') == [('k e y', 'v')]


def test_parse_qsl_duplicate_keys_preserved():
    """QS-EP4"""
    assert parse_qsl('a=1&b=3&a=2&a=1') == [
        ('a', '1'), ('b', '3'), ('a', '2'), ('a', '1')]


@pytest.mark.parametrize('qs', ['', '&&', ';', '&;&'])
def test_parse_qsl_empty_inputs(qs):
    """QS-BV1"""
    assert parse_qsl(qs) == []


def test_parse_qsl_blank_values_kept():
    """QS-BV2"""
    assert parse_qsl('a=&b') == [('a', None), ('b', None)]
    assert parse_qsl('a=', keep_blank_values=True) == [('a', None)]
    assert parse_qsl('a', keep_blank_values=True) == [('a', None)]


def test_parse_qsl_blank_values_skipped():
    """QS-BV3"""
    assert parse_qsl('a=', keep_blank_values=False) == []
    assert parse_qsl('a', keep_blank_values=False) == []
    assert parse_qsl('a=&b&c=1', keep_blank_values=False) == [('c', '1')]


def test_parse_qsl_value_contains_equals():
    """QS-BV4"""
    assert parse_qsl('a=b=c') == [('a', 'b=c')]
    assert parse_qsl('a=b=c&d=e') == [('a', 'b=c'), ('d', 'e')]


# ---------------------------------------------------------------- resolve_path_parts

def test_resolve_path_parts_no_dots():
    """RP-EP1"""
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']
    assert resolve_path_parts(['a', 'b', 'c']) == ['a', 'b', 'c']


def test_resolve_path_parts_single_dot_in_middle():
    """RP-EP2"""
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']
    assert resolve_path_parts(['', '.', 'a', '.', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_double_dot_in_middle():
    """RP-EP3"""
    assert resolve_path_parts(['', 'a', '..', 'b']) == ['', 'b']
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']


def test_resolve_path_parts_empty():
    """RP-BV1"""
    assert resolve_path_parts([]) == []
    assert resolve_path_parts(()) == []


def test_resolve_path_parts_trailing_dot_segments_keep_slash():
    """RP-BV2"""
    assert resolve_path_parts(['', 'a', '.']) == ['', 'a', '']
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']


def test_resolve_path_parts_cannot_remove_root():
    """RP-BV3"""
    # one '..' too many for a rooted path: the leading '' must survive
    assert resolve_path_parts(['', 'a', '..', '..', 'b']) == ['', 'b']
    assert resolve_path_parts(['', '..', 'b']) == ['', 'b']
    res = resolve_path_parts(['', '..'])
    assert res[0] == ''


# ---------------------------------------------------------------- find_all_links

def _link_texts(links):
    return [link.to_text() for link in links]


def test_find_all_links_one_and_many():
    """FL-EP1"""
    one = find_all_links('Visit https://boltons.rtfd.org please')
    assert _link_texts(one) == ['https://boltons.rtfd.org']
    assert isinstance(one[0], URL)

    many = find_all_links(
        'See http://example.com/a and https://example.org/b now')
    assert _link_texts(many) == ['http://example.com/a',
                                 'https://example.org/b']


def test_find_all_links_with_text_interleaved():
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


def test_find_all_links_default_scheme_applied():
    """FL-EP3"""
    res = find_all_links('go to www.example.com now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'www.example.com'

    res = find_all_links('go to www.example.com now', default_scheme='http')
    assert len(res) == 1
    assert res[0].scheme == 'http'
    assert res[0].to_text() == 'http://www.example.com'


def test_find_all_links_default_scheme_false():
    """FL-EP4"""
    res = find_all_links('see www.example.com and http://a.com/x',
                         default_scheme=False)
    assert _link_texts(res) == ['http://a.com/x']
    assert all(link.scheme for link in res)


def test_find_all_links_scheme_filter():
    """FL-EP5"""
    text = 'a http://a.com/x b https://b.com/y'
    res = find_all_links(text, schemes=['https'])
    assert _link_texts(res) == ['https://b.com/y']

    res = find_all_links(text, schemes=['http'])
    assert _link_texts(res) == ['http://a.com/x']

    res = find_all_links(text, schemes=['ftp'])
    assert res == []

    # with_text keeps the rejected link as plain text
    res = find_all_links(text, with_text=True, schemes=['https'])
    urls = [x for x in res if isinstance(x, URL)]
    strings = [x for x in res if isinstance(x, str)]
    assert [u.to_text() for u in urls] == ['https://b.com/y']
    assert 'http://a.com/x' in ''.join(strings)
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


def test_find_all_links_broken_port_does_not_raise():
    """FL-EP6"""
    text = 'bad http://example.com:abc/x then http://ok.example.com/y end'
    res = find_all_links(text)
    for link in res:
        assert ':abc' not in link.to_text()
    res = find_all_links(text, with_text=True)
    for link in res:
        if isinstance(link, URL):
            assert ':abc' not in link.to_text()


def test_find_all_links_empty_text():
    """FL-BV1"""
    assert find_all_links('') == []
    assert find_all_links('', with_text=True) == []


def test_find_all_links_whole_text_is_link():
    """FL-BV2"""
    res = find_all_links('https://example.com/path', with_text=True)
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].to_text() == 'https://example.com/path'
    assert '' not in res


def test_find_all_links_trailing_punctuation_excluded():
    """FL-BV3"""
    res = find_all_links('Visit https://boltons.rtfd.org!')
    assert _link_texts(res) == ['https://boltons.rtfd.org']
    res = find_all_links('Go to http://example.com/a. Then stop')
    assert _link_texts(res) == ['http://example.com/a']


# ---------------------------------------------------------------- unquote

def test_unquote_no_percent_returned_unchanged():
    """UQ-EP1"""
    assert unquote('abc') == 'abc'
    assert unquote('a b+c') == 'a b+c'
    assert unquote('caf\u00e9') == 'caf\u00e9'


def test_unquote_space_and_multibyte():
    """UQ-EP2"""
    assert unquote('abc%20def') == 'abc def'
    assert unquote('%E2%82%AC') == '\u20ac'
    assert unquote('%E4%BD%A0%E5%A5%BD') == '\u4f60\u597d'
    assert unquote('a%20%E2%82%ACb') == 'a \u20acb'
    assert unquote('caf\u00e9%20x') == 'caf\u00e9 x'


def test_unquote_latin1_encoding():
    """UQ-EP3"""
    assert unquote('%E9', encoding='latin-1') == '\u00e9'
    assert unquote('a%E9b', encoding='latin-1') == 'a\u00e9b'
    # default utf-8 cannot decode the lone byte
    assert unquote('%E9') == '\ufffd'


def test_unquote_invalid_utf8_replace_and_strict():
    """UQ-EP4"""
    assert unquote('%FF') == '\ufffd'
    assert unquote('a%FFb', errors='replace') == 'a\ufffdb'
    with pytest.raises(UnicodeDecodeError):
        unquote('%FF', errors='strict')


def test_unquote_empty():
    """UQ-BV1"""
    assert unquote('') == ''


def test_unquote_incomplete_escape_kept():
    """UQ-BV2"""
    assert unquote('abc%') == 'abc%'
    assert unquote('abc%2') == 'abc%2'
    assert unquote('%') == '%'
    assert unquote('a%20b%') == 'a b%'


def test_unquote_none_encoding_and_errors_use_defaults():
    """UQ-BV3"""
    assert unquote('%E2%82%AC', encoding=None, errors=None) == '\u20ac'
    assert unquote('%FF', encoding=None, errors=None) == '\ufffd'
    assert unquote('a%20b', encoding=None) == 'a b'


# ---------------------------------------------------------------- unquote_to_bytes

def test_unquote_to_bytes_str_and_bytes_same():
    """UB-EP1"""
    assert unquote_to_bytes('abc%20def') == b'abc def'
    assert unquote_to_bytes(b'abc%20def') == b'abc def'
    assert unquote_to_bytes('abc') == b'abc'
    assert unquote_to_bytes(b'abc') == b'abc'
    assert unquote_to_bytes('%E2%82%AC') == unquote_to_bytes(b'%E2%82%AC')
    assert unquote_to_bytes('\u00e9') == b'\xc3\xa9'


def test_unquote_to_bytes_hex_case_insensitive():
    """UB-EP2"""
    assert unquote_to_bytes('%2f') == b'/'
    assert unquote_to_bytes('%2F') == b'/'
    assert unquote_to_bytes('%e2%82%ac') == unquote_to_bytes('%E2%82%AC')
    assert unquote_to_bytes('%e2%82%ac') == b'\xe2\x82\xac'


def test_unquote_to_bytes_non_hex_kept():
    """UB-EP3"""
    assert unquote_to_bytes('%zz') == b'%zz'
    assert unquote_to_bytes('a%zzb') == b'a%zzb'
    assert unquote_to_bytes('%zz%41') == b'%zzA'


def test_unquote_to_bytes_empty():
    """UB-BV1"""
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_extreme_byte_values():
    """UB-BV2"""
    assert unquote_to_bytes('%00') == b'\x00'
    assert unquote_to_bytes('%ff') == b'\xff'
    assert unquote_to_bytes('%FF') == b'\xff'
    assert unquote_to_bytes('a%00b') == b'a\x00b'


def test_unquote_to_bytes_incomplete_escape_kept():
    """UB-BV3"""
    assert unquote_to_bytes('abc%') == b'abc%'
    assert unquote_to_bytes('abc%4') == b'abc%4'
    assert unquote_to_bytes(b'abc%') == b'abc%'
    assert unquote_to_bytes(b'abc%4') == b'abc%4'


# ---------------------------------------------------------------- register_scheme

def test_register_scheme_with_netloc_and_port(scheme_state):
    """RS-EP1"""
    register_scheme('zzfoo', uses_netloc=True, default_port=1234)
    url = URL('zzfoo://example.com:1234/x')
    assert url.default_port == 1234
    assert url.uses_netloc
    assert urlutils.SCHEME_PORT_MAP['zzfoo'] == 1234
    assert 'zzfoo' not in urlutils.NO_NETLOC_SCHEMES
    # default port is omitted when rendering, other ports are kept
    assert url.to_text() == 'zzfoo://example.com/x'
    assert URL('zzfoo://example.com:99/x').to_text() == \
        'zzfoo://example.com:99/x'


def test_register_scheme_without_netloc(scheme_state):
    """RS-EP2"""
    register_scheme('zzbar', uses_netloc=False)
    url = URL('zzbar:abc')
    assert not url.uses_netloc
    assert 'zzbar' in urlutils.NO_NETLOC_SCHEMES
    assert 'zzbar' not in urlutils.SCHEME_PORT_MAP
    assert url.to_text() == 'zzbar:abc'


def test_register_scheme_no_netloc_with_port_raises(scheme_state):
    """RS-EP3"""
    with pytest.raises(ValueError):
        register_scheme('zzbaz', uses_netloc=False, default_port=80)
    assert 'zzbaz' not in urlutils.NO_NETLOC_SCHEMES
    assert 'zzbaz' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_non_integer_port_raises(scheme_state):
    """RS-EP4"""
    with pytest.raises(ValueError):
        register_scheme('zzbad', uses_netloc=True, default_port='abc')
    assert 'zzbad' not in urlutils.SCHEME_PORT_MAP
    with pytest.raises(ValueError):
        register_scheme('zzbad', default_port='not-a-number')
    assert 'zzbad' not in urlutils.SCHEME_PORT_MAP


@pytest.mark.parametrize('bad', ['yes', 1, 0, 'True'])
def test_register_scheme_bad_uses_netloc_raises(scheme_state, bad):
    """RS-EP5"""
    with pytest.raises(ValueError):
        register_scheme('zzworse', uses_netloc=bad)
    assert 'zzworse' not in urlutils.NO_NETLOC_SCHEMES
    assert 'zzworse' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_port_zero_and_numeric_string(scheme_state):
    """RS-BV1"""
    register_scheme('zzzero', uses_netloc=True, default_port=0)
    assert urlutils.SCHEME_PORT_MAP['zzzero'] == 0
    assert URL('zzzero://h/').default_port == 0

    register_scheme('zzstr', uses_netloc=True, default_port='8080')
    assert urlutils.SCHEME_PORT_MAP['zzstr'] == 8080
    assert isinstance(urlutils.SCHEME_PORT_MAP['zzstr'], int)
    assert URL('zzstr://h/').default_port == 8080


def test_register_scheme_last_registration_wins(scheme_state):
    """RS-BV2"""
    register_scheme('zzflip', uses_netloc=True, default_port=21)
    assert urlutils.SCHEME_PORT_MAP['zzflip'] == 21
    assert 'zzflip' not in urlutils.NO_NETLOC_SCHEMES

    register_scheme('zzflip', uses_netloc=False)
    assert 'zzflip' in urlutils.NO_NETLOC_SCHEMES
    assert 'zzflip' not in urlutils.SCHEME_PORT_MAP

    register_scheme('zzflip', uses_netloc=True, default_port=22)
    assert 'zzflip' not in urlutils.NO_NETLOC_SCHEMES
    assert urlutils.SCHEME_PORT_MAP['zzflip'] == 22
    assert URL('zzflip://h/').default_port == 22

    register_scheme('zzflip', uses_netloc=False)
    assert 'zzflip' in urlutils.NO_NETLOC_SCHEMES
    assert 'zzflip' not in urlutils.SCHEME_PORT_MAP


def test_register_scheme_uppercase_is_lowercased(scheme_state):
    """RS-BV3"""
    register_scheme('ZzUpper', uses_netloc=True, default_port=99)
    assert 'zzupper' in urlutils.SCHEME_PORT_MAP
    assert 'ZzUpper' not in urlutils.SCHEME_PORT_MAP
    assert urlutils.SCHEME_PORT_MAP['zzupper'] == 99
    assert URL('zzupper://h/').default_port == 99

    register_scheme('ZZUPNO', uses_netloc=False)
    assert 'zzupno' in urlutils.NO_NETLOC_SCHEMES
    assert 'ZZUPNO' not in urlutils.NO_NETLOC_SCHEMES


# ---------------------------------------------------------------- URL.to_text

@pytest.mark.parametrize('text', [
    'http://user:pw@example.com:8080/a/b?x=1&y=2#frag',
    'https://example.com/a/b',
    'http://example.com/a?x=1',
    'ftp://ftp.example.org/pub/file.txt',
])
def test_to_text_round_trip(text):
    """UT-EP1"""
    assert URL(text).to_text() == text


def test_to_text_no_netloc_scheme():
    """UT-EP2"""
    text = URL('mailto:a@example.com').to_text()
    assert text == 'mailto:a@example.com'
    assert '//' not in text


def test_to_text_full_quote_non_ascii_path():
    """UT-EP3"""
    url = URL('http://example.com/caf\u00e9/x')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert '%C3%A9' in quoted
    assert quoted.startswith('http://example.com/caf')
    assert quoted.endswith('/x')


def test_to_text_fragment_set_afterwards():
    """UT-EP4"""
    url = URL('http://listen.hatnote.com')
    url.fragment = 'en'
    assert url.to_text() == 'http://listen.hatnote.com#en'
    assert url.to_text().endswith('#en')


def test_to_text_empty_url():
    """UT-BV1"""
    assert URL('').to_text() == ''
    assert URL().to_text() == ''


def test_to_text_no_path_vs_root_path():
    """UT-BV2"""
    no_path = URL('http://example.com').to_text()
    root = URL('http://example.com/').to_text()
    assert no_path == 'http://example.com'
    assert root == 'http://example.com/'
    assert no_path != root


def test_to_text_adds_slash_before_relative_path_parts():
    """UT-BV3"""
    url = URL('http://example.com')
    url.path_parts = ('a', 'b')
    assert url.to_text() == 'http://example.com/a/b'


# ---------------------------------------------------------------- URL.get_authority

def test_get_authority_non_default_port():
    """GA-EP1"""
    assert URL('http://example.com:8080/').get_authority() == 'example.com:8080'
    assert URL('https://example.com:8443/x').get_authority() == \
        'example.com:8443'


def test_get_authority_userinfo():
    """GA-EP2"""
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'

    url = URL('http://user:pw@example.com/')
    assert url.get_authority(with_userinfo=True) == 'user:pw@example.com'
    assert url.get_authority() == 'example.com'


def test_get_authority_ipv6_bracketed():
    """GA-EP3"""
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'


def test_get_authority_internationalized_host():
    """GA-EP4"""
    url = URL('http://b\u00fccher.example/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.example'
    assert url.get_authority(full_quote=False) == 'b\u00fccher.example'
    assert url.get_authority() == 'b\u00fccher.example'


def test_get_authority_default_port_omitted_next_port_shown():
    """GA-BV1"""
    assert URL('http://example.com:80/').get_authority() == 'example.com'
    assert URL('http://example.com:81/').get_authority() == 'example.com:81'
    assert URL('https://example.com:443/').get_authority() == 'example.com'
    assert URL('https://example.com:444/').get_authority() == \
        'example.com:444'


def test_get_authority_port_zero_shown():
    """GA-BV2"""
    assert URL('http://example.com:0/').get_authority() == 'example.com:0'


def test_get_authority_no_host():
    """GA-BV3"""
    assert URL('/just/path').get_authority() == ''
    assert URL('').get_authority() == ''
    assert URL('/just/path').get_authority(full_quote=True) == ''
```
