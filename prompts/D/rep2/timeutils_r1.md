Below are the functions under test, their EP/BVA table, the current pytest
suite, and mutants (small deliberate bugs) that the suite does not detect.

Write additional tests that fail on these mutants and pass on the original code.
Skip a mutant if no test can tell it from the original (an equivalent mutant).

Rules:
- Answer with one Python code block holding one complete new test file, nothing else.
- Use test names that do not appear in the current suite.
- Import from `boltons.timeutils`. Use only pytest and the standard library.
- No network, no files, no sleeping, no dependence on the current time or time zone.
- Restore any global state a test changes.
- Do not run any tool or read any file; work only from this message.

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

## Current suite

```python
import calendar
from datetime import date, datetime, timedelta, timezone, tzinfo
from itertools import islice

import pytest

from boltons.timeutils import (
    daterange,
    decimal_relative_time,
    dt_to_timestamp,
    isoparse,
    parse_timedelta,
    relative_time,
    strpdate,
)


# ---------------------------------------------------------------- daterange

def test_daterange_positive_int_step():
    """DR-EP1"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 4))) == [
        date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 3)]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 6), step=2)) == [
        date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]
    # docstring example: stop is not included
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 26))) == [
        date(2015, 12, 25)]


def test_daterange_negative_int_step():
    """DR-EP2"""
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), step=-1)) == [
        date(2020, 1, 5), date(2020, 1, 4), date(2020, 1, 3),
        date(2020, 1, 2)]
    assert list(daterange(date(2020, 1, 9), date(2020, 1, 1), step=-3)) == [
        date(2020, 1, 9), date(2020, 1, 6), date(2020, 1, 3)]


def test_daterange_timedelta_step():
    """DR-EP3"""
    result = list(daterange(date(2020, 1, 1), date(2020, 1, 8),
                            step=timedelta(days=3)))
    assert result == [date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7)]
    result = list(daterange(date(2020, 1, 8), date(2020, 1, 1),
                            step=timedelta(days=-3)))
    assert result == [date(2020, 1, 8), date(2020, 1, 5), date(2020, 1, 2)]


def test_daterange_tuple_step():
    """DR-EP4"""
    # docstring example: monthly, inclusive
    assert list(daterange(date(2017, 5, 1), date(2017, 8, 1),
                          step=(0, 1, 0), inclusive=True)) == [
        date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1),
        date(2017, 8, 1)]
    # yearly
    assert list(daterange(date(2020, 1, 1), date(2023, 1, 1),
                          step=(1, 0, 0))) == [
        date(2020, 1, 1), date(2021, 1, 1), date(2022, 1, 1)]
    # year, month and day components combined
    assert list(daterange(date(2020, 1, 1), date(2021, 3, 5),
                          step=(1, 2, 3))) == [
        date(2020, 1, 1), date(2021, 3, 4)]
    # day-only tuple
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 20),
                          step=(0, 0, 7))) == [
        date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15)]


def test_daterange_stop_none_is_infinite():
    """DR-EP5"""
    gen = daterange(date(2020, 1, 30), None)
    assert list(islice(gen, 4)) == [
        date(2020, 1, 30), date(2020, 1, 31), date(2020, 2, 1),
        date(2020, 2, 2)]
    gen = daterange(date(2020, 1, 1), None, step=-7)
    assert list(islice(gen, 3)) == [
        date(2020, 1, 1), date(2019, 12, 25), date(2019, 12, 18)]
    # many more items than any finite range would give
    assert len(list(islice(daterange(date(2020, 1, 1), None), 500))) == 500


def test_daterange_start_not_date():
    """DR-EP6"""
    with pytest.raises(TypeError):
        list(daterange("2020-01-01", date(2020, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(20200101, date(2020, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(None, date(2020, 1, 5)))


def test_daterange_stop_not_date_or_none():
    """DR-EP7"""
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), "2020-01-05"))
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), 5))


def test_daterange_step_does_not_advance():
    """DR-EP8"""
    start = date(2015, 1, 1)
    stop = date(2015, 6, 1)
    with pytest.raises(ValueError):
        list(daterange(start, stop, step=0))
    with pytest.raises(ValueError):
        list(daterange(start, stop, step=(0, 0, 0)))
    with pytest.raises(ValueError):
        list(daterange(start, stop, step=timedelta(0)))
    # self-cancelling: +1 month then -31 days from Jan 1 lands on Jan 1
    with pytest.raises(ValueError):
        list(daterange(start, stop, step=(0, 1, -31)))
    # also with an unbounded range
    with pytest.raises(ValueError):
        list(islice(daterange(start, None, step=0), 3))


def test_daterange_step_pointing_away_from_stop():
    """DR-EP9"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=-1)) == []
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), step=1)) == []
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5),
                          step=-1, inclusive=True)) == []
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1),
                          step=timedelta(days=2), inclusive=True)) == []
    assert list(daterange(date(2020, 1, 1), date(2020, 6, 1),
                          step=(0, -1, 0))) == []


def test_daterange_stop_equals_start():
    """DR-BV1"""
    d = date(2020, 3, 3)
    assert list(daterange(d, d)) == []
    assert list(daterange(d, d, inclusive=False)) == []
    assert list(daterange(d, d, inclusive=True)) == [d]
    assert list(daterange(d, d, step=-1, inclusive=True)) == [d]
    assert list(daterange(d, d, step=-1, inclusive=False)) == []


def test_daterange_stop_one_day_after_start():
    """DR-BV2"""
    start = date(2020, 3, 3)
    assert list(daterange(start, date(2020, 3, 4), inclusive=False)) == [start]
    assert list(daterange(start, date(2020, 3, 4))) == [start]
    # one day before start, going down
    assert list(daterange(start, date(2020, 3, 2), step=-1)) == [start]


def test_daterange_inclusive_step_lands_on_stop():
    """DR-BV3"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 4),
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 3),
        date(2020, 1, 4)]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=2,
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), step=-2,
                          inclusive=True)) == [
        date(2020, 1, 5), date(2020, 1, 3), date(2020, 1, 1)]
    # exclusive on the same data omits stop
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=2)) == [
        date(2020, 1, 1), date(2020, 1, 3)]


def test_daterange_inclusive_step_misses_stop():
    """DR-BV4"""
    result = list(daterange(date(2020, 1, 1), date(2020, 1, 4), step=2,
                            inclusive=True))
    assert result == [date(2020, 1, 1), date(2020, 1, 3)]
    result = list(daterange(date(2020, 1, 5), date(2020, 1, 2), step=-2,
                            inclusive=True))
    assert result == [date(2020, 1, 5), date(2020, 1, 3)]
    result = list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=3,
                            inclusive=True))
    assert result == [date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7),
                      date(2020, 1, 10)]
    result = list(daterange(date(2020, 1, 1), date(2020, 1, 9), step=3,
                            inclusive=True))
    assert result == [date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7)]


def test_daterange_month_step_from_month_end():
    """DR-BV5"""
    result = list(daterange(date(2021, 1, 31), date(2021, 6, 1),
                            step=(0, 1, 0)))
    assert result[0] == date(2021, 1, 31)
    assert result[1] == date(2021, 2, 28)
    assert [d.month for d in result] == [1, 2, 3, 4, 5]
    assert all(d.year == 2021 for d in result)
    for d in result:
        assert d.day <= calendar.monthrange(d.year, d.month)[1]
    # leap year: February clamps to the 29th
    leap = list(daterange(date(2020, 1, 31), date(2020, 4, 1),
                          step=(0, 1, 0)))
    assert leap[1] == date(2020, 2, 29)
    assert [d.month for d in leap] == [1, 2, 3]


def test_daterange_daily_across_february():
    """DR-BV6"""
    leap = list(daterange(date(2020, 2, 27), date(2020, 3, 2)))
    assert leap == [date(2020, 2, 27), date(2020, 2, 28), date(2020, 2, 29),
                    date(2020, 3, 1)]
    common = list(daterange(date(2021, 2, 27), date(2021, 3, 2)))
    assert common == [date(2021, 2, 27), date(2021, 2, 28),
                      date(2021, 3, 1)]
    assert date(2021, 2, 29 - 1) in common  # Feb 28 present, no Feb 29


def test_daterange_monthly_across_year_end():
    """DR-BV7"""
    result = list(daterange(date(2020, 11, 15), date(2021, 3, 1),
                            step=(0, 1, 0)))
    assert result == [date(2020, 11, 15), date(2020, 12, 15),
                      date(2021, 1, 15), date(2021, 2, 15)]
    # 12 months is one year
    assert list(daterange(date(2020, 12, 1), date(2022, 6, 1),
                          step=(0, 12, 0))) == [
        date(2020, 12, 1), date(2021, 12, 1)]
    # going backwards over January to December
    assert list(daterange(date(2021, 2, 10), date(2020, 11, 1),
                          step=(0, -1, 0))) == [
        date(2021, 2, 10), date(2021, 1, 10), date(2020, 12, 10)]


# ----------------------------------------------------------------- isoparse

def test_isoparse_naive_roundtrip():
    """IP-EP1"""
    dt = datetime(2020, 5, 6, 7, 8, 9)
    result = isoparse(dt.isoformat())
    assert result == dt
    assert result.tzinfo is None
    dt = datetime(2021, 12, 31, 23, 59, 58, 123456)
    result = isoparse(dt.isoformat())
    assert result == dt
    assert result.tzinfo is None
    assert isoparse('1970-01-01T00:00:00') == datetime(1970, 1, 1)


def test_isoparse_z_suffix():
    """IP-EP2"""
    result = isoparse('1970-01-01T00:00:00Z')
    assert result.tzinfo is not None
    assert result.utcoffset() == timedelta(0)
    assert result == datetime(1970, 1, 1, tzinfo=timezone.utc)
    result = isoparse('2020-01-02T03:04:05.5Z')
    assert result == datetime(2020, 1, 2, 3, 4, 5, 500000,
                              tzinfo=timezone.utc)


def test_isoparse_numeric_offsets():
    """IP-EP3"""
    result = isoparse('1970-01-01T00:00:00+05:30')
    assert result.utcoffset() == timedelta(hours=5, minutes=30)
    assert result == datetime(1970, 1, 1, tzinfo=timezone(
        timedelta(hours=5, minutes=30)))
    result = isoparse('2020-01-02T03:04:05-0800')
    assert result.utcoffset() == timedelta(hours=-8)
    assert result.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
    result = isoparse('2020-01-02T03:04:05+0100')
    assert result.utcoffset() == timedelta(hours=1)
    result = isoparse('2020-01-02T03:04:05-05:00')
    assert result.utcoffset() == timedelta(hours=-5)


def test_isoparse_aware_roundtrip():
    """IP-EP3"""
    dt = datetime(2020, 7, 8, 9, 10, 11, 12345,
                  tzinfo=timezone(timedelta(hours=-3, minutes=-30)))
    assert isoparse(dt.isoformat()) == dt
    assert isoparse(dt.isoformat()).utcoffset() == dt.utcoffset()


def test_isoparse_invalid_text():
    """IP-EP4"""
    with pytest.raises(ValueError):
        isoparse('not a date')
    with pytest.raises(ValueError):
        isoparse('')
    with pytest.raises(ValueError):
        isoparse('abc')


def test_isoparse_fraction_digits():
    """IP-BV1"""
    assert isoparse('1970-01-01T00:00:00.851') == datetime(
        1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse('1970-01-01T00:00:00.851').microsecond == 851000
    assert isoparse('1970-01-01T00:00:00.123456').microsecond == 123456
    assert isoparse('1970-01-01T00:00:00.5').microsecond == 500000
    assert isoparse('1970-01-01T00:00:00.000001').microsecond == 1
    assert isoparse('1970-01-01T00:00:00.05').microsecond == 50000
    assert isoparse('1970-01-01T00:00:00.000').microsecond == 0


def test_isoparse_fraction_truncated_past_microseconds():
    """IP-BV2"""
    assert isoparse('1970-01-01T00:00:00.1234567').microsecond == 123456
    assert isoparse('1970-01-01T00:00:00.123456789').microsecond == 123456
    # truncated, not rounded
    assert isoparse('1970-01-01T00:00:00.999999999').microsecond == 999999
    assert isoparse('1970-01-01T00:00:00.9999995').microsecond == 999999


def test_isoparse_offset_boundaries():
    """IP-BV3"""
    result = isoparse('2020-01-01T00:00:00+00:00')
    assert result.utcoffset() == timedelta(0)
    assert result == datetime(2020, 1, 1, tzinfo=timezone.utc)
    result = isoparse('2020-01-01T00:00:00+23:59')
    assert result.utcoffset() == timedelta(hours=23, minutes=59)
    result = isoparse('2020-01-01T00:00:00-23:59')
    assert result.utcoffset() == -timedelta(hours=23, minutes=59)
    result = isoparse('2020-01-01T00:00:00-00:30')
    assert result.utcoffset() == timedelta(minutes=-30)


def test_isoparse_offset_with_seconds():
    """IP-BV4"""
    result = isoparse('2020-01-01T00:00:00+05:30:15')
    assert result.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    assert result.replace(tzinfo=None) == datetime(2020, 1, 1)
    result = isoparse('2020-01-01T00:00:00-05:30:15')
    assert result.utcoffset() == -timedelta(hours=5, minutes=30, seconds=15)


def test_isoparse_time_boundary():
    """IP-BV5"""
    assert isoparse('2020-01-01T23:59:59') == datetime(2020, 1, 1, 23, 59, 59)
    assert isoparse('2020-01-01T00:00:00') == datetime(2020, 1, 1, 0, 0, 0)
    with pytest.raises(ValueError):
        isoparse('2020-01-01T24:00:00')
    with pytest.raises(ValueError):
        isoparse('2020-01-01T23:60:00')
    with pytest.raises(ValueError):
        isoparse('2020-01-01T23:59:60')


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_abbreviations():
    """PT-EP1"""
    assert parse_timedelta('1w') == timedelta(weeks=1)
    assert parse_timedelta('2d') == timedelta(days=2)
    assert parse_timedelta('3h') == timedelta(hours=3)
    assert parse_timedelta('4m') == timedelta(minutes=4)
    assert parse_timedelta('5s') == timedelta(seconds=5)
    assert parse_timedelta('1w 2d 3h 4m 5s') == timedelta(
        weeks=1, days=2, hours=3, minutes=4, seconds=5)
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)


def test_parse_timedelta_full_words_and_whitespace():
    """PT-EP2"""
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)
    assert parse_timedelta('1 week') == timedelta(days=7)
    assert parse_timedelta('3 hours 2 minutes 1 second') == timedelta(
        hours=3, minutes=2, seconds=1)
    assert parse_timedelta('  2   days  ') == timedelta(days=2)


def test_parse_timedelta_decimals():
    """PT-EP3"""
    assert parse_timedelta('3.5m') == timedelta(seconds=210)
    assert parse_timedelta('.5h') == timedelta(minutes=30)
    assert parse_timedelta('1.5d') == timedelta(days=1, hours=12)
    assert parse_timedelta('0.25s') == timedelta(milliseconds=250)


def test_parse_timedelta_negative():
    """PT-EP4"""
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(
        days=-11, seconds=43400)
    assert parse_timedelta('-2d') == timedelta(days=-2)
    assert parse_timedelta('1h -30m') == timedelta(minutes=30)


def test_parse_timedelta_unknown_unit():
    """PT-EP5"""
    with pytest.raises(ValueError):
        parse_timedelta('5 years')
    with pytest.raises(ValueError):
        parse_timedelta('3x')
    with pytest.raises(ValueError):
        parse_timedelta('1d 5 years')


def test_parse_timedelta_no_value_and_unit():
    """PT-EP6"""
    with pytest.raises(ValueError):
        parse_timedelta('abc')
    with pytest.raises(ValueError):
        parse_timedelta('5')
    with pytest.raises(ValueError):
        parse_timedelta('d')


def test_parse_timedelta_empty_text():
    """PT-BV1"""
    assert parse_timedelta('') == timedelta(0)
    assert parse_timedelta('   ') == timedelta(0)
    assert parse_timedelta('\t\n ') == timedelta(0)
    assert isinstance(parse_timedelta(''), timedelta)


def test_parse_timedelta_zero_values():
    """PT-BV2"""
    assert parse_timedelta('0s') == timedelta(0)
    assert parse_timedelta('0.0d') == timedelta(0)
    assert parse_timedelta('0w 0d 0h 0m 0s') == timedelta(0)
    assert parse_timedelta('0s 1m') == timedelta(minutes=1)


def test_parse_timedelta_scientific_notation():
    """PT-BV3"""
    assert parse_timedelta('1e3s') == timedelta(seconds=1000)
    assert parse_timedelta('1e3s') != timedelta(seconds=1)


# ---------------------------------------------------- decimal_relative_time

_BASE = datetime(2020, 1, 1, 12, 0, 0)


def test_decimal_relative_time_past():
    """DT-EP1"""
    assert decimal_relative_time(_BASE - timedelta(days=2), _BASE) == (
        2.0, 'days')
    assert decimal_relative_time(_BASE - timedelta(hours=5), _BASE) == (
        5.0, 'hours')
    assert decimal_relative_time(
        _BASE - timedelta(days=1, seconds=3600), _BASE) == (1.0, 'day')


def test_decimal_relative_time_future():
    """DT-EP2"""
    assert decimal_relative_time(_BASE + timedelta(days=2), _BASE) == (
        -2.0, 'days')
    assert decimal_relative_time(_BASE + timedelta(hours=5), _BASE) == (
        -5.0, 'hours')
    assert decimal_relative_time(_BASE, _BASE - timedelta(days=900),
                                 ndigits=1) == (-2.5, 'years')


def test_decimal_relative_time_no_cardinalize():
    """DT-EP3"""
    assert decimal_relative_time(_BASE - timedelta(days=3), _BASE,
                                 cardinalize=False) == (3.0, 'day')
    assert decimal_relative_time(_BASE - timedelta(hours=7), _BASE,
                                 cardinalize=False) == (7.0, 'hour')
    assert decimal_relative_time(_BASE - timedelta(days=3), _BASE,
                                 cardinalize=True) == (3.0, 'days')


def test_decimal_relative_time_default_other_naive_and_aware():
    """DT-EP4"""
    value, unit = decimal_relative_time(datetime(2000, 1, 1))
    assert isinstance(value, float)
    assert value > 0
    assert unit == 'years'
    value, unit = decimal_relative_time(
        datetime(2000, 1, 1, tzinfo=timezone.utc))
    assert value > 0
    assert unit == 'years'
    value, unit = decimal_relative_time(datetime(2999, 1, 1))
    assert value < 0
    assert unit == 'years'
    value, unit = decimal_relative_time(
        datetime(2999, 1, 1, tzinfo=timezone(timedelta(hours=9))))
    assert value < 0
    assert unit == 'years'


def test_decimal_relative_time_zero_difference():
    """DT-BV1"""
    result = decimal_relative_time(_BASE, _BASE)
    assert result == (0.0, 'seconds')
    assert isinstance(result[0], float)
    assert decimal_relative_time(_BASE, _BASE, cardinalize=False) == (
        0.0, 'second')


def test_decimal_relative_time_exactly_one_unit():
    """DT-BV2"""
    assert decimal_relative_time(_BASE - timedelta(seconds=1), _BASE) == (
        1.0, 'second')
    assert decimal_relative_time(_BASE - timedelta(hours=1), _BASE) == (
        1.0, 'hour')
    assert decimal_relative_time(_BASE - timedelta(days=1), _BASE) == (
        1.0, 'day')
    assert decimal_relative_time(_BASE + timedelta(days=1), _BASE) == (
        -1.0, 'day')


def test_decimal_relative_time_ndigits():
    """DT-BV3"""
    d = _BASE
    other = _BASE - timedelta(days=900)
    assert decimal_relative_time(d, other, ndigits=0) == (-2.0, 'years')
    assert decimal_relative_time(d, other, ndigits=1) == (-2.5, 'years')
    value, unit = decimal_relative_time(d - timedelta(seconds=0.002), d,
                                        ndigits=5)
    assert value == pytest.approx(0.002)
    assert unit == 'seconds'


def test_decimal_relative_time_unit_switch_points():
    """DT-BV4"""
    assert decimal_relative_time(_BASE - timedelta(seconds=59), _BASE) == (
        59.0, 'seconds')
    assert decimal_relative_time(_BASE - timedelta(seconds=60), _BASE) == (
        1.0, 'minute')
    assert decimal_relative_time(_BASE - timedelta(seconds=61), _BASE) == (
        1.0, 'minute')
    assert decimal_relative_time(_BASE - timedelta(minutes=59), _BASE) == (
        59.0, 'minutes')
    assert decimal_relative_time(_BASE - timedelta(minutes=60), _BASE) == (
        1.0, 'hour')


# ------------------------------------------------------------ relative_time

def test_relative_time_past():
    """RT-EP1"""
    assert relative_time(_BASE - timedelta(days=3), _BASE) == '3 days ago'
    assert relative_time(_BASE - timedelta(hours=5), _BASE) == '5 hours ago'
    assert relative_time(_BASE - timedelta(days=1, seconds=36000), _BASE,
                         ndigits=1) == '1.4 days ago'


def test_relative_time_future():
    """RT-EP2"""
    assert relative_time(_BASE + timedelta(days=3), _BASE) == (
        '3 days from now')
    assert relative_time(_BASE + timedelta(hours=5), _BASE) == (
        '5 hours from now')
    assert '-' not in relative_time(_BASE + timedelta(days=3), _BASE)
    assert relative_time(_BASE + timedelta(days=1, seconds=36000), _BASE,
                         ndigits=1) == '1.4 days from now'


def test_relative_time_zero_difference():
    """RT-BV1"""
    assert relative_time(_BASE, _BASE) == '0 seconds ago'
    assert relative_time(_BASE, _BASE, ndigits=1) == '0 seconds ago'


def test_relative_time_singular_and_plural():
    """RT-BV2"""
    assert relative_time(_BASE - timedelta(hours=1), _BASE) == '1 hour ago'
    assert relative_time(_BASE - timedelta(hours=2), _BASE) == '2 hours ago'
    assert relative_time(_BASE - timedelta(seconds=1), _BASE) == (
        '1 second ago')
    assert relative_time(_BASE - timedelta(seconds=2), _BASE) == (
        '2 seconds ago')
    assert relative_time(_BASE + timedelta(days=1), _BASE) == (
        '1 day from now')
    assert relative_time(_BASE + timedelta(days=2), _BASE) == (
        '2 days from now')


def test_relative_time_integer_value_without_decimal_point():
    """RT-BV3"""
    assert relative_time(_BASE + timedelta(days=7), _BASE, ndigits=1) == (
        '1 week from now')
    assert relative_time(_BASE - timedelta(days=1), _BASE, ndigits=1) == (
        '1 day ago')
    assert relative_time(_BASE - timedelta(days=2), _BASE, ndigits=1) == (
        '2 days ago')


# ---------------------------------------------------------- dt_to_timestamp

class _NoOffsetTZ(tzinfo):
    """A tzinfo whose utcoffset() is None, so datetimes are naive."""

    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_naive_is_utc():
    """TS-EP1"""
    assert dt_to_timestamp(datetime(1970, 1, 2)) == 86400.0
    assert dt_to_timestamp(datetime(2000, 1, 1)) == 946684800.0
    assert isinstance(dt_to_timestamp(datetime(1970, 1, 2)), float)


def test_dt_to_timestamp_aware_non_utc():
    """TS-EP2"""
    plus5 = timezone(timedelta(hours=5))
    assert dt_to_timestamp(datetime(1970, 1, 1, 5, 0, 0, tzinfo=plus5)) == 0.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0,
                                    tzinfo=plus5)) == -18000.0
    minus8 = timezone(timedelta(hours=-8))
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0,
                                    tzinfo=minus8)) == 28800.0
    assert dt_to_timestamp(datetime(2000, 1, 1, tzinfo=timezone.utc)) == (
        946684800.0)


def test_dt_to_timestamp_tzinfo_without_offset_is_naive():
    """TS-EP3"""
    dt = datetime(1970, 1, 2, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 86400.0
    assert dt_to_timestamp(dt) == dt_to_timestamp(datetime(1970, 1, 2))


def test_dt_to_timestamp_epoch_boundaries():
    """TS-BV1"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0)) == 0.0
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59)) == -1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)) == 1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, tzinfo=timezone.utc)) == 0.0
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59,
                                    tzinfo=timezone.utc)) == -1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1,
                                    tzinfo=timezone.utc)) == 1.0


def test_dt_to_timestamp_microseconds():
    """TS-BV2"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1)) == (
        pytest.approx(1e-6, abs=1e-12))
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 500000)) == 1.5
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1,
                                    tzinfo=timezone.utc)) == (
        pytest.approx(1e-6, abs=1e-12))
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59,
                                    999999)) == pytest.approx(-1e-6, abs=1e-12)


# ----------------------------------------------------------------- strpdate

def test_strpdate_date_only_format():
    """SD-EP1"""
    result = strpdate('2016-02-14', '%Y-%m-%d')
    assert result == date(2016, 2, 14)
    assert type(result) is date
    result = strpdate('26/12 (2015)', '%d/%m (%Y)')
    assert result == date(2015, 12, 26)
    assert type(result) is date


def test_strpdate_time_fields_ignored():
    """SD-EP2"""
    assert strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S') == date(
        2015, 12, 31)
    assert strpdate('20160101 00:00:00.001', '%Y%m%d %H:%M:%S.%f') == date(
        2016, 1, 1)
    result = strpdate('20160101 12:30:00', '%Y%m%d %H:%M:%S')
    assert type(result) is date


def test_strpdate_mismatch_raises():
    """SD-EP3"""
    with pytest.raises(ValueError):
        strpdate('2016/02/14', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('not a date', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('2016-02-14 extra', '%Y-%m-%d')


def test_strpdate_leap_day():
    """SD-BV1"""
    assert strpdate('2016-02-29', '%Y-%m-%d') == date(2016, 2, 29)
    with pytest.raises(ValueError):
        strpdate('2015-02-29', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('2016-02-30', '%Y-%m-%d')


def test_strpdate_end_of_day_does_not_round_up():
    """SD-BV2"""
    assert strpdate('20151231 23:59:59.999999',
                    '%Y%m%d %H:%M:%S.%f') == date(2015, 12, 31)
    assert strpdate('20160228 23:59:59.999999',
                    '%Y%m%d %H:%M:%S.%f') == date(2016, 2, 28)

```

## Undetected mutants (43 of 43)

```diff
# boltons.timeutils.x_daterange__mutmut_10: survived
@@ -55,7 +55,7 @@
     if not isinstance(start, date):
         raise TypeError("start expected datetime.date instance")
     if stop and not isinstance(stop, date):
-        raise TypeError("stop expected datetime.date instance or None")
+        raise TypeError("XXstop expected datetime.date instance or NoneXX")
     try:
         y_step, m_step, d_step = step
     except TypeError:

# boltons.timeutils.x_daterange__mutmut_100: survived
@@ -103,7 +103,7 @@
         yield now
         prev, now = now, _advance(now)
         if now == prev:
-            raise ValueError('step does not advance: %r' % (step,))
+            raise ValueError('XXstep does not advance: %rXX' % (step,))
         if stop is not None and abs(stop - now) >= abs(stop - prev):
             # the step has stopped approaching stop (e.g. month/day
             # cancellation partway through a sequence); terminate

# boltons.timeutils.x_daterange__mutmut_101: survived
@@ -103,7 +103,7 @@
         yield now
         prev, now = now, _advance(now)
         if now == prev:
-            raise ValueError('step does not advance: %r' % (step,))
+            raise ValueError('STEP DOES NOT ADVANCE: %R' % (step,))
         if stop is not None and abs(stop - now) >= abs(stop - prev):
             # the step has stopped approaching stop (e.g. month/day
             # cancellation partway through a sequence); terminate

# boltons.timeutils.x_daterange__mutmut_106: survived
@@ -104,7 +104,7 @@
         prev, now = now, _advance(now)
         if now == prev:
             raise ValueError('step does not advance: %r' % (step,))
-        if stop is not None and abs(stop - now) >= abs(stop - prev):
+        if stop is not None and abs(stop - now) > abs(stop - prev):
             # the step has stopped approaching stop (e.g. month/day
             # cancellation partway through a sequence); terminate
             # rather than iterate forever. finished() above yields the

# boltons.timeutils.x_daterange__mutmut_11: survived
@@ -55,7 +55,7 @@
     if not isinstance(start, date):
         raise TypeError("start expected datetime.date instance")
     if stop and not isinstance(stop, date):
-        raise TypeError("stop expected datetime.date instance or None")
+        raise TypeError("stop expected datetime.date instance or none")
     try:
         y_step, m_step, d_step = step
     except TypeError:

# boltons.timeutils.x_daterange__mutmut_12: survived
@@ -55,7 +55,7 @@
     if not isinstance(start, date):
         raise TypeError("start expected datetime.date instance")
     if stop and not isinstance(stop, date):
-        raise TypeError("stop expected datetime.date instance or None")
+        raise TypeError("STOP EXPECTED DATETIME.DATE INSTANCE OR NONE")
     try:
         y_step, m_step, d_step = step
     except TypeError:

# boltons.timeutils.x_daterange__mutmut_23: survived
@@ -67,8 +67,7 @@
     elif isinstance(d_step, timedelta):
         pass
     else:
-        raise ValueError('step expected int, timedelta, or tuple'
-                         ' (year, month, day), not: %r' % step)
+        raise ValueError(None)
     
     m_step += y_step * 12
 

# boltons.timeutils.x_daterange__mutmut_24: survived
@@ -68,7 +68,7 @@
         pass
     else:
         raise ValueError('step expected int, timedelta, or tuple'
-                         ' (year, month, day), not: %r' % step)
+                         ' (year, month, day), not: %r' / step)
     
     m_step += y_step * 12
 

# boltons.timeutils.x_daterange__mutmut_25: survived
@@ -67,7 +67,7 @@
     elif isinstance(d_step, timedelta):
         pass
     else:
-        raise ValueError('step expected int, timedelta, or tuple'
+        raise ValueError('XXstep expected int, timedelta, or tupleXX'
                          ' (year, month, day), not: %r' % step)
     
     m_step += y_step * 12

# boltons.timeutils.x_daterange__mutmut_26: survived
@@ -67,7 +67,7 @@
     elif isinstance(d_step, timedelta):
         pass
     else:
-        raise ValueError('step expected int, timedelta, or tuple'
+        raise ValueError('STEP EXPECTED INT, TIMEDELTA, OR TUPLE'
                          ' (year, month, day), not: %r' % step)
     
     m_step += y_step * 12

# boltons.timeutils.x_daterange__mutmut_27: survived
@@ -68,7 +68,7 @@
         pass
     else:
         raise ValueError('step expected int, timedelta, or tuple'
-                         ' (year, month, day), not: %r' % step)
+                         'XX (year, month, day), not: %rXX' % step)
     
     m_step += y_step * 12
 

# boltons.timeutils.x_daterange__mutmut_28: survived
@@ -68,7 +68,7 @@
         pass
     else:
         raise ValueError('step expected int, timedelta, or tuple'
-                         ' (year, month, day), not: %r' % step)
+                         ' (YEAR, MONTH, DAY), NOT: %R' % step)
     
     m_step += y_step * 12
 

# boltons.timeutils.x_daterange__mutmut_4: survived
@@ -53,7 +53,7 @@
     sequence of dates.*
     """
     if not isinstance(start, date):
-        raise TypeError("start expected datetime.date instance")
+        raise TypeError(None)
     if stop and not isinstance(stop, date):
         raise TypeError("stop expected datetime.date instance or None")
     try:

# boltons.timeutils.x_daterange__mutmut_5: survived
@@ -53,7 +53,7 @@
     sequence of dates.*
     """
     if not isinstance(start, date):
-        raise TypeError("start expected datetime.date instance")
+        raise TypeError("XXstart expected datetime.date instanceXX")
     if stop and not isinstance(stop, date):
         raise TypeError("stop expected datetime.date instance or None")
     try:

# boltons.timeutils.x_daterange__mutmut_6: survived
@@ -53,7 +53,7 @@
     sequence of dates.*
     """
     if not isinstance(start, date):
-        raise TypeError("start expected datetime.date instance")
+        raise TypeError("START EXPECTED DATETIME.DATE INSTANCE")
     if stop and not isinstance(stop, date):
         raise TypeError("stop expected datetime.date instance or None")
     try:

# boltons.timeutils.x_daterange__mutmut_66: survived
@@ -81,7 +81,7 @@
         return cur + d_step
 
     if stop is None:
-        finished = lambda now, stop: False
+        finished = lambda now, stop: None
     elif start <= stop:
         finished = operator.gt if inclusive else operator.ge
     else:

# boltons.timeutils.x_daterange__mutmut_68: survived
@@ -82,7 +82,7 @@
 
     if stop is None:
         finished = lambda now, stop: False
-    elif start <= stop:
+    elif start < stop:
         finished = operator.gt if inclusive else operator.ge
     else:
         finished = operator.lt if inclusive else operator.le

# boltons.timeutils.x_daterange__mutmut_79: survived
@@ -95,7 +95,7 @@
     # range(1, 5, -1).
     probe = _advance(start)
     if probe == start:
-        raise ValueError('step does not advance: %r' % (step,))
+        raise ValueError(None)
     if stop is not None and start != stop and (probe > start) != (stop > start):
         return
 

# boltons.timeutils.x_daterange__mutmut_81: survived
@@ -95,7 +95,7 @@
     # range(1, 5, -1).
     probe = _advance(start)
     if probe == start:
-        raise ValueError('step does not advance: %r' % (step,))
+        raise ValueError('XXstep does not advance: %rXX' % (step,))
     if stop is not None and start != stop and (probe > start) != (stop > start):
         return
 

# boltons.timeutils.x_daterange__mutmut_82: survived
@@ -95,7 +95,7 @@
     # range(1, 5, -1).
     probe = _advance(start)
     if probe == start:
-        raise ValueError('step does not advance: %r' % (step,))
+        raise ValueError('STEP DOES NOT ADVANCE: %R' % (step,))
     if stop is not None and start != stop and (probe > start) != (stop > start):
         return
 

# boltons.timeutils.x_daterange__mutmut_87: survived
@@ -96,7 +96,7 @@
     probe = _advance(start)
     if probe == start:
         raise ValueError('step does not advance: %r' % (step,))
-    if stop is not None and start != stop and (probe > start) != (stop > start):
+    if stop is not None and start != stop and (probe >= start) != (stop > start):
         return
 
     while not finished(now, stop):

# boltons.timeutils.x_daterange__mutmut_89: survived
@@ -96,7 +96,7 @@
     probe = _advance(start)
     if probe == start:
         raise ValueError('step does not advance: %r' % (step,))
-    if stop is not None and start != stop and (probe > start) != (stop > start):
+    if stop is not None and start != stop and (probe > start) != (stop >= start):
         return
 
     while not finished(now, stop):

# boltons.timeutils.x_daterange__mutmut_9: survived
@@ -55,7 +55,7 @@
     if not isinstance(start, date):
         raise TypeError("start expected datetime.date instance")
     if stop and not isinstance(stop, date):
-        raise TypeError("stop expected datetime.date instance or None")
+        raise TypeError(None)
     try:
         y_step, m_step, d_step = step
     except TypeError:

# boltons.timeutils.x_daterange__mutmut_98: survived
@@ -103,7 +103,7 @@
         yield now
         prev, now = now, _advance(now)
         if now == prev:
-            raise ValueError('step does not advance: %r' % (step,))
+            raise ValueError(None)
         if stop is not None and abs(stop - now) >= abs(stop - prev):
             # the step has stopped approaching stop (e.g. month/day
             # cancellation partway through a sequence); terminate

# boltons.timeutils.x_daterange__mutmut_99: survived
@@ -103,7 +103,7 @@
         yield now
         prev, now = now, _advance(now)
         if now == prev:
-            raise ValueError('step does not advance: %r' % (step,))
+            raise ValueError('step does not advance: %r' / (step,))
         if stop is not None and abs(stop - now) >= abs(stop - prev):
             # the step has stopped approaching stop (e.g. month/day
             # cancellation partway through a sequence); terminate

# boltons.timeutils.x_decimal_relative_time__mutmut_1: survived
@@ -1,4 +1,4 @@
-def decimal_relative_time(d, other=None, ndigits=0, cardinalize=True):
+def decimal_relative_time(d, other=None, ndigits=1, cardinalize=True):
     """Get a tuple representing the relative time difference between two
     :class:`~datetime.datetime` objects or one
     :class:`~datetime.datetime` and now.

# boltons.timeutils.x_decimal_relative_time__mutmut_6: survived
@@ -32,7 +32,7 @@
     """
     if other is None:
         if d.tzinfo is None:
-            other = datetime.now(timezone.utc).replace(tzinfo=None)
+            other = datetime.now(None).replace(tzinfo=None)
         else:
             other = datetime.now(d.tzinfo)
     diff = other - d

# boltons.timeutils.x_isoparse__mutmut_13: survived
@@ -42,7 +42,7 @@
         if tz == 'Z':
             tzinfo = timezone.utc
         else:
-            digits = tz[1:].replace(':', '').split('.')[0]
+            digits = tz[1:].replace(':', '').split(None)[0]
             hh, mm = int(digits[0:2]), int(digits[2:4])
             ss = int(digits[4:6] or 0)
             sign = -1 if tz[0] == '-' else 1

# boltons.timeutils.x_isoparse__mutmut_21: survived
@@ -42,7 +42,7 @@
         if tz == 'Z':
             tzinfo = timezone.utc
         else:
-            digits = tz[1:].replace(':', '').split('.')[0]
+            digits = tz[1:].replace(':', '').split('XX.XX')[0]
             hh, mm = int(digits[0:2]), int(digits[2:4])
             ss = int(digits[4:6] or 0)
             sign = -1 if tz[0] == '-' else 1

# boltons.timeutils.x_isoparse__mutmut_34: survived
@@ -44,7 +44,7 @@
         else:
             digits = tz[1:].replace(':', '').split('.')[0]
             hh, mm = int(digits[0:2]), int(digits[2:4])
-            ss = int(digits[4:6] or 0)
+            ss = int(digits[4:7] or 0)
             sign = -1 if tz[0] == '-' else 1
             tzinfo = timezone(sign * timedelta(hours=hh, minutes=mm,
                                                seconds=ss))

# boltons.timeutils.x_isoparse__mutmut_69: survived
@@ -54,5 +54,5 @@
         # fractional-second digits are not microseconds until scaled:
         # '.851' means 851000us, not 851us. Digits past microsecond
         # precision are truncated (e.g. nanosecond timestamps).
-        dt_args[6] = int(parts[6].ljust(6, '0')[:6])
+        dt_args[6] = int(parts[6].ljust(7, '0')[:6])
     return datetime(*dt_args, tzinfo=tzinfo)

# boltons.timeutils.x_parse_timedelta__mutmut_11: survived
@@ -31,8 +31,7 @@
         try:
             unit_key = _PARSE_TD_KW_MAP[unit]
         except KeyError:
-            raise ValueError('invalid time unit %r, expected one of %r'
-                             % (unit, _PARSE_TD_KW_MAP.keys()))
+            raise ValueError(None)
         try:
             value = float(value)
         except ValueError:

# boltons.timeutils.x_parse_timedelta__mutmut_13: survived
@@ -31,7 +31,7 @@
         try:
             unit_key = _PARSE_TD_KW_MAP[unit]
         except KeyError:
-            raise ValueError('invalid time unit %r, expected one of %r'
+            raise ValueError('XXinvalid time unit %r, expected one of %rXX'
                              % (unit, _PARSE_TD_KW_MAP.keys()))
         try:
             value = float(value)

# boltons.timeutils.x_parse_timedelta__mutmut_14: survived
@@ -31,7 +31,7 @@
         try:
             unit_key = _PARSE_TD_KW_MAP[unit]
         except KeyError:
-            raise ValueError('invalid time unit %r, expected one of %r'
+            raise ValueError('INVALID TIME UNIT %R, EXPECTED ONE OF %R'
                              % (unit, _PARSE_TD_KW_MAP.keys()))
         try:
             value = float(value)

# boltons.timeutils.x_parse_timedelta__mutmut_17: survived
@@ -36,8 +36,7 @@
         try:
             value = float(value)
         except ValueError:
-            raise ValueError('invalid time value for unit %r: %r'
-                             % (unit, value))
+            raise ValueError(None)
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():
         raise ValueError('no time value and unit found in %r' % (text,))

# boltons.timeutils.x_parse_timedelta__mutmut_18: survived
@@ -36,8 +36,7 @@
         try:
             value = float(value)
         except ValueError:
-            raise ValueError('invalid time value for unit %r: %r'
-                             % (unit, value))
+            raise ValueError('invalid time value for unit %r: %r' / (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():
         raise ValueError('no time value and unit found in %r' % (text,))

# boltons.timeutils.x_parse_timedelta__mutmut_19: survived
@@ -36,7 +36,7 @@
         try:
             value = float(value)
         except ValueError:
-            raise ValueError('invalid time value for unit %r: %r'
+            raise ValueError('XXinvalid time value for unit %r: %rXX'
                              % (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():

# boltons.timeutils.x_parse_timedelta__mutmut_20: survived
@@ -36,7 +36,7 @@
         try:
             value = float(value)
         except ValueError:
-            raise ValueError('invalid time value for unit %r: %r'
+            raise ValueError('INVALID TIME VALUE FOR UNIT %R: %R'
                              % (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():

# boltons.timeutils.x_parse_timedelta__mutmut_24: survived
@@ -40,5 +40,5 @@
                              % (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():
-        raise ValueError('no time value and unit found in %r' % (text,))
+        raise ValueError(None)
     return timedelta(**td_kwargs)

# boltons.timeutils.x_parse_timedelta__mutmut_26: survived
@@ -40,5 +40,5 @@
                              % (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():
-        raise ValueError('no time value and unit found in %r' % (text,))
+        raise ValueError('XXno time value and unit found in %rXX' % (text,))
     return timedelta(**td_kwargs)

# boltons.timeutils.x_parse_timedelta__mutmut_27: survived
@@ -40,5 +40,5 @@
                              % (unit, value))
         td_kwargs[unit_key] = value
     if not td_kwargs and text.strip():
-        raise ValueError('no time value and unit found in %r' % (text,))
+        raise ValueError('NO TIME VALUE AND UNIT FOUND IN %R' % (text,))
     return timedelta(**td_kwargs)

# boltons.timeutils.x_relative_time__mutmut_1: survived
@@ -1,4 +1,4 @@
-def relative_time(d, other=None, ndigits=0):
+def relative_time(d, other=None, ndigits=1):
     """Get a string representation of the difference between two
     :class:`~datetime.datetime` objects or one
     :class:`~datetime.datetime` and the current time. Handles past and

# boltons.timeutils.x_relative_time__mutmut_10: survived
@@ -23,7 +23,7 @@
     '1 week from now'
 
     """
-    drt, unit = decimal_relative_time(d, other, ndigits, cardinalize=True)
+    drt, unit = decimal_relative_time(d, other, ndigits, )
     phrase = 'ago'
     if drt < 0:
         phrase = 'from now'
```
