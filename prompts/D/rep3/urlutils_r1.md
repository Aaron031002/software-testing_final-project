Below are the functions under test, their EP/BVA table, the current pytest
suite, and mutants (small deliberate bugs) that the suite does not detect.

Write additional tests that fail on these mutants and pass on the original code.
Skip a mutant if no test can tell it from the original (an equivalent mutant).

Rules:
- Answer with one Python code block holding one complete new test file, nothing else.
- Use test names that do not appear in the current suite.
- Import from `boltons.urlutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

## Functions

```python
def parse_host(host):
    """\
    Low-level function used to parse the host portion of a URL.

    Returns a tuple of (family, host) where *family* is a
    :mod:`socket` module constant or ``None``, and host is a string.

    >>> parse_host('googlewebsite.com') == (None, 'googlewebsite.com')
    True
    >>> parse_host('[::1]') == (socket.AF_INET6, '::1')
    True
    >>> parse_host('192.168.1.1') == (socket.AF_INET, '192.168.1.1')
    True

    Odd doctest formatting above due to py3's switch from int to enums
    for :mod:`socket` constants.

    """
    if not host:
        return None, ''
    if ':' in host and '[' == host[0] and ']' == host[-1]:
        host = host[1:-1]
        try:
            inet_pton(socket.AF_INET6, host)
        except OSError as se:
            raise URLParseError(f'invalid IPv6 host: {host!r} ({se!r})')
        except UnicodeEncodeError:
            pass  # TODO: this can't be a real host right?
        else:
            family = socket.AF_INET6
            return family, host
    try:
        inet_pton(socket.AF_INET, host)
    except (OSError, UnicodeEncodeError):
        family = None  # not an IP
    else:
        family = socket.AF_INET
    return family, host

def parse_url(url_text):
    """\
    Used to parse the text for a single URL into a dictionary, used
    internally by the :class:`URL` type.

    Note that "URL" has a very narrow, standards-based
    definition. While :func:`parse_url` may raise
    :class:`URLParseError` under a very limited number of conditions,
    such as non-integer port, a surprising number of strings are
    technically valid URLs. For instance, the text ``"url"`` is a
    valid URL, because it is a relative path.

    In short, do not expect this function to validate form inputs or
    other more colloquial usages of URLs.

    >>> res = parse_url('http://127.0.0.1:3000/?a=1')
    >>> sorted(res.keys())  # res is a basic dictionary
    ['_netloc_sep', 'authority', 'family', 'fragment', 'host', 'password', 'path', 'port', 'query', 'scheme', 'username']
    """
    url_text = str(url_text)
    # raise TypeError('parse_url expected text, not %r' % url_str)
    um = _URL_RE.match(url_text)
    try:
        gs = um.groupdict()
    except AttributeError:
        raise URLParseError('could not parse url: %r' % url_text)

    au_text = gs['authority']
    user, pw, hostinfo = None, None, au_text

    if au_text:
        userinfo, sep, hostinfo = au_text.rpartition('@')
        if sep:
            # TODO: empty userinfo error?
            user, _, pw = userinfo.partition(':')

    host, port = None, None
    if hostinfo:
        host, sep, port_str = hostinfo.partition(':')
        if sep:
            if host and host[0] == '[' and ']' in port_str:
                host_right, _, port_str = port_str.partition(']')
                host = host + ':' + host_right + ']'
                if port_str and port_str[0] == ':':
                    port_str = port_str[1:]

            try:
                port = int(port_str)
            except ValueError:
                if port_str:  # empty ports ok according to RFC 3986 6.2.3
                    raise URLParseError('expected integer for port, not %r'
                                        % port_str)
                port = None

    family, host = parse_host(host)

    gs['username'] = user
    gs['password'] = pw
    gs['family'] = family
    gs['host'] = host
    gs['port'] = port
    return gs

def parse_qsl(qs, keep_blank_values=True, encoding=DEFAULT_ENCODING):
    """
    Converts a query string into a list of (key, value) pairs.
    """
    pairs = [s2 for s1 in qs.split('&') for s2 in s1.split(';')]
    ret = []
    for pair in pairs:
        if not pair:
            continue
        key, _, value = pair.partition('=')
        if not value:
            if keep_blank_values:
                value = None
            else:
                continue
        key = unquote(key.replace('+', ' '), encoding=encoding)
        if value:
            value = unquote(value.replace('+', ' '), encoding=encoding)
        ret.append((key, value))
    return ret

def resolve_path_parts(path_parts):
    """Normalize the URL path by resolving segments of '.' and '..',
    resulting in a dot-free path.  See RFC 3986 section 5.2.4, Remove
    Dot Segments.
    """
    # TODO: what to do with multiple slashes
    ret = []

    for part in path_parts:
        if part == '.':
            pass
        elif part == '..':
            if ret and (len(ret) > 1 or ret[0]):  # prevent unrooting
                ret.pop()
        else:
            ret.append(part)

    if list(path_parts[-1:]) in (['.'], ['..']):
        ret.append('')

    return ret

def find_all_links(text, with_text=False, default_scheme='https', schemes=()):
    """This function uses heuristics to searches plain text for strings
    that look like URLs, returning a :class:`list` of :class:`URL`
    objects. It supports limiting the accepted schemes, and returning
    interleaved text as well.

    >>> find_all_links('Visit https://boltons.rtfd.org!')
    [URL(u'https://boltons.rtfd.org')]
    >>> find_all_links('Visit https://boltons.rtfd.org!', with_text=True)
    [u'Visit ', URL(u'https://boltons.rtfd.org'), u'!']

    Args:
       text (str): The text to search.

       with_text (bool): Whether or not to interleave plaintext blocks
          with the returned URL objects. Having all tokens can be
          useful for transforming the text, e.g., replacing links with
          HTML equivalents. Defaults to ``False``.

       default_scheme (str): Many URLs are written without the scheme
          component. This function can match a reasonable subset of
          those, provided *default_scheme* is set to a string. Set to
          ``False`` to disable matching scheme-less URLs. Defaults to
          ``'https'``.

       schemes (list): A list of strings that a URL's scheme must
          match in order to be included in the results. Defaults to
          empty, which matches all schemes.

    .. note:: Currently this function does not support finding IPv6
      addresses or URLs with netloc-less schemes, like mailto.

    """
    text = to_unicode(text)
    prev_end, start, end = 0, None, None
    ret = []
    _add = ret.append

    def _add_text(t):
        if ret and isinstance(ret[-1], str):
            ret[-1] += t
        else:
            _add(t)

    for match in _FIND_ALL_URL_RE.finditer(text):
        start, end = match.start(1), match.end(1)
        if prev_end < start and with_text:
            _add(text[prev_end:start])
        prev_end = end
        try:
            cur_url_text = match.group(0)
            cur_url = URL(cur_url_text)
            if not cur_url.scheme:
                if default_scheme:
                    cur_url = URL(default_scheme + '://' + cur_url_text)
                else:
                    if with_text:
                        _add_text(text[start:end])
                    continue
            if schemes and cur_url.scheme not in schemes:
                if with_text:
                    _add_text(text[start:end])
            else:
                _add(cur_url)
        except URLParseError:
            # currently this should only be hit with broken port
            # strings. the regex above doesn't support ipv6 addresses
            if with_text:
                _add_text(text[start:end])

    if with_text:
        tail = text[prev_end:]
        if tail:
            _add_text(tail)

    return ret

def unquote(string, encoding='utf-8', errors='replace'):
    """Percent-decode a string, by replacing %xx escapes with their
    single-character equivalent. The optional *encoding* and *errors*
    parameters specify how to decode percent-encoded sequences into
    Unicode characters, as accepted by the :meth:`bytes.decode()` method.  By
    default, percent-encoded sequences are decoded with UTF-8, and
    invalid sequences are replaced by a placeholder character.

    >>> unquote(u'abc%20def')
    u'abc def'
    """
    if '%' not in string:
        string.split
        return string
    if encoding is None:
        encoding = 'utf-8'
    if errors is None:
        errors = 'replace'
    bits = _ASCII_RE.split(string)
    res = [bits[0]]
    append = res.append
    for i in range(1, len(bits), 2):
        append(unquote_to_bytes(bits[i]).decode(encoding, errors))
        append(bits[i + 1])
    return ''.join(res)

def unquote_to_bytes(string):
    """unquote_to_bytes('abc%20def') -> b'abc def'."""
    # Note: strings are encoded as UTF-8. This is only an issue if it contains
    # unescaped non-ASCII characters, which URIs should not.
    if not string:
        # Is it a string-like object?
        string.split
        return b''
    if isinstance(string, str):
        string = string.encode('utf-8')
    bits = string.split(b'%')
    if len(bits) == 1:
        return string
    # import pdb;pdb.set_trace()
    res = [bits[0]]
    append = res.append

    for item in bits[1:]:
        try:
            append(_HEX_CHAR_MAP[item[:2]])
            append(item[2:])
        except KeyError:
            append(b'%')
            append(item)
    return b''.join(res)

def register_scheme(text, uses_netloc=None, default_port=None):
    """Registers new scheme information, resulting in correct port and
    slash behavior from the URL object. There are dozens of standard
    schemes preregistered, so this function is mostly meant for
    proprietary internal customizations or stopgaps on missing
    standards information. If a scheme seems to be missing, please
    `file an issue`_!

    Args:
        text (str): Text representing the scheme.
           (the 'http' in 'http://hatnote.com')
        uses_netloc (bool): Does the scheme support specifying a
           network host? For instance, "http" does, "mailto" does not.
        default_port (int): The default port, if any, for netloc-using
           schemes.

    .. _file an issue: https://github.com/mahmoud/boltons/issues
    """
    text = text.lower()
    if default_port is not None:
        try:
            default_port = int(default_port)
        except ValueError:
            raise ValueError('default_port expected integer or None, not %r'
                             % (default_port,))

    if uses_netloc is True:
        SCHEME_PORT_MAP[text] = default_port
        NO_NETLOC_SCHEMES.discard(text)
    elif uses_netloc is False:
        if default_port is not None:
            raise ValueError('unexpected default port while specifying'
                             ' non-netloc scheme: %r' % default_port)
        NO_NETLOC_SCHEMES.add(text)
        SCHEME_PORT_MAP.pop(text, None)
    elif uses_netloc is not None:
        raise ValueError('uses_netloc expected True, False, or None')

    return

# method of class URL
    def to_text(self, full_quote=False):
        """Render a string representing the current state of the URL
        object.

        >>> url = URL('http://listen.hatnote.com')
        >>> url.fragment = 'en'
        >>> print(url.to_text())
        http://listen.hatnote.com#en

        By setting the *full_quote* flag, the URL can either be fully
        quoted or minimally quoted. The most common characteristic of
        an encoded-URL is the presence of percent-encoded text (e.g.,
        %60).  Unquoted URLs are more readable and suitable
        for display, whereas fully-quoted URLs are more conservative
        and generally necessary for sending over the network.
        """
        scheme = self.scheme
        path = '/'.join([quote_path_part(p, full_quote=full_quote)
                          for p in self.path_parts])
        authority = self.get_authority(full_quote=full_quote,
                                       with_userinfo=True)
        query_string = self.query_params.to_text(full_quote=full_quote)
        fragment = quote_fragment_part(self.fragment, full_quote=full_quote)

        parts = []
        _add = parts.append
        if scheme:
            _add(scheme)
            _add(':')
        if authority:
            _add('//')
            _add(authority)
        elif (scheme and path[:2] != '//' and self.uses_netloc):
            _add('//')
        if path:
            if scheme and authority and path[:1] != '/':
                _add('/')
                # TODO: i think this is here because relative paths
                # with absolute authorities = undefined
            _add(path)
        if query_string:
            _add('?')
            _add(query_string)
        if fragment:
            _add('#')
            _add(fragment)
        return ''.join(parts)

# method of class URL
    def get_authority(self, full_quote=False, with_userinfo=False):
        """Used by URL schemes that have a network location,
        :meth:`~URL.get_authority` combines :attr:`username`,
        :attr:`password`, :attr:`host`, and :attr:`port` into one
        string, the *authority*, that is used for
        connecting to a network-accessible resource.

        Used internally by :meth:`~URL.to_text()` and can be useful
        for labeling connections.

        >>> url = URL('ftp://user@ftp.debian.org:2121/debian/README')
        >>> print(url.get_authority())
        ftp.debian.org:2121
        >>> print(url.get_authority(with_userinfo=True))
        user@ftp.debian.org:2121

        Args:
           full_quote (bool): Whether or not to apply IDNA encoding.
              Defaults to ``False``.
           with_userinfo (bool): Whether or not to include username
              and password, technically part of the
              authority. Defaults to ``False``.

        """
        parts = []
        _add = parts.append
        if with_userinfo and (self.username or self.password):
            _add(quote_userinfo_part(self.username))
            if self.password:
                _add(':')
                _add(quote_userinfo_part(self.password))
            _add('@')
        if self.host:
            if self.family == socket.AF_INET6:
                _add('[')
                _add(self.host)
                _add(']')
            elif full_quote:
                _add(self.host.encode('idna').decode('ascii'))
            else:
                _add(self.host)
            if self.port is not None and self.port != self.default_port:
                _add(':')
                _add(str(self.port))
        return ''.join(parts)
```

## EP/BVA table

# urlutils 等價類與邊界值

狀態：**AI 草稿，待專題作者審查**。預期行為取自 docstring 與它引用的 RFC 3986；標「未載明」的項目不可寫成斷言。

## PH parse_host(host)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PH-EP1 | 有效 | 一般網域名稱 | (None, host) |
| PH-EP2 | 有效 | IPv4 | (AF_INET, host) |
| PH-EP3 | 有效 | 方括號 IPv6 | (AF_INET6, 去掉方括號的位址) |
| PH-EP4 | 無效 | 方括號內不是有效 IPv6：[::zz] | URLParseError |
| PH-BV1 | 邊界 | 空字串、None | (None, '') |
| PH-BV2 | 邊界 | 255.255.255.255 與 256.0.0.1 | AF_INET；None（視為名稱） |
| PH-BV3 | 邊界 | 最短的 IPv6 [::] | (AF_INET6, '::') |

## PU parse_url(url_text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PU-EP1 | 有效 | scheme、userinfo、host、port、path、query、fragment 齊全 | 各欄位正確 |
| PU-EP2 | 有效 | 相對路徑 url | 只有 path |
| PU-EP3 | 有效 | IPv6 主機，有 port 與沒有 port | host 去方括號，port 正確或 None |
| PU-EP4 | 無效 | port 不是整數 | URLParseError |
| PU-EP5 | 有效 | 只有 username、沒有 password | password 為空字串或 None（未載明，只斷言 username） |
| PU-BV1 | 邊界 | port 0、1、65535 | 整數原值（0 不可被丟掉） |
| PU-BV2 | 邊界 | 冒號後 port 為空：http://a:/ | port 為 None |
| PU-BV3 | 邊界 | 空字串 | 不拋錯，host 為空 |
| PU-BV4 | 邊界 | password 含 @ 或 :（最後一個 @ 才是分隔） | username、password、host 切分正確 |

## QS parse_qsl(qs, keep_blank_values=True, encoding='utf8')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| QS-EP1 | 有效 | a=1&b=2 | 依序的 (key, value) |
| QS-EP2 | 有效 | 以分號分隔 | 與 & 相同 |
| QS-EP3 | 有效 | 加號與 %20 | 解成空白 |
| QS-EP4 | 有效 | 重複的 key | 全部保留且順序不變 |
| QS-BV1 | 邊界 | 空字串、只有 && | [] |
| QS-BV2 | 邊界 | a=、a，keep_blank_values=True | value 為 None |
| QS-BV3 | 邊界 | a=、a，keep_blank_values=False | 略過 |
| QS-BV4 | 邊界 | value 內含 =：a=b=c | ('a', 'b=c') |

## RP resolve_path_parts(path_parts)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| RP-EP1 | 有效 | 沒有點段 | 不變 |
| RP-EP2 | 有效 | 中間的 . | 移除 |
| RP-EP3 | 有效 | 中間的 .. | 移除前一段 |
| RP-BV1 | 邊界 | 空序列 | [] |
| RP-BV2 | 邊界 | 結尾為 . 或 .. | 結果以空字串結尾（保留斜線） |
| RP-BV3 | 邊界 | .. 比可移除的段數多 1，且為根路徑 | 不會移除根（第一個空字串） |

## FL find_all_links(text, with_text=False, default_scheme='https', schemes=())

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| FL-EP1 | 有效 | 文字中一個、多個連結 | 依序的 URL |
| FL-EP2 | 有效 | with_text=True | 文字與 URL 交錯，接起來涵蓋全文 |
| FL-EP3 | 有效 | www. 開頭沒有 scheme | 套用 default_scheme |
| FL-EP4 | 有效 | default_scheme=False | 沒有 scheme 的不算連結 |
| FL-EP5 | 有效 | schemes 限制 | 不符的 scheme 不回傳；with_text 時保留成文字 |
| FL-EP6 | 無效 | port 壞掉的連結 | 不拋錯，不回傳該連結 |
| FL-BV1 | 邊界 | 空字串 | [] |
| FL-BV2 | 邊界 | 整段文字就是連結，with_text=True | 只有一個 URL，沒有空字串 |
| FL-BV3 | 邊界 | 連結後緊接標點 | 標點不屬於連結 |

## UQ unquote(string, encoding='utf-8', errors='replace')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| UQ-EP1 | 有效 | 沒有 % | 原字串 |
| UQ-EP2 | 有效 | %20、UTF-8 多位元組 | 正確字元 |
| UQ-EP3 | 有效 | encoding=latin-1 | 依該編碼解碼 |
| UQ-EP4 | 無效 | 無效 UTF-8，errors 為 replace 與 strict | U+FFFD；UnicodeDecodeError |
| UQ-BV1 | 邊界 | 空字串 | '' |
| UQ-BV2 | 邊界 | 結尾只有 %、%2 | 保留原文 |
| UQ-BV3 | 邊界 | encoding=None、errors=None | 使用預設 |

## UB unquote_to_bytes(string)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| UB-EP1 | 有效 | str 與 bytes 輸入 | 相同的 bytes |
| UB-EP2 | 有效 | 大寫與小寫十六進位 | 相同結果 |
| UB-EP3 | 無效 | %zz 非十六進位 | 保留原文 |
| UB-BV1 | 邊界 | '' 與 b'' | b'' |
| UB-BV2 | 邊界 | %00、%ff | b'\x00'、b'\xff' |
| UB-BV3 | 邊界 | 結尾 %、%4 | 保留原文 |

## RS register_scheme(text, uses_netloc=None, default_port=None)

測試會改到全域表，必須用獨特的 scheme 名稱並在結束後還原。

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| RS-EP1 | 有效 | uses_netloc=True，有 port | URL.default_port 為該值，uses_netloc 為 True |
| RS-EP2 | 有效 | uses_netloc=False | URL.uses_netloc 為 False |
| RS-EP3 | 無效 | uses_netloc=False 且有 port | ValueError |
| RS-EP4 | 無效 | port 無法轉整數 | ValueError |
| RS-EP5 | 無效 | uses_netloc 不是 True、False、None | ValueError |
| RS-BV1 | 邊界 | default_port=0 與字串 '8080' | 0；8080 |
| RS-BV2 | 邊界 | 同一 scheme 由 True 改成 False 再改回 | 以最後一次為準 |
| RS-BV3 | 邊界 | scheme 含大寫 | 轉成小寫註冊 |

## UT URL.to_text(full_quote=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| UT-EP1 | 有效 | 完整 URL | 輸出等於輸入 |
| UT-EP2 | 有效 | 不用 netloc 的 scheme：mailto: | 沒有 // |
| UT-EP3 | 有效 | full_quote=True，非 ASCII 路徑 | 只含 ASCII 且有百分比編碼 |
| UT-EP4 | 有效 | 設定 fragment 後 | 結尾 #fragment |
| UT-BV1 | 邊界 | 空 URL | '' |
| UT-BV2 | 邊界 | 沒有 path、path 為 / | 兩者可區分 |
| UT-BV3 | 邊界 | 有 host，path 不以 / 開頭（手動設 path_parts） | 自動補 / |

## GA URL.get_authority(full_quote=False, with_userinfo=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| GA-EP1 | 有效 | 非預設 port | host:port |
| GA-EP2 | 有效 | with_userinfo=True：只有 user、user 加 password | user@host；user:pw@host |
| GA-EP3 | 有效 | IPv6 | 方括號包住 |
| GA-EP4 | 有效 | 國際化網域，full_quote 為 True 與 False | xn-- 形式；原文 |
| GA-BV1 | 邊界 | port 等於預設（80）、差 1（81） | 省略；顯示 |
| GA-BV2 | 邊界 | port 為 0 | 顯示 :0 |
| GA-BV3 | 邊界 | 沒有 host | '' |

## Current suite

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

## Undetected mutants (49 of 49)

```diff
# boltons.urlutils.x_find_all_links__mutmut_19: survived
@@ -43,7 +43,7 @@
             _add(t)
 
     for match in _FIND_ALL_URL_RE.finditer(text):
-        start, end = match.start(1), match.end(1)
+        start, end = match.start(2), match.end(1)
         if prev_end < start and with_text:
             _add(text[prev_end:start])
         prev_end = end

# boltons.urlutils.x_find_all_links__mutmut_28: survived
@@ -48,7 +48,7 @@
             _add(text[prev_end:start])
         prev_end = end
         try:
-            cur_url_text = match.group(0)
+            cur_url_text = match.group(1)
             cur_url = URL(cur_url_text)
             if not cur_url.scheme:
                 if default_scheme:

# boltons.urlutils.x_find_all_links__mutmut_37: survived
@@ -55,7 +55,7 @@
                     cur_url = URL(default_scheme + '://' + cur_url_text)
                 else:
                     if with_text:
-                        _add_text(text[start:end])
+                        _add_text(None)
                     continue
             if schemes and cur_url.scheme not in schemes:
                 if with_text:

# boltons.urlutils.x_parse_host__mutmut_22: survived
@@ -23,7 +23,7 @@
         try:
             inet_pton(socket.AF_INET6, host)
         except OSError as se:
-            raise URLParseError(f'invalid IPv6 host: {host!r} ({se!r})')
+            raise URLParseError(None)
         except UnicodeEncodeError:
             pass  # TODO: this can't be a real host right?
         else:

# boltons.urlutils.x_parse_host__mutmut_3: survived
@@ -18,7 +18,7 @@
     """
     if not host:
         return None, ''
-    if ':' in host and '[' == host[0] and ']' == host[-1]:
+    if ':' in host and '[' == host[0] or ']' == host[-1]:
         host = host[1:-1]
         try:
             inet_pton(socket.AF_INET6, host)

# boltons.urlutils.x_parse_host__mutmut_4: survived
@@ -18,7 +18,7 @@
     """
     if not host:
         return None, ''
-    if ':' in host and '[' == host[0] and ']' == host[-1]:
+    if ':' in host or '[' == host[0] and ']' == host[-1]:
         host = host[1:-1]
         try:
             inet_pton(socket.AF_INET6, host)

# boltons.urlutils.x_parse_qsl__mutmut_19: survived
@@ -13,7 +13,7 @@
                 value = None
             else:
                 continue
-        key = unquote(key.replace('+', ' '), encoding=encoding)
+        key = unquote(key.replace('+', ' '), encoding=None)
         if value:
             value = unquote(value.replace('+', ' '), encoding=encoding)
         ret.append((key, value))

# boltons.urlutils.x_parse_qsl__mutmut_21: survived
@@ -13,7 +13,7 @@
                 value = None
             else:
                 continue
-        key = unquote(key.replace('+', ' '), encoding=encoding)
+        key = unquote(key.replace('+', ' '), )
         if value:
             value = unquote(value.replace('+', ' '), encoding=encoding)
         ret.append((key, value))

# boltons.urlutils.x_parse_qsl__mutmut_30: survived
@@ -15,6 +15,6 @@
                 continue
         key = unquote(key.replace('+', ' '), encoding=encoding)
         if value:
-            value = unquote(value.replace('+', ' '), encoding=encoding)
+            value = unquote(value.replace('+', ' '), encoding=None)
         ret.append((key, value))
     return ret

# boltons.urlutils.x_parse_qsl__mutmut_32: survived
@@ -15,6 +15,6 @@
                 continue
         key = unquote(key.replace('+', ' '), encoding=encoding)
         if value:
-            value = unquote(value.replace('+', ' '), encoding=encoding)
+            value = unquote(value.replace('+', ' '), )
         ret.append((key, value))
     return ret

# boltons.urlutils.x_parse_qsl__mutmut_9: survived
@@ -6,7 +6,7 @@
     ret = []
     for pair in pairs:
         if not pair:
-            continue
+            break
         key, _, value = pair.partition('=')
         if not value:
             if keep_blank_values:

# boltons.urlutils.x_parse_url__mutmut_27: survived
@@ -38,7 +38,7 @@
     if hostinfo:
         host, sep, port_str = hostinfo.partition(':')
         if sep:
-            if host and host[0] == '[' and ']' in port_str:
+            if host and host[0] == '[' or ']' in port_str:
                 host_right, _, port_str = port_str.partition(']')
                 host = host + ':' + host_right + ']'
                 if port_str and port_str[0] == ':':

# boltons.urlutils.x_parse_url__mutmut_36: survived
@@ -39,7 +39,7 @@
         host, sep, port_str = hostinfo.partition(':')
         if sep:
             if host and host[0] == '[' and ']' in port_str:
-                host_right, _, port_str = port_str.partition(']')
+                host_right, _, port_str = port_str.rpartition(']')
                 host = host + ':' + host_right + ']'
                 if port_str and port_str[0] == ':':
                     port_str = port_str[1:]

# boltons.urlutils.x_parse_url__mutmut_52: survived
@@ -48,8 +48,7 @@
                 port = int(port_str)
             except ValueError:
                 if port_str:  # empty ports ok according to RFC 3986 6.2.3
-                    raise URLParseError('expected integer for port, not %r'
-                                        % port_str)
+                    raise URLParseError(None)
                 port = None
 
     family, host = parse_host(host)

# boltons.urlutils.x_parse_url__mutmut_54: survived
@@ -48,7 +48,7 @@
                 port = int(port_str)
             except ValueError:
                 if port_str:  # empty ports ok according to RFC 3986 6.2.3
-                    raise URLParseError('expected integer for port, not %r'
+                    raise URLParseError('XXexpected integer for port, not %rXX'
                                         % port_str)
                 port = None
 

# boltons.urlutils.x_parse_url__mutmut_6: survived
@@ -23,7 +23,7 @@
     try:
         gs = um.groupdict()
     except AttributeError:
-        raise URLParseError('could not parse url: %r' % url_text)
+        raise URLParseError(None)
 
     au_text = gs['authority']
     user, pw, hostinfo = None, None, au_text

# boltons.urlutils.x_parse_url__mutmut_7: survived
@@ -23,7 +23,7 @@
     try:
         gs = um.groupdict()
     except AttributeError:
-        raise URLParseError('could not parse url: %r' % url_text)
+        raise URLParseError('could not parse url: %r' / url_text)
 
     au_text = gs['authority']
     user, pw, hostinfo = None, None, au_text

# boltons.urlutils.x_parse_url__mutmut_8: survived
@@ -23,7 +23,7 @@
     try:
         gs = um.groupdict()
     except AttributeError:
-        raise URLParseError('could not parse url: %r' % url_text)
+        raise URLParseError('XXcould not parse url: %rXX' % url_text)
 
     au_text = gs['authority']
     user, pw, hostinfo = None, None, au_text

# boltons.urlutils.x_parse_url__mutmut_9: survived
@@ -23,7 +23,7 @@
     try:
         gs = um.groupdict()
     except AttributeError:
-        raise URLParseError('could not parse url: %r' % url_text)
+        raise URLParseError('COULD NOT PARSE URL: %R' % url_text)
 
     au_text = gs['authority']
     user, pw, hostinfo = None, None, au_text

# boltons.urlutils.x_register_scheme__mutmut_10: survived
@@ -21,7 +21,7 @@
         try:
             default_port = int(default_port)
         except ValueError:
-            raise ValueError('default_port expected integer or None, not %r'
+            raise ValueError('DEFAULT_PORT EXPECTED INTEGER OR NONE, NOT %R'
                              % (default_port,))
 
     if uses_netloc is True:

# boltons.urlutils.x_register_scheme__mutmut_18: survived
@@ -29,8 +29,7 @@
         NO_NETLOC_SCHEMES.discard(text)
     elif uses_netloc is False:
         if default_port is not None:
-            raise ValueError('unexpected default port while specifying'
-                             ' non-netloc scheme: %r' % default_port)
+            raise ValueError(None)
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:

# boltons.urlutils.x_register_scheme__mutmut_20: survived
@@ -29,7 +29,7 @@
         NO_NETLOC_SCHEMES.discard(text)
     elif uses_netloc is False:
         if default_port is not None:
-            raise ValueError('unexpected default port while specifying'
+            raise ValueError('XXunexpected default port while specifyingXX'
                              ' non-netloc scheme: %r' % default_port)
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)

# boltons.urlutils.x_register_scheme__mutmut_21: survived
@@ -29,7 +29,7 @@
         NO_NETLOC_SCHEMES.discard(text)
     elif uses_netloc is False:
         if default_port is not None:
-            raise ValueError('unexpected default port while specifying'
+            raise ValueError('UNEXPECTED DEFAULT PORT WHILE SPECIFYING'
                              ' non-netloc scheme: %r' % default_port)
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)

# boltons.urlutils.x_register_scheme__mutmut_22: survived
@@ -30,7 +30,7 @@
     elif uses_netloc is False:
         if default_port is not None:
             raise ValueError('unexpected default port while specifying'
-                             ' non-netloc scheme: %r' % default_port)
+                             'XX non-netloc scheme: %rXX' % default_port)
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:

# boltons.urlutils.x_register_scheme__mutmut_23: survived
@@ -30,7 +30,7 @@
     elif uses_netloc is False:
         if default_port is not None:
             raise ValueError('unexpected default port while specifying'
-                             ' non-netloc scheme: %r' % default_port)
+                             ' NON-NETLOC SCHEME: %R' % default_port)
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:

# boltons.urlutils.x_register_scheme__mutmut_29: survived
@@ -34,6 +34,6 @@
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:
-        raise ValueError('uses_netloc expected True, False, or None')
+        raise ValueError(None)
 
     return

# boltons.urlutils.x_register_scheme__mutmut_30: survived
@@ -34,6 +34,6 @@
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:
-        raise ValueError('uses_netloc expected True, False, or None')
+        raise ValueError('XXuses_netloc expected True, False, or NoneXX')
 
     return

# boltons.urlutils.x_register_scheme__mutmut_31: survived
@@ -34,6 +34,6 @@
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:
-        raise ValueError('uses_netloc expected True, False, or None')
+        raise ValueError('uses_netloc expected true, false, or none')
 
     return

# boltons.urlutils.x_register_scheme__mutmut_32: survived
@@ -34,6 +34,6 @@
         NO_NETLOC_SCHEMES.add(text)
         SCHEME_PORT_MAP.pop(text, None)
     elif uses_netloc is not None:
-        raise ValueError('uses_netloc expected True, False, or None')
+        raise ValueError('USES_NETLOC EXPECTED TRUE, FALSE, OR NONE')
 
     return

# boltons.urlutils.x_register_scheme__mutmut_6: survived
@@ -21,8 +21,7 @@
         try:
             default_port = int(default_port)
         except ValueError:
-            raise ValueError('default_port expected integer or None, not %r'
-                             % (default_port,))
+            raise ValueError(None)
 
     if uses_netloc is True:
         SCHEME_PORT_MAP[text] = default_port

# boltons.urlutils.x_register_scheme__mutmut_8: survived
@@ -21,7 +21,7 @@
         try:
             default_port = int(default_port)
         except ValueError:
-            raise ValueError('default_port expected integer or None, not %r'
+            raise ValueError('XXdefault_port expected integer or None, not %rXX'
                              % (default_port,))
 
     if uses_netloc is True:

# boltons.urlutils.x_register_scheme__mutmut_9: survived
@@ -21,7 +21,7 @@
         try:
             default_port = int(default_port)
         except ValueError:
-            raise ValueError('default_port expected integer or None, not %r'
+            raise ValueError('default_port expected integer or none, not %r'
                              % (default_port,))
 
     if uses_netloc is True:

# boltons.urlutils.x_unquote__mutmut_10: survived
@@ -13,7 +13,7 @@
         string.split
         return string
     if encoding is None:
-        encoding = 'utf-8'
+        encoding = 'UTF-8'
     if errors is None:
         errors = 'replace'
     bits = _ASCII_RE.split(string)

# boltons.urlutils.x_unquote__mutmut_2: survived
@@ -1,4 +1,4 @@
-def unquote(string, encoding='utf-8', errors='replace'):
+def unquote(string, encoding='UTF-8', errors='replace'):
     """Percent-decode a string, by replacing %xx escapes with their
     single-character equivalent. The optional *encoding* and *errors*
     parameters specify how to decode percent-encoded sequences into

# boltons.urlutils.x_unquote_to_bytes__mutmut_6: survived
@@ -7,7 +7,7 @@
         string.split
         return b''
     if isinstance(string, str):
-        string = string.encode('utf-8')
+        string = string.encode('UTF-8')
     bits = string.split(b'%')
     if len(bits) == 1:
         return string

# boltons.urlutils.xǁURLǁget_authority__mutmut_25: survived
@@ -36,7 +36,7 @@
             _add(self.host)
             _add(']')
         elif full_quote:
-            _add(self.host.encode('idna').decode('ascii'))
+            _add(self.host.encode('IDNA').decode('ascii'))
         else:
             _add(self.host)
         if self.port is not None and self.port != self.default_port:

# boltons.urlutils.xǁURLǁget_authority__mutmut_27: survived
@@ -36,7 +36,7 @@
             _add(self.host)
             _add(']')
         elif full_quote:
-            _add(self.host.encode('idna').decode('ascii'))
+            _add(self.host.encode('idna').decode('ASCII'))
         else:
             _add(self.host)
         if self.port is not None and self.port != self.default_port:

# boltons.urlutils.xǁURLǁto_text__mutmut_1: survived
@@ -1,4 +1,4 @@
-def to_text(self, full_quote=False):
+def to_text(self, full_quote=True):
     """Render a string representing the current state of the URL
         object.
 

# boltons.urlutils.xǁURLǁto_text__mutmut_11: survived
@@ -17,7 +17,7 @@
     scheme = self.scheme
     path = '/'.join([quote_path_part(p, full_quote=full_quote)
                       for p in self.path_parts])
-    authority = self.get_authority(full_quote=full_quote,
+    authority = self.get_authority(full_quote=None,
                                    with_userinfo=True)
     query_string = self.query_params.to_text(full_quote=full_quote)
     fragment = quote_fragment_part(self.fragment, full_quote=full_quote)

# boltons.urlutils.xǁURLǁto_text__mutmut_13: survived
@@ -17,8 +17,7 @@
     scheme = self.scheme
     path = '/'.join([quote_path_part(p, full_quote=full_quote)
                       for p in self.path_parts])
-    authority = self.get_authority(full_quote=full_quote,
-                                   with_userinfo=True)
+    authority = self.get_authority(with_userinfo=True)
     query_string = self.query_params.to_text(full_quote=full_quote)
     fragment = quote_fragment_part(self.fragment, full_quote=full_quote)
 

# boltons.urlutils.xǁURLǁto_text__mutmut_17: survived
@@ -19,7 +19,7 @@
                       for p in self.path_parts])
     authority = self.get_authority(full_quote=full_quote,
                                    with_userinfo=True)
-    query_string = self.query_params.to_text(full_quote=full_quote)
+    query_string = self.query_params.to_text(full_quote=None)
     fragment = quote_fragment_part(self.fragment, full_quote=full_quote)
 
     parts = []

# boltons.urlutils.xǁURLǁto_text__mutmut_20: survived
@@ -20,7 +20,7 @@
     authority = self.get_authority(full_quote=full_quote,
                                    with_userinfo=True)
     query_string = self.query_params.to_text(full_quote=full_quote)
-    fragment = quote_fragment_part(self.fragment, full_quote=full_quote)
+    fragment = quote_fragment_part(self.fragment, full_quote=None)
 
     parts = []
     _add = parts.append

# boltons.urlutils.xǁURLǁto_text__mutmut_22: survived
@@ -20,7 +20,7 @@
     authority = self.get_authority(full_quote=full_quote,
                                    with_userinfo=True)
     query_string = self.query_params.to_text(full_quote=full_quote)
-    fragment = quote_fragment_part(self.fragment, full_quote=full_quote)
+    fragment = quote_fragment_part(self.fragment, )
 
     parts = []
     _add = parts.append

# boltons.urlutils.xǁURLǁto_text__mutmut_33: survived
@@ -30,7 +30,7 @@
     if authority:
         _add('//')
         _add(authority)
-    elif (scheme and path[:2] != '//' and self.uses_netloc):
+    elif (scheme and path[:3] != '//' and self.uses_netloc):
         _add('//')
     if path:
         if scheme and authority and path[:1] != '/':

# boltons.urlutils.xǁURLǁto_text__mutmut_34: survived
@@ -30,7 +30,7 @@
     if authority:
         _add('//')
         _add(authority)
-    elif (scheme and path[:2] != '//' and self.uses_netloc):
+    elif (scheme and path[:2] == '//' and self.uses_netloc):
         _add('//')
     if path:
         if scheme and authority and path[:1] != '/':

# boltons.urlutils.xǁURLǁto_text__mutmut_35: survived
@@ -30,7 +30,7 @@
     if authority:
         _add('//')
         _add(authority)
-    elif (scheme and path[:2] != '//' and self.uses_netloc):
+    elif (scheme and path[:2] != 'XX//XX' and self.uses_netloc):
         _add('//')
     if path:
         if scheme and authority and path[:1] != '/':

# boltons.urlutils.xǁURLǁto_text__mutmut_36: survived
@@ -31,7 +31,7 @@
         _add('//')
         _add(authority)
     elif (scheme and path[:2] != '//' and self.uses_netloc):
-        _add('//')
+        _add(None)
     if path:
         if scheme and authority and path[:1] != '/':
             _add('/')

# boltons.urlutils.xǁURLǁto_text__mutmut_37: survived
@@ -31,7 +31,7 @@
         _add('//')
         _add(authority)
     elif (scheme and path[:2] != '//' and self.uses_netloc):
-        _add('//')
+        _add('XX//XX')
     if path:
         if scheme and authority and path[:1] != '/':
             _add('/')

# boltons.urlutils.xǁURLǁto_text__mutmut_9: survived
@@ -15,7 +15,7 @@
         and generally necessary for sending over the network.
         """
     scheme = self.scheme
-    path = '/'.join([quote_path_part(p, full_quote=full_quote)
+    path = '/'.join([quote_path_part(p, )
                       for p in self.path_parts])
     authority = self.get_authority(full_quote=full_quote,
                                    with_userinfo=True)
```
