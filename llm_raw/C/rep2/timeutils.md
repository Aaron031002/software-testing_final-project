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
