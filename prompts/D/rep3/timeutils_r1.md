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
import itertools
import calendar
from datetime import date, datetime, timedelta, timezone, tzinfo

import pytest

from boltons.timeutils import (
    daterange,
    isoparse,
    parse_timedelta,
    decimal_relative_time,
    relative_time,
    dt_to_timestamp,
    strpdate,
)

BASE = datetime(2020, 1, 1, 12, 0, 0)


# ---------------------------------------------------------------- daterange

def test_daterange_positive_int_step_excludes_stop():
    """DR-EP1"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 4))) == [
        date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 3)]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 8), step=3)) == [
        date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7)]


def test_daterange_negative_int_step_excludes_stop():
    """DR-EP2"""
    assert list(daterange(date(2020, 1, 4), date(2020, 1, 1), step=-1)) == [
        date(2020, 1, 4), date(2020, 1, 3), date(2020, 1, 2)]
    assert list(daterange(date(2020, 1, 9), date(2020, 1, 1), step=-3)) == [
        date(2020, 1, 9), date(2020, 1, 6), date(2020, 1, 3)]


def test_daterange_timedelta_step():
    """DR-EP3"""
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 8),
                         step=timedelta(days=2)))
    assert res == [date(2020, 1, 1), date(2020, 1, 3),
                   date(2020, 1, 5), date(2020, 1, 7)]
    res = list(daterange(date(2020, 1, 8), date(2020, 1, 1),
                         step=timedelta(days=-3)))
    assert res == [date(2020, 1, 8), date(2020, 1, 5), date(2020, 1, 2)]


def test_daterange_tuple_step():
    """DR-EP4"""
    res = list(daterange(date(2017, 5, 1), date(2017, 8, 1),
                         step=(0, 1, 0), inclusive=True))
    assert res == [date(2017, 5, 1), date(2017, 6, 1),
                   date(2017, 7, 1), date(2017, 8, 1)]
    res = list(daterange(date(2020, 1, 1), date(2023, 1, 1), step=(1, 0, 0)))
    assert res == [date(2020, 1, 1), date(2021, 1, 1), date(2022, 1, 1)]
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 20), step=(0, 0, 7)))
    assert res == [date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15)]


def test_daterange_stop_none_is_infinite():
    """DR-EP5"""
    res = list(itertools.islice(daterange(date(2020, 1, 30), None), 4))
    assert res == [date(2020, 1, 30), date(2020, 1, 31),
                   date(2020, 2, 1), date(2020, 2, 2)]
    res = list(itertools.islice(daterange(date(2020, 1, 1), None, step=2), 3))
    assert res == [date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]


def test_daterange_start_not_date_raises_typeerror():
    """DR-EP6"""
    with pytest.raises(TypeError):
        list(daterange('2020-01-01', date(2020, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(None, date(2020, 1, 5)))


def test_daterange_stop_invalid_raises_typeerror():
    """DR-EP7"""
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), '2020-01-05'))
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), 5))


def test_daterange_non_advancing_step_raises_valueerror():
    """DR-EP8"""
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=0))
    # 2020-03-01 + 1 month = 2020-04-01, minus 31 days = 2020-03-01 again
    with pytest.raises(ValueError):
        list(daterange(date(2020, 3, 1), date(2020, 6, 1), step=(0, 1, -31)))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), None, step=0))


def test_daterange_step_away_from_stop_is_empty():
    """DR-EP9"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=-1)) == []
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), step=1)) == []
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=-1,
                          inclusive=True)) == []
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), step=1,
                          inclusive=True)) == []


def test_daterange_stop_equals_start():
    """DR-BV1"""
    d = date(2020, 5, 5)
    assert list(daterange(d, d)) == []
    assert list(daterange(d, d, inclusive=False)) == []
    assert list(daterange(d, d, inclusive=True)) == [d]


def test_daterange_stop_one_day_after_start_exclusive():
    """DR-BV2"""
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 26))) == [
        date(2015, 12, 25)]
    assert list(daterange(date(2020, 2, 28), date(2020, 2, 29))) == [
        date(2020, 2, 28)]


def test_daterange_inclusive_step_lands_on_stop():
    """DR-BV3"""
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=2,
                         inclusive=True))
    assert res == [date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=2))
    assert res == [date(2020, 1, 1), date(2020, 1, 3)]
    res = list(daterange(date(2020, 1, 5), date(2020, 1, 1), step=-2,
                         inclusive=True))
    assert res == [date(2020, 1, 5), date(2020, 1, 3), date(2020, 1, 1)]
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 4), inclusive=True))
    assert res == [date(2020, 1, 1), date(2020, 1, 2),
                   date(2020, 1, 3), date(2020, 1, 4)]


def test_daterange_inclusive_step_misses_stop_by_one_day():
    """DR-BV4"""
    res = list(daterange(date(2020, 1, 1), date(2020, 1, 4), step=2,
                         inclusive=True))
    assert res == [date(2020, 1, 1), date(2020, 1, 3)]
    assert date(2020, 1, 4) not in res
    assert all(d <= date(2020, 1, 4) for d in res)
    res = list(daterange(date(2020, 1, 4), date(2020, 1, 1), step=-2,
                         inclusive=True))
    assert res == [date(2020, 1, 4), date(2020, 1, 2)]


def test_daterange_monthly_from_31st_clamps_to_month_end():
    """DR-BV5"""
    res = list(daterange(date(2021, 1, 31), date(2021, 6, 1), step=(0, 1, 0)))
    assert res[0] == date(2021, 1, 31)
    assert res[1] == date(2021, 2, 28)
    assert len(res) == 5
    assert [d.month for d in res] == [1, 2, 3, 4, 5]
    assert all(d.year == 2021 for d in res)
    for d in res:
        assert d.day <= calendar.monthrange(d.year, d.month)[1]
    # leap year: February clamps to 29
    res = list(daterange(date(2020, 1, 31), date(2020, 4, 1), step=(0, 1, 0)))
    assert res[1] == date(2020, 2, 29)
    assert [d.month for d in res] == [1, 2, 3]


def test_daterange_daily_across_feb_leap_and_common_year():
    """DR-BV6"""
    leap = list(daterange(date(2020, 2, 27), date(2020, 3, 2)))
    assert leap == [date(2020, 2, 27), date(2020, 2, 28),
                    date(2020, 2, 29), date(2020, 3, 1)]
    common = list(daterange(date(2021, 2, 27), date(2021, 3, 2)))
    assert common == [date(2021, 2, 27), date(2021, 2, 28), date(2021, 3, 1)]
    assert date(2021, 2, 28) + timedelta(days=1) == date(2021, 3, 1)


def test_daterange_monthly_across_december():
    """DR-BV7"""
    res = list(daterange(date(2020, 11, 15), date(2021, 3, 1),
                         step=(0, 1, 0)))
    assert res == [date(2020, 11, 15), date(2020, 12, 15),
                   date(2021, 1, 15), date(2021, 2, 15)]
    res = list(daterange(date(2020, 12, 1), date(2021, 2, 1),
                         step=(0, 1, 0), inclusive=True))
    assert res == [date(2020, 12, 1), date(2021, 1, 1), date(2021, 2, 1)]


# ----------------------------------------------------------------- isoparse

def test_isoparse_naive_roundtrip():
    """IP-EP1"""
    dt = datetime(2020, 1, 2, 3, 4, 5, 678901)
    res = isoparse(dt.isoformat())
    assert res == dt
    assert res.tzinfo is None
    res = isoparse('2020-01-02T03:04:05')
    assert res == datetime(2020, 1, 2, 3, 4, 5)
    assert res.tzinfo is None
    assert isoparse('1970-01-01T00:00:00') == datetime(1970, 1, 1)


def test_isoparse_z_suffix_is_utc():
    """IP-EP2"""
    res = isoparse('1970-01-01T00:00:00Z')
    assert res.tzinfo is not None
    assert res.utcoffset() == timedelta(0)
    assert res == datetime(1970, 1, 1, tzinfo=timezone.utc)
    res = isoparse('2020-01-02T03:04:05Z')
    assert res == datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    assert res.utcoffset() == timedelta(0)


def test_isoparse_numeric_offsets():
    """IP-EP3"""
    res = isoparse('2020-01-02T03:04:05+05:30')
    assert res.utcoffset() == timedelta(hours=5, minutes=30)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
    res = isoparse('2020-01-02T03:04:05-0800')
    assert res.utcoffset() == timedelta(hours=-8)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
    res = isoparse('1970-01-01T00:00:00+05:30')
    assert res == datetime(1970, 1, 1, tzinfo=timezone(
        timedelta(seconds=19800)))
    aware = datetime(2020, 6, 1, 8, 9, 10, 11, tzinfo=timezone.utc)
    assert isoparse(aware.isoformat()) == aware


def test_isoparse_invalid_text_raises_valueerror():
    """IP-EP4"""
    with pytest.raises(ValueError):
        isoparse('not a date')
    with pytest.raises(ValueError):
        isoparse('')
    with pytest.raises(ValueError):
        isoparse('abc')


def test_isoparse_fractional_seconds_digit_counts():
    """IP-BV1"""
    assert isoparse('1970-01-01T00:00:00.851') == datetime(
        1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse('1970-01-01T00:00:00.851').microsecond == 851000
    assert isoparse('2020-01-02T03:04:05.123456').microsecond == 123456
    assert isoparse('2020-01-02T03:04:05.5').microsecond == 500000
    assert isoparse('2020-01-02T03:04:05.000001').microsecond == 1
    assert isoparse('2020-01-02T03:04:05.05').microsecond == 50000
    dt = datetime(2020, 1, 2, 3, 4, 5, 123456)
    assert isoparse(dt.isoformat()) == dt


def test_isoparse_fraction_beyond_microseconds_truncated():
    """IP-BV2"""
    assert isoparse('2020-01-02T03:04:05.1234567').microsecond == 123456
    assert isoparse('2020-01-02T03:04:05.123456789').microsecond == 123456
    assert isoparse('2020-01-02T03:04:05.9999999').microsecond == 999999
    assert isoparse('2020-01-02T03:04:05.123456789') == datetime(
        2020, 1, 2, 3, 4, 5, 123456)


def test_isoparse_offset_boundaries():
    """IP-BV3"""
    assert isoparse('2020-01-02T03:04:05+00:00').utcoffset() == timedelta(0)
    assert isoparse('2020-01-02T03:04:05+23:59').utcoffset() == timedelta(
        hours=23, minutes=59)
    assert isoparse('2020-01-02T03:04:05-23:59').utcoffset() == timedelta(
        hours=-23, minutes=-59)
    assert isoparse('2020-01-02T03:04:05-00:30').utcoffset() == timedelta(
        minutes=-30)


def test_isoparse_offset_with_seconds():
    """IP-BV4"""
    res = isoparse('2020-01-02T03:04:05+05:30:15')
    assert res.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
    res = isoparse('2020-01-02T03:04:05-05:30:15')
    assert res.utcoffset() == -timedelta(hours=5, minutes=30, seconds=15)


def test_isoparse_hour_range_boundary():
    """IP-BV5"""
    res = isoparse('2020-01-02T23:59:59')
    assert (res.hour, res.minute, res.second) == (23, 59, 59)
    assert res == datetime(2020, 1, 2, 23, 59, 59)
    with pytest.raises(ValueError):
        isoparse('2020-01-02T24:00:00')


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_short_units():
    """PT-EP1"""
    assert parse_timedelta('2w') == timedelta(weeks=2)
    assert parse_timedelta('3d') == timedelta(days=3)
    assert parse_timedelta('4h') == timedelta(hours=4)
    assert parse_timedelta('5m') == timedelta(minutes=5)
    assert parse_timedelta('6s') == timedelta(seconds=6)
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)
    assert parse_timedelta('1w 1d 1h 1m 1s') == timedelta(
        weeks=1, days=1, hours=1, minutes=1, seconds=1)


def test_parse_timedelta_full_words_and_whitespace():
    """PT-EP2"""
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)
    assert parse_timedelta('1 hour 30 minutes') == timedelta(minutes=90)
    assert parse_timedelta('  2   days  ') == timedelta(days=2)


def test_parse_timedelta_decimals():
    """PT-EP3"""
    assert parse_timedelta('3.5m') == timedelta(seconds=210)
    assert parse_timedelta('.5h') == timedelta(seconds=1800)
    assert parse_timedelta('1.5d') == timedelta(days=1, hours=12)
    assert parse_timedelta('0.5s') == timedelta(milliseconds=500)


def test_parse_timedelta_negative_values():
    """PT-EP4"""
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(
        days=-11, seconds=43400)
    assert parse_timedelta('-2h') == timedelta(hours=-2)
    assert parse_timedelta('-1h 30m') == timedelta(minutes=-30)
    assert parse_timedelta('1h -30m') == timedelta(minutes=30)


def test_parse_timedelta_unknown_unit_raises():
    """PT-EP5"""
    with pytest.raises(ValueError):
        parse_timedelta('5 years')
    with pytest.raises(ValueError):
        parse_timedelta('3x')


def test_parse_timedelta_no_value_or_unit_raises():
    """PT-EP6"""
    with pytest.raises(ValueError):
        parse_timedelta('abc')
    with pytest.raises(ValueError):
        parse_timedelta('5')


def test_parse_timedelta_empty_and_blank_are_zero():
    """PT-BV1"""
    assert parse_timedelta('') == timedelta(0)
    assert parse_timedelta('   ') == timedelta(0)
    assert parse_timedelta(' \t ') == timedelta(0)


def test_parse_timedelta_zero_values():
    """PT-BV2"""
    assert parse_timedelta('0s') == timedelta(0)
    assert parse_timedelta('0.0d') == timedelta(0)
    assert parse_timedelta('0w 0h') == timedelta(0)


def test_parse_timedelta_scientific_notation():
    """PT-BV3"""
    assert parse_timedelta('1e3s') == timedelta(seconds=1000)


# ------------------------------------------------- decimal_relative_time

def test_decimal_relative_time_past_is_positive():
    """DT-EP1"""
    other = datetime(2020, 1, 10)
    assert decimal_relative_time(datetime(2020, 1, 8), other) == (2.0, 'days')
    assert decimal_relative_time(other - timedelta(hours=3), other) == (
        3.0, 'hours')
    assert decimal_relative_time(
        other - timedelta(days=1, seconds=3600), other) == (1.0, 'day')


def test_decimal_relative_time_future_is_negative():
    """DT-EP2"""
    other = datetime(2020, 1, 10)
    assert decimal_relative_time(datetime(2020, 1, 12), other) == (
        -2.0, 'days')
    assert decimal_relative_time(other + timedelta(hours=3), other) == (
        -3.0, 'hours')
    assert decimal_relative_time(other + timedelta(days=1), other) == (
        -1.0, 'day')
    assert decimal_relative_time(other, other - timedelta(days=900),
                                 ndigits=1) == (-2.5, 'years')


def test_decimal_relative_time_cardinalize_flag():
    """DT-EP3"""
    other = datetime(2020, 1, 10)
    d = other - timedelta(days=2)
    assert decimal_relative_time(d, other, cardinalize=False) == (2.0, 'day')
    assert decimal_relative_time(d, other, cardinalize=True) == (2.0, 'days')
    assert decimal_relative_time(d, other) == (2.0, 'days')
    d = other - timedelta(hours=5)
    assert decimal_relative_time(d, other, cardinalize=False) == (5.0, 'hour')
    assert decimal_relative_time(other + timedelta(days=3), other,
                                 cardinalize=False) == (-3.0, 'day')


def test_decimal_relative_time_other_none_uses_utc_now():
    """DT-EP4"""
    val, unit = decimal_relative_time(datetime(2000, 1, 1))
    assert isinstance(val, float)
    assert unit == 'years'
    assert val > 20
    val, unit = decimal_relative_time(
        datetime(2000, 1, 1, tzinfo=timezone.utc))
    assert unit == 'years'
    assert val > 20
    val, unit = decimal_relative_time(
        datetime(2000, 1, 1, tzinfo=timezone(timedelta(hours=8))))
    assert unit == 'years'
    assert val > 20
    val, unit = decimal_relative_time(datetime(3000, 1, 1))
    assert unit == 'years'
    assert val < -100


def test_decimal_relative_time_zero_difference():
    """DT-BV1"""
    res = decimal_relative_time(BASE, BASE)
    assert res == (0.0, 'seconds')
    assert isinstance(res[0], float)
    assert decimal_relative_time(BASE, BASE, cardinalize=False) == (
        0.0, 'second')


def test_decimal_relative_time_exactly_one_unit_is_singular():
    """DT-BV2"""
    assert decimal_relative_time(BASE - timedelta(seconds=1), BASE) == (
        1.0, 'second')
    assert decimal_relative_time(BASE - timedelta(hours=1), BASE) == (
        1.0, 'hour')
    assert decimal_relative_time(BASE - timedelta(days=1), BASE) == (
        1.0, 'day')
    assert decimal_relative_time(BASE + timedelta(seconds=1), BASE) == (
        -1.0, 'second')
    assert decimal_relative_time(BASE + timedelta(days=1), BASE) == (
        -1.0, 'day')


def test_decimal_relative_time_ndigits_rounding():
    """DT-BV3"""
    d = BASE
    other = BASE - timedelta(days=900)
    assert decimal_relative_time(d, other, ndigits=0) == (-2.0, 'years')
    assert decimal_relative_time(d, other, ndigits=1) == (-2.5, 'years')
    assert decimal_relative_time(other, d, ndigits=0) == (2.0, 'years')
    assert decimal_relative_time(other, d, ndigits=1) == (2.5, 'years')
    assert decimal_relative_time(BASE - timedelta(seconds=0.002), BASE,
                                 ndigits=5) == (0.002, 'seconds')


def test_decimal_relative_time_unit_switch_points():
    """DT-BV4"""
    assert decimal_relative_time(BASE - timedelta(seconds=59), BASE) == (
        59.0, 'seconds')
    assert decimal_relative_time(BASE - timedelta(seconds=60), BASE) == (
        1.0, 'minute')
    assert decimal_relative_time(BASE - timedelta(seconds=61), BASE) == (
        1.0, 'minute')
    assert decimal_relative_time(BASE - timedelta(seconds=61), BASE,
                                 ndigits=2) == (1.02, 'minutes')
    assert decimal_relative_time(BASE - timedelta(minutes=59), BASE) == (
        59.0, 'minutes')
    assert decimal_relative_time(BASE - timedelta(minutes=60), BASE) == (
        1.0, 'hour')


# ------------------------------------------------------------ relative_time

def test_relative_time_past_ends_with_ago():
    """RT-EP1"""
    assert relative_time(BASE - timedelta(hours=3), BASE) == '3 hours ago'
    assert relative_time(BASE - timedelta(days=5), BASE) == '5 days ago'
    assert relative_time(BASE - timedelta(days=1, seconds=36000), BASE,
                         ndigits=1) == '1.4 days ago'


def test_relative_time_future_ends_with_from_now_without_sign():
    """RT-EP2"""
    assert relative_time(BASE + timedelta(hours=3), BASE) == (
        '3 hours from now')
    assert relative_time(BASE + timedelta(days=5), BASE) == '5 days from now'
    assert '-' not in relative_time(BASE + timedelta(days=2), BASE)
    assert relative_time(BASE + timedelta(days=1, seconds=36000), BASE,
                         ndigits=1) == '1.4 days from now'


def test_relative_time_zero_difference():
    """RT-BV1"""
    assert relative_time(BASE, BASE) == '0 seconds ago'
    assert relative_time(BASE, BASE, ndigits=1) == '0 seconds ago'


def test_relative_time_singular_and_plural():
    """RT-BV2"""
    assert relative_time(BASE - timedelta(days=1), BASE) == '1 day ago'
    assert relative_time(BASE - timedelta(days=2), BASE) == '2 days ago'
    assert relative_time(BASE - timedelta(hours=1), BASE) == '1 hour ago'
    assert relative_time(BASE - timedelta(hours=2), BASE) == '2 hours ago'
    assert relative_time(BASE + timedelta(days=1), BASE) == '1 day from now'
    assert relative_time(BASE + timedelta(days=2), BASE) == '2 days from now'


def test_relative_time_integer_value_has_no_trailing_zero():
    """RT-BV3"""
    assert relative_time(BASE + timedelta(days=7), BASE, ndigits=1) == (
        '1 week from now')
    assert relative_time(BASE - timedelta(days=14), BASE, ndigits=1) == (
        '2 weeks ago')
    assert relative_time(BASE - timedelta(hours=3), BASE, ndigits=2) == (
        '3 hours ago')


# ---------------------------------------------------------- dt_to_timestamp

class _NoOffsetTZ(tzinfo):
    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_naive_is_utc():
    """TS-EP1"""
    assert dt_to_timestamp(datetime(2020, 1, 1, 10, 0, 0)) == 1577872800.0
    assert dt_to_timestamp(datetime(2020, 1, 1)) == 1577836800.0
    assert isinstance(dt_to_timestamp(datetime(2020, 1, 1)), float)


def test_dt_to_timestamp_aware_non_utc():
    """TS-EP2"""
    plus2 = timezone(timedelta(hours=2))
    assert dt_to_timestamp(datetime(2020, 1, 1, 12, 0, tzinfo=plus2)) == (
        1577872800.0)
    minus5 = timezone(timedelta(hours=-5))
    assert dt_to_timestamp(datetime(2020, 1, 1, 5, 0, tzinfo=minus5)) == (
        1577872800.0)
    assert dt_to_timestamp(
        datetime(2020, 1, 1, 10, 0, tzinfo=timezone.utc)) == 1577872800.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 5, 30, tzinfo=timezone(
        timedelta(hours=5, minutes=30)))) == 0.0


def test_dt_to_timestamp_tzinfo_with_none_offset_is_naive():
    """TS-EP3"""
    dt = datetime(2020, 1, 1, 10, 0, 0, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 1577872800.0
    assert dt_to_timestamp(dt) == dt_to_timestamp(datetime(2020, 1, 1, 10))


def test_dt_to_timestamp_epoch_boundaries():
    """TS-BV1"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0)) == 0.0
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59)) == -1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)) == 1.0
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    assert dt_to_timestamp(epoch) == 0.0
    assert dt_to_timestamp(epoch - timedelta(seconds=1)) == -1.0
    assert dt_to_timestamp(epoch + timedelta(seconds=1)) == 1.0


def test_dt_to_timestamp_keeps_microseconds():
    """TS-BV2"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1)) == pytest.approx(
        1e-06, abs=1e-12)
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1)) > 0.0
    assert dt_to_timestamp(datetime(2020, 1, 1, 10, 0, 0, 500000)) == (
        1577872800.5)
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59, 500000)) == -0.5


# ----------------------------------------------------------------- strpdate

def test_strpdate_date_only_format_returns_date():
    """SD-EP1"""
    res = strpdate('2016-02-14', '%Y-%m-%d')
    assert res == date(2016, 2, 14)
    assert type(res) is date
    assert not isinstance(res, datetime)
    assert strpdate('26/12 (2015)', '%d/%m (%Y)') == date(2015, 12, 26)


def test_strpdate_time_fields_ignored():
    """SD-EP2"""
    res = strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S')
    assert res == date(2015, 12, 31)
    assert type(res) is date
    assert strpdate('20160101 00:00:00.001',
                    '%Y%m%d %H:%M:%S.%f') == date(2016, 1, 1)


def test_strpdate_mismatch_raises_valueerror():
    """SD-EP3"""
    with pytest.raises(ValueError):
        strpdate('2016-02-14', '%d/%m/%Y')
    with pytest.raises(ValueError):
        strpdate('not a date', '%Y-%m-%d')


def test_strpdate_leap_day_validity():
    """SD-BV1"""
    assert strpdate('2016-02-29', '%Y-%m-%d') == date(2016, 2, 29)
    with pytest.raises(ValueError):
        strpdate('2015-02-29', '%Y-%m-%d')


def test_strpdate_end_of_day_does_not_round_up():
    """SD-BV2"""
    res = strpdate('20160101 23:59:59.999999', '%Y%m%d %H:%M:%S.%f')
    assert res == date(2016, 1, 1)
    res = strpdate('20161231 23:59:59.999999', '%Y%m%d %H:%M:%S.%f')
    assert res == date(2016, 12, 31)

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
