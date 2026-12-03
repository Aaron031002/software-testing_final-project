```python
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
)


@pytest.fixture
def restored_scheme_tables():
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

def test_x_parse_host_invalid_ipv6_message():
    with pytest.raises(URLParseError) as ei:
        parse_host('[::zz]')
    msg = str(ei.value)
    assert 'invalid IPv6 host' in msg
    assert "'::zz'" in msg


@pytest.mark.parametrize('host', ['example.com:80', 'a:b', 'host:'])
def test_x_parse_host_colon_without_brackets_is_a_name(host):
    assert parse_host(host) == (None, host)


@pytest.mark.parametrize('host', ['a]', 'abc]', '[abc]', '[abc', '[a.b]'])
def test_x_parse_host_partial_or_colonless_brackets_are_a_name(host):
    assert parse_host(host) == (None, host)


# ---------------------------------------------------------------- parse_url

def test_x_parse_url_port_error_message_exact():
    with pytest.raises(URLParseError) as ei:
        parse_url('http://example.com:abc/')
    assert str(ei.value) == "expected integer for port, not 'abc'"


def test_x_parse_url_close_bracket_in_plain_host_port_raises():
    with pytest.raises(URLParseError) as ei:
        parse_url('http://example.com:80]')
    assert 'expected integer for port' in str(ei.value)


def test_x_parse_url_double_close_bracket_reports_port_error():
    with pytest.raises(URLParseError) as ei:
        parse_url('http://[::1]]')
    assert 'expected integer for port' in str(ei.value)


# ---------------------------------------------------------------- parse_qsl

def test_x_parse_qsl_key_uses_given_encoding():
    assert parse_qsl('caf%E9=1', encoding='latin-1') == [('café', '1')]
    assert parse_qsl('caf%E9=1') == [('caf�', '1')]


def test_x_parse_qsl_value_uses_given_encoding():
    assert parse_qsl('a=caf%E9', encoding='latin-1') == [('a', 'café')]
    assert parse_qsl('a=caf%E9') == [('a', 'caf�')]


def test_x_parse_qsl_empty_pair_in_middle_does_not_stop_parsing():
    assert parse_qsl('a=1&&b=2') == [('a', '1'), ('b', '2')]
    assert parse_qsl('&a=1;;b=2&') == [('a', '1'), ('b', '2')]
    assert parse_qsl('a=1&&&b=2&&c=3') == [('a', '1'), ('b', '2'), ('c', '3')]


# ---------------------------------------------------------------- find_all_links

def test_x_find_all_links_no_default_scheme_with_text_keeps_plain_text():
    text = 'see www.example.com and http://a.com/x'
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert all(isinstance(x, (str, URL)) for x in res)
    urls = [x for x in res if isinstance(x, URL)]
    assert [u.to_text() for u in urls] == ['http://a.com/x']
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


def test_x_find_all_links_no_default_scheme_with_text_link_first():
    text = 'www.example.com and http://a.com/x'
    res = find_all_links(text, default_scheme=False, with_text=True)
    assert None not in res
    assert all(isinstance(x, (str, URL)) for x in res)
    joined = ''.join(x if isinstance(x, str) else x.to_text() for x in res)
    assert joined == text


def test_x_find_all_links_with_text_leading_and_trailing_segments():
    res = find_all_links('go to www.example.com/a?b=1#c now', with_text=True)
    assert len(res) == 3
    assert res[0] == 'go to '
    assert isinstance(res[1], URL)
    assert res[1].host == 'www.example.com'
    assert res[2] == ' now'

    res = find_all_links('link http://user@example.com:8080/p?q=1 end',
                         with_text=True)
    assert len(res) == 3
    assert res[0] == 'link '
    assert isinstance(res[1], URL)
    assert res[1].host == 'example.com'
    assert res[1].port == 8080
    assert res[2] == ' end'


def test_x_find_all_links_with_text_between_two_links():
    res = find_all_links('a http://a.com/x and http://b.com/y z',
                         with_text=True)
    assert len(res) == 5
    assert res[0] == 'a '
    assert res[1].host == 'a.com'
    assert res[2] == ' and '
    assert res[3].host == 'b.com'
    assert res[4] == ' z'


# ---------------------------------------------------------------- register_scheme

def test_x_register_scheme_bad_port_message(restored_scheme_tables):
    with pytest.raises(ValueError) as ei:
        register_scheme('zzmsgone', uses_netloc=True, default_port='abc')
    assert str(ei.value) == \
        "default_port expected integer or None, not 'abc'"


def test_x_register_scheme_no_netloc_port_message(restored_scheme_tables):
    with pytest.raises(ValueError) as ei:
        register_scheme('zzmsgtwo', uses_netloc=False, default_port=80)
    assert str(ei.value) == \
        'unexpected default port while specifying non-netloc scheme: 80'


def test_x_register_scheme_bad_uses_netloc_message(restored_scheme_tables):
    with pytest.raises(ValueError) as ei:
        register_scheme('zzmsgthree', uses_netloc='yes')
    assert str(ei.value) == 'uses_netloc expected True, False, or None'


# ---------------------------------------------------------------- URL.to_text

def test_x_to_text_default_does_not_quote_host():
    url = URL('http://bücher.example/')
    assert url.to_text() == 'http://bücher.example/'
    assert url.to_text(full_quote=False) == 'http://bücher.example/'
    assert 'xn--' not in url.to_text()


def test_x_to_text_full_quote_encodes_host():
    url = URL('http://bücher.example/')
    assert url.to_text(full_quote=True) == 'http://xn--bcher-kva.example/'


def test_x_to_text_default_does_not_percent_encode_path():
    url = URL('http://example.com/café/x')
    assert '%C3%A9' not in url.to_text()
    assert '%C3%A9' not in url.to_text(full_quote=False)
    assert '%C3%A9' in url.to_text(full_quote=True)


def test_x_to_text_full_quote_encodes_query():
    url = URL('http://example.com/?q=café')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert 'caf%C3%A9' in quoted
    assert '%C3%A9' not in url.to_text()


def test_x_to_text_full_quote_encodes_fragment():
    url = URL('http://example.com/#café')
    quoted = url.to_text(full_quote=True)
    assert quoted.isascii()
    assert 'caf%C3%A9' in quoted
    assert '%C3%A9' not in url.to_text()


def test_x_to_text_netloc_scheme_without_host_gets_double_slash():
    assert URL('http:///x').to_text() == 'http:///x'


def test_x_to_text_path_already_starting_with_double_slash():
    url = URL('http:///x')
    url.path_parts = ('', '', 'x')
    assert url.to_text() == 'http://x'
```
