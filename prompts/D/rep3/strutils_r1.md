Below are the functions under test, their EP/BVA table, the current pytest
suite, and mutants (small deliberate bugs) that the suite does not detect.

Write additional tests that fail on these mutants and pass on the original code.
Skip a mutant if no test can tell it from the original (an equivalent mutant).

Rules:
- Answer with one Python code block holding one complete new test file, nothing else.
- Use test names that do not appear in the current suite.
- Import from `boltons.strutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

## Functions

```python
def singularize(word):
    """Semi-intelligently converts an English plural *word* to its
    singular form, preserving case pattern.

    >>> singularize('chances')
    'chance'
    >>> singularize('Activities')
    'Activity'
    >>> singularize('Glasses')
    'Glass'
    >>> singularize('FEET')
    'FOOT'

    """
    orig_word, word = word, word.strip().lower()
    if not word or word in _IRR_S2P:
        return orig_word

    irr_singular = _IRR_P2S.get(word)
    if irr_singular:
        singular = irr_singular
    elif not word.endswith('s'):
        return orig_word
    elif len(word) == 2:
        singular = word[:-1]  # or just return word?
    elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
        singular = word[:-3] + 'y'
    elif word.endswith('es') and word[-3] == 's':
        singular = word[:-2]
    elif word.endswith('ss'):
        # Words ending in a double 's' (glass, boss, kiss) are already
        # singular; their plurals end in 'sses' and are handled above. Do
        # not blindly strip the trailing 's', which would produce 'glas',
        # 'bos', 'kis' and break idempotency (singularize('Glasses') ==
        # 'Glass', but 'Glass' must stay 'Glass').
        return orig_word
    else:
        singular = word[:-1]
    return _match_case(orig_word, singular)

def _match_case(master, disciple):
    if not master.strip():
        return disciple
    if master.lower() == master:
        return disciple.lower()
    elif master.upper() == master:
        return disciple.upper()
    elif master.title() == master:
        return disciple.title()
    return disciple

def pluralize(word):
    """Semi-intelligently converts an English *word* from singular form to
    plural, preserving case pattern.

    >>> pluralize('friend')
    'friends'
    >>> pluralize('enemy')
    'enemies'
    >>> pluralize('Sheep')
    'Sheep'
    """
    orig_word, word = word, word.strip().lower()
    if not word or word in _IRR_P2S:
        return orig_word
    irr_plural = _IRR_S2P.get(word)
    if irr_plural:
        plural = irr_plural
    elif word.endswith('y') and word[-2:-1] not in 'aeiou':
        plural = word[:-1] + 'ies'
    elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
        plural = word if word.endswith('es') else word + 'es'
    else:
        plural = word + 's'
    return _match_case(orig_word, plural)

def args2cmd(args, sep=' '):
    r"""Return a shell-escaped string version of *args*, separated by
    *sep*, using the same rules as the Microsoft C runtime.

    >>> print(args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']))
    aa [bb] cc'cc dd\"dd

    As you can see, escaping is through backslashing and not quoting,
    and double quotes are the only special character. See the comment
    in the code for more details. Based on internal code from the
    :mod:`subprocess` module.

    """
    # technique description from subprocess below
    """
    1) Arguments are delimited by white space, which is either a
       space or a tab.

    2) A string surrounded by double quotation marks is
       interpreted as a single argument, regardless of white space
       contained within.  A quoted string can be embedded in an
       argument.

    3) A double quotation mark preceded by a backslash is
       interpreted as a literal double quotation mark.

    4) Backslashes are interpreted literally, unless they
       immediately precede a double quotation mark.

    5) If backslashes immediately precede a double quotation mark,
       every pair of backslashes is interpreted as a literal
       backslash.  If the number of backslashes is odd, the last
       backslash escapes the next double quotation mark as
       described in rule 3.

    See http://msdn.microsoft.com/en-us/library/17w5ykft.aspx
    or search http://msdn.microsoft.com for
    "Parsing C++ Command-Line Arguments"
    """
    result = []
    needquote = False
    for arg in args:
        bs_buf = []

        # Add the separator between this argument and the others
        if result:
            result.append(sep)

        needquote = (" " in arg) or ("\t" in arg) or not arg
        if needquote:
            result.append('"')

        for c in arg:
            if c == '\\':
                # Don't know if we need to double yet.
                bs_buf.append(c)
            elif c == '"':
                # Double backslashes.
                result.append('\\' * len(bs_buf)*2)
                bs_buf = []
                result.append('\\"')
            else:
                # Normal char
                if bs_buf:
                    result.extend(bs_buf)
                    bs_buf = []
                result.append(c)

        # Add remaining backslashes, if any.
        if bs_buf:
            result.extend(bs_buf)

        if needquote:
            result.extend(bs_buf)
            result.append('"')

    return ''.join(result)

def ellipsize(text, max_len=160, *, ellipsis='…'):
    """Truncate *text* to at most *max_len* characters, cutting at the
    last space before the limit and appending *ellipsis*. The returned
    string, ellipsis included, is never longer than *max_len*.

    Text short enough to fit is returned unchanged:

    >>> ellipsize('Hello, World!', 16)
    'Hello, World!'

    Longer text is cut at a space, never mid-word, and trailing
    punctuation at the cut is stripped:

    >>> ellipsize('Beautiful is better than ugly. Explicit is better.', 31)
    'Beautiful is better than ugly…'

    A ``.`` between two digits is a decimal point, not sentence
    punctuation, and numbers are kept whole:

    >>> ellipsize('rates around 6.5% this week', 20)
    'rates around 6.5%…'

    A single token longer than *max_len* is hard-cut at the limit:

    >>> ellipsize('antidisestablishmentarianism', 10)
    'antidises…'

    Args:
        text (str): The string to truncate.
        max_len (int): Maximum length of the result, including the
            ellipsis. Must be greater than ``len(ellipsis)``.
        ellipsis (str): The suffix appended to truncated text.
            Defaults to ``'…'`` (U+2026, HORIZONTAL ELLIPSIS).
    """
    if max_len <= len(ellipsis):
        raise ValueError('expected max_len greater than length of'
                         ' ellipsis %r, not %r' % (ellipsis, max_len))
    if len(text) <= max_len:
        return text
    limit = max_len - len(ellipsis)
    cut_at = text.rfind(' ', 0, limit + 1)
    if cut_at <= 0:
        # no space boundary available, hard-cut mid-token
        return text[:limit] + ellipsis
    end = cut_at
    while end > 0:
        ch = text[end - 1]
        if ch.isspace() or ch in ',;:!?':
            end -= 1
        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
                                and text[end].isdigit()):
            # sentence-ending period; a "." between two digits is a
            # decimal point and is preserved (e.g. "6.5%")
            end -= 1
        else:
            break
    if not end:
        return text[:limit] + ellipsis
    return text[:end] + ellipsis

def format_int_list(int_list, delim=',', range_delim='-', delim_space=False):
    """Returns a sorted range string from a list of positive integers
    (*int_list*). Contiguous ranges of integers are collapsed to min
    and max values. Reverse of :func:`parse_int_list`.

    Args:
        int_list (list): List of positive integers to be converted
           into a range string (e.g. [1,2,4,5,6,8]).
        delim (char): Defaults to ','. Separates integers and
           contiguous ranges of integers.
        range_delim (char): Defaults to '-'. Indicates a contiguous
           range of integers.
        delim_space (bool): Defaults to ``False``. If ``True``, adds a
           space after all *delim* characters.

    >>> format_int_list([1,3,5,6,7,8,10,11,15])
    '1,3,5-8,10-11,15'

    """
    output = []
    contig_range = collections.deque()

    for x in sorted(int_list):

        # Handle current (and first) value.
        if len(contig_range) < 1:
            contig_range.append(x)

        # Handle current value, given multiple previous values are contiguous.
        elif len(contig_range) > 1:
            delta = x - contig_range[-1]

            # Current value is contiguous.
            if delta == 1:
                contig_range.append(x)

            # Current value is non-contiguous.
            elif delta > 1:
                range_substr = '{:d}{}{:d}'.format(min(contig_range),
                                                      range_delim,
                                                      max(contig_range))
                output.append(range_substr)
                contig_range.clear()
                contig_range.append(x)

            # Current value repeated.
            else:
                continue

        # Handle current value, given no previous contiguous integers
        else:
            delta = x - contig_range[0]

            # Current value is contiguous.
            if delta == 1:
                contig_range.append(x)

            # Current value is non-contiguous.
            elif delta > 1:
                output.append(f'{contig_range.popleft():d}')
                contig_range.append(x)

            # Current value repeated.
            else:
                continue

    # Handle the last value.
    else:

        # Last value is non-contiguous.
        if len(contig_range) == 1:
            output.append(f'{contig_range.popleft():d}')
            contig_range.clear()

        # Last value is part of contiguous range.
        elif len(contig_range) > 1:
            range_substr = '{:d}{}{:d}'.format(min(contig_range),
                                                  range_delim,
                                                  max(contig_range))
            output.append(range_substr)
            contig_range.clear()

    if delim_space:
        output_str = (delim+' ').join(output)
    else:
        output_str = delim.join(output)

    return output_str

def complement_int_list(
        range_string, range_start=0, range_end=None,
        delim=',', range_delim='-'):
    """ Returns range string that is the complement of the one provided as
    *range_string* parameter.

    These range strings are of the kind produce by :func:`format_int_list`, and
    parseable by :func:`parse_int_list`.

    Args:
        range_string (str): String of comma separated positive integers or
           ranges (e.g. '1,2,4-6,8'). Typical of a custom page range string
           used in printer dialogs.
        range_start (int): A positive integer from which to start the resulting
           range. Value is inclusive. Defaults to ``0``.
        range_end (int): A positive integer from which the produced range is
           stopped. Value is exclusive. Defaults to the maximum value found in
           the provided ``range_string``.
        delim (char): Defaults to ','. Separates integers and contiguous ranges
           of integers.
        range_delim (char): Defaults to '-'. Indicates a contiguous range of
           integers.

    >>> complement_int_list('1,3,5-8,10-11,15')
    '0,2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_start=0)
    '0,2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_start=1)
    '2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_start=2)
    '2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_start=3)
    '4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=15)
    '0,2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=14)
    '0,2,4,9,12-13'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=13)
    '0,2,4,9,12'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=20)
    '0,2,4,9,12-14,16-19'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=0)
    ''

    >>> complement_int_list('1,3,5-8,10-11,15', range_start=-1)
    '0,2,4,9,12-14'

    >>> complement_int_list('1,3,5-8,10-11,15', range_end=-1)
    ''

    >>> complement_int_list('1,3,5-8', range_start=1, range_end=1)
    ''

    >>> complement_int_list('1,3,5-8', range_start=2, range_end=2)
    ''

    >>> complement_int_list('1,3,5-8', range_start=2, range_end=3)
    '2'

    >>> complement_int_list('1,3,5-8', range_start=-10, range_end=-5)
    ''

    >>> complement_int_list('1,3,5-8', range_start=20, range_end=10)
    ''

    >>> complement_int_list('')
    ''
    """
    int_list = set(parse_int_list(range_string, delim, range_delim))
    if range_end is None:
        if int_list:
            range_end = max(int_list) + 1
        else:
            range_end = range_start
    complement_values = set(
        range(range_end)) - int_list - set(range(range_start))
    return format_int_list(complement_values, delim, range_delim)

# method of class MultiReplace
    def __init__(self, sub_map, **kwargs):
        """Compile any regular expressions that have been passed."""
        options = {
            'regex': False,
            'flags': 0,
        }
        options.update(kwargs)
        self.group_map = {}
        regex_values = []

        if isinstance(sub_map, Mapping):
            sub_map = sub_map.items()

        for idx, vals in enumerate(sub_map):
            group_name = f'group{idx}'
            if isinstance(vals[0], str):
                # If we're not treating input strings like a regex, escape it
                if not options['regex']:
                    exp = re.escape(vals[0])
                else:
                    exp = vals[0]
            else:
                # Compiled pattern: scope its flags to its own group so
                # they survive being combined into one expression.
                exp = vals[0].pattern
                flag_letters = ''.join(
                    letter for flag, letter in _SCOPED_FLAG_LETTERS
                    if vals[0].flags & flag)
                if flag_letters:
                    if vals[0].flags & re.VERBOSE:
                        # end any trailing comment before the closing paren
                        exp += '\n'
                    exp = f'(?{flag_letters}:{exp})'

            regex_values.append(f'(?P<{group_name}>{exp})')
            self.group_map[group_name] = vals[1]

        self.combined_pattern = re.compile(
            '|'.join(regex_values),
            flags=options['flags']
        )

# method of class MultiReplace
    def _get_value(self, match):
        """Given a match object find replacement value."""
        return self.group_map[match.lastgroup]

# method of class MultiReplace
    def sub(self, text):
        """
        Run substitutions on the input text.

        Given an input string, run all substitutions given in the
        constructor.
        """
        if not self.group_map:
            return text
        return self.combined_pattern.sub(self._get_value, text)

def parse_int_list(range_string, delim=',', range_delim='-'):
    """Returns a sorted list of positive integers based on
    *range_string*. Reverse of :func:`format_int_list`.

    Args:
        range_string (str): String of comma separated positive
            integers or ranges (e.g. '1,2,4-6,8'). Typical of a custom
            page range string used in printer dialogs.
        delim (char): Defaults to ','. Separates integers and
            contiguous ranges of integers.
        range_delim (char): Defaults to '-'. Indicates a contiguous
            range of integers.

    >>> parse_int_list('1,3,5-8,10-11,15')
    [1, 3, 5, 6, 7, 8, 10, 11, 15]

    """
    output = []

    for x in range_string.strip().split(delim):

        # Range
        if range_delim in x:
            range_limits = list(map(int, x.split(range_delim)))
            output += list(range(min(range_limits), max(range_limits)+1))

        # Empty String
        elif not x:
            continue

        # Integer
        else:
            output.append(int(x))

    return sorted(output)

def int_ranges_from_int_list(range_string, delim=',', range_delim='-'):
    """ Transform a string of ranges (*range_string*) into a tuple of tuples.

    Args:
        range_string (str): String of comma separated positive integers or
           ranges (e.g. '1,2,4-6,8'). Typical of a custom page range string
           used in printer dialogs.
        delim (char): Defaults to ','. Separates integers and contiguous ranges
           of integers.
        range_delim (char): Defaults to '-'. Indicates a contiguous range of
           integers.

    >>> int_ranges_from_int_list('1,3,5-8,10-11,15')
    ((1, 1), (3, 3), (5, 8), (10, 11), (15, 15))

    >>> int_ranges_from_int_list('1')
    ((1, 1),)

    >>> int_ranges_from_int_list('')
    ()
    """
    int_tuples = []
    # Normalize the range string to our internal format for processing.
    range_string = format_int_list(
        parse_int_list(range_string, delim, range_delim))
    if range_string:
        for bounds in range_string.split(','):
            if '-' in bounds:
                start, end = bounds.split('-')
            else:
                start, end = bounds, bounds
            int_tuples.append((int(start), int(end)))
    return tuple(int_tuples)

def slugify(text, delim='_', lower=True, ascii=False):
    """
    A basic function that turns text full of scary characters
    (i.e., punctuation and whitespace), into a relatively safe
    lowercased string separated only by the delimiter specified
    by *delim*, which defaults to ``_``.

    The *ascii* convenience flag will :func:`asciify` the slug if
    you require ascii-only slugs.

    >>> slugify('First post! Hi!!!!~1    ')
    'first_post_hi_1'

    >>> slugify("Kurt Gödel's pretty cool.", ascii=True) == \
        b'kurt_goedel_s_pretty_cool'
    True

    """
    ret = delim.join(split_punct_ws(text)) or delim if text else ''
    if ascii:
        ret = asciify(ret)
    if lower:
        ret = ret.lower()
    return ret

def iter_splitlines(text):
    r"""Like :meth:`str.splitlines`, but returns an iterator of lines
    instead of a list. Also similar to :meth:`file.next`, as that also
    lazily reads and yields lines from a file.

    This function works with a variety of line endings, but as always,
    be careful when mixing line endings within a file.

    >>> list(iter_splitlines('\nhi\nbye\n'))
    ['', 'hi', 'bye', '']
    >>> list(iter_splitlines('\r\nhi\rbye\r\n'))
    ['', 'hi', 'bye', '']
    >>> list(iter_splitlines(''))
    []
    """
    prev_end, len_text = 0, len(text)
    # print('last: %r' % last_idx)
    # start, end = None, None
    for match in _line_ending_re.finditer(text):
        start, end = match.start(1), match.end(1)
        # print(start, end)
        if prev_end <= start:
            yield text[prev_end:start]
        if end == len_text:
            yield ''
        prev_end = end
    tail = text[prev_end:]
    if tail:
        yield tail
    return

def unwrap_text(text, ending='\n\n'):
    r"""
    Unwrap text, the natural complement to :func:`textwrap.wrap`.

    >>> text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    >>> unwrap_text(text)
    'Short lines wrapped small.\n\nAnother paragraph.'

    Args:
       text: A string to unwrap.
       ending (str): The string to join all unwrapped paragraphs
          by. Pass ``None`` to get the list. Defaults to '\n\n' for
          compatibility with Markdown and RST.

    """
    all_grafs = []
    cur_graf = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            cur_graf.append(line)
        else:
            all_grafs.append(' '.join(cur_graf))
            cur_graf = []
    if cur_graf:
        all_grafs.append(' '.join(cur_graf))
    if ending is None:
        return all_grafs
    return ending.join(all_grafs)

def bytes2human(nbytes, ndigits=0):
    """Turns an integer value of *nbytes* into a human readable format. Set
    *ndigits* to control how many digits after the decimal point
    should be shown (default ``0``).

    >>> bytes2human(128991)
    '126K'
    >>> bytes2human(100001221)
    '95M'
    >>> bytes2human(0, 2)
    '0.00B'
    >>> bytes2human(1024)
    '1K'
    >>> bytes2human(1024 ** 8)
    '1Y'
    """
    if isinstance(nbytes, float) and not math.isfinite(nbytes):
        raise ValueError(f'expected a finite number of bytes, not {nbytes!r}')
    abs_bytes = abs(nbytes)
    # pick the unit after rounding, so e.g. 1023.99K displays as 1M
    for (size, symbol), (next_size, next_symbol) in _SIZE_RANGES:
        if round(abs_bytes / size, ndigits) < 1024:
            break
    hnbytes = float(nbytes) / size
    return '{hnbytes:.{ndigits}f}{symbol}'.format(hnbytes=hnbytes,
                                                  ndigits=ndigits,
                                                  symbol=symbol)
```

## EP/BVA table

# strutils 等價類與邊界值

狀態：**AI 草稿，待專題作者審查**。預期行為取自 docstring；標「未載明」的項目不可寫成斷言。

## SG singularize(word)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SG-EP1 | 有效 | 規則變化 -s | 去掉 s |
| SG-EP2 | 有效 | 子音加 ies | 改成 y |
| SG-EP3 | 有效 | -sses | 去掉 es |
| SG-EP4 | 有效 | 不規則：feet | foot |
| SG-EP5 | 有效 | 已經是單數：glass、foot | 不變 |
| SG-EP6 | 有效 | 大小寫：全小寫、全大寫、首字大寫 | 保留樣式 |
| SG-BV1 | 邊界 | 空字串、只有空白 | 原樣回傳 |
| SG-BV2 | 邊界 | 母音加 ies 或 ys：monkeys | monkey |

## PL pluralize(word)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PL-EP1 | 有效 | 一般名詞 | 加 s |
| PL-EP2 | 有效 | 子音加 y | 改成 ies |
| PL-EP3 | 有效 | 結尾 s、x、z、ch、sh | 加 es |
| PL-EP4 | 有效 | 不規則：foot；單複同形：sheep | feet；sheep |
| PL-EP5 | 有效 | 大小寫樣式 | 保留 |
| PL-BV1 | 邊界 | 空字串 | 原樣回傳 |
| PL-BV2 | 邊界 | 母音加 y：day | days |

## AC args2cmd(args, sep=' ')

預期可對照標準函式庫 `subprocess.list2cmdline`（docstring 說明源自 subprocess）。

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| AC-EP1 | 有效 | 沒有特殊字元 | 以 sep 連接 |
| AC-EP2 | 有效 | 含空白或 tab | 以雙引號包住 |
| AC-EP3 | 有效 | 含雙引號 | 前面加反斜線 |
| AC-EP4 | 有效 | 反斜線不在雙引號前 | 原樣 |
| AC-BV1 | 邊界 | 空 list；含空字串的 list | ''；'""' |
| AC-BV2 | 邊界 | 雙引號前有 1 個、2 個反斜線 | 反斜線加倍再加 \" |
| AC-BV3 | 邊界 | 需要引號且以反斜線結尾 | 結尾反斜線加倍 |

## EL ellipsize(text, max_len=160, *, ellipsis='…')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| EL-EP1 | 有效 | 文字較短 | 不變 |
| EL-EP2 | 有效 | 文字較長且有空白 | 在空白處截斷，加省略號 |
| EL-EP3 | 有效 | 截斷處有標點 | 去掉結尾標點 |
| EL-EP4 | 有效 | 單一長字 | 在上限硬切 |
| EL-EP5 | 有效 | 數字中的小數點 | 數字保持完整 |
| EL-EP6 | 無效 | max_len 不大於省略號長度 | ValueError |
| EL-BV1 | 邊界 | 長度等於 max_len、多 1 | 不變；截斷 |
| EL-BV2 | 邊界 | max_len 為省略號長度加 1 | 長度不超過 max_len |
| EL-BV3 | 邊界 | 空白剛好在上限位置 | 保留完整的前一個字 |
| EL-BV4 | 邊界 | 任何結果 | 長度不超過 max_len |

## FI format_int_list(int_list, delim=',', range_delim='-', delim_space=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| FI-EP1 | 有效 | 不連續 | 逐一列出 |
| FI-EP2 | 有效 | 連續 | 收合為 min-max |
| FI-EP3 | 有效 | 未排序、有重複 | 排序並去除重複 |
| FI-EP4 | 有效 | 自訂 delim、range_delim、delim_space=True | 依設定輸出 |
| FI-BV1 | 邊界 | 空 list、1 個元素 | ''；該數 |
| FI-BV2 | 邊界 | 連續 2 個（最短範圍）、相差 2 | 1-2；1,3 |
| FI-BV3 | 邊界 | 範圍在結尾、單一值在結尾 | 最後一項正確 |
| FI-BV4 | 邊界 | 重複值在範圍內與單一值後 | 不影響結果 |

## CI complement_int_list(range_string, range_start=0, range_end=None, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| CI-EP1 | 有效 | 只有 range_string | 0 到最大值之間缺少的數 |
| CI-EP2 | 有效 | 指定 range_start（含） | 從該數開始 |
| CI-EP3 | 有效 | 指定 range_end（不含） | 到該數之前 |
| CI-EP4 | 有效 | 自訂 delim、range_delim | 輸入與輸出都用該分隔 |
| CI-BV1 | 邊界 | 空字串 | '' |
| CI-BV2 | 邊界 | range_end 等於最大值、加 1、減 1 | 依不含規則 |
| CI-BV3 | 邊界 | range_start 等於 range_end、相差 1 | ''；最多一個數 |
| CI-BV4 | 邊界 | range_end 為 0 或負數 | '' |

## MR MultiReplace(sub_map, **kwargs) 與 sub(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| MR-EP1 | 有效 | dict 字串取代 | 全部取代 |
| MR-EP2 | 有效 | tuple 序列 | 依順序優先 |
| MR-EP3 | 有效 | 預設 regex=False，字串含 regex 特殊字元 | 當成一般文字 |
| MR-EP4 | 有效 | regex=True | 當成 pattern |
| MR-EP5 | 有效 | 已編譯且帶 IGNORECASE 的 pattern | 只對該 pattern 生效 |
| MR-BV1 | 邊界 | 空 sub_map | 原文 |
| MR-BV2 | 邊界 | 空文字 | '' |
| MR-BV3 | 邊界 | 互換：a 換 b、b 換 a | 一次完成，不會二次取代 |

## PI parse_int_list(range_string, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PI-EP1 | 有效 | 單一數與範圍混合 | 展開並排序 |
| PI-EP2 | 有效 | 未排序 | 排序 |
| PI-EP3 | 有效 | 自訂分隔 | 正確解析 |
| PI-EP4 | 無效 | 非數字 | ValueError |
| PI-BV1 | 邊界 | 空字串、結尾多一個逗號 | []；忽略空項 |
| PI-BV2 | 邊界 | 範圍起訖相同 5-5 | [5] |
| PI-BV3 | 邊界 | 範圍反向 8-5 | 5 到 8 |

## IR int_ranges_from_int_list(range_string, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IR-EP1 | 有效 | 混合 | tuple of tuples |
| IR-EP2 | 有效 | 自訂分隔 | 正確 |
| IR-BV1 | 邊界 | 空字串、單一數 | ()；((1, 1),) |
| IR-BV2 | 邊界 | 相鄰的範圍 1-2,3-4 | 合併為 (1, 4) |

## SL slugify(text, delim='_', lower=True, ascii=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SL-EP1 | 有效 | 標點與空白混合 | 以 delim 連接 |
| SL-EP2 | 有效 | lower=False | 保留大小寫 |
| SL-EP3 | 有效 | ascii=True | 回傳 ASCII bytes |
| SL-EP4 | 有效 | 自訂 delim | 使用該分隔 |
| SL-BV1 | 邊界 | 空字串 | '' |
| SL-BV2 | 邊界 | 前後都是標點 | 前後沒有 delim |

## IS iter_splitlines(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IS-EP1 | 有效 | \n、\r、\r\n 各種行尾 | 逐行 |
| IS-EP2 | 有效 | 其他行尾：\x0b、\f、\x85、 、  | 也切開 |
| IS-EP3 | 有效 | 回傳型別 | 迭代器，不是 list |
| IS-BV1 | 邊界 | 空字串 | 沒有任何元素 |
| IS-BV2 | 邊界 | 結尾有、沒有行尾 | 有行尾時最後多一個空字串 |
| IS-BV3 | 邊界 | 連續兩個行尾 | 中間一個空字串 |

## UW unwrap_text(text, ending='\n\n')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| UW-EP1 | 有效 | 一段多行 | 合併為一行，以空白連接 |
| UW-EP2 | 有效 | 多段 | 以 ending 連接 |
| UW-EP3 | 有效 | ending=None | 段落 list |
| UW-BV1 | 邊界 | 空字串 | '' |
| UW-BV2 | 邊界 | 最後一段有、沒有結尾換行 | 最後一段都保留 |
| UW-BV3 | 邊界 | 段落間多於一個空行 | 未載明，不寫斷言 |

## BH bytes2human(nbytes, ndigits=0)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| BH-EP1 | 有效 | 各單位的一般值 | 正確單位 |
| BH-EP2 | 有效 | ndigits=2 | 兩位小數 |
| BH-EP3 | 有效 | 負數 | 帶負號，單位依絕對值 |
| BH-EP4 | 無效 | inf、nan | ValueError |
| BH-BV1 | 邊界 | 0、1023、1024、1025 | 0B、1023B、1K、1K |
| BH-BV2 | 邊界 | 1024 的 2 次方減 1 | 進位顯示 1M，不是 1024K |
| BH-BV3 | 邊界 | 1024 的 8 次方與 9 次方 | 1Y；1024Y |

## Current suite

```python
import re
import subprocess

import pytest

from boltons.strutils import (
    MultiReplace,
    args2cmd,
    bytes2human,
    complement_int_list,
    ellipsize,
    format_int_list,
    int_ranges_from_int_list,
    iter_splitlines,
    parse_int_list,
    pluralize,
    singularize,
    slugify,
    unwrap_text,
)


# ---------------------------------------------------------------- singularize

@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('dogs', 'dog'),
    ('cars', 'car'),
    ('trees', 'tree'),
])
def test_singularize_regular_s(word, expected):
    """SG-EP1"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('activities', 'activity'),
    ('cities', 'city'),
    ('babies', 'baby'),
    ('Activities', 'Activity'),
])
def test_singularize_consonant_ies(word, expected):
    """SG-EP2"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('glasses', 'glass'),
    ('classes', 'class'),
    ('kisses', 'kiss'),
    ('bosses', 'boss'),
    ('Glasses', 'Glass'),
])
def test_singularize_sses(word, expected):
    """SG-EP3"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('feet', 'foot'),
    ('Feet', 'Foot'),
    ('FEET', 'FOOT'),
])
def test_singularize_irregular(word, expected):
    """SG-EP4"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word', [
    'glass', 'Glass', 'GLASS', 'class', 'kiss', 'boss', 'foot', 'dog',
])
def test_singularize_already_singular(word):
    """SG-EP5"""
    assert singularize(word) == word


def test_singularize_idempotent_on_double_s():
    """SG-EP5"""
    once = singularize('Glasses')
    assert once == 'Glass'
    assert singularize(once) == 'Glass'


@pytest.mark.parametrize('word, expected', [
    ('chances', 'chance'),
    ('CHANCES', 'CHANCE'),
    ('Chances', 'Chance'),
    ('activities', 'activity'),
    ('ACTIVITIES', 'ACTIVITY'),
    ('Activities', 'Activity'),
    ('glasses', 'glass'),
    ('GLASSES', 'GLASS'),
    ('Glasses', 'Glass'),
])
def test_singularize_case_pattern(word, expected):
    """SG-EP6"""
    assert singularize(word) == expected


@pytest.mark.parametrize('word', ['', ' ', '   ', '\t'])
def test_singularize_empty_and_blank(word):
    """SG-BV1"""
    assert singularize(word) == word


@pytest.mark.parametrize('word, expected', [
    ('monkeys', 'monkey'),
    ('days', 'day'),
    ('boys', 'boy'),
    ('keys', 'key'),
    ('cookies', 'cookie'),
])
def test_singularize_vowel_before_ys_or_ies(word, expected):
    """SG-BV2"""
    assert singularize(word) == expected


# ------------------------------------------------------------------ pluralize

@pytest.mark.parametrize('word, expected', [
    ('friend', 'friends'),
    ('cat', 'cats'),
    ('tree', 'trees'),
    ('car', 'cars'),
])
def test_pluralize_regular(word, expected):
    """PL-EP1"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('enemy', 'enemies'),
    ('city', 'cities'),
    ('baby', 'babies'),
    ('activity', 'activities'),
])
def test_pluralize_consonant_y(word, expected):
    """PL-EP2"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('bus', 'buses'),
    ('glass', 'glasses'),
    ('box', 'boxes'),
    ('buzz', 'buzzes'),
    ('church', 'churches'),
    ('dish', 'dishes'),
])
def test_pluralize_sibilant_endings(word, expected):
    """PL-EP3"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('foot', 'feet'),
    ('Sheep', 'Sheep'),
    ('sheep', 'sheep'),
])
def test_pluralize_irregular_and_invariant(word, expected):
    """PL-EP4"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word, expected', [
    ('dog', 'dogs'),
    ('Dog', 'Dogs'),
    ('DOG', 'DOGS'),
    ('enemy', 'enemies'),
    ('Enemy', 'Enemies'),
    ('ENEMY', 'ENEMIES'),
    ('foot', 'feet'),
    ('Foot', 'Feet'),
    ('FOOT', 'FEET'),
    ('Box', 'Boxes'),
    ('BOX', 'BOXES'),
])
def test_pluralize_case_pattern(word, expected):
    """PL-EP5"""
    assert pluralize(word) == expected


@pytest.mark.parametrize('word', ['', ' ', '   '])
def test_pluralize_empty_and_blank(word):
    """PL-BV1"""
    assert pluralize(word) == word


@pytest.mark.parametrize('word, expected', [
    ('day', 'days'),
    ('boy', 'boys'),
    ('key', 'keys'),
    ('toy', 'toys'),
])
def test_pluralize_vowel_before_y(word, expected):
    """PL-BV2"""
    assert pluralize(word) == expected


# ------------------------------------------------------------------- args2cmd

def test_args2cmd_plain_args_joined_by_sep():
    """AC-EP1"""
    assert args2cmd(['a', 'b', 'c']) == 'a b c'
    assert args2cmd(['a', 'b', 'c'], sep=',') == 'a,b,c'
    assert args2cmd(['a', 'b'], sep='--') == 'a--b'
    assert args2cmd(['solo']) == 'solo'
    assert args2cmd(['solo'], sep=',') == 'solo'


def test_args2cmd_docstring_example():
    """AC-EP1 AC-EP3"""
    assert args2cmd(['aa', '[bb]', "cc'cc", 'dd"dd']) == 'aa [bb] cc\'cc dd\\"dd'


@pytest.mark.parametrize('args, expected', [
    (['a b'], '"a b"'),
    (['a\tb'], '"a\tb"'),
    (['x', 'a b', 'y'], 'x "a b" y'),
    ([' lead'], '" lead"'),
    (['trail '], '"trail "'),
])
def test_args2cmd_whitespace_gets_quoted(args, expected):
    """AC-EP2"""
    assert args2cmd(args) == expected


@pytest.mark.parametrize('args, expected', [
    (['a"b'], 'a\\"b'),
    (['"'], '\\"'),
    (['"a"'], '\\"a\\"'),
    (['x', 'a"b'], 'x a\\"b'),
])
def test_args2cmd_double_quote_escaped(args, expected):
    """AC-EP3"""
    assert args2cmd(args) == expected


@pytest.mark.parametrize('args, expected', [
    (['a\\b'], 'a\\b'),
    (['a\\\\b'], 'a\\\\b'),
    (['\\a'], '\\a'),
    (['ab\\'], 'ab\\'),
    (["cc'cc", '[bb]'], "cc'cc [bb]"),
])
def test_args2cmd_backslash_not_before_quote_unchanged(args, expected):
    """AC-EP4"""
    assert args2cmd(args) == expected


def test_args2cmd_empty_list_and_empty_string_arg():
    """AC-BV1"""
    assert args2cmd([]) == ''
    assert args2cmd(['']) == '""'
    assert args2cmd(['a', '']) == 'a ""'
    assert args2cmd(['', 'a']) == '"" a'
    assert args2cmd(['', '']) == '"" ""'


def test_args2cmd_backslashes_before_quote_doubled():
    """AC-BV2"""
    # one backslash before the quote -> 2 (doubled) + 1 (escape) + quote
    assert args2cmd(['a' + '\\' * 1 + '"' + 'b']) == 'a' + '\\' * 3 + '"' + 'b'
    # two backslashes before the quote -> 4 (doubled) + 1 (escape) + quote
    assert args2cmd(['a' + '\\' * 2 + '"' + 'b']) == 'a' + '\\' * 5 + '"' + 'b'
    # three backslashes
    assert args2cmd(['a' + '\\' * 3 + '"']) == 'a' + '\\' * 7 + '"'
    # zero backslashes
    assert args2cmd(['a"']) == 'a' + '\\' + '"'


def test_args2cmd_trailing_backslash_doubled_when_quoted():
    """AC-BV3"""
    assert args2cmd(['a b\\']) == '"a b' + '\\' * 2 + '"'
    assert args2cmd(['a b\\\\']) == '"a b' + '\\' * 4 + '"'
    assert args2cmd(['a b\\', 'c']) == '"a b' + '\\' * 2 + '" c'
    # not quoted: trailing backslash stays single
    assert args2cmd(['ab\\']) == 'ab\\'


@pytest.mark.parametrize('args', [
    [],
    [''],
    ['a'],
    ['a', 'b c', 'd"e'],
    ['a b\\'],
    ['a b\\\\'],
    ['a\\"b'],
    ['a\\\\"b'],
    ['tab\there', '"quoted"', ''],
    ['C:\\Program Files\\x\\', 'y'],
    ['a\\b', 'c\\\\'],
])
def test_args2cmd_matches_subprocess_list2cmdline(args):
    """AC-EP1 AC-EP2 AC-EP3 AC-EP4 AC-BV1 AC-BV2 AC-BV3"""
    assert args2cmd(args) == subprocess.list2cmdline(args)


# ------------------------------------------------------------------ ellipsize

def test_ellipsize_short_text_unchanged():
    """EL-EP1"""
    assert ellipsize('Hello, World!', 16) == 'Hello, World!'
    assert ellipsize('short') == 'short'
    assert ellipsize('') == ''


def test_ellipsize_cuts_at_last_space():
    """EL-EP2"""
    assert ellipsize('The quick brown fox jumps', 15) == 'The quick…'
    assert ellipsize('hello world foo', 10, ellipsis='...') == 'hello...'
    assert ellipsize('one two three four five', 14) == 'one two three…'


def test_ellipsize_strips_trailing_punctuation_at_cut():
    """EL-EP3"""
    assert ellipsize('Beautiful is better than ugly. Explicit is better.',
                     31) == 'Beautiful is better than ugly…'
    assert ellipsize('one two, three four', 10) == 'one two…'
    assert ellipsize('say what?! more words here', 12) == 'say what…'
    assert ellipsize('ab  cdefgh', 5) == 'ab…'
    assert ellipsize('alpha; beta gamma delta', 9) == 'alpha…'
    assert ellipsize('alpha: beta gamma delta', 9) == 'alpha…'


def test_ellipsize_single_long_word_hard_cut():
    """EL-EP4"""
    assert ellipsize('antidisestablishmentarianism', 10) == 'antidises…'
    assert ellipsize('abcdefghij', 5) == 'abcd…'


def test_ellipsize_default_max_len_is_160():
    """EL-EP4 EL-BV1"""
    assert ellipsize('a' * 160) == 'a' * 160
    assert ellipsize('a' * 161) == 'a' * 159 + '…'


def test_ellipsize_keeps_decimal_numbers_whole():
    """EL-EP5"""
    assert ellipsize('rates around 6.5% this week', 20) == 'rates around 6.5%…'
    assert ellipsize('v 3.14 then more text', 8) == 'v 3.14…'
    assert ellipsize('pi is 3.14159 roughly', 14) == 'pi is 3.14159…'


@pytest.mark.parametrize('max_len', [1, 0, -1, -10])
def test_ellipsize_invalid_max_len_raises(max_len):
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('some text that is long', max_len)


def test_ellipsize_invalid_max_len_raises_even_for_short_text():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('a', 1)
    with pytest.raises(ValueError):
        ellipsize('', 1)


def test_ellipsize_invalid_max_len_with_custom_ellipsis():
    """EL-EP6"""
    with pytest.raises(ValueError):
        ellipsize('hello world', 3, ellipsis='...')
    with pytest.raises(ValueError):
        ellipsize('hello world', 2, ellipsis='...')
    assert ellipsize('hello world', 4, ellipsis='...') == 'h...'


def test_ellipsize_length_boundary():
    """EL-BV1"""
    text = 'abcde fghi'
    assert len(text) == 10
    assert ellipsize(text, 10) == text
    assert ellipsize(text, 11) == text
    assert ellipsize(text, 9) == 'abcde…'
    assert ellipsize('abcdefghij', 10) == 'abcdefghij'
    assert ellipsize('abcdefghijk', 10) == 'abcdefghi…'


def test_ellipsize_min_max_len_is_ellipsis_len_plus_one():
    """EL-BV2"""
    r = ellipsize('abc def', 2)
    assert r == 'a…'
    assert len(r) == 2
    r = ellipsize('a bcd', 2)
    assert r == 'a…'
    assert len(r) == 2
    r = ellipsize('abcdef', 4, ellipsis='...')
    assert r == 'a...'
    assert len(r) == 4


def test_ellipsize_space_exactly_at_limit_keeps_previous_word():
    """EL-BV3"""
    # limit = 8 - 1 = 7, and index 7 is a space: 'ab cdef' fits fully
    assert ellipsize('ab cdef ghij', 8) == 'ab cdef…'
    assert ellipsize('abcdefg hij', 8) == 'abcdefg…'


def test_ellipsize_space_just_past_limit_is_not_used():
    """EL-BV3"""
    # the space at index 8 would make the result 9 characters long
    r = ellipsize('ab cdefg hij', 8)
    assert r == 'ab…'
    assert len(r) <= 8


_PROPERTY_TEXTS = [
    'The quick brown fox jumps over the lazy dog. 3.14 is pi, ok? yes!',
    'antidisestablishmentarianism is a long word',
    '. . . . abcdef ghijkl',
    'a b c d e f g h i j k l m n o p',
    'word,   ;;; spaced   out!!! text...',
    '    leading spaces and more words here',
    'x' * 50,
]


@pytest.mark.parametrize('text', _PROPERTY_TEXTS)
def test_ellipsize_result_never_longer_than_max_len(text):
    """EL-BV4 EL-BV2"""
    for max_len in range(2, len(text) + 5):
        r = ellipsize(text, max_len)
        assert len(r) <= max_len
        if len(text) <= max_len:
            assert r == text
        else:
            assert r.endswith('…')


@pytest.mark.parametrize('text', _PROPERTY_TEXTS)
def test_ellipsize_result_never_longer_with_custom_ellipsis(text):
    """EL-BV4 EL-BV2"""
    for max_len in range(4, len(text) + 5):
        r = ellipsize(text, max_len, ellipsis='...')
        assert len(r) <= max_len
        if len(text) <= max_len:
            assert r == text
        else:
            assert r.endswith('...')


# ------------------------------------------------------------- format_int_list

def test_format_int_list_non_contiguous():
    """FI-EP1"""
    assert format_int_list([1, 3, 5]) == '1,3,5'
    assert format_int_list([2, 4, 6, 8]) == '2,4,6,8'
    assert format_int_list([10, 20, 30]) == '10,20,30'


def test_format_int_list_contiguous_collapsed():
    """FI-EP2"""
    assert format_int_list([1, 2, 3, 4, 5]) == '1-5'
    assert format_int_list([5, 6, 7, 8]) == '5-8'
    assert format_int_list(range(10, 14)) == '10-13'


def test_format_int_list_docstring_example():
    """FI-EP1 FI-EP2"""
    assert format_int_list([1, 3, 5, 6, 7, 8, 10, 11, 15]) == '1,3,5-8,10-11,15'


def test_format_int_list_sorts_and_dedupes():
    """FI-EP3"""
    assert format_int_list([5, 3, 1, 2, 4, 4]) == '1-5'
    assert format_int_list([3, 1, 2, 10, 9, 8, 20, 20]) == '1-3,8-10,20'
    assert format_int_list([9, 9, 9]) == '9'
    assert format_int_list([15, 1, 11, 3, 10, 8, 7, 6, 5]) == '1,3,5-8,10-11,15'


def test_format_int_list_custom_delimiters():
    """FI-EP4"""
    assert format_int_list([1, 2, 3, 5, 7, 8], delim=';',
                           range_delim='~') == '1~3;5;7~8'
    assert format_int_list([1, 2, 3, 5, 7, 8], delim=';', range_delim='~',
                           delim_space=True) == '1~3; 5; 7~8'
    assert format_int_list([1, 3, 5], delim_space=True) == '1, 3, 5'
    assert format_int_list([1, 3, 5], delim_space=False) == '1,3,5'
    assert format_int_list([1, 2, 3], range_delim=':') == '1:3'
    assert format_int_list([1, 2, 4], delim=';', range_delim='~',
                           delim_space=True) == '1~2; 4'
    assert format_int_list([1, 3], delim='|') == '1|3'


def test_format_int_list_empty_and_single():
    """FI-BV1"""
    assert format_int_list([]) == ''
    assert format_int_list([7]) == '7'
    assert format_int_list([0]) == '0'
    assert format_int_list([7, 7]) == '7'


def test_format_int_list_shortest_range_and_gap_of_two():
    """FI-BV2"""
    assert format_int_list([1, 2]) == '1-2'
    assert format_int_list([1, 3]) == '1,3'
    assert format_int_list([1, 2, 4]) == '1-2,4'
    assert format_int_list([1, 3, 4]) == '1,3-4'
    assert format_int_list([1, 3, 5]) == '1,3,5'


def test_format_int_list_last_item():
    """FI-BV3"""
    assert format_int_list([1, 3, 4, 5]) == '1,3-5'
    assert format_int_list([1, 2, 3, 7]) == '1-3,7'
    assert format_int_list([1, 2, 5, 6]) == '1-2,5-6'
    assert format_int_list([1, 5]) == '1,5'
    assert format_int_list([1, 5, 6]) == '1,5-6'


def test_format_int_list_duplicates_do_not_change_result():
    """FI-BV4"""
    assert format_int_list([1, 1, 2, 2, 3]) == '1-3'
    assert format_int_list([5, 5, 9, 9]) == '5,9'
    assert format_int_list([1, 2, 2, 4, 4]) == '1-2,4'
    assert format_int_list([1, 1, 3, 3, 4, 4, 4, 9]) == '1,3-4,9'
    assert format_int_list([1, 2, 3, 3]) == '1-3'
    assert format_int_list([2, 2, 4]) == '2,4'


# --------------------------------------------------------- complement_int_list

def test_complement_default_end_is_max():
    """CI-EP1"""
    assert complement_int_list('1,3,5-8,10-11,15') == '0,2,4,9,12-14'
    assert complement_int_list('2,4') == '0-1,3'
    assert complement_int_list('0,1,2') == ''


def test_complement_range_start_inclusive():
    """CI-EP2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_start=0) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_start=1) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=2) == '2,4,9,12-14'
    assert complement_int_list(s, range_start=3) == '4,9,12-14'
    assert complement_int_list(s, range_start=4) == '4,9,12-14'
    assert complement_int_list(s, range_start=5) == '9,12-14'


def test_complement_range_end_exclusive():
    """CI-EP3"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=13) == '0,2,4,9,12'
    assert complement_int_list(s, range_end=20) == '0,2,4,9,12-14,16-19'
    assert complement_int_list(s, range_end=5) == '0,2,4'


def test_complement_custom_delimiters():
    """CI-EP4"""
    assert complement_int_list('1;3;5~8;10~11;15', delim=';',
                               range_delim='~') == '0;2;4;9;12~14'
    assert complement_int_list('1;3;5~8', delim=';',
                               range_delim='~') == '0;2;4'
    assert complement_int_list('1|3', delim='|', range_end=6) == '0|2|4-5' \
        or complement_int_list('1|3', delim='|', range_end=6) == '0|2|4-5'


def test_complement_empty_string():
    """CI-BV1"""
    assert complement_int_list('') == ''


def test_complement_range_end_around_max():
    """CI-BV2"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=14) == '0,2,4,9,12-13'
    assert complement_int_list(s, range_end=15) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=16) == '0,2,4,9,12-14'
    assert complement_int_list(s, range_end=17) == '0,2,4,9,12-14,16'


def test_complement_start_equals_end_or_differs_by_one():
    """CI-BV3"""
    assert complement_int_list('1,3,5-8', range_start=1, range_end=1) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=0, range_end=0) == ''
    assert complement_int_list('1,3,5-8', range_start=2, range_end=3) == '2'
    assert complement_int_list('1,3,5-8', range_start=4, range_end=5) == '4'
    assert complement_int_list('1,3,5-8', range_start=0, range_end=1) == '0'
    assert complement_int_list('1,3,5-8', range_start=1, range_end=2) == ''
    assert complement_int_list('1,3,5-8', range_start=20, range_end=10) == ''


def test_complement_end_zero_or_negative():
    """CI-BV4"""
    s = '1,3,5-8,10-11,15'
    assert complement_int_list(s, range_end=0) == ''
    assert complement_int_list(s, range_end=-1) == ''
    assert complement_int_list(s, range_end=-5) == ''
    assert complement_int_list('1,3,5-8', range_start=-10, range_end=-5) == ''
    assert complement_int_list(s, range_start=-1) == '0,2,4,9,12-14'


# --------------------------------------------------------------- MultiReplace

def test_multireplace_dict_replaces_all():
    """MR-EP1"""
    mr = MultiReplace({'cat': 'dog', 'red': 'blue'})
    assert mr.sub('red cat') == 'blue dog'
    assert mr.sub('cat cat red') == 'dog dog blue'
    assert mr.sub('no match here') == 'no match here'
    mr = MultiReplace({'a': '1', 'b': '2', 'c': '3'})
    assert mr.sub('abcabc') == '123123'


def test_multireplace_many_entries():
    """MR-EP1"""
    sub_map = {'w%02d' % i: 'v%02d' % i for i in range(15)}
    mr = MultiReplace(sub_map)
    assert mr.sub('w00 w01 w10 w14') == 'v00 v01 v10 v14'


def test_multireplace_sequence_order_priority():
    """MR-EP2"""
    assert MultiReplace([('ab', 'X'), ('abc', 'Y')]).sub('abc') == 'Xc'
    assert MultiReplace([('abc', 'Y'), ('ab', 'X')]).sub('abc') == 'Y'
    assert MultiReplace([('a', '1'), ('b', '2')]).sub('ab') == '12'


def test_multireplace_strings_are_literal_by_default():
    """MR-EP3"""
    mr = MultiReplace({'a.c': 'X'})
    assert mr.sub('abc a.c') == 'abc X'
    mr = MultiReplace({'1+1': 'two'})
    assert mr.sub('1+1 and 11') == 'two and 11'
    mr = MultiReplace({'(x)': 'Y', '[z]': 'W'})
    assert mr.sub('(x) x [z] z') == 'Y x W z'
    mr = MultiReplace({'a|b': 'X'})
    assert mr.sub('a b a|b') == 'a b X'


def test_multireplace_regex_true_uses_patterns():
    """MR-EP4"""
    mr = MultiReplace({r'a.c': 'X'}, regex=True)
    assert mr.sub('abc a.c axc') == 'X X X'
    mr = MultiReplace({r'\d+': 'N'}, regex=True)
    assert mr.sub('a1 b22 c333') == 'aN bN cN'
    mr = MultiReplace({'cat|dog': 'pet'}, regex=True)
    assert mr.sub('cat dog bird') == 'pet pet bird'


def test_multireplace_regex_flags_option():
    """MR-EP4"""
    mr = MultiReplace({'abc': 'X'}, regex=True, flags=re.IGNORECASE)
    assert mr.sub('ABC abc') == 'X X'


def test_multireplace_compiled_pattern_ignorecase_scoped():
    """MR-EP5"""
    mr = MultiReplace([(re.compile('abc', re.I), 'X'), ('def', 'Y')])
    assert mr.sub('ABC DEF def') == 'X DEF Y'
    assert mr.sub('abc') == 'X'
    assert mr.sub('aBc') == 'X'


def test_multireplace_flag_does_not_leak_to_other_patterns():
    """MR-EP5"""
    mr = MultiReplace([('abc', 'X'), (re.compile('def', re.I), 'Y')])
    assert mr.sub('ABC DEF') == 'ABC Y'
    mr = MultiReplace([(re.compile('abc'), 'X'), (re.compile('def', re.I), 'Y')])
    assert mr.sub('ABC abc DEF') == 'ABC X Y'


def test_multireplace_empty_sub_map_returns_text():
    """MR-BV1"""
    assert MultiReplace({}).sub('hello') == 'hello'
    assert MultiReplace([]).sub('hello world') == 'hello world'
    assert MultiReplace({}).sub('') == ''


def test_multireplace_empty_text():
    """MR-BV2"""
    assert MultiReplace({'a': 'b'}).sub('') == ''
    assert MultiReplace([('a', 'b')]).sub('') == ''
    assert MultiReplace({'a': 'b'}, regex=True).sub('') == ''


def test_multireplace_swap_is_single_pass():
    """MR-BV3"""
    assert MultiReplace({'a': 'b', 'b': 'a'}).sub('abba') == 'baab'
    assert MultiReplace([('a', 'b'), ('b', 'a')]).sub('ab') == 'ba'
    assert MultiReplace({'x': 'y', 'y': 'z', 'z': 'x'}).sub('xyz') == 'yzx'


# -------------------------------------------------------------- parse_int_list

def test_parse_int_list_mixed():
    """PI-EP1"""
    assert parse_int_list('1,3,5-8,10-11,15') == [1, 3, 5, 6, 7, 8, 10, 11, 15]
    assert parse_int_list('1') == [1]
    assert parse_int_list('2-4') == [2, 3, 4]
    assert parse_int_list('1,2,4-6,8') == [1, 2, 4, 5, 6, 8]


def test_parse_int_list_sorted_output():
    """PI-EP2"""
    assert parse_int_list('5,1,3') == [1, 3, 5]
    assert parse_int_list('10-12,1,5-6') == [1, 5, 6, 10, 11, 12]
    assert parse_int_list('9,8,7') == [7, 8, 9]


def test_parse_int_list_custom_delimiters():
    """PI-EP3"""
    assert parse_int_list('1;3;5~8', ';', '~') == [1, 3, 5, 6, 7, 8]
    assert parse_int_list('1;3;5~8', delim=';', range_delim='~') == [
        1, 3, 5, 6, 7, 8]
    assert parse_int_list('1 3 5:7', delim=' ', range_delim=':') == [
        1, 3, 5, 6, 7]
    assert parse_int_list('4|2', delim='|') == [2, 4]


@pytest.mark.parametrize('bad', ['a', '1,b', '1-x', '1.5', 'abc', 'x-y'])
def test_parse_int_list_non_numeric_raises(bad):
    """PI-EP4"""
    with pytest.raises(ValueError):
        parse_int_list(bad)


def test_parse_int_list_empty_and_trailing_delim():
    """PI-BV1"""
    assert parse_int_list('') == []
    assert parse_int_list('1,2,') == [1, 2]
    assert parse_int_list(',') == []
    assert parse_int_list('1,,2') == [1, 2]
    assert parse_int_list('5,') == [5]


def test_parse_int_list_range_same_start_and_end():
    """PI-BV2"""
    assert parse_int_list('5-5') == [5]
    assert parse_int_list('1,5-5,9') == [1, 5, 9]


def test_parse_int_list_reversed_range():
    """PI-BV3"""
    assert parse_int_list('8-5') == [5, 6, 7, 8]
    assert parse_int_list('3-1') == [1, 2, 3]
    assert parse_int_list('10-9,1') == [1, 9, 10]


# ------------------------------------------------------ int_ranges_from_int_list

def test_int_ranges_mixed():
    """IR-EP1"""
    assert int_ranges_from_int_list('1,3,5-8,10-11,15') == (
        (1, 1), (3, 3), (5, 8), (10, 11), (15, 15))
    r = int_ranges_from_int_list('1,3,5-8,10-11,15')
    assert isinstance(r, tuple)
    assert all(isinstance(t, tuple) for t in r)
    assert int_ranges_from_int_list('2-4') == ((2, 4),)
    assert int_ranges_from_int_list('9,1,2') == ((1, 2), (9, 9))


def test_int_ranges_custom_delimiters():
    """IR-EP2"""
    assert int_ranges_from_int_list('1;3;5~8', ';', '~') == (
        (1, 1), (3, 3), (5, 8))
    assert int_ranges_from_int_list('1;3;5~8', delim=';',
                                    range_delim='~') == ((1, 1), (3, 3), (5, 8))
    assert int_ranges_from_int_list('2:4 9', delim=' ',
                                    range_delim=':') == ((2, 4), (9, 9))


def test_int_ranges_empty_and_single():
    """IR-BV1"""
    assert int_ranges_from_int_list('') == ()
    assert int_ranges_from_int_list('1') == ((1, 1),)
    assert int_ranges_from_int_list('7') == ((7, 7),)


def test_int_ranges_adjacent_ranges_merge():
    """IR-BV2"""
    assert int_ranges_from_int_list('1-2,3-4') == ((1, 4),)
    assert int_ranges_from_int_list('1-2,4-5') == ((1, 2), (4, 5))
    assert int_ranges_from_int_list('1,2,3') == ((1, 3),)
    assert int_ranges_from_int_list('1-2;3-4', ';', '-') == ((1, 4),)


# -------------------------------------------------------------------- slugify

def test_slugify_punctuation_and_whitespace_joined():
    """SL-EP1"""
    assert slugify('First post! Hi!!!!~1    ') == 'first_post_hi_1'
    assert slugify('hello world') == 'hello_world'
    assert slugify('a!!  b') == 'a_b'
    assert slugify('a\tb\nc') == 'a_b_c'
    assert slugify('one, two; three.') == 'one_two_three'


def test_slugify_lower_false_keeps_case():
    """SL-EP2"""
    assert slugify('Hello World', lower=False) == 'Hello_World'
    assert slugify('Hello World', lower=True) == 'hello_world'
    assert slugify('ABC def', lower=False) == 'ABC_def'


def test_slugify_ascii_returns_bytes():
    """SL-EP3"""
    r = slugify("Kurt Gödel's pretty cool.", ascii=True)
    assert isinstance(r, bytes)
    assert r == b'kurt_goedel_s_pretty_cool'
    r = slugify('plain text', ascii=True)
    assert isinstance(r, bytes)
    assert r == b'plain_text'
    assert isinstance(slugify('plain text'), str)


def test_slugify_custom_delim():
    """SL-EP4"""
    assert slugify('Hello World', delim='-') == 'hello-world'
    assert slugify('a b c', delim='.') == 'a.b.c'
    assert slugify('a b c', delim='--') == 'a--b--c'
    assert slugify('First post! Hi!!!!~1    ', delim='-') == 'first-post-hi-1'


def test_slugify_empty_string():
    """SL-BV1"""
    assert slugify('') == ''
    assert slugify('', delim='-') == ''


def test_slugify_no_leading_or_trailing_delim():
    """SL-BV2"""
    assert slugify('!!hello world!!') == 'hello_world'
    assert slugify('  hello  ') == 'hello'
    assert slugify('...a...') == 'a'
    assert slugify('!!hello world!!', delim='-') == 'hello-world'
    assert not slugify('?! x y !?').startswith('_')
    assert not slugify('?! x y !?').endswith('_')


# ------------------------------------------------------------- iter_splitlines

@pytest.mark.parametrize('text, expected', [
    ('\nhi\nbye\n', ['', 'hi', 'bye', '']),
    ('\r\nhi\rbye\r\n', ['', 'hi', 'bye', '']),
    ('a\nb', ['a', 'b']),
    ('a\rb', ['a', 'b']),
    ('a\r\nb', ['a', 'b']),
    ('a\nb\rc\r\nd', ['a', 'b', 'c', 'd']),
])
def test_iter_splitlines_basic_endings(text, expected):
    """IS-EP1"""
    assert list(iter_splitlines(text)) == expected


@pytest.mark.parametrize('ending', [
    '\x0b', '\x0c', '\x85', '\u2028', '\u2029',
])
def test_iter_splitlines_other_endings(ending):
    """IS-EP2"""
    assert list(iter_splitlines('a' + ending + 'b')) == ['a', 'b']


def test_iter_splitlines_all_other_endings_together():
    """IS-EP2"""
    text = 'a\x0bb\x0cc\x85d\u2028e\u2029f'
    assert list(iter_splitlines(text)) == ['a', 'b', 'c', 'd', 'e', 'f']


def test_iter_splitlines_returns_iterator_not_list():
    """IS-EP3"""
    r = iter_splitlines('a\nb\nc')
    assert not isinstance(r, (list, tuple))
    assert iter(r) is r
    assert hasattr(r, '__next__')
    assert next(r) == 'a'
    assert next(r) == 'b'
    assert next(r) == 'c'
    with pytest.raises(StopIteration):
        next(r)


def test_iter_splitlines_empty_text():
    """IS-BV1"""
    assert list(iter_splitlines('')) == []


def test_iter_splitlines_trailing_line_ending():
    """IS-BV2"""
    assert list(iter_splitlines('a\n')) == ['a', '']
    assert list(iter_splitlines('a')) == ['a']
    assert list(iter_splitlines('a\nb\n')) == ['a', 'b', '']
    assert list(iter_splitlines('a\nb')) == ['a', 'b']
    assert list(iter_splitlines('a\r\n')) == ['a', '']
    assert list(iter_splitlines('a\r')) == ['a', '']
    assert list(iter_splitlines('\n')) == ['', '']


def test_iter_splitlines_consecutive_endings():
    """IS-BV3"""
    assert list(iter_splitlines('a\n\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\r\n\r\nb')) == ['a', '', 'b']
    assert list(iter_splitlines('a\n\n\nb')) == ['a', '', '', 'b']
    assert list(iter_splitlines('a\r\rb')) == ['a', '', 'b']


# ---------------------------------------------------------------- unwrap_text

def test_unwrap_text_single_paragraph_joined_with_spaces():
    """UW-EP1"""
    assert unwrap_text('a\nb\nc') == 'a b c'
    assert unwrap_text('a\n  b  \n c') == 'a b c'
    assert unwrap_text('hello') == 'hello'
    assert unwrap_text('Short \n lines  \nwrapped') == 'Short lines wrapped'


def test_unwrap_text_paragraphs_joined_with_ending():
    """UW-EP2"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text) == (
        'Short lines wrapped small.\n\nAnother paragraph.')
    assert unwrap_text('a\nb\n\nc') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc', ending='|') == 'a b|c'
    assert unwrap_text('a\n\nb\n\nc', ending='') == 'abc'
    assert unwrap_text('a\n\nb\n\nc') == 'a\n\nb\n\nc'


def test_unwrap_text_ending_none_returns_list():
    """UW-EP3"""
    text = "Short \n lines  \nwrapped\nsmall.\n\nAnother\nparagraph."
    assert unwrap_text(text, ending=None) == [
        'Short lines wrapped small.', 'Another paragraph.']
    assert unwrap_text('a\nb', ending=None) == ['a b']
    assert unwrap_text('a\n\nb', ending=None) == ['a', 'b']


def test_unwrap_text_empty_string():
    """UW-BV1"""
    assert unwrap_text('') == ''
    assert unwrap_text('', ending=None) == []


def test_unwrap_text_last_paragraph_kept_with_or_without_newline():
    """UW-BV2"""
    assert unwrap_text('a\nb\n\nc') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc\n') == 'a b\n\nc'
    assert unwrap_text('a\nb\n\nc\nd') == 'a b\n\nc d'
    assert unwrap_text('a\nb\n\nc\nd\n') == 'a b\n\nc d'
    assert unwrap_text('a\n\nb', ending=None) == ['a', 'b']
    assert unwrap_text('a\n\nb\n', ending=None) == ['a', 'b']
    assert unwrap_text('only\n') == 'only'


# ----------------------------------------------------------------- bytes2human

@pytest.mark.parametrize('nbytes, expected', [
    (128991, '126K'),
    (100001221, '95M'),
    (512, '512B'),
    (2048, '2K'),
    (5 * 1024 ** 2, '5M'),
    (3 * 1024 ** 3, '3G'),
    (1024 ** 4, '1T'),
    (2 * 1024 ** 5, '2P'),
    (1024 ** 6, '1E'),
    (1024 ** 7, '1Z'),
    (1, '1B'),
])
def test_bytes2human_typical_values(nbytes, expected):
    """BH-EP1"""
    assert bytes2human(nbytes) == expected


@pytest.mark.parametrize('nbytes, ndigits, expected', [
    (0, 2, '0.00B'),
    (1536, 2, '1.50K'),
    (128991, 2, '125.97K'),
    (1023, 1, '1023.0B'),
    (1024, 2, '1.00K'),
    (5 * 1024 ** 2, 3, '5.000M'),
    (1048575, 2, '1.00M'),
])
def test_bytes2human_ndigits(nbytes, ndigits, expected):
    """BH-EP2"""
    assert bytes2human(nbytes, ndigits) == expected


def test_bytes2human_ndigits_keyword():
    """BH-EP2"""
    assert bytes2human(1536, ndigits=2) == '1.50K'
    assert bytes2human(1536, ndigits=1) == '1.5K'


@pytest.mark.parametrize('nbytes, expected', [
    (-2048, '-2K'),
    (-100001221, '-95M'),
    (-1023, '-1023B'),
    (-1024, '-1K'),
    (-1025, '-1K'),
    (-(1024 ** 2 - 1), '-1M'),
    (-512, '-512B'),
])
def test_bytes2human_negative(nbytes, expected):
    """BH-EP3"""
    assert bytes2human(nbytes) == expected


def test_bytes2human_negative_with_ndigits():
    """BH-EP3"""
    assert bytes2human(-1536, 2) == '-1.50K'
    assert bytes2human(-1048575, 2) == '-1.00M'


@pytest.mark.parametrize('value', [
    float('inf'), float('-inf'), float('nan'),
])
def test_bytes2human_non_finite_raises(value):
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(value)


def test_bytes2human_non_finite_raises_with_ndigits():
    """BH-EP4"""
    with pytest.raises(ValueError):
        bytes2human(float('inf'), 2)
    with pytest.raises(ValueError):
        bytes2human(float('nan'), 2)


def test_bytes2human_unit_boundaries():
    """BH-BV1"""
    assert bytes2human(0) == '0B'
    assert bytes2human(1023) == '1023B'
    assert bytes2human(1024) == '1K'
    assert bytes2human(1025) == '1K'
    assert bytes2human(1) == '1B'
    assert bytes2human(1024 ** 2) == '1M'
    assert bytes2human(1024 ** 2 + 1) == '1M'
    assert bytes2human(1024 ** 3) == '1G'


def test_bytes2human_unit_boundaries_with_ndigits():
    """BH-BV1"""
    assert bytes2human(0, 2) == '0.00B'
    assert bytes2human(1023, 2) == '1023.00B'
    assert bytes2human(1024, 2) == '1.00K'
    assert bytes2human(1025, 2) == '1.00K'


@pytest.mark.parametrize('power, expected', [
    (2, '1M'),
    (3, '1G'),
    (4, '1T'),
    (5, '1P'),
    (6, '1E'),
    (7, '1Z'),
])
def test_bytes2human_rounds_up_into_next_unit(power, expected):
    """BH-BV2"""
    assert bytes2human(1024 ** power - 1) == expected


def test_bytes2human_just_below_next_unit_is_not_1024_of_previous():
    """BH-BV2"""
    r = bytes2human(1024 ** 2 - 1)
    assert r == '1M'
    assert r != '1024K'
    # not rounded up when digits keep it below 1024
    assert bytes2human(1024 ** 2 - 1, 2) == '1.00M'
    assert bytes2human(1024 ** 2 - 1024, 0) == '1023K'


def test_bytes2human_yotta_boundary():
    """BH-BV3"""
    assert bytes2human(1024 ** 8) == '1Y'
    assert bytes2human(1024 ** 9) == '1024Y'
    assert bytes2human(1024 ** 8, 2) == '1.00Y'
    assert bytes2human(2 * 1024 ** 8) == '2Y'

```

## Undetected mutants (51 of 51)

```diff
# boltons.strutils.x_args2cmd__mutmut_3: survived
@@ -38,7 +38,7 @@
     "Parsing C++ Command-Line Arguments"
     """
     result = []
-    needquote = False
+    needquote = None
     for arg in args:
         bs_buf = []
 

# boltons.strutils.x_args2cmd__mutmut_4: survived
@@ -38,7 +38,7 @@
     "Parsing C++ Command-Line Arguments"
     """
     result = []
-    needquote = False
+    needquote = True
     for arg in args:
         bs_buf = []
 

# boltons.strutils.x_bytes2human__mutmut_11: survived
@@ -19,7 +19,7 @@
     abs_bytes = abs(nbytes)
     # pick the unit after rounding, so e.g. 1023.99K displays as 1M
     for (size, symbol), (next_size, next_symbol) in _SIZE_RANGES:
-        if round(abs_bytes / size, ndigits) < 1024:
+        if round(abs_bytes / size, ) < 1024:
             break
     hnbytes = float(nbytes) / size
     return '{hnbytes:.{ndigits}f}{symbol}'.format(hnbytes=hnbytes,

# boltons.strutils.x_bytes2human__mutmut_2: survived
@@ -14,7 +14,7 @@
     >>> bytes2human(1024 ** 8)
     '1Y'
     """
-    if isinstance(nbytes, float) and not math.isfinite(nbytes):
+    if isinstance(nbytes, float) or not math.isfinite(nbytes):
         raise ValueError(f'expected a finite number of bytes, not {nbytes!r}')
     abs_bytes = abs(nbytes)
     # pick the unit after rounding, so e.g. 1023.99K displays as 1M

# boltons.strutils.x_bytes2human__mutmut_5: survived
@@ -15,7 +15,7 @@
     '1Y'
     """
     if isinstance(nbytes, float) and not math.isfinite(nbytes):
-        raise ValueError(f'expected a finite number of bytes, not {nbytes!r}')
+        raise ValueError(None)
     abs_bytes = abs(nbytes)
     # pick the unit after rounding, so e.g. 1023.99K displays as 1M
     for (size, symbol), (next_size, next_symbol) in _SIZE_RANGES:

# boltons.strutils.x_bytes2human__mutmut_9: survived
@@ -19,7 +19,7 @@
     abs_bytes = abs(nbytes)
     # pick the unit after rounding, so e.g. 1023.99K displays as 1M
     for (size, symbol), (next_size, next_symbol) in _SIZE_RANGES:
-        if round(abs_bytes / size, ndigits) < 1024:
+        if round(abs_bytes / size, None) < 1024:
             break
     hnbytes = float(nbytes) / size
     return '{hnbytes:.{ndigits}f}{symbol}'.format(hnbytes=hnbytes,

# boltons.strutils.x_ellipsize__mutmut_15: survived
@@ -38,7 +38,7 @@
     if len(text) <= max_len:
         return text
     limit = max_len - len(ellipsis)
-    cut_at = text.rfind(' ', 0, limit + 1)
+    cut_at = text.rfind(' ', None, limit + 1)
     if cut_at <= 0:
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis

# boltons.strutils.x_ellipsize__mutmut_22: survived
@@ -38,7 +38,7 @@
     if len(text) <= max_len:
         return text
     limit = max_len - len(ellipsis)
-    cut_at = text.rfind(' ', 0, limit + 1)
+    cut_at = text.rfind(' ', 1, limit + 1)
     if cut_at <= 0:
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis

# boltons.strutils.x_ellipsize__mutmut_25: survived
@@ -39,7 +39,7 @@
         return text
     limit = max_len - len(ellipsis)
     cut_at = text.rfind(' ', 0, limit + 1)
-    if cut_at <= 0:
+    if cut_at < 0:
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis
     end = cut_at

# boltons.strutils.x_ellipsize__mutmut_26: survived
@@ -39,7 +39,7 @@
         return text
     limit = max_len - len(ellipsis)
     cut_at = text.rfind(' ', 0, limit + 1)
-    if cut_at <= 0:
+    if cut_at <= 1:
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis
     end = cut_at

# boltons.strutils.x_ellipsize__mutmut_29: survived
@@ -43,7 +43,7 @@
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis
     end = cut_at
-    while end > 0:
+    while end >= 0:
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1

# boltons.strutils.x_ellipsize__mutmut_30: survived
@@ -43,7 +43,7 @@
         # no space boundary available, hard-cut mid-token
         return text[:limit] + ellipsis
     end = cut_at
-    while end > 0:
+    while end > 1:
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1

# boltons.strutils.x_ellipsize__mutmut_36: survived
@@ -45,7 +45,7 @@
     end = cut_at
     while end > 0:
         ch = text[end - 1]
-        if ch.isspace() or ch in ',;:!?':
+        if ch.isspace() or ch in 'XX,;:!?XX':
             end -= 1
         elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
                                 and text[end].isdigit()):

# boltons.strutils.x_ellipsize__mutmut_4: survived
@@ -33,8 +33,7 @@
             Defaults to ``'…'`` (U+2026, HORIZONTAL ELLIPSIS).
     """
     if max_len <= len(ellipsis):
-        raise ValueError('expected max_len greater than length of'
-                         ' ellipsis %r, not %r' % (ellipsis, max_len))
+        raise ValueError(None)
     if len(text) <= max_len:
         return text
     limit = max_len - len(ellipsis)

# boltons.strutils.x_ellipsize__mutmut_44: survived
@@ -47,8 +47,7 @@
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1
-        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
-                                and text[end].isdigit()):
+        elif ch == '.' and not (end > 1 and text[end - 2].isdigit() or text[end].isdigit()):
             # sentence-ending period; a "." between two digits is a
             # decimal point and is preserved (e.g. "6.5%")
             end -= 1

# boltons.strutils.x_ellipsize__mutmut_46: survived
@@ -47,7 +47,7 @@
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1
-        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
+        elif ch == '.' and not (end >= 1 and text[end - 2].isdigit()
                                 and text[end].isdigit()):
             # sentence-ending period; a "." between two digits is a
             # decimal point and is preserved (e.g. "6.5%")

# boltons.strutils.x_ellipsize__mutmut_47: survived
@@ -47,7 +47,7 @@
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1
-        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
+        elif ch == '.' and not (end > 2 and text[end - 2].isdigit()
                                 and text[end].isdigit()):
             # sentence-ending period; a "." between two digits is a
             # decimal point and is preserved (e.g. "6.5%")

# boltons.strutils.x_ellipsize__mutmut_48: survived
@@ -47,7 +47,7 @@
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1
-        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
+        elif ch == '.' and not (end > 1 and text[end + 2].isdigit()
                                 and text[end].isdigit()):
             # sentence-ending period; a "." between two digits is a
             # decimal point and is preserved (e.g. "6.5%")

# boltons.strutils.x_ellipsize__mutmut_49: survived
@@ -47,7 +47,7 @@
         ch = text[end - 1]
         if ch.isspace() or ch in ',;:!?':
             end -= 1
-        elif ch == '.' and not (end > 1 and text[end - 2].isdigit()
+        elif ch == '.' and not (end > 1 and text[end - 3].isdigit()
                                 and text[end].isdigit()):
             # sentence-ending period; a "." between two digits is a
             # decimal point and is preserved (e.g. "6.5%")

# boltons.strutils.x_ellipsize__mutmut_6: survived
@@ -33,7 +33,7 @@
             Defaults to ``'…'`` (U+2026, HORIZONTAL ELLIPSIS).
     """
     if max_len <= len(ellipsis):
-        raise ValueError('expected max_len greater than length of'
+        raise ValueError('XXexpected max_len greater than length ofXX'
                          ' ellipsis %r, not %r' % (ellipsis, max_len))
     if len(text) <= max_len:
         return text

# boltons.strutils.x_ellipsize__mutmut_7: survived
@@ -33,7 +33,7 @@
             Defaults to ``'…'`` (U+2026, HORIZONTAL ELLIPSIS).
     """
     if max_len <= len(ellipsis):
-        raise ValueError('expected max_len greater than length of'
+        raise ValueError('EXPECTED MAX_LEN GREATER THAN LENGTH OF'
                          ' ellipsis %r, not %r' % (ellipsis, max_len))
     if len(text) <= max_len:
         return text

# boltons.strutils.x_ellipsize__mutmut_8: survived
@@ -34,7 +34,7 @@
     """
     if max_len <= len(ellipsis):
         raise ValueError('expected max_len greater than length of'
-                         ' ellipsis %r, not %r' % (ellipsis, max_len))
+                         'XX ellipsis %r, not %rXX' % (ellipsis, max_len))
     if len(text) <= max_len:
         return text
     limit = max_len - len(ellipsis)

# boltons.strutils.x_ellipsize__mutmut_9: survived
@@ -34,7 +34,7 @@
     """
     if max_len <= len(ellipsis):
         raise ValueError('expected max_len greater than length of'
-                         ' ellipsis %r, not %r' % (ellipsis, max_len))
+                         ' ELLIPSIS %R, NOT %R' % (ellipsis, max_len))
     if len(text) <= max_len:
         return text
     limit = max_len - len(ellipsis)

# boltons.strutils.x_format_int_list__mutmut_19: survived
@@ -35,7 +35,7 @@
                 contig_range.append(x)
 
             # Current value is non-contiguous.
-            elif delta > 1:
+            elif delta >= 1:
                 range_substr = '{:d}{}{:d}'.format(min(contig_range),
                                                       range_delim,
                                                       max(contig_range))

# boltons.strutils.x_format_int_list__mutmut_41: survived
@@ -56,7 +56,7 @@
                 contig_range.append(x)
 
             # Current value is non-contiguous.
-            elif delta > 1:
+            elif delta >= 1:
                 output.append(f'{contig_range.popleft():d}')
                 contig_range.append(x)
 

# boltons.strutils.x_format_int_list__mutmut_49: survived
@@ -73,7 +73,7 @@
             contig_range.clear()
 
         # Last value is part of contiguous range.
-        elif len(contig_range) > 1:
+        elif len(contig_range) >= 1:
             range_substr = '{:d}{}{:d}'.format(min(contig_range),
                                                   range_delim,
                                                   max(contig_range))

# boltons.strutils.x_pluralize__mutmut_13: survived
@@ -15,7 +15,7 @@
     irr_plural = _IRR_S2P.get(word)
     if irr_plural:
         plural = irr_plural
-    elif word.endswith('y') and word[-2:-1] not in 'aeiou':
+    elif word.endswith('y') and word[+2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
         plural = word if word.endswith('es') else word + 'es'

# boltons.strutils.x_pluralize__mutmut_18: survived
@@ -15,7 +15,7 @@
     irr_plural = _IRR_S2P.get(word)
     if irr_plural:
         plural = irr_plural
-    elif word.endswith('y') and word[-2:-1] not in 'aeiou':
+    elif word.endswith('y') and word[-2:-1] not in 'XXaeiouXX':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
         plural = word if word.endswith('es') else word + 'es'

# boltons.strutils.x_pluralize__mutmut_25: survived
@@ -16,7 +16,7 @@
     if irr_plural:
         plural = irr_plural
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
-        plural = word[:-1] + 'ies'
+        plural = word[:-1] + 'IES'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
         plural = word if word.endswith('es') else word + 'es'
     else:

# boltons.strutils.x_pluralize__mutmut_31: survived
@@ -17,7 +17,7 @@
         plural = irr_plural
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
-    elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
+    elif word[-1] in 'XXsxzXX' or word.endswith('ch') or word.endswith('sh'):
         plural = word if word.endswith('es') else word + 'es'
     else:
         plural = word + 's'

# boltons.strutils.x_pluralize__mutmut_40: survived
@@ -18,7 +18,7 @@
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
-        plural = word if word.endswith('es') else word + 'es'
+        plural = word if (word.endswith('es')) and False else word + 'es'
     else:
         plural = word + 's'
     return _match_case(orig_word, plural)

# boltons.strutils.x_pluralize__mutmut_43: survived
@@ -18,7 +18,7 @@
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
-        plural = word if word.endswith('es') else word + 'es'
+        plural = word if word.endswith('XXesXX') else word + 'es'
     else:
         plural = word + 's'
     return _match_case(orig_word, plural)

# boltons.strutils.x_pluralize__mutmut_44: survived
@@ -18,7 +18,7 @@
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
-        plural = word if word.endswith('es') else word + 'es'
+        plural = word if word.endswith('ES') else word + 'es'
     else:
         plural = word + 's'
     return _match_case(orig_word, plural)

# boltons.strutils.x_pluralize__mutmut_47: survived
@@ -18,7 +18,7 @@
     elif word.endswith('y') and word[-2:-1] not in 'aeiou':
         plural = word[:-1] + 'ies'
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
-        plural = word if word.endswith('es') else word + 'es'
+        plural = word if word.endswith('es') else word + 'ES'
     else:
         plural = word + 's'
     return _match_case(orig_word, plural)

# boltons.strutils.x_pluralize__mutmut_51: survived
@@ -20,5 +20,5 @@
     elif word[-1] in 'sxz' or word.endswith('ch') or word.endswith('sh'):
         plural = word if word.endswith('es') else word + 'es'
     else:
-        plural = word + 's'
+        plural = word + 'S'
     return _match_case(orig_word, plural)

# boltons.strutils.x_singularize__mutmut_14: survived
@@ -21,7 +21,7 @@
         singular = irr_singular
     elif not word.endswith('s'):
         return orig_word
-    elif len(word) == 2:
+    elif len(word) == 3:
         singular = word[:-1]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'

# boltons.strutils.x_singularize__mutmut_15: survived
@@ -22,7 +22,7 @@
     elif not word.endswith('s'):
         return orig_word
     elif len(word) == 2:
-        singular = word[:-1]  # or just return word?
+        singular = None  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':

# boltons.strutils.x_singularize__mutmut_16: survived
@@ -22,7 +22,7 @@
     elif not word.endswith('s'):
         return orig_word
     elif len(word) == 2:
-        singular = word[:-1]  # or just return word?
+        singular = word[:+1]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':

# boltons.strutils.x_singularize__mutmut_17: survived
@@ -22,7 +22,7 @@
     elif not word.endswith('s'):
         return orig_word
     elif len(word) == 2:
-        singular = word[:-1]  # or just return word?
+        singular = word[:-2]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':

# boltons.strutils.x_singularize__mutmut_23: survived
@@ -23,7 +23,7 @@
         return orig_word
     elif len(word) == 2:
         singular = word[:-1]  # or just return word?
-    elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
+    elif word.endswith('ies') and word[-5:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':
         singular = word[:-2]

# boltons.strutils.x_singularize__mutmut_27: survived
@@ -23,7 +23,7 @@
         return orig_word
     elif len(word) == 2:
         singular = word[:-1]  # or just return word?
-    elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
+    elif word.endswith('ies') and word[-4:-3] not in 'XXaeiouXX':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':
         singular = word[:-2]

# boltons.strutils.x_singularize__mutmut_28: survived
@@ -23,7 +23,7 @@
         return orig_word
     elif len(word) == 2:
         singular = word[:-1]  # or just return word?
-    elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
+    elif word.endswith('ies') and word[-4:-3] not in 'AEIOU':
         singular = word[:-3] + 'y'
     elif word.endswith('es') and word[-3] == 's':
         singular = word[:-2]

# boltons.strutils.x_singularize__mutmut_3: survived
@@ -13,7 +13,7 @@
 
     """
     orig_word, word = word, word.strip().lower()
-    if not word or word in _IRR_S2P:
+    if not word and word in _IRR_S2P:
         return orig_word
 
     irr_singular = _IRR_P2S.get(word)

# boltons.strutils.x_singularize__mutmut_34: survived
@@ -24,7 +24,7 @@
     elif len(word) == 2:
         singular = word[:-1]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
-        singular = word[:-3] + 'y'
+        singular = word[:-3] + 'Y'
     elif word.endswith('es') and word[-3] == 's':
         singular = word[:-2]
     elif word.endswith('ss'):

# boltons.strutils.x_singularize__mutmut_39: survived
@@ -25,7 +25,7 @@
         singular = word[:-1]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
-    elif word.endswith('es') and word[-3] == 's':
+    elif word.endswith('es') and word[+3] == 's':
         singular = word[:-2]
     elif word.endswith('ss'):
         # Words ending in a double 's' (glass, boss, kiss) are already

# boltons.strutils.x_singularize__mutmut_40: survived
@@ -25,7 +25,7 @@
         singular = word[:-1]  # or just return word?
     elif word.endswith('ies') and word[-4:-3] not in 'aeiou':
         singular = word[:-3] + 'y'
-    elif word.endswith('es') and word[-3] == 's':
+    elif word.endswith('es') and word[-4] == 's':
         singular = word[:-2]
     elif word.endswith('ss'):
         # Words ending in a double 's' (glass, boss, kiss) are already

# boltons.strutils.xǁMultiReplaceǁ__init____mutmut_26: survived
@@ -23,7 +23,7 @@
             # Compiled pattern: scope its flags to its own group so
             # they survive being combined into one expression.
             exp = vals[0].pattern
-            flag_letters = ''.join(
+            flag_letters = 'XXXX'.join(
                 letter for flag, letter in _SCOPED_FLAG_LETTERS
                 if vals[0].flags & flag)
             if flag_letters:

# boltons.strutils.xǁMultiReplaceǁ__init____mutmut_31: survived
@@ -29,7 +29,7 @@
             if flag_letters:
                 if vals[0].flags & re.VERBOSE:
                     # end any trailing comment before the closing paren
-                    exp += '\n'
+                    exp = '\n'
                 exp = f'(?{flag_letters}:{exp})'
 
         regex_values.append(f'(?P<{group_name}>{exp})')

# boltons.strutils.xǁMultiReplaceǁ__init____mutmut_32: survived
@@ -29,7 +29,7 @@
             if flag_letters:
                 if vals[0].flags & re.VERBOSE:
                     # end any trailing comment before the closing paren
-                    exp += '\n'
+                    exp -= '\n'
                 exp = f'(?{flag_letters}:{exp})'
 
         regex_values.append(f'(?P<{group_name}>{exp})')

# boltons.strutils.xǁMultiReplaceǁ__init____mutmut_33: survived
@@ -29,7 +29,7 @@
             if flag_letters:
                 if vals[0].flags & re.VERBOSE:
                     # end any trailing comment before the closing paren
-                    exp += '\n'
+                    exp += 'XX\nXX'
                 exp = f'(?{flag_letters}:{exp})'
 
         regex_values.append(f'(?P<{group_name}>{exp})')

# boltons.strutils.xǁMultiReplaceǁ__init____mutmut_7: survived
@@ -2,7 +2,7 @@
     """Compile any regular expressions that have been passed."""
     options = {
         'regex': False,
-        'flags': 0,
+        'flags': 1,
     }
     options.update(kwargs)
     self.group_map = {}
```
