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
