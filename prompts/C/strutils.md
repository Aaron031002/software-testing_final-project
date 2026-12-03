Write pytest tests for the functions below, from the Python library boltons
(module `boltons.strutils`). The goal is tests that detect bugs: each test must
fail if the function's behaviour changes.

Rules:
- Answer with one Python code block holding one complete test file, nothing else.
- Import from `boltons.strutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

Each test must cover at least one row of this equivalence partitioning (EP) and
boundary value (BV) table. Put the row IDs in the test's docstring, e.g. """DR-BV2""".
Cover every row, except rows marked 未載明 (undocumented), which must not be asserted.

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
