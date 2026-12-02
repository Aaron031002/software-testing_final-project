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


@pytest.fixture
def scheme_state():
    saved_map = dict(SCHEME_PORT_MAP)
    saved_no = set(NO_NETLOC_SCHEMES)
    yield
    SCHEME_PORT_MAP.clear()
    SCHEME_PORT_MAP.update(saved_map)
    NO_NETLOC_SCHEMES.clear()
    NO_NETLOC_SCHEMES.update(saved_no)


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


def test_parse_host_ipv6_brackets_stripped():
    assert parse_host('[::1]') == (socket.AF_INET6, '::1')
    assert parse_host('[2001:db8::1]') == (socket.AF_INET6, '2001:db8::1')


def test_parse_host_invalid_ipv6_raises():
    with pytest.raises(URLParseError, match='invalid IPv6 host'):
        parse_host('[zzz:yyy]')
    with pytest.raises(URLParseError):
        parse_host('[:::]')


def test_parse_host_unbalanced_brackets_not_ipv6():
    assert parse_host('[::1') == (None, '[::1')
    assert parse_host('::1]') == (None, '::1]')


def test_parse_host_bracketed_ipv4_without_colon_is_plain():
    assert parse_host('[1.2.3.4]') == (None, '[1.2.3.4]')


def test_parse_host_unbracketed_ipv6_is_plain():
    assert parse_host('::1') == (None, '::1')


# ----------------------------------------------------------------- parse_url

def test_parse_url_keys():
    res = parse_url('http://127.0.0.1:3000/?a=1')
    assert sorted(res.keys()) == [
        '_netloc_sep', 'authority', 'family', 'fragment', 'host', 'password',
        'path', 'port', 'query', 'scheme', 'username']
    assert res['family'] == socket.AF_INET
    assert res['host'] == '127.0.0.1'
    assert res['port'] == 3000
    assert res['path'] == '/'
    assert res['query'] == 'a=1'
    assert res['fragment'] is None


def test_parse_url_full():
    res = parse_url('https://user:secret@example.com:8443/a/b?x=1&y=2#frag')
    assert res['scheme'] == 'https'
    assert res['_netloc_sep'] == '//'
    assert res['authority'] == 'user:secret@example.com:8443'
    assert res['username'] == 'user'
    assert res['password'] == 'secret'
    assert res['host'] == 'example.com'
    assert res['family'] is None
    assert res['port'] == 8443
    assert res['path'] == '/a/b'
    assert res['query'] == 'x=1&y=2'
    assert res['fragment'] == 'frag'


def test_parse_url_relative_path_only():
    res = parse_url('url')
    assert res['scheme'] is None
    assert res['authority'] is None
    assert res['_netloc_sep'] is None
    assert res['path'] == 'url'
    assert res['host'] == ''
    assert res['port'] is None
    assert res['username'] is None
    assert res['password'] is None


def test_parse_url_no_authority_scheme():
    res = parse_url('mailto:someone@example.com')
    assert res['scheme'] == 'mailto'
    assert res['authority'] is None
    assert res['path'] == 'someone@example.com'
    assert res['host'] == ''


def test_parse_url_username_only():
    res = parse_url('http://user@host/')
    assert res['username'] == 'user'
    assert res['password'] == ''
    assert res['host'] == 'host'


def test_parse_url_no_userinfo():
    res = parse_url('http://host/')
    assert res['username'] is None
    assert res['password'] is None


def test_parse_url_at_sign_in_password_uses_last_at():
    res = parse_url('http://u:p@w@host/')
    assert res['username'] == 'u'
    assert res['password'] == 'p@w'
    assert res['host'] == 'host'


def test_parse_url_colon_in_password():
    res = parse_url('http://u:p:q@host/')
    assert res['username'] == 'u'
    assert res['password'] == 'p:q'


def test_parse_url_ipv6_with_port():
    res = parse_url('http://[::1]:8080/x')
    assert res['family'] == socket.AF_INET6
    assert res['host'] == '::1'
    assert res['port'] == 8080
    assert res['path'] == '/x'


def test_parse_url_ipv6_without_port():
    res = parse_url('http://[2001:db8::1]/')
    assert res['family'] == socket.AF_INET6
    assert res['host'] == '2001:db8::1'
    assert res['port'] is None


def test_parse_url_ipv6_empty_port():
    res = parse_url('http://[::1]:/')
    assert res['host'] == '::1'
    assert res['port'] is None


def test_parse_url_bad_ipv6_raises():
    with pytest.raises(URLParseError):
        parse_url('http://[:::]/')


def test_parse_url_ipv6_bad_port_raises():
    with pytest.raises(URLParseError):
        parse_url('http://[::1]:abc/')


def test_parse_url_bad_port_raises():
    with pytest.raises(URLParseError, match='expected integer for port'):
        parse_url('http://host:abc/')
    with pytest.raises(URLParseError):
        parse_url('http://host:80:90/')


def test_parse_url_empty_port_ok():
    res = parse_url('http://host:/path')
    assert res['host'] == 'host'
    assert res['port'] is None
    assert res['path'] == '/path'


def test_parse_url_port_zero():
    assert parse_url('http://host:0/')['port'] == 0


def test_parse_url_empty_query_vs_missing():
    assert parse_url('http://h/p?')['query'] == ''
    assert parse_url('http://h/p')['query'] is None
    assert parse_url('http://h/p#')['fragment'] == ''


def test_parse_url_fragment_may_contain_question_mark():
    res = parse_url('http://h/p#a?b')
    assert res['fragment'] == 'a?b'
    assert res['query'] is None


def test_parse_url_accepts_non_str():
    class Thing:
        def __str__(self):
            return 'http://example.org/z'
    res = parse_url(Thing())
    assert res['host'] == 'example.org'
    assert res['path'] == '/z'


# ----------------------------------------------------------------- parse_qsl

def test_parse_qsl_basic():
    assert parse_qsl('a=1&b=2') == [('a', '1'), ('b', '2')]


def test_parse_qsl_semicolon_separator():
    assert parse_qsl('a=1;b=2&c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


def test_parse_qsl_empty_inputs():
    assert parse_qsl('') == []
    assert parse_qsl('&&;;') == []


def test_parse_qsl_blank_values_kept_as_none():
    assert parse_qsl('a&b=') == [('a', None), ('b', None)]


def test_parse_qsl_blank_values_dropped():
    assert parse_qsl('a&b=&c=3', keep_blank_values=False) == [('c', '3')]
    assert parse_qsl('a=', keep_blank_values=False) == []


def test_parse_qsl_plus_and_percent_decoding():
    assert parse_qsl('a=b+c&d%20e=f%26g') == [('a', 'b c'), ('d e', 'f&g')]


def test_parse_qsl_encoded_plus_stays_plus():
    assert parse_qsl('a=%2B&%2B=1') == [('a', '+'), ('+', '1')]


def test_parse_qsl_value_with_equals():
    assert parse_qsl('a=1=2') == [('a', '1=2')]


def test_parse_qsl_empty_key():
    assert parse_qsl('=v') == [('', 'v')]


def test_parse_qsl_zero_string_value_kept():
    assert parse_qsl('a=0') == [('a', '0')]


def test_parse_qsl_utf8_default():
    assert parse_qsl('k=%C3%A9') == [('k', 'é')]


def test_parse_qsl_encoding_param():
    assert parse_qsl('k=%e9', encoding='latin-1') == [('k', 'é')]
    assert parse_qsl('%e9=1', encoding='latin-1') == [('é', '1')]


def test_parse_qsl_duplicate_keys_preserved_in_order():
    assert parse_qsl('a=1&a=2&b=3&a=4') == [
        ('a', '1'), ('a', '2'), ('b', '3'), ('a', '4')]


# --------------------------------------------------------- resolve_path_parts

def test_resolve_path_parts_empty():
    assert resolve_path_parts([]) == []


def test_resolve_path_parts_no_dots():
    assert resolve_path_parts(['', 'a', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_single_dot_removed():
    assert resolve_path_parts(['', 'a', '.', 'b']) == ['', 'a', 'b']


def test_resolve_path_parts_double_dot_pops():
    assert resolve_path_parts(['', 'a', 'b', '..', 'c']) == ['', 'a', 'c']


def test_resolve_path_parts_cannot_unroot():
    assert resolve_path_parts(['', '..', 'a']) == ['', 'a']
    assert resolve_path_parts(['', 'a', '..', '..', 'b']) == ['', 'b']


def test_resolve_path_parts_relative_path_can_pop_first_segment():
    assert resolve_path_parts(['a', '..', 'b']) == ['b']


def test_resolve_path_parts_relative_dotdot_with_nothing_to_pop():
    assert resolve_path_parts(['..', 'a']) == ['a']


def test_resolve_path_parts_trailing_dot_adds_empty_segment():
    assert resolve_path_parts(['', 'a', '.']) == ['', 'a', '']


def test_resolve_path_parts_trailing_dotdot_adds_empty_segment():
    assert resolve_path_parts(['', 'a', 'b', '..']) == ['', 'a', '']
    assert resolve_path_parts(['a', '..']) == ['']
    assert resolve_path_parts(['..']) == ['']
    assert resolve_path_parts(['']) == ['']


def test_resolve_path_parts_dotdot_beyond_root_trailing():
    assert resolve_path_parts(['', 'a', 'b', '..', '..', '..']) == ['', '']


def test_resolve_path_parts_dot_in_middle_no_trailing_slash():
    assert resolve_path_parts(['', '.', 'a']) == ['', 'a']


def test_resolve_path_parts_empty_segments_kept():
    assert resolve_path_parts(['', 'a', '', 'b']) == ['', 'a', '', 'b']


def test_resolve_path_parts_does_not_mutate_input_and_accepts_tuple():
    src = ['', 'a', '..', 'b']
    assert resolve_path_parts(src) == ['', 'b']
    assert src == ['', 'a', '..', 'b']
    assert resolve_path_parts(('', 'a', '..', 'b')) == ['', 'b']


def test_resolve_path_parts_dotdot_as_substring_is_literal():
    assert resolve_path_parts(['', '...', 'a..', '.a']) == ['', '...', 'a..', '.a']


# ------------------------------------------------------------ find_all_links

def test_find_all_links_doc_example():
    res = find_all_links('Visit https://boltons.rtfd.org!')
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].to_text() == 'https://boltons.rtfd.org'
    assert res[0].scheme == 'https'
    assert res[0].host == 'boltons.rtfd.org'


def test_find_all_links_with_text():
    res = find_all_links('Visit https://boltons.rtfd.org!', with_text=True)
    assert len(res) == 3
    assert res[0] == 'Visit '
    assert isinstance(res[1], URL)
    assert res[1].to_text() == 'https://boltons.rtfd.org'
    assert res[2] == '!'


def test_find_all_links_no_urls():
    assert find_all_links('nothing to see here') == []
    assert find_all_links('') == []


def test_find_all_links_no_urls_with_text_returns_whole_text():
    assert find_all_links('nothing to see here', with_text=True) == [
        'nothing to see here']


def test_find_all_links_without_text_has_only_urls():
    res = find_all_links('a http://one.com b http://two.org c')
    assert all(isinstance(r, URL) for r in res)
    assert [r.host for r in res] == ['one.com', 'two.org']


def test_find_all_links_multiple_with_text_order():
    res = find_all_links('a http://one.com b http://two.org c', with_text=True)
    assert [type(r) is URL for r in res] == [False, True, False, True, False]
    assert res[0] == 'a '
    assert res[1].host == 'one.com'
    assert res[2] == ' b '
    assert res[3].host == 'two.org'
    assert res[4] == ' c'


def test_find_all_links_no_leading_or_trailing_text():
    res = find_all_links('http://one.com', with_text=True)
    assert len(res) == 1
    assert isinstance(res[0], URL)
    assert res[0].host == 'one.com'


def test_find_all_links_schemes_filter():
    text = 'http://a.com and ftp://b.com'
    res = find_all_links(text, schemes=['http'])
    assert len(res) == 1
    assert res[0].scheme == 'http'
    assert res[0].host == 'a.com'
    res = find_all_links(text, schemes=['ftp'])
    assert len(res) == 1
    assert res[0].scheme == 'ftp'
    assert res[0].host == 'b.com'
    res = find_all_links(text, schemes=['gopher'])
    assert res == []
    res = find_all_links(text)
    assert [r.scheme for r in res] == ['http', 'ftp']


def test_find_all_links_schemes_filter_with_text_keeps_filtered_as_text():
    text = 'http://a.com and ftp://b.com'
    res = find_all_links(text, with_text=True, schemes=['http'])
    assert isinstance(res[0], URL)
    assert res[0].host == 'a.com'
    assert len(res) == 2
    assert isinstance(res[1], str)
    assert 'ftp://b.com' in res[1]
    assert 'and' in res[1]


def test_find_all_links_default_scheme_applied_to_schemeless():
    res = find_all_links('see www.example.com now')
    for r in res:
        assert r.scheme == 'https'
    res_ftp = find_all_links('see www.example.com now', default_scheme='ftp')
    assert len(res_ftp) == len(res)
    for r in res_ftp:
        assert r.scheme == 'ftp'


def test_find_all_links_default_scheme_disabled_keeps_text_intact():
    text = 'see www.example.com now http://real.org end'
    res = find_all_links(text, with_text=True, default_scheme=False)
    hosts = [r.host for r in res if isinstance(r, URL)]
    assert hosts == ['real.org']
    for r in res:
        if isinstance(r, URL):
            assert r.scheme == 'http'
    joined = ''.join(r if isinstance(r, str) else r.to_text() for r in res)
    assert joined == text


def test_find_all_links_default_scheme_disabled_drops_schemeless_urls():
    res = find_all_links('see www.example.com now', default_scheme=False)
    assert res == []


def test_find_all_links_text_reconstructs_original():
    text = 'Go to https://x.org/path?q=1 or http://y.net/ today.'
    res = find_all_links(text, with_text=True)
    joined = ''.join(r if isinstance(r, str) else r.to_text() for r in res)
    assert joined == text


# ------------------------------------------------------------------- unquote

def test_unquote_basic():
    assert unquote('abc%20def') == 'abc def'


def test_unquote_no_percent_returned_unchanged():
    assert unquote('abc def') == 'abc def'
    assert unquote('') == ''


def test_unquote_multiple_escapes():
    assert unquote('%41%42%43') == 'ABC'
    assert unquote('a%2Fb%2fc') == 'a/b/c'


def test_unquote_utf8_multibyte():
    assert unquote('%E4%B8%AD%E6%96%87') == '中文'
    assert unquote('%c3%a9') == 'é'


def test_unquote_invalid_escape_left_alone():
    assert unquote('%zz') == '%zz'
    assert unquote('100%') == '100%'
    assert unquote('a%2') == 'a%2'
    assert unquote('%4g') == '%4g'


def test_unquote_does_not_decode_plus():
    assert unquote('a+b') == 'a+b'
    assert unquote('a+b%20c') == 'a+b c'


def test_unquote_non_ascii_text_preserved():
    assert unquote('é%20x') == 'é x'
    assert unquote('%41中%42') == 'A中B'


def test_unquote_invalid_utf8_replaced_by_default():
    assert unquote('%ff') == '�'
    assert unquote('a%ffb') == 'a�b'


def test_unquote_errors_strict_raises():
    with pytest.raises(UnicodeDecodeError):
        unquote('%ff', errors='strict')


def test_unquote_errors_ignore():
    assert unquote('a%ffb', errors='ignore') == 'ab'


def test_unquote_errors_none_means_replace():
    assert unquote('%ff', errors=None) == '�'


def test_unquote_encoding_latin1():
    assert unquote('%e9', encoding='latin-1') == 'é'
    assert unquote('%e9') == '�'


def test_unquote_encoding_none_means_utf8():
    assert unquote('%c3%a9', encoding=None) == 'é'


def test_unquote_percent_percent():
    assert unquote('%%41') == '%A'


# ---------------------------------------------------------- unquote_to_bytes

def test_unquote_to_bytes_empty():
    assert unquote_to_bytes('') == b''
    assert unquote_to_bytes(b'') == b''


def test_unquote_to_bytes_basic():
    assert unquote_to_bytes('abc%20def') == b'abc def'


def test_unquote_to_bytes_no_percent():
    assert unquote_to_bytes('abc') == b'abc'
    assert unquote_to_bytes(b'abc') == b'abc'


def test_unquote_to_bytes_bytes_input():
    assert unquote_to_bytes(b'a%41%2f') == b'aA/'


def test_unquote_to_bytes_non_ascii_text_utf8_encoded():
    assert unquote_to_bytes('é') == b'\xc3\xa9'
    assert unquote_to_bytes('é%41') == b'\xc3\xa9A'


def test_unquote_to_bytes_raw_bytes():
    assert unquote_to_bytes('%e4%b8') == b'\xe4\xb8'
    assert unquote_to_bytes('%00%ff') == b'\x00\xff'


def test_unquote_to_bytes_invalid_escapes_kept():
    assert unquote_to_bytes('%zz') == b'%zz'
    assert unquote_to_bytes('%') == b'%'
    assert unquote_to_bytes('100%') == b'100%'
    assert unquote_to_bytes('%4') == b'%4'
    assert unquote_to_bytes('%41%') == b'A%'
    assert unquote_to_bytes('%4z41') == b'%4z41'


def test_unquote_to_bytes_case_insensitive_hex():
    assert unquote_to_bytes('%2F%2f') == b'//'
    assert unquote_to_bytes('%Aa') == b'\xaa'


def test_unquote_to_bytes_non_string_raises():
    with pytest.raises(AttributeError):
        unquote_to_bytes(None)


# ----------------------------------------------------------- register_scheme

def test_register_scheme_netloc_with_port(scheme_state):
    register_scheme('ZZFoo', uses_netloc=True, default_port=1234)
    assert SCHEME_PORT_MAP['zzfoo'] == 1234
    assert 'zzfoo' not in NO_NETLOC_SCHEMES
    assert 'ZZFoo' not in SCHEME_PORT_MAP


def test_register_scheme_port_string_converted_to_int(scheme_state):
    register_scheme('zzfoo', uses_netloc=True, default_port='4321')
    assert SCHEME_PORT_MAP['zzfoo'] == 4321
    assert isinstance(SCHEME_PORT_MAP['zzfoo'], int)


def test_register_scheme_netloc_without_port(scheme_state):
    register_scheme('zzfoo', uses_netloc=True)
    assert 'zzfoo' in SCHEME_PORT_MAP
    assert SCHEME_PORT_MAP['zzfoo'] is None


def test_register_scheme_no_netloc(scheme_state):
    register_scheme('zzbar', uses_netloc=False)
    assert 'zzbar' in NO_NETLOC_SCHEMES
    assert 'zzbar' not in SCHEME_PORT_MAP


def test_register_scheme_no_netloc_removes_existing_port(scheme_state):
    register_scheme('zzbar', uses_netloc=True, default_port=5)
    assert SCHEME_PORT_MAP['zzbar'] == 5
    register_scheme('zzbar', uses_netloc=False)
    assert 'zzbar' not in SCHEME_PORT_MAP
    assert 'zzbar' in NO_NETLOC_SCHEMES


def test_register_scheme_netloc_true_removes_from_no_netloc(scheme_state):
    register_scheme('zzbar', uses_netloc=False)
    assert 'zzbar' in NO_NETLOC_SCHEMES
    register_scheme('zzbar', uses_netloc=True, default_port=7)
    assert 'zzbar' not in NO_NETLOC_SCHEMES
    assert SCHEME_PORT_MAP['zzbar'] == 7


def test_register_scheme_no_netloc_with_port_raises(scheme_state):
    with pytest.raises(ValueError, match='unexpected default port'):
        register_scheme('zzbaz', uses_netloc=False, default_port=80)
    assert 'zzbaz' not in NO_NETLOC_SCHEMES
    assert 'zzbaz' not in SCHEME_PORT_MAP


def test_register_scheme_bad_port_raises(scheme_state):
    with pytest.raises(ValueError, match='default_port expected integer'):
        register_scheme('zzbaz', uses_netloc=True, default_port='abc')
    assert 'zzbaz' not in SCHEME_PORT_MAP


def test_register_scheme_bad_uses_netloc_raises(scheme_state):
    with pytest.raises(ValueError, match='uses_netloc expected'):
        register_scheme('zzbaz', uses_netloc='yes')
    assert 'zzbaz' not in SCHEME_PORT_MAP
    assert 'zzbaz' not in NO_NETLOC_SCHEMES


def test_register_scheme_none_changes_nothing(scheme_state):
    before_map = dict(SCHEME_PORT_MAP)
    before_no = set(NO_NETLOC_SCHEMES)
    assert register_scheme('zzqux') is None
    assert register_scheme('zzqux', default_port=99) is None
    assert SCHEME_PORT_MAP == before_map
    assert NO_NETLOC_SCHEMES == before_no


def test_register_scheme_affects_url_default_port(scheme_state):
    register_scheme('zzfoo', uses_netloc=True, default_port=99)
    assert URL('zzfoo://h:99/x').to_text() == 'zzfoo://h/x'
    assert URL('zzfoo://h:100/x').to_text() == 'zzfoo://h:100/x'


def test_register_scheme_affects_url_slashes(scheme_state):
    register_scheme('zzmail', uses_netloc=False)
    assert URL('zzmail:abc').to_text() == 'zzmail:abc'
    register_scheme('zzmail', uses_netloc=True)
    assert URL('zzmail:abc').to_text() == 'zzmail://abc'


# ------------------------------------------------------------------- to_text

def test_to_text_doc_example():
    url = URL('http://listen.hatnote.com')
    url.fragment = 'en'
    assert url.to_text() == 'http://listen.hatnote.com#en'


def test_to_text_round_trip_full():
    text = 'http://user:pw@example.com:8080/a/b?x=1&y=2#frag'
    assert URL(text).to_text() == text


def test_to_text_simple_round_trips():
    for text in ['http://example.com/', 'http://example.com/a/b/c',
                 'https://example.com/?q=1', 'http://example.com/#top',
                 'ftp://user@ftp.debian.org:2121/debian/README']:
        assert URL(text).to_text() == text


def test_to_text_default_port_dropped():
    assert URL('http://example.com:80/').to_text() == 'http://example.com/'
    assert URL('https://example.com:443/x').to_text() == 'https://example.com/x'


def test_to_text_non_default_port_kept():
    assert URL('https://example.com:80/').to_text() == 'https://example.com:80/'
    assert URL('http://example.com:8080/').to_text() == 'http://example.com:8080/'


def test_to_text_username_only():
    assert URL('ftp://user@h/').to_text() == 'ftp://user@h/'


def test_to_text_username_and_password():
    assert URL('ftp://user:pw@h/').to_text() == 'ftp://user:pw@h/'


def test_to_text_scheme_relative():
    assert URL('//host/p').to_text() == '//host/p'


def test_to_text_relative_path_has_no_scheme_or_slashes():
    assert URL('a/b').to_text() == 'a/b'


def test_to_text_query_and_fragment_order():
    assert URL('http://h/p?a=1#f').to_text() == 'http://h/p?a=1#f'


def test_to_text_ipv6_host_bracketed():
    assert URL('http://[::1]:8080/x').to_text() == 'http://[::1]:8080/x'
    assert URL('http://[::1]/x').to_text() == 'http://[::1]/x'


def test_to_text_full_quote_idna_host():
    url = URL('http://bücher.de/')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.de/'
    assert url.to_text(full_quote=False) == 'http://bücher.de/'
    assert url.to_text() == 'http://bücher.de/'


def test_to_text_fragment_set_after_parse():
    url = URL('http://h/p')
    url.fragment = 'x'
    assert url.to_text() == 'http://h/p#x'
    url.fragment = ''
    assert url.to_text() == 'http://h/p'


# ------------------------------------------------------------- get_authority

def test_get_authority_doc_examples():
    url = URL('ftp://user@ftp.debian.org:2121/debian/README')
    assert url.get_authority() == 'ftp.debian.org:2121'
    assert url.get_authority(with_userinfo=True) == 'user@ftp.debian.org:2121'


def test_get_authority_userinfo_with_password():
    url = URL('http://user:pw@example.com:8080/')
    assert url.get_authority() == 'example.com:8080'
    assert url.get_authority(with_userinfo=True) == 'user:pw@example.com:8080'


def test_get_authority_password_only():
    url = URL('http://:pw@example.com/')
    assert url.get_authority(with_userinfo=True) == ':pw@example.com'
    assert url.get_authority() == 'example.com'


def test_get_authority_default_port_omitted():
    assert URL('http://h:80/').get_authority() == 'h'
    assert URL('https://h:443/').get_authority() == 'h'
    assert URL('http://h:443/').get_authority() == 'h:443'


def test_get_authority_no_port():
    assert URL('http://h/').get_authority() == 'h'


def test_get_authority_ipv6():
    assert URL('http://[::1]:8080/').get_authority() == '[::1]:8080'
    assert URL('http://[::1]/').get_authority() == '[::1]'
    assert URL('http://u@[2001:db8::1]:81/').get_authority(
        with_userinfo=True) == 'u@[2001:db8::1]:81'


def test_get_authority_no_host_is_empty():
    assert URL('/just/a/path').get_authority() == ''
    assert URL('/just/a/path').get_authority(with_userinfo=True) == ''


def test_get_authority_full_quote_idna():
    url = URL('http://bücher.de:8080/')
    assert url.get_authority(full_quote=True) == 'xn--bcher-kva.de:8080'
    assert url.get_authority(full_quote=False) == 'bücher.de:8080'


def test_get_authority_full_quote_ipv6_not_idna_encoded():
    url = URL('http://[::1]:9/')
    assert url.get_authority(full_quote=True) == '[::1]:9'


def test_module_exposes_expected_names():
    assert urlutils.parse_url is parse_url
    assert urlutils.parse_host is parse_host
```
