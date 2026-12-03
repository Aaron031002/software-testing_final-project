Write pytest tests for the functions below, from the Python library boltons
(module `boltons.urlutils`). The goal is tests that detect bugs: each test must
fail if the function's behaviour changes.

Rules:
- Answer with one Python code block holding one complete test file, nothing else.
- Import from `boltons.urlutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

Each test must cover at least one row of this equivalence partitioning (EP) and
boundary value (BV) table. Put the row IDs in the test's docstring, e.g. """DR-BV2""".
Cover every row, except rows marked 未載明 (undocumented), which must not be asserted.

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
