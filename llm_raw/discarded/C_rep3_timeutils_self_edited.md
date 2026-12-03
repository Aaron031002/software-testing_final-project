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

BASE = datetime(2020, 6, 15, 12, 0, 0)


# ---------------------------------------------------------------- daterange

def test_daterange_positive_step_excludes_stop():
    """DR-EP1"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), 3)) == [
        date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7)]
    assert list(daterange(date(2015, 12, 25), date(2016, 1, 1))) == [
        date(2015, 12, 25) + timedelta(days=i) for i in range(7)]


def test_daterange_negative_step_excludes_stop():
    """DR-EP2"""
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), -3)) == [
        date(2020, 1, 10), date(2020, 1, 7), date(2020, 1, 4)]
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), -1)) == [
        date(2020, 1, 5), date(2020, 1, 4), date(2020, 1, 3), date(2020, 1, 2)]


def test_daterange_timedelta_step():
    """DR-EP3"""
    out = list(daterange(date(2020, 1, 1), date(2020, 1, 8),
                         timedelta(days=2)))
    assert out == [date(2020, 1, 1), date(2020, 1, 3),
                   date(2020, 1, 5), date(2020, 1, 7)]
    out = list(daterange(date(2020, 1, 8), date(2020, 1, 1),
                         timedelta(days=-3)))
    assert out == [date(2020, 1, 8), date(2020, 1, 5), date(2020, 1, 2)]


def test_daterange_tuple_step():
    """DR-EP4"""
    assert list(daterange(date(2017, 5, 1), date(2017, 8, 1),
                          step=(0, 1, 0))) == [
        date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1)]
    assert list(daterange(date(2020, 1, 1), date(2023, 1, 1),
                          step=(1, 0, 0))) == [
        date(2020, 1, 1), date(2021, 1, 1), date(2022, 1, 1)]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 20),
                          step=(0, 0, 7))) == [
        date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15)]


def test_daterange_stop_none_is_infinite():
    """DR-EP5"""
    out = list(islice(daterange(date(2020, 1, 30), None), 5))
    assert out == [date(2020, 1, 30), date(2020, 1, 31), date(2020, 2, 1),
                   date(2020, 2, 2), date(2020, 2, 3)]
    out = list(islice(daterange(date(2020, 1, 1), None, step=2), 3))
    assert out == [date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]


def test_daterange_start_not_date_raises_typeerror():
    """DR-EP6"""
    with pytest.raises(TypeError):
        list(daterange("2020-01-01", date(2020, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(20200101, date(2020, 1, 5)))


def test_daterange_stop_invalid_raises_typeerror():
    """DR-EP7"""
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), "2020-01-05"))
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), 5))


def test_daterange_non_advancing_step_raises_valueerror():
    """DR-EP8"""
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), 0))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 3, 1), (0, 1, -31)))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), (0, 0, 0)))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), timedelta(0)))


def test_daterange_step_away_from_stop_is_empty():
    """DR-EP9"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), -1)) == []
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), 1)) == []
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), -1,
                          inclusive=True)) == []


def test_daterange_stop_equals_start():
    """DR-BV1"""
    d = date(2020, 3, 3)
    assert list(daterange(d, d)) == []
    assert list(daterange(d, d, inclusive=False)) == []
    assert list(daterange(d, d, inclusive=True)) == [d]


def test_daterange_stop_one_day_after_start_exclusive():
    """DR-BV2"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 2))) == [
        date(2020, 1, 1)]
    assert list(daterange(date(2020, 1, 2), date(2020, 1, 1), -1)) == [
        date(2020, 1, 2)]


def test_daterange_inclusive_step_lands_on_stop():
    """DR-BV3"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), 2,
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5)]
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), -2,
                          inclusive=True)) == [
        date(2020, 1, 5), date(2020, 1, 3), date(2020, 1, 1)]
    assert list(daterange(date(2017, 5, 1), date(2017, 8, 1), step=(0, 1, 0),
                          inclusive=True)) == [
        date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1),
        date(2017, 8, 1)]
    # same range without inclusive leaves stop out
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), 2)) == [
        date(2020, 1, 1), date(2020, 1, 3)]


def test_daterange_inclusive_step_misses_stop_by_one_day():
    """DR-BV4"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 4), 2,
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 3)]
    # stop only one day after start, step jumps over it
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 2), 2,
                          inclusive=True)) == [date(2020, 1, 1)]
    # descending: never goes past stop
    assert list(daterange(date(2020, 1, 4), date(2020, 1, 1), -2,
                          inclusive=True)) == [
        date(2020, 1, 4), date(2020, 1, 2)]


def test_daterange_month_step_from_day_31_clamps():
    """DR-BV5"""
    out = list(daterange(date(2020, 1, 31), date(2020, 6, 1), step=(0, 1, 0)))
    assert out[0] == date(2020, 1, 31)
    assert out[1] == date(2020, 2, 29)
    assert [d.month for d in out] == [1, 2, 3, 4, 5]
    for d in out:
        assert d.year == 2020
        assert 1 <= d.day <= calendar.monthrange(d.year, d.month)[1]


def test_daterange_daily_across_february_leap_and_common_year():
    """DR-BV6"""
    leap = list(daterange(date(2020, 2, 27), date(2020, 3, 2)))
    assert leap == [date(2020, 2, 27), date(2020, 2, 28), date(2020, 2, 29),
                    date(2020, 3, 1)]
    common = list(daterange(date(2021, 2, 27), date(2021, 3, 2)))
    assert common == [date(2021, 2, 27), date(2021, 2, 28), date(2021, 3, 1)]


def test_daterange_month_step_crosses_year_boundary():
    """DR-BV7"""
    out = list(daterange(date(2020, 11, 15), date(2021, 3, 1),
                         step=(0, 1, 0)))
    assert out == [date(2020, 11, 15), date(2020, 12, 15),
                   date(2021, 1, 15), date(2021, 2, 15)]
    back = list(daterange(date(2021, 2, 15), date(2020, 10, 1),
                          step=(0, -1, 0)))
    assert back == [date(2021, 2, 15), date(2021, 1, 15),
                    date(2020, 12, 15), date(2020, 11, 15),
                    date(2020, 10, 15)]


# ----------------------------------------------------------------- isoparse

def test_isoparse_naive_roundtrip():
    """IP-EP1"""
    dt = datetime(2020, 1, 2, 3, 4, 5, 678901)
    res = isoparse(dt.isoformat())
    assert res == dt
    assert res.tzinfo is None
    dt2 = datetime(1970, 1, 1, 0, 0)
    assert isoparse(dt2.isoformat()) == dt2
    assert isoparse('2021-12-31T23:59:58') == datetime(2021, 12, 31, 23, 59, 58)


def test_isoparse_z_suffix_is_utc():
    """IP-EP2"""
    res = isoparse('2020-01-02T03:04:05Z')
    assert res.tzinfo is not None
    assert res.utcoffset() == timedelta(0)
    assert res == datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)


def test_isoparse_numeric_offsets():
    """IP-EP3"""
    plus = isoparse('1970-01-01T00:00:00+05:30')
    assert plus.utcoffset() == timedelta(hours=5, minutes=30)
    assert plus == datetime(1970, 1, 1, tzinfo=timezone(
        timedelta(hours=5, minutes=30)))
    minus = isoparse('1970-01-01T00:00:00-0500')
    assert minus.utcoffset() == timedelta(hours=-5)
    assert minus == datetime(1970, 1, 1, tzinfo=timezone(timedelta(hours=-5)))
    aware = datetime(2020, 5, 6, 7, 8, 9, 123456,
                     tzinfo=timezone(timedelta(hours=-3, minutes=-30)))
    assert isoparse(aware.isoformat()) == aware
    assert isoparse(aware.isoformat()).utcoffset() == timedelta(
        hours=-3, minutes=-30)


def test_isoparse_invalid_raises_valueerror():
    """IP-EP4"""
    with pytest.raises(ValueError):
        isoparse('not a date')
    with pytest.raises(ValueError):
        isoparse('')
    with pytest.raises(ValueError):
        isoparse('abc')


def test_isoparse_fractional_second_digits():
    """IP-BV1"""
    assert isoparse('1970-01-01T00:00:00.851') == datetime(
        1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse('1970-01-01T00:00:00.123456') == datetime(
        1970, 1, 1, 0, 0, 0, 123456)
    assert isoparse('1970-01-01T00:00:00.5') == datetime(
        1970, 1, 1, 0, 0, 0, 500000)
    assert isoparse('1970-01-01T00:00:00.000001') == datetime(
        1970, 1, 1, 0, 0, 0, 1)
    assert isoparse('1970-01-01T00:00:00.05') == datetime(
        1970, 1, 1, 0, 0, 0, 50000)


def test_isoparse_fraction_beyond_microseconds_truncated():
    """IP-BV2"""
    assert isoparse('1970-01-01T00:00:00.1234567') == datetime(
        1970, 1, 1, 0, 0, 0, 123456)
    assert isoparse('1970-01-01T00:00:00.123456789') == datetime(
        1970, 1, 1, 0, 0, 0, 123456)
    assert isoparse('1970-01-01T00:00:00.9999999') == datetime(
        1970, 1, 1, 0, 0, 0, 999999)


def test_isoparse_timezone_offset_extremes():
    """IP-BV3"""
    zero = isoparse('2020-01-01T00:00:00+00:00')
    assert zero.utcoffset() == timedelta(0)
    assert zero == datetime(2020, 1, 1, tzinfo=timezone.utc)
    hi = isoparse('2020-01-01T00:00:00+23:59')
    assert hi.utcoffset() == timedelta(hours=23, minutes=59)
    lo = isoparse('2020-01-01T00:00:00-23:59')
    assert lo.utcoffset() == -timedelta(hours=23, minutes=59)


def test_isoparse_timezone_offset_with_seconds():
    """IP-BV4"""
    res = isoparse('2020-01-01T00:00:00+05:30:15')
    assert res.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    res = isoparse('2020-01-01T00:00:00-05:30:15')
    assert res.utcoffset() == -timedelta(hours=5, minutes=30, seconds=15)


def test_isoparse_hour_boundaries():
    """IP-BV5"""
    assert isoparse('2020-01-01T23:59:59') == datetime(2020, 1, 1, 23, 59, 59)
    with pytest.raises(ValueError):
        isoparse('2020-01-01T24:00:00')


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_abbreviated_units():
    """PT-EP1"""
    assert parse_timedelta('1w') == timedelta(weeks=1)
    assert parse_timedelta('2d') == timedelta(days=2)
    assert parse_timedelta('3h') == timedelta(hours=3)
    assert parse_timedelta('4m') == timedelta(minutes=4)
    assert parse_timedelta('5s') == timedelta(seconds=5)
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)
    assert parse_timedelta('1w2d3h4m5s') == timedelta(
        weeks=1, days=2, hours=3, minutes=4, seconds=5)


def test_parse_timedelta_full_words_and_whitespace():
    """PT-EP2"""
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)
    assert parse_timedelta('  3 hours   4 minutes 5 seconds ') == timedelta(
        hours=3, minutes=4, seconds=5)


def test_parse_timedelta_decimals():
    """PT-EP3"""
    assert parse_timedelta('3.5m') == timedelta(seconds=210)
    assert parse_timedelta('.5h') == timedelta(minutes=30)
    assert parse_timedelta('1.5d') == timedelta(days=1, hours=12)


def test_parse_timedelta_negative_values():
    """PT-EP4"""
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(
        days=-11, seconds=43400)
    assert parse_timedelta('-2h') == timedelta(hours=-2)
    assert parse_timedelta('1h -30m') == timedelta(minutes=30)


def test_parse_timedelta_unknown_unit_raises():
    """PT-EP5"""
    with pytest.raises(ValueError):
        parse_timedelta('5 years')
    with pytest.raises(ValueError):
        parse_timedelta('3x')
    with pytest.raises(ValueError):
        parse_timedelta('1d 5 fortnights')


def test_parse_timedelta_no_value_or_unit_raises():
    """PT-EP6"""
    with pytest.raises(ValueError):
        parse_timedelta('abc')
    with pytest.raises(ValueError):
        parse_timedelta('5')
    with pytest.raises(ValueError):
        parse_timedelta('hello world')


def test_parse_timedelta_empty_and_whitespace_are_zero():
    """PT-BV1"""
    assert parse_timedelta('') == timedelta(0)
    assert parse_timedelta('   ') == timedelta(0)
    assert parse_timedelta(' \t\n') == timedelta(0)


def test_parse_timedelta_zero_values():
    """PT-BV2"""
    assert parse_timedelta('0s') == timedelta(0)
    assert parse_timedelta('0.0d') == timedelta(0)
    assert parse_timedelta('0 weeks 0 days') == timedelta(0)


def test_parse_timedelta_scientific_notation():
    """PT-BV3"""
    assert parse_timedelta('1e3s') == timedelta(seconds=1000)
    assert parse_timedelta('1e3s') != timedelta(seconds=1)


# ---------------------------------------------------- decimal_relative_time

def test_decimal_relative_time_d_before_other_positive():
    """DT-EP1"""
    assert decimal_relative_time(BASE, BASE + timedelta(days=5)) == (
        5.0, 'days')
    assert decimal_relative_time(BASE, BASE + timedelta(hours=5)) == (
        5.0, 'hours')
    assert decimal_relative_time(BASE, BASE + timedelta(minutes=30)) == (
        30.0, 'minutes')


def test_decimal_relative_time_d_after_other_negative():
    """DT-EP2"""
    assert decimal_relative_time(BASE + timedelta(days=5), BASE) == (
        -5.0, 'days')
    assert decimal_relative_time(BASE + timedelta(hours=3), BASE) == (
        -3.0, 'hours')
    assert decimal_relative_time(BASE, BASE - timedelta(days=900),
                                 ndigits=1) == (-2.5, 'years')


def test_decimal_relative_time_cardinalize_false_keeps_singular():
    """DT-EP3"""
    assert decimal_relative_time(BASE, BASE + timedelta(days=5),
                                 cardinalize=False) == (5.0, 'day')
    assert decimal_relative_time(BASE, BASE + timedelta(hours=5),
                                 cardinalize=False) == (5.0, 'hour')
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=30),
                                 cardinalize=False) == (30.0, 'second')
    assert decimal_relative_time(BASE, BASE + timedelta(days=5),
                                 cardinalize=True) == (5.0, 'days')


def test_decimal_relative_time_other_none_naive_and_aware():
    """DT-EP4"""
    past_naive = decimal_relative_time(datetime(2000, 1, 1))
    assert past_naive[0] > 0
    assert past_naive[1] == 'years'
    past_aware = decimal_relative_time(
        datetime(2000, 1, 1, tzinfo=timezone.utc))
    assert past_aware[0] > 0
    assert past_aware[1] == 'years'
    future_naive = decimal_relative_time(datetime(9000, 1, 1))
    assert future_naive[0] < 0
    assert future_naive[1] == 'years'
    future_aware = decimal_relative_time(
        datetime(9000, 1, 1, tzinfo=timezone(timedelta(hours=8))))
    assert future_aware[0] < 0
    assert future_aware[1] == 'years'


def test_decimal_relative_time_zero_difference():
    """DT-BV1"""
    res = decimal_relative_time(BASE, BASE)
    assert res == (0.0, 'seconds')
    assert isinstance(res[0], float)


def test_decimal_relative_time_exactly_one_unit():
    """DT-BV2"""
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=1)) == (
        1.0, 'second')
    assert decimal_relative_time(BASE, BASE + timedelta(hours=1)) == (
        1.0, 'hour')
    assert decimal_relative_time(BASE, BASE + timedelta(days=1)) == (
        1.0, 'day')
    assert decimal_relative_time(BASE + timedelta(days=1), BASE) == (
        -1.0, 'day')
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=2)) == (
        2.0, 'seconds')


def test_decimal_relative_time_ndigits_rounding():
    """DT-BV3"""
    d = BASE - timedelta(days=900)
    assert decimal_relative_time(BASE, d, ndigits=0) == (-2.0, 'years')
    assert decimal_relative_time(BASE, d, ndigits=1) == (-2.5, 'years')
    assert decimal_relative_time(d, BASE, ndigits=0) == (2.0, 'years')
    assert decimal_relative_time(d, BASE, ndigits=1) == (2.5, 'years')
    assert decimal_relative_time(BASE - timedelta(seconds=0.002), BASE,
                                 ndigits=5) == (0.002, 'seconds')


def test_decimal_relative_time_unit_switch_points():
    """DT-BV4"""
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=59)) == (
        59.0, 'seconds')
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=60)) == (
        1.0, 'minute')
    assert decimal_relative_time(BASE, BASE + timedelta(seconds=61)) == (
        1.0, 'minute')
    assert decimal_relative_time(BASE, BASE + timedelta(minutes=59)) == (
        59.0, 'minutes')
    assert decimal_relative_time(BASE, BASE + timedelta(minutes=60)) == (
        1.0, 'hour')


# ----------------------------------------------------------- relative_time

def test_relative_time_past_ends_with_ago():
    """RT-EP1"""
    assert relative_time(BASE, BASE + timedelta(days=3)) == '3 days ago'
    assert relative_time(BASE, BASE + timedelta(hours=5)) == '5 hours ago'
    assert relative_time(BASE - timedelta(days=1, seconds=36000), BASE,
                         ndigits=1) == '1.4 days ago'
    assert relative_time(BASE, BASE + timedelta(days=1, seconds=36000),
                         ndigits=1) == '1.4 days ago'


def test_relative_time_future_ends_with_from_now_without_sign():
    """RT-EP2"""
    res = relative_time(BASE + timedelta(days=3), BASE)
    assert res == '3 days from now'
    assert '-' not in res
    assert relative_time(BASE + timedelta(minutes=10), BASE) == (
        '10 minutes from now')


def test_relative_time_zero_difference():
    """RT-BV1"""
    assert relative_time(BASE, BASE) == '0 seconds ago'
    assert relative_time(BASE, BASE, ndigits=1) == '0 seconds ago'


def test_relative_time_singular_and_plural():
    """RT-BV2"""
    assert relative_time(BASE, BASE + timedelta(days=1)) == '1 day ago'
    assert relative_time(BASE, BASE + timedelta(days=2)) == '2 days ago'
    assert relative_time(BASE, BASE + timedelta(hours=1)) == '1 hour ago'
    assert relative_time(BASE, BASE + timedelta(hours=2)) == '2 hours ago'
    assert relative_time(BASE, BASE + timedelta(minutes=1)) == '1 minute ago'
    assert relative_time(BASE, BASE + timedelta(minutes=2)) == '2 minutes ago'
    assert relative_time(BASE + timedelta(days=1), BASE) == '1 day from now'
    assert relative_time(BASE + timedelta(days=2), BASE) == '2 days from now'


def test_relative_time_integer_value_has_no_decimal_point():
    """RT-BV3"""
    assert relative_time(BASE + timedelta(days=7), BASE,
                         ndigits=1) == '1 week from now'
    assert relative_time(BASE, BASE + timedelta(days=2),
                         ndigits=1) == '2 days ago'
    assert relative_time(BASE, BASE + timedelta(days=1, seconds=36000),
                         ndigits=1) == '1.4 days ago'


# ---------------------------------------------------------- dt_to_timestamp

class _NoOffsetTZ(tzinfo):
    """tzinfo whose utcoffset() is None, so datetimes using it are naive."""

    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_naive_is_utc():
    """TS-EP1"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 10)) == 10.0
    assert dt_to_timestamp(datetime(2020, 1, 1)) == 1577836800.0
    assert dt_to_timestamp(datetime(2020, 1, 1, 10)) == 1577872800.0
    assert isinstance(dt_to_timestamp(datetime(2020, 1, 1)), float)


def test_dt_to_timestamp_aware_non_utc_converted():
    """TS-EP2"""
    tz = timezone(timedelta(hours=2))
    assert dt_to_timestamp(datetime(2020, 1, 1, 12, tzinfo=tz)) == 1577872800.0
    tz2 = timezone(timedelta(hours=5, minutes=30))
    assert dt_to_timestamp(datetime(1970, 1, 1, 5, 30, tzinfo=tz2)) == 0.0
    tz3 = timezone(timedelta(hours=-8))
    assert dt_to_timestamp(datetime(2020, 1, 1, 2, tzinfo=tz3)) == 1577872800.0
    assert dt_to_timestamp(datetime(2020, 1, 1, 10, tzinfo=timezone.utc)) == (
        1577872800.0)


def test_dt_to_timestamp_tzinfo_without_offset_treated_naive():
    """TS-EP3"""
    dt = datetime(1970, 1, 1, 0, 0, 10, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 10.0
    dt2 = datetime(2020, 1, 1, 10, tzinfo=_NoOffsetTZ())
    assert dt_to_timestamp(dt2) == 1577872800.0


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


def test_dt_to_timestamp_keeps_microseconds():
    """TS-BV2"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1)) == pytest.approx(
        1e-6, abs=1e-9)
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 500000)) == 1.5
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1,
                                    tzinfo=timezone.utc)) == pytest.approx(
        1e-6, abs=1e-9)
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59,
                                    999999)) == pytest.approx(-1e-6, abs=1e-9)


# ----------------------------------------------------------------- strpdate

def test_strpdate_date_only_format_returns_date():
    """SD-EP1"""
    res = strpdate('2016-02-14', '%Y-%m-%d')
    assert res == date(2016, 2, 14)
    assert type(res) is date
    assert not isinstance(res, datetime)
    assert strpdate('26/12 (2015)', '%d/%m (%Y)') == date(2015, 12, 26)


def test_strpdate_time_fields_are_ignored():
    """SD-EP2"""
    res = strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S')
    assert res == date(2015, 12, 31)
    assert type(res) is date
    assert strpdate('20160101 00:00:00.001', '%Y%m%d %H:%M:%S.%f') == date(
        2016, 1, 1)


def test_strpdate_mismatch_raises_valueerror():
    """SD-EP3"""
    with pytest.raises(ValueError):
        strpdate('not a date', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('2016/02/14', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('2016-13-01', '%Y-%m-%d')


def test_strpdate_leap_day_validity():
    """SD-BV1"""
    assert strpdate('2016-02-29', '%Y-%m-%d') == date(2016, 2, 29)
    with pytest.raises(ValueError):
        strpdate('2015-02-29', '%Y-%m-%d')


def test_strpdate_end_of_day_does_not_roll_over():
    """SD-BV2"""
    assert strpdate('2016-02-28 23:59:59.999999',
                    '%Y-%m-%d %H:%M:%S.%f') == date(2016, 2, 28)
    assert strpdate('20151231 23:59:59.999999',
                    '%Y%m%d %H:%M:%S.%f') == date(2015, 12, 31)
```
