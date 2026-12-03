Write pytest tests for the functions below, from the Python library boltons
(module `boltons.timeutils`). The goal is tests that detect bugs: each test must
fail if the function's behaviour changes.

Rules:
- Answer with one Python code block holding one complete test file, nothing else.
- Import from `boltons.timeutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

Each test must cover at least one row of this equivalence partitioning (EP) and
boundary value (BV) table. Put the row IDs in the test's docstring, e.g. """DR-BV2""".
Cover every row, except rows marked 未載明 (undocumented), which must not be asserted.

## Functions

```python
def daterange(start, stop, step=1, inclusive=False):
    """In the spirit of :func:`range` and :func:`xrange`, the `daterange`
    generator that yields a sequence of :class:`~datetime.date`
    objects, starting at *start*, incrementing by *step*, until *stop*
    is reached.

    When *inclusive* is True, the final date may be *stop*, **if**
    *step* falls evenly on it. By default, *step* is one day. See
    details below for many more details.

    Args:
        start (datetime.date): The starting date The first value in
            the sequence.
        stop (datetime.date): The stopping date. By default not
            included in return. Can be `None` to yield an infinite
            sequence.
        step (int): The value to increment *start* by to reach
            *stop*. Can be an :class:`int` number of days, a
            :class:`datetime.timedelta`, or a :class:`tuple` of integers,
            `(year, month, day)`. Positive and negative *step* values
            are supported. A step that does not advance (e.g. ``0`` or a
            self-cancelling tuple like ``(0, 1, -31)``) raises
            :exc:`ValueError`; a step pointed away from *stop* yields
            nothing, like ``range(1, 5, -1)``.
        inclusive (bool): Whether or not the *stop* date can be
            returned. *stop* is only returned when a *step* falls evenly
            on it.

    >>> christmas = date(year=2015, month=12, day=25)
    >>> boxing_day = date(year=2015, month=12, day=26)
    >>> new_year = date(year=2016, month=1,  day=1)
    >>> for day in daterange(christmas, new_year):
    ...     print(repr(day))
    datetime.date(2015, 12, 25)
    datetime.date(2015, 12, 26)
    datetime.date(2015, 12, 27)
    datetime.date(2015, 12, 28)
    datetime.date(2015, 12, 29)
    datetime.date(2015, 12, 30)
    datetime.date(2015, 12, 31)
    >>> for day in daterange(christmas, boxing_day):
    ...     print(repr(day))
    datetime.date(2015, 12, 25)
    >>> for day in daterange(date(2017, 5, 1), date(2017, 8, 1),
    ...                      step=(0, 1, 0), inclusive=True):
    ...     print(repr(day))
    datetime.date(2017, 5, 1)
    datetime.date(2017, 6, 1)
    datetime.date(2017, 7, 1)
    datetime.date(2017, 8, 1)

    *Be careful when using stop=None, as this will yield an infinite
    sequence of dates.*
    """
    if not isinstance(start, date):
        raise TypeError("start expected datetime.date instance")
    if stop and not isinstance(stop, date):
        raise TypeError("stop expected datetime.date instance or None")
    try:
        y_step, m_step, d_step = step
    except TypeError:
        y_step, m_step, d_step = 0, 0, step
    else:
        y_step, m_step = int(y_step), int(m_step)
    if isinstance(d_step, int):
        d_step = timedelta(days=int(d_step))
    elif isinstance(d_step, timedelta):
        pass
    else:
        raise ValueError('step expected int, timedelta, or tuple'
                         ' (year, month, day), not: %r' % step)
    
    m_step += y_step * 12

    def _advance(cur):
        if m_step:
            m_y_step, cur_month = divmod((cur.month - 1) + m_step, 12)
            year, month = cur.year + m_y_step, cur_month + 1
            day = min(cur.day, calendar.monthrange(year, month)[1])
            cur = cur.replace(year=year, month=month, day=day)
        return cur + d_step

    if stop is None:
        finished = lambda now, stop: False
    elif start <= stop:
        finished = operator.gt if inclusive else operator.ge
    else:
        finished = operator.lt if inclusive else operator.le
    now = start

    # guard against steps that cannot make progress: a stationary step
    # (e.g. 0, or month/day cancellation like (0, 1, -31)) would loop
    # forever, and a step pointed away from *stop* would walk off
    # unboundedly. The former raises, the latter yields nothing, like
    # range(1, 5, -1).
    probe = _advance(start)
    if probe == start:
        raise ValueError('step does not advance: %r' % (step,))
    if stop is not None and start != stop and (probe > start) != (stop > start):
        return

    while not finished(now, stop):
        yield now
        prev, now = now, _advance(now)
        if now == prev:
            raise ValueError('step does not advance: %r' % (step,))
        if stop is not None and abs(stop - now) >= abs(stop - prev):
            # the step has stopped approaching stop (e.g. month/day
            # cancellation partway through a sequence); terminate
            # rather than iterate forever. finished() above yields the
            # same result for plain overshoot.
            return
    return

def isoparse(iso_str):
    """Parses the limited subset of `ISO8601-formatted time`_ strings as
    returned by :meth:`datetime.datetime.isoformat`.

    >>> epoch_dt = datetime.fromtimestamp(0, timezone.utc).replace(tzinfo=None)
    >>> iso_str = epoch_dt.isoformat()
    >>> print(iso_str)
    1970-01-01T00:00:00
    >>> isoparse(iso_str)
    datetime.datetime(1970, 1, 1, 0, 0)

    >>> utcnow = datetime.now(timezone.utc).replace(tzinfo=None)
    >>> utcnow == isoparse(utcnow.isoformat())
    True

    For further datetime parsing, see the `iso8601`_ package for strict
    ISO parsing and `dateutil <https://pypi.python.org/pypi/python-dateutil>`__
    package for loose parsing and more.

    .. _ISO8601-formatted time: https://en.wikipedia.org/wiki/ISO_8601
    .. _iso8601: https://pypi.python.org/pypi/iso8601

    >>> isoparse('1970-01-01T00:00:00.851')
    datetime.datetime(1970, 1, 1, 0, 0, 0, 851000)

    Timezone suffixes (``Z``, ``+HH:MM``, ``-HHMM``, and so on) yield
    timezone-aware datetimes, so aware
    :meth:`~datetime.datetime.isoformat` output round-trips, too.

    >>> isoparse('1970-01-01T00:00:00+05:30')
    datetime.datetime(1970, 1, 1, 0, 0, tzinfo=datetime.timezone(datetime.timedelta(seconds=19800)))
    >>> aware_now = datetime.now(timezone.utc)
    >>> aware_now == isoparse(aware_now.isoformat())
    True

    """
    tzinfo = None
    tz_match = _ISO_TZ_RE.search(iso_str)
    if tz_match:
        iso_str = iso_str[:tz_match.start()]
        tz = tz_match.group(1)
        if tz == 'Z':
            tzinfo = timezone.utc
        else:
            digits = tz[1:].replace(':', '').split('.')[0]
            hh, mm = int(digits[0:2]), int(digits[2:4])
            ss = int(digits[4:6] or 0)
            sign = -1 if tz[0] == '-' else 1
            tzinfo = timezone(sign * timedelta(hours=hh, minutes=mm,
                                               seconds=ss))
    parts = _NONDIGIT_RE.split(iso_str)
    dt_args = [int(p) for p in parts]
    if len(parts) > 6:
        # fractional-second digits are not microseconds until scaled:
        # '.851' means 851000us, not 851us. Digits past microsecond
        # precision are truncated (e.g. nanosecond timestamps).
        dt_args[6] = int(parts[6].ljust(6, '0')[:6])
    return datetime(*dt_args, tzinfo=tzinfo)

def parse_timedelta(text):
    """Robustly parses a short text description of a time period into a
    :class:`datetime.timedelta`. Supports weeks, days, hours, minutes,
    and seconds, with or without decimal points:

    Args:
        text (str): Text to parse.
    Returns:
        datetime.timedelta
    Raises:
        ValueError: on parse failure. Empty or whitespace-only text
            returns a zero timedelta; other text without a recognized
            value and unit raises.

    >>> parse_td('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)
    True

    Also supports full words and whitespace.

    >>> parse_td('2 weeks 1 day') == timedelta(days=15)
    True

    Negative times are supported, too:

    >>> parse_td('-1.5 weeks 3m 20s') == timedelta(days=-11, seconds=43400)
    True
    """
    td_kwargs = {}
    for match in _PARSE_TD_RE.finditer(text):
        value, unit = match.group('value'), match.group('unit')
        try:
            unit_key = _PARSE_TD_KW_MAP[unit]
        except KeyError:
            raise ValueError('invalid time unit %r, expected one of %r'
                             % (unit, _PARSE_TD_KW_MAP.keys()))
        try:
            value = float(value)
        except ValueError:
            raise ValueError('invalid time value for unit %r: %r'
                             % (unit, value))
        td_kwargs[unit_key] = value
    if not td_kwargs and text.strip():
        raise ValueError('no time value and unit found in %r' % (text,))
    return timedelta(**td_kwargs)

def decimal_relative_time(d, other=None, ndigits=0, cardinalize=True):
    """Get a tuple representing the relative time difference between two
    :class:`~datetime.datetime` objects or one
    :class:`~datetime.datetime` and now.

    Args:
        d (datetime): The first datetime object.
        other (datetime): An optional second datetime object. If
            unset, defaults to the current time as determined
            :meth:`datetime.utcnow`.
        ndigits (int): The number of decimal digits to round to,
            defaults to ``0``.
        cardinalize (bool): Whether to pluralize the time unit if
            appropriate, defaults to ``True``.
    Returns:
        (float, str): A tuple of the :class:`float` difference and
           respective unit of time, pluralized if appropriate and
           *cardinalize* is set to ``True``.

    Unlike :func:`relative_time`, this method's return is amenable to
    localization into other languages and custom phrasing and
    formatting.

    >>> now = datetime.now(timezone.utc).replace(tzinfo=None)
    >>> decimal_relative_time(now - timedelta(days=1, seconds=3600), now)
    (1.0, 'day')
    >>> decimal_relative_time(now - timedelta(seconds=0.002), now, ndigits=5)
    (0.002, 'seconds')
    >>> decimal_relative_time(now, now - timedelta(days=900), ndigits=1)
    (-2.5, 'years')

    """
    if other is None:
        if d.tzinfo is None:
            other = datetime.now(timezone.utc).replace(tzinfo=None)
        else:
            other = datetime.now(d.tzinfo)
    diff = other - d
    diff_seconds = timedelta.total_seconds(diff)
    abs_diff = abs(diff)
    b_idx = bisect.bisect(_BOUND_DELTAS, abs_diff) - 1
    bbound, bunit, bname = _BOUNDS[b_idx]
    f_diff = diff_seconds / timedelta.total_seconds(bunit)
    rounded_diff = round(f_diff, ndigits)
    if cardinalize:
        return rounded_diff, _cardinalize_time_unit(bname, abs(rounded_diff))
    return rounded_diff, bname

def relative_time(d, other=None, ndigits=0):
    """Get a string representation of the difference between two
    :class:`~datetime.datetime` objects or one
    :class:`~datetime.datetime` and the current time. Handles past and
    future times.

    Args:
        d (datetime): The first datetime object.
        other (datetime): An optional second datetime object. If
            unset, defaults to the current time as determined
            :meth:`datetime.utcnow`.
        ndigits (int): The number of decimal digits to round to,
            defaults to ``0``.
    Returns:
        A short English-language string.

    >>> now = datetime.now(timezone.utc).replace(tzinfo=None)
    >>> relative_time(now, ndigits=1)
    '0 seconds ago'
    >>> relative_time(now - timedelta(days=1, seconds=36000), ndigits=1)
    '1.4 days ago'
    >>> relative_time(now + timedelta(days=7), now, ndigits=1)
    '1 week from now'

    """
    drt, unit = decimal_relative_time(d, other, ndigits, cardinalize=True)
    phrase = 'ago'
    if drt < 0:
        phrase = 'from now'
    return f'{abs(drt):g} {unit} {phrase}'

def dt_to_timestamp(dt):
    """Converts from a :class:`~datetime.datetime` object to an integer
    timestamp, suitable interoperation with :func:`time.time` and
    other `Epoch-based timestamps`.

    .. _Epoch-based timestamps: https://en.wikipedia.org/wiki/Unix_time

    >>> timestamp = int(time.time())
    >>> utc_dt = datetime.fromtimestamp(timestamp, timezone.utc)
    >>> timestamp - dt_to_timestamp(utc_dt)
    0.0

    ``dt_to_timestamp`` supports both timezone-aware and naïve
    :class:`~datetime.datetime` objects. Note that it assumes naïve
    datetime objects are implied UTC, such as those generated with
    :meth:`datetime.datetime.utcnow`. If your datetime objects are
    local time, such as those generated with
    :meth:`datetime.datetime.now`, first convert it using the
    :meth:`datetime.datetime.replace` method with ``tzinfo=``
    :class:`LocalTZ` object in this module, then pass the result of
    that to ``dt_to_timestamp``.

    A datetime is naïve when its :meth:`~datetime.datetime.utcoffset`
    returns ``None``, even if it has a ``tzinfo`` object.
    """
    if dt.utcoffset() is not None:
        td = dt - EPOCH_AWARE
    else:
        td = dt.replace(tzinfo=timezone.utc) - EPOCH_AWARE
    return timedelta.total_seconds(td)

def strpdate(string, format):
    """Parse the date string according to the format in `format`.  Returns a
    :class:`date` object.  Internally, :meth:`datetime.strptime` is used to
    parse the string and thus conversion specifiers for time fields (e.g. `%H`)
    may be provided;  these will be parsed but ignored.

    Args:
        string (str): The date string to be parsed.
        format (str): The `strptime`_-style date format string.
    Returns:
        datetime.date

    .. _`strptime`: https://docs.python.org/2/library/datetime.html#strftime-strptime-behavior

    >>> strpdate('2016-02-14', '%Y-%m-%d')
    datetime.date(2016, 2, 14)
    >>> strpdate('26/12 (2015)', '%d/%m (%Y)')
    datetime.date(2015, 12, 26)
    >>> strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S')
    datetime.date(2015, 12, 31)
    >>> strpdate('20160101 00:00:00.001', '%Y%m%d %H:%M:%S.%f')
    datetime.date(2016, 1, 1)
    """
    whence = datetime.strptime(string, format)
    return whence.date()
```

## EP/BVA table

# timeutils 等價類與邊界值

狀態：**AI 草稿，待專題作者審查**。預期行為取自 docstring；標「未載明」的項目不可寫成斷言。

## DR daterange(start, stop, step=1, inclusive=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| DR-EP1 | 有效 | step 為正整數天數，stop 在 start 之後 | 由 start 遞增，不含 stop |
| DR-EP2 | 有效 | step 為負整數，stop 在 start 之前 | 由 start 遞減，不含 stop |
| DR-EP3 | 有效 | step 為 timedelta | 依 timedelta 前進 |
| DR-EP4 | 有效 | step 為 (年, 月, 日) tuple | 依年月日前進 |
| DR-EP5 | 有效 | stop=None | 無限序列（只取前幾個） |
| DR-EP6 | 無效 | start 不是 date | TypeError |
| DR-EP7 | 無效 | stop 不是 date 也不是 None | TypeError |
| DR-EP8 | 無效 | step 不前進：0、(0, 1, -31) | ValueError |
| DR-EP9 | 有效 | step 方向與 stop 相反 | 空序列 |
| DR-BV1 | 邊界 | stop 等於 start，inclusive 分別為 False、True | 空序列；只有 start |
| DR-BV2 | 邊界 | stop 為 start 加 1 天，inclusive=False | 只有 start |
| DR-BV3 | 邊界 | inclusive=True，step 剛好落在 stop | 包含 stop |
| DR-BV4 | 邊界 | inclusive=True，step 沒有落在 stop（差 1 天） | 不包含 stop，也不超過 stop |
| DR-BV5 | 邊界 | 1/31 起，step=(0, 1, 0) | 不拋錯，每月一個日期，日數不超過該月月底 |
| DR-BV6 | 邊界 | 每日前進跨過 2/28：閏年與平年 | 閏年含 2/29，平年不含 |
| DR-BV7 | 邊界 | 以月前進跨過 12 月到 1 月 | 年份加 1 |

## IP isoparse(iso_str)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IP-EP1 | 有效 | 無時區的 isoformat() 字串 | naïve datetime，與原值相等 |
| IP-EP2 | 有效 | 結尾 Z | tzinfo 為 UTC |
| IP-EP3 | 有效 | +HH:MM 與 -HHMM | 對應正負位移 |
| IP-EP4 | 無效 | 非日期文字、空字串 | ValueError |
| IP-BV1 | 邊界 | 小數秒 3 位（.851）、6 位、1 位 | 851000、原值、補零到 6 位 |
| IP-BV2 | 邊界 | 小數秒 7 位以上 | 截斷到微秒 |
| IP-BV3 | 邊界 | 時區 +00:00、+23:59、-23:59 | 正確位移 |
| IP-BV4 | 邊界 | 時區含秒 +05:30:15 | 位移含 15 秒 |
| IP-BV5 | 邊界 | 23:59:59 有效；24:00:00 的小時超出範圍 | 正確值；ValueError |

## PT parse_timedelta(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PT-EP1 | 有效 | w、d、h、m、s 縮寫各一 | 對應 timedelta |
| PT-EP2 | 有效 | 完整單字與空白：2 weeks 1 day | 15 天 |
| PT-EP3 | 有效 | 帶小數：3.5m、.5h | 正確換算 |
| PT-EP4 | 有效 | 負值：-1.5 weeks 3m 20s | 只有該項為負 |
| PT-EP5 | 無效 | 未知單位：5 years、3x | ValueError |
| PT-EP6 | 無效 | 沒有數值或單位的文字：abc、5 | ValueError |
| PT-BV1 | 邊界 | 空字串、只有空白 | timedelta(0) |
| PT-BV2 | 邊界 | 0s、0.0d | timedelta(0) |
| PT-BV3 | 邊界 | 科學記號 1e3s | 1000 秒 |

## DT decimal_relative_time(d, other=None, ndigits=0, cardinalize=True)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| DT-EP1 | 有效 | d 早於 other | 正值與單位 |
| DT-EP2 | 有效 | d 晚於 other | 負值與單位 |
| DT-EP3 | 有效 | cardinalize=False | 單位維持單數 |
| DT-EP4 | 有效 | other=None，d 為 naïve 與 aware | 以目前 UTC 時間比較，不拋錯 |
| DT-BV1 | 邊界 | 差 0 秒 | 0.0 與 seconds |
| DT-BV2 | 邊界 | 剛好 1 秒、1 小時、1 天的差 | 數值 1.0，單位為單數 |
| DT-BV3 | 邊界 | ndigits=0 與 ndigits=1，差 900 天 | 四捨五入位數正確 |
| DT-BV4 | 邊界 | 差 59 秒、60 秒、61 秒；59 分、60 分 | 單位切換處：60 秒為分鐘、60 分為小時 |

## RT relative_time(d, other=None, ndigits=0)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| RT-EP1 | 有效 | 過去時間 | 結尾 ago |
| RT-EP2 | 有效 | 未來時間 | 結尾 from now，數值不帶負號 |
| RT-BV1 | 邊界 | 差 0 秒 | 0 seconds ago |
| RT-BV2 | 邊界 | 剛好 1 單位與 2 單位 | 單數與複數 |
| RT-BV3 | 邊界 | ndigits=1 時整數值 | 不顯示 .0（1 week from now） |

## TS dt_to_timestamp(dt)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| TS-EP1 | 有效 | naïve datetime | 視為 UTC |
| TS-EP2 | 有效 | aware datetime（非 UTC） | 換算成 UTC 的 timestamp |
| TS-EP3 | 有效 | 有 tzinfo 但 utcoffset() 為 None | 視為 naïve |
| TS-BV1 | 邊界 | epoch 當下、前 1 秒、後 1 秒 | 0.0、-1.0、1.0 |
| TS-BV2 | 邊界 | 含 1 微秒 | 保留小數 |

## SD strpdate(string, format)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SD-EP1 | 有效 | 只有日期的格式 | date 物件（不是 datetime） |
| SD-EP2 | 有效 | 含時間的格式 | 忽略時間 |
| SD-EP3 | 無效 | 字串與格式不符 | ValueError |
| SD-BV1 | 邊界 | 2016-02-29 與 2015-02-29 | 有效；ValueError |
| SD-BV2 | 邊界 | 23:59:59.999999 | 日期不進位 |
