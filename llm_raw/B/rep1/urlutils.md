```python
import socket

import pytest

from boltons import urlutils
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


# ---------------------------------------------------------------- fixtures

@pytest.fixture
def restore_schemes():
    saved_map = dict(SCHEME_PORT_MAP)
    saved_no = set(NO_NETLOC_SCHEMES)
    try:
        yield
    finally:
        SCHEME_PORT_MAP.clear()
        SCHEME_PORT_MAP.update(saved_map)
        NO_NETLOC_SCHEMES.clear()
        NO_NETLOC_SCHEMES.update(saved_no)


def _render(items):
    return [i if isinstance(i, str) else ('URL', i.to_text()) for i in items]


# --------------------------------------------------------------- parse_host

def test_parse_host_empty_and_none():
    assert parse_host('') == (None, '')
    assert parse_host(None) == (None, '')


def test_parse_host_hostname():
    assert parse_host('googlewebsite.com') == (None, 'googlewebsite.com')
    assert parse_host('localhost') == (None, 'localhost')


def test_parse_host_ipv4():
    fam, host = parse_host('192.168.1.1')
    assert fam == socket.AF_INET
    assert host == '192.168.1.1'


def test_parse_host_ipv4_invalid_is_plain_host():
    assert parse_host('256.1.1.1') == (None, '256.1.1.1')
    assert parse_host('1.2.3') == (None, '1.2.3')


def test_parse_host_ipv6_brackets_stripped():
    fam, host = parse_host('[::1]')
    assert fam == socket.AF_INET6
    assert host == '::1'
    fam, host = parse_host('[2001:db8::1]')
    assert fam == socket.AF_INET6
    assert host == '2001:db8::1'


def test_parse_host_ipv6_without_brackets_is_not_recognized():
    assert parse_host('::1') == (None, '::1')


def test_parse_host_unclosed_bracket_is_plain_host():
    assert parse_host('[::1') == (None, '[::1')


def test_parse_host_bracketed_ipv4_without_colon_is_plain_host():
    assert parse_host('[1.2.3.4]') == (None, '[1.2.3.4]')


def test_parse_host_invalid_ipv6_raises():
    with pytest.raises(URLParseError):
        parse_host('[zzz:1]')
    with pytest.raises(URLParseError):
        parse_host('[1:2:3:4:5:6:7:8:9]')


# ---------------------------------------------------------------- parse_url

def test_parse_url_doc_example_keys_and_values():
    res = parse_url('http://127.0.0.1:3000/?a=1')
    assert sorted(res.keys()) == [
        '_netloc_sep', 'authority', 'family', 'fragment', 'host',
        'password', 'path', 'port', 'query', 'scheme', 'username']
    assert res['scheme'] == 'http'
    assert res['_netloc_sep'] == '//'
    assert res['authority'] == '127.0.0.1:3000'
    assert res['host'] == '127.0.0.1'
    assert res['family'] == socket.AF_INET
    assert res['port'] == 3000
    assert isinstance(res['port'], int)
    assert res['path'] == '/'
    assert res['query'] == 'a=1'
    assert not res['fragment']
    assert res['username'] is None
    assert res['password'] is None


def test_parse_url_full():
    res = parse_url('https://user:pw@example.com:8080/a/b?x=1&y=2#frag')
    assert res['scheme'] == 'https'
    assert res['username'] == 'user'
    assert res['password'] == 'pw'
    assert res['host'] == 'example.com'
    assert res['family'] is None
    assert res['port'] == 8080
    assert res['path'] == '/a/b'
    assert res['query'] == 'x=1&y=2'
    assert res['fragment'] == 'frag'


def test_parse_url_user_without_password():
    res = parse_url('http://user@example.com/')
    assert res['username'] == 'user'
    assert res['password'] == ''
    assert res['host'] == 'example.com'
    assert res['port'] is None


def test_parse_url_password_may_contain_colon():
    res = parse_url('http://u:p:q@h.com/')
    assert res['username'] == 'u'
    assert res['password'] == 'p:q'
    assert res['host'] == 'h.com'


def test_parse_url_userinfo_split_on_last_at():
    res = parse_url('http://a@b@host.com/')
    assert res['username'] == 'a@b'
    assert res['host'] == 'host.com'


def test_parse_url_no_userinfo_gives_none():
    res = parse_url('http://example.com/')
    assert res['username'] is None
    assert res['password'] is None


def test_parse_url_ipv6_with_port():
    res = parse_url('http://[::1]:8080/')
    assert res['host'] == '::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] == 8080


def test_parse_url_ipv6_without_port():
    res = parse_url('http://[2001:db8::1]/x')
    assert res['host'] == '2001:db8::1'
    assert res['family'] == socket.AF_INET6
    assert res['port'] is None
    assert res['path'] == '/x'


def test_parse_url_ipv6_with_userinfo_and_port():
    res = parse_url('http://u:p@[::1]:81/')
    assert res['username'] == 'u'
    assert res['password'] == 'p'
    assert res['host'] == '::1'
    assert res['port'] == 81


def test_parse_url_invalid_ipv6_raises():
    with pytest.raises(URLParseError):
        parse_url('http://[zzz:1]/')


def test_parse_url_bad_port_raises():
    with pytest.raises(URLParseError):
        parse_url('http://example.com:abc/')
    with pytest.raises(URLParseError):
        parse_url('http://[::1]:xyz/')


def test_parse_url_empty_port_is_none():
    res = parse_url('http://example.com:/')
    assert res['host'] == 'example.com'
    assert res['port'] is None
    res = parse_url('http://[::1]:/')
    assert res['host'] == '::1'
    assert res['port'] is None


def test_parse_url_relative_path_only():
    res = parse_url('url')
    assert res['scheme'] is None
    assert res['path'] == 'url'
    assert res['host'] == ''
    assert res['family'] is None
    assert res['port'] is None
    assert res['username'] is None


def test_parse_url_scheme_relative():
    res = parse_url('//host.com/path')
    assert not res['scheme']
    assert res['host'] == 'host.com'
    assert res['path'] == '/path'


def test_parse_url_netloc_less_scheme():
    res = parse_url('mailto:joe')
    assert res['scheme'] == 'mailto'
    assert res['path'] == 'joe'
    assert not res['_netloc_sep']
    assert res['host'] == ''


def test_parse_url_accepts_non_str_via_str():
    class Thing:
        def __str__(self):
            return 'http://example.com:99/z'
    res = parse_url(Thing())
    assert res['host'] == 'example.com'
    assert res['port'] == 99
    assert res['path'] == '/z'


def test_parse_url_fragment_and_query_separation():
    res = parse_url('http://a.com/p?q=1#f?g=2')
    assert res['query'] == 'q=1'
    assert res['fragment'] == 'f?g=2'


# ---------------------------------------------------------------- parse_qsl

def test_parse_qsl_basic():
    assert parse_qsl('a=1&b=2') == [('a', '1'), ('b', '2')]


def test_parse_qsl_semicolon_separator():
    assert parse_qsl('a=1;b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1&b=2;c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_empty_string():
    assert parse_qsl('') == []


def test_parse_qsl_skips_empty_pairs():
    assert parse_qsl('&&a=1&;&') == [('a', '1')]


def test_parse_qsl_blank_values_kept_as_none():
    assert parse_qsl('a=&b') == [('a', None), ('b', None)]
    assert parse_qsl('a') == [('a', None)]


def test_parse_qsl_blank_values_dropped():
    assert parse_qsl('a=1&b=&c', keep_blank_values=False) == [('a', '1')]
    assert parse_qsl('a=', keep_blank_values=False) == []


def test_parse_qsl_plus_is_space_in_key_and_value():
    assert parse_qsl('a+b=c+d') == [('a b', 'c d')]


def test_parse_qsl_percent_decoding():
    assert parse_qsl('a%20b=%41%2B') == [('a b', 'A+')]
    # an encoded plus is a literal plus, not a space
    assert parse_qsl('k=%2B') == [('k', '+')]
    # an encoded ampersand does not split the pair
    assert parse_qsl('k=a%26b') == [('k', 'a&b')]


def test_parse_qsl_value_keeps_extra_equals():
    assert parse_qsl('a=b=c') == [('a', 'b=c')]


def test_parse_qsl_empty_key():
    assert parse_qsl('=v') == [('', 'v')]


def test_parse_qsl_duplicates_and_order_preserved():
    assert parse_qsl('a=2&a=1&b=0') == [('a', '2'), ('a', '1'), ('b', '0')]


def test_parse_qsl_encoding_parameter():
    assert parse_qsl('a=%E9', encoding='latin-1') == [('a', '\xe9')]
    assert parse_qsl('%E9=1', encoding='latin-1') == [('\xe9', '1')]
    assert parse_qsl('a=%E2%82%AC') == [('a', '€')]
    assert parse_qsl('a=%E9') == [('a', '�')]


# -------------------------------------------------------- resolve_path_parts

def test_resolve_path_parts_plain():
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_empty():
    assert resolve_path_parts([]) == []


def test_resolve_path_parts_single_dot_removed():
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_double_dot_pops():
    assert resolve_path_parts(['', 'a', '..', 'b']) == ['', 'b']
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']


def test_resolve_path_parts_trailing_dot_adds_slash():
    assert resolve_path_parts(['', 'a', '.']) == ['', 'a', '']


def test_resolve_path_parts_trailing_dotdot_adds_slash():
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']
    assert resolve_path_parts(['', 'a', 'b', '..', '..']) == ['', '']


def test_resolve_path_parts_cannot_unroot():
    assert resolve_path_parts(['', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', '..', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', '..']) == ['', '']


def test_resolve_path_parts_relative_paths():
    assert resolve_path_parts(['a', '..', 'b']) == ['b']
    assert resolve_path_parts(['..', 'a']) == ['a']
    assert resolve_path_parts(['a', '..', '..', 'b']) == ['b']


def test_resolve_path_parts_only_dots_in_middle_not_trailing():
    assert resolve_path_parts(['', '.', 'a']) == ['', 'a']


def test_resolve_path_parts_multiple_slashes_preserved():
    assert resolve_path_parts(['', 'a', '', 'b']) == ['', 'a', '', 'b']


def test_resolve_path_parts_three_dots_is_ordinary():
    assert resolve_path_parts(['', '...', 'a']) == ['', '...', 'a']
    assert resolve_path_parts(['', 'a', '...']) == ['', 'a', '...']


def test_resolve_path_parts_does_not_mutate_input():
    parts = ['', 'a', '..', 'b', '.']
    snapshot = list(parts)
    out = resolve_path_parts(parts)
    assert parts == snapshot
    assert out == ['', 'b', '']


def test_resolve_path_parts_accepts_tuple():
    assert resolve_path_parts(('', 'a', '..')) == ['', '']


# ----------------------------------------------------------- find_all_links

def test_find_all_links_doc_example():
    res = find_all_links('Visit https://boltons.rtfd.org!')
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].to_text() == 'https://boltons.rtfd.org'
    assert res[0].scheme == 'https'
    assert res[0].host == 'boltons.rtfd.org'


def test_find_all_links_with_text_doc_example():
    res = find_all_links('Visit https://boltons.rtfd.org!', with_text=True)
    assert _render(res) == ['Visit ', ('URL', 'https://boltons.rtfd.org'), '!']
    assert isinstance(res[1], URL)


def test_find_all_links_no_links():
    assert find_all_links('nothing to see here') == []
    assert find_all_links('') == []
    assert find_all_links('nothing to see', with_text=True) == ['nothing to see']


def test_find_all_links_empty_with_text():
    assert find_all_links('', with_text=True) == []


def test_find_all_links_multiple_in_order():
    res = find_all_links('http://a.com/x and https://b.org/y')
    assert [u.to_text() for u in res] == ['http://a.com/x', 'https://b.org/y']


def test_find_all_links_with_text_interleaved():
    res = find_all_links('a http://x.com/1 b http://y.org/2 c', with_text=True)
    assert _render(res) == ['a ', ('URL', 'http://x.com/1'), ' b ',
                            ('URL', 'http://y.org/2'), ' c']


def test_find_all_links_with_text_joined_text_reconstructs_input():
    text = 'start http://x.com/1, middle http://y.org/2. end'
    res = find_all_links(text, with_text=True)
    rebuilt = ''.join(i if isinstance(i, str) else i.to_text() for i in res)
    assert rebuilt == text


def test_find_all_links_schemeless_gets_default_scheme():
    res = find_all_links('see www.example.com/page now')
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].to_text() == 'https://www.example.com/page'


def test_find_all_links_custom_default_scheme():
    res = find_all_links('see www.example.com/page now', default_scheme='http')
    assert len(res) == 1
    assert res[0].scheme == 'http'
    assert res[0].to_text() == 'http://www.example.com/page'


def test_find_all_links_default_scheme_disabled():
    text = 'see www.example.com/page now'
    assert find_all_links(text, default_scheme=False) == []
    assert find_all_links(text, default_scheme=False, with_text=True) == [text]


def test_find_all_links_explicit_scheme_ignores_default_scheme():
    res = find_all_links('http://a.com/x', default_scheme='ftp')
    assert len(res) == 1
    assert res[0].scheme == 'http'


def test_find_all_links_schemes_filter():
    res = find_all_links('http://a.com/x and https://b.org/y', schemes=['https'])
    assert len(res) == 1
    assert res[0].scheme == 'https'
    assert res[0].host == 'b.org'


def test_find_all_links_schemes_filter_matches_all_when_empty():
    res = find_all_links('http://a.com/x and https://b.org/y', schemes=())
    assert len(res) == 2


def test_find_all_links_schemes_filter_excludes_everything():
    assert find_all_links('http://a.com/x', schemes=['ftp']) == []


def test_find_all_links_schemes_filter_applies_to_default_scheme():
    text = 'www.example.com/page'
    assert len(find_all_links(text, schemes=['https'])) == 1
    assert find_all_links(text, schemes=['http']) == []


def test_find_all_links_broken_port_is_skipped():
    assert find_all_links('http://example.com:abc/') == []


def test_find_all_links_broken_port_kept_as_text():
    text = 'bad http://example.com:abc/ end'
    assert find_all_links(text, with_text=True) == [text]


def test_find_all_links_trailing_punctuation_excluded():
    res = find_all_links('go to http://example.com/a, then http://b.org/c.')
    assert [u.to_text() for u in res] == ['http://example.com/a', 'http://b.org/c']


# ------------------------------------------------------------------ unquote

def test_unquote_no_percent_returned_as_is():
    assert unquote('abc def') == 'abc def'
    assert unquote('') == ''


def test_unquote_basic():
    assert unquote('abc%20def') == 'abc def'
    assert unquote('%41%42%43') == 'ABC'


def test_unquote_lowercase_hex():
    assert unquote('%4a%4A') == 'JJ'


def test_unquote_utf8_multibyte():
    assert unquote('%E2%82%AC') == '€'
    assert unquote('%C3%A9') == '\xe9'
    assert unquote('x%F0%9F%98%80y') == 'x\U0001F600y'


def test_unquote_invalid_utf8_replaced_by_default():
    assert unquote('%FF') == '�'
    assert unquote('a%FFb') == 'a�b'


def test_unquote_errors_strict_raises():
    with pytest.raises(UnicodeDecodeError):
        unquote('%FF', errors='strict')


def test_unquote_errors_ignore():
    assert unquote('a%FFb', errors='ignore') == 'ab'


def test_unquote_errors_none_means_replace():
    assert unquote('%FF', errors=None) == '�'


def test_unquote_encoding_param():
    assert unquote('%E9', encoding='latin-1') == '\xe9'
    assert unquote('%E9') == '�'


def test_unquote_encoding_none_means_utf8():
    assert unquote('%E2%82%AC', encoding=None) == '€'


def test_unquote_malformed_escapes_left_alone():
    assert unquote('a%zz') == 'a%zz'
    assert unquote('100%') == '100%'
    assert unquote('%4') == '%4'
    assert unquote('%%41') == '%A'


def test_unquote_percent_25_not_double_decoded():
    assert unquote('%2541') == '%41'
    assert unquote('%25') == '%'


def test_unquote_non_ascii_text_preserved():
    assert unquote('\xe9%20x') == '\xe9 x'
    assert unquote('€%41') == '€A'


def test_unquote_mixed_text_and_escapes():
    assert unquote('a%20b%2Fc/d') == 'a b/c/d'
    assert unquote('%41bc%42') == 'AbcB'


# --------------------------------------------------------- unquote_to_bytes

def test_unquote_to_bytes_empty():
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_basic():
    assert unquote_to_bytes('abc%20def') == b'abc def'


def test_unquote_to_bytes_no_percent():
    assert unquote_to_bytes('abc') == b'abc'
    assert unquote_to_bytes(b'abc') == b'abc'


def test_unquote_to_bytes_bytes_input():
    assert unquote_to_bytes(b'a%41%00z') == b'aA\x00z'


def test_unquote_to_bytes_hex_case():
    assert unquote_to_bytes('%4a%4A%ff%FF') == b'JJ\xff\xff'


def test_unquote_to_bytes_non_ascii_str_encoded_utf8():
    assert unquote_to_bytes('\xe9') == b'\xc3\xa9'
    assert unquote_to_bytes('\xe9%41') == b'\xc3\xa9A'


def test_unquote_to_bytes_malformed_left_alone():
    assert unquote_to_bytes('%zz') == b'%zz'
    assert unquote_to_bytes('%') == b'%'
    assert unquote_to_bytes('a%4') == b'a%4'
    assert unquote_to_bytes('%%41') == b'%A'


def test_unquote_to_bytes_trailing_text_after_escape_kept():
    assert unquote_to_bytes('%41BC') == b'ABC'
    assert unquote_to_bytes('x%41y%42z') == b'xAyBz'


def test_unquote_to_bytes_non_string_raises():
    with pytest.raises(AttributeError):
        unquote_to_bytes(None)


# ---------------------------------------------------------- register_scheme

def test_register_scheme_netloc_with_port(restore_schemes):
    register_scheme('zzproto1', uses_netloc=True, default_port=1234)
    assert SCHEME_PORT_MAP['zzproto1'] == 1234
    assert 'zzproto1' not in NO_NETLOC_SCHEMES


def test_register_scheme_text_lowercased(restore_schemes):
    register_scheme('ZzProto2', uses_netloc=True, default_port=5)
    assert SCHEME_PORT_MAP['zzproto2'] == 5
    assert 'ZzProto2' not in SCHEME_PORT_MAP


def test_register_scheme_port_coerced_to_int(restore_schemes):
    register_scheme('zzproto3', uses_netloc=True, default_port='99')
    assert SCHEME_PORT_MAP['zzproto3'] == 99
    assert isinstance(SCHEME_PORT_MAP['zzproto3'], int)


def test_register_scheme_bad_port_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('zzproto4', uses_netloc=True, default_port='abc')
    assert 'zzproto4' not in SCHEME_PORT_MAP
    assert 'zzproto4' not in NO_NETLOC_SCHEMES


def test_register_scheme_netloc_no_port(restore_schemes):
    register_scheme('zzproto5', uses_netloc=True)
    assert 'zzproto5' in SCHEME_PORT_MAP
    assert SCHEME_PORT_MAP['zzproto5'] is None


def test_register_scheme_no_netloc(restore_schemes):
    register_scheme('zzproto6', uses_netloc=False)
    assert 'zzproto6' in NO_NETLOC_SCHEMES
    assert 'zzproto6' not in SCHEME_PORT_MAP


def test_register_scheme_no_netloc_removes_existing_port(restore_schemes):
    register_scheme('zzproto7', uses_netloc=True, default_port=7)
    register_scheme('zzproto7', uses_netloc=False)
    assert 'zzproto7' in NO_NETLOC_SCHEMES
    assert 'zzproto7' not in SCHEME_PORT_MAP


def test_register_scheme_netloc_removes_from_no_netloc(restore_schemes):
    register_scheme('zzproto8', uses_netloc=False)
    register_scheme('zzproto8', uses_netloc=True, default_port=8)
    assert 'zzproto8' not in NO_NETLOC_SCHEMES
    assert SCHEME_PORT_MAP['zzproto8'] == 8


def test_register_scheme_no_netloc_with_port_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('zzproto9', uses_netloc=False, default_port=80)
    assert 'zzproto9' not in NO_NETLOC_SCHEMES
    assert 'zzproto9' not in SCHEME_PORT_MAP


def test_register_scheme_invalid_uses_netloc_raises(restore_schemes):
    with pytest.raises(ValueError):
        register_scheme('zzproto10', uses_netloc='yes')
    with pytest.raises(ValueError):
        register_scheme('zzproto10', uses_netloc=1)
    assert 'zzproto10' not in SCHEME_PORT_MAP
    assert 'zzproto10' not in NO_NETLOC_SCHEMES


def test_register_scheme_none_netloc_is_noop(restore_schemes):
    before_map = dict(SCHEME_PORT_MAP)
    before_no = set(NO_NETLOC_SCHEMES)
    register_scheme('zzproto11')
    assert SCHEME_PORT_MAP == before_map
    assert NO_NETLOC_SCHEMES == before_no


def test_register_scheme_returns_none(restore_schemes):
    assert register_scheme('zzproto12', uses_netloc=True) is None


def test_register_scheme_restore_fixture_effective():
    # runs after tests that registered schemes; nothing may have leaked
    for name in ('zzproto1', 'zzproto2', 'zzproto3', 'zzproto5',
                 'zzproto6', 'zzproto7', 'zzproto8'):
        assert name not in SCHEME_PORT_MAP
        assert name not in NO_NETLOC_SCHEMES


def test_register_scheme_affects_url_rendering(restore_schemes):
    register_scheme('zzproto13', uses_netloc=True, default_port=1234)
    assert URL('zzproto13://h.com:1234/x').to_text() == 'zzproto13://h.com/x'
    assert URL('zzproto13://h.com:1235/x').to_text() == 'zzproto13://h.com:1235/x'


# ------------------------------------------------------------------ to_text

def test_to_text_doc_example_fragment():
    url = URL('http://listen.hatnote.com')
    url.fragment = 'en'
    assert url.to_text() == 'http://listen.hatnote.com#en'


@pytest.mark.parametrize('text', [
    'http://example.com',
    'http://example.com/',
    'http://example.com/a/b',
    'http://example.com/a/b?x=1&y=2',
    'http://example.com/a/b?x=1&y=2#frag',
    'http://example.com/#frag',
    'http://user:pw@example.com/p',
    'http://user@example.com/p',
    'http://example.com:8080/p',
    'http://user:pw@example.com:8080/p?q=1#f',
    'http://[::1]:8080/x',
    'http://[2001:db8::1]/x',
    'https://example.com/a/b/',
    '/a/b?x=1',
    '/a/b#frag',
    'a/b',
])
def test_to_text_roundtrip(text):
    assert URL(text).to_text() == text


def test_to_text_default_port_dropped():
    assert URL('http://example.com:80/').to_text() == 'http://example.com/'
    assert URL('https://example.com:443/').to_text() == 'https://example.com/'


def test_to_text_non_default_port_kept():
    assert URL('http://example.com:81/').to_text() == 'http://example.com:81/'
    # 443 is the https default, not the http one
    assert URL('http://example.com:443/').to_text() == 'http://example.com:443/'
    assert URL('https://example.com:80/').to_text() == 'https://example.com:80/'


def test_to_text_unknown_scheme_keeps_port():
    assert URL('qqunknown://h.com:99/x').to_text() == 'qqunknown://h.com:99/x'


def test_to_text_no_netloc_scheme_has_no_slashes():
    assert URL('mailto:joe').to_text() == 'mailto:joe'


def test_to_text_netloc_scheme_without_authority_gets_slashes():
    assert URL('http:///x').to_text() == 'http:///x'


def test_to_text_relative_path_with_authority_gets_slash():
    url = URL('http://example.com')
    url.path_parts = ('foo',)
    assert url.to_text() == 'http://example.com/foo'


def test_to_text_full_quote_percent_encodes_non_ascii_path():
    url = URL('http://example.com/\xe9')
    assert url.to_text(full_quote=True) == 'http://example.com/%C3%A9'
    assert url.to_text() == 'http://example.com/\xe9'


def test_to_text_full_quote_default_false():
    url = URL('http://example.com/\xe9')
    assert url.to_text() == url.to_text(full_quote=False)
    assert url.to_text() != url.to_text(full_quote=True)


def test_to_text_full_quote_idna_host():
    url = URL('http://b\xfccher.example/')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.example/'
    assert url.to_text() == 'http://b\xfccher.example/'


def test_to_text_repeated_query_keys_preserved():
    assert URL('http://a.com/?a=1&a=2&b=3').to_text() == 'http://a.com/?a=1&a=2&b=3'


def test_to_text_reflects_mutation():
    url = URL('http://example.com/a?x=1')
    url.scheme = 'https'
    url.fragment = 'top'
    assert url.to_text() == 'https://example.com/a?x=1#top'


# ------------------------------------------------------------ get_authority

def test_get_authority_doc_examples():
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'


def test_get_authority_userinfo_with_password():
    url = URL('http://u:p@h.com/')
    assert url.get_authority() == 'h.com'
    assert url.get_authority(with_userinfo=True) == 'u:p@h.com'


def test_get_authority_userinfo_without_password_has_no_colon():
    url = URL('http://u@h.com/')
    assert url.get_authority(with_userinfo=True) == 'u@h.com'


def test_get_authority_no_userinfo():
    url = URL('http://h.com/')
    assert url.get_authority(with_userinfo=True) == 'h.com'


def test_get_authority_default_port_omitted():
    assert URL('http://h.com:80').get_authority() == 'h.com'
    assert URL('https://h.com:443').get_authority() == 'h.com'


def test_get_authority_non_default_port_included():
    assert URL('http://h.com:443').get_authority() == 'h.com:443'
    assert URL('https://h.com:80').get_authority() == 'h.com:80'
    assert URL('http://h.com:8080').get_authority() == 'h.com:8080'


def test_get_authority_unknown_scheme_port_included():
    assert URL('qqunknown://h.com:99/').get_authority() == 'h.com:99'


def test_get_authority_ipv6_bracketed():
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'
    assert URL('http://[::1]:80/').get_authority() == '[::1]'


def test_get_authority_no_host_is_empty():
    assert URL('/path').get_authority() == ''
    assert URL('/path').get_authority(with_userinfo=True) == ''


def test_get_authority_full_quote_idna():
    url = URL('http://b\xfccher.example:8080/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.example:8080'
    assert url.get_authority() == 'b\xfccher.example:8080'


def test_get_authority_full_quote_leaves_ipv6_alone():
    assert URL('http://[::1]:81/').get_authority(full_quote=True) == '[::1]:81'


def test_get_authority_with_userinfo_defaults_false():
    url = URL('http://u:p@h.com/')
    assert '@' not in url.get_authority()
    assert '@' in url.get_authority(with_userinfo=True)
```
