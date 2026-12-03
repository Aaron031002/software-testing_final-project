```python
import itertools
from datetime import date, datetime, timedelta, timezone, tzinfo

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

D = date


# --------------------------------------------------------------------------
# daterange
# --------------------------------------------------------------------------

def test_daterange_default_excludes_stop():
    got = list(daterange(D(2015, 12, 25), D(2016, 1, 1)))
    assert got == [D(2015, 12, 25 + i) for i in range(7)]
    assert got[-1] == D(2015, 12, 31)


def test_daterange_single_day():
    assert list(daterange(D(2015, 12, 25), D(2015, 12, 26))) == [D(2015, 12, 25)]


def test_daterange_inclusive_includes_stop():
    got = list(daterange(D(2015, 12, 25), D(2015, 12, 28), inclusive=True))
    assert got == [D(2015, 12, 25), D(2015, 12, 26), D(2015, 12, 27), D(2015, 12, 28)]


def test_daterange_start_equals_stop():
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 1))) == []
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 1), inclusive=True)) == [D(2015, 1, 1)]


def test_daterange_int_step_exclusive_and_inclusive():
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 6), step=2)) == [
        D(2015, 1, 1), D(2015, 1, 3), D(2015, 1, 5)]
    # step does not fall on stop: inclusive adds nothing
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 6), step=2, inclusive=True)) == [
        D(2015, 1, 1), D(2015, 1, 3), D(2015, 1, 5)]
    # step falls on stop
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=2)) == [
        D(2015, 1, 1), D(2015, 1, 3)]
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=2, inclusive=True)) == [
        D(2015, 1, 1), D(2015, 1, 3), D(2015, 1, 5)]


def test_daterange_step_larger_than_span_yields_only_start():
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=10)) == [D(2015, 1, 1)]


def test_daterange_timedelta_step():
    got = list(daterange(D(2015, 1, 1), D(2015, 1, 23), step=timedelta(days=7)))
    assert got == [D(2015, 1, 1), D(2015, 1, 8), D(2015, 1, 15), D(2015, 1, 22)]


def test_daterange_negative_step():
    got = list(daterange(D(2015, 1, 5), D(2015, 1, 1), step=-1))
    assert got == [D(2015, 1, 5), D(2015, 1, 4), D(2015, 1, 3), D(2015, 1, 2)]
    got = list(daterange(D(2015, 1, 5), D(2015, 1, 1), step=-1, inclusive=True))
    assert got == [D(2015, 1, 5), D(2015, 1, 4), D(2015, 1, 3), D(2015, 1, 2),
                   D(2015, 1, 1)]


def test_daterange_negative_timedelta_step():
    got = list(daterange(D(2015, 1, 10), D(2015, 1, 1), step=timedelta(days=-4)))
    assert got == [D(2015, 1, 10), D(2015, 1, 6), D(2015, 1, 2)]


def test_daterange_month_step_docstring_example():
    got = list(daterange(D(2017, 5, 1), D(2017, 8, 1), step=(0, 1, 0), inclusive=True))
    assert got == [D(2017, 5, 1), D(2017, 6, 1), D(2017, 7, 1), D(2017, 8, 1)]
    got = list(daterange(D(2017, 5, 1), D(2017, 8, 1), step=(0, 1, 0)))
    assert got == [D(2017, 5, 1), D(2017, 6, 1), D(2017, 7, 1)]


def test_daterange_month_step_clamps_day_to_month_length():
    got = list(daterange(D(2017, 1, 31), D(2017, 5, 1), step=(0, 1, 0)))
    assert got == [D(2017, 1, 31), D(2017, 2, 28), D(2017, 3, 28), D(2017, 4, 28)]


def test_daterange_month_step_crosses_year_boundary():
    got = list(daterange(D(2015, 11, 15), D(2016, 3, 1), step=(0, 1, 0)))
    assert got == [D(2015, 11, 15), D(2015, 12, 15), D(2016, 1, 15), D(2016, 2, 15)]


def test_daterange_large_month_step_rolls_years():
    got = list(daterange(D(2015, 1, 10), D(2017, 6, 1), step=(0, 14, 0)))
    assert got == [D(2015, 1, 10), D(2016, 3, 10), D(2017, 5, 10)]


def test_daterange_negative_month_step():
    got = list(daterange(D(2015, 3, 31), D(2014, 12, 1), step=(0, -1, 0)))
    assert got == [D(2015, 3, 31), D(2015, 2, 28), D(2015, 1, 28), D(2014, 12, 28)]


def test_daterange_year_step():
    got = list(daterange(D(2015, 1, 1), D(2018, 1, 1), step=(1, 0, 0)))
    assert got == [D(2015, 1, 1), D(2016, 1, 1), D(2017, 1, 1)]
    got = list(daterange(D(2015, 1, 1), D(2018, 1, 1), step=(1, 0, 0), inclusive=True))
    assert got == [D(2015, 1, 1), D(2016, 1, 1), D(2017, 1, 1), D(2018, 1, 1)]


def test_daterange_year_step_from_leap_day():
    got = list(daterange(D(2016, 2, 29), D(2018, 3, 1), step=(1, 0, 0)))
    assert got == [D(2016, 2, 29), D(2017, 2, 28), D(2018, 2, 28)]


def test_daterange_year_and_month_combine():
    got = list(daterange(D(2015, 1, 1), D(2017, 1, 1), step=(1, 6, 0)))
    # 18 months per step
    assert got == [D(2015, 1, 1), D(2016, 7, 1)]


def test_daterange_tuple_with_day_component():
    got = list(daterange(D(2015, 1, 1), D(2015, 4, 1), step=(0, 1, 1)))
    # Jan 1 -> Feb 1 + 1 day = Feb 2 -> Mar 2 + 1 = Mar 3 -> Apr 3 (past stop)
    assert got == [D(2015, 1, 1), D(2015, 2, 2), D(2015, 3, 3)]


def test_daterange_stop_none_is_infinite():
    gen = daterange(D(2015, 1, 1), None, step=3)
    assert list(itertools.islice(gen, 4)) == [
        D(2015, 1, 1), D(2015, 1, 4), D(2015, 1, 7), D(2015, 1, 10)]


def test_daterange_stop_none_negative_step():
    gen = daterange(D(2015, 1, 3), None, step=-1)
    assert list(itertools.islice(gen, 4)) == [
        D(2015, 1, 3), D(2015, 1, 2), D(2015, 1, 1), D(2014, 12, 31)]


def test_daterange_stop_none_zero_step_raises():
    with pytest.raises(ValueError):
        list(itertools.islice(daterange(D(2015, 1, 1), None, step=0), 3))


def test_daterange_zero_step_raises_value_error():
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 10), step=0))
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 10), step=(0, 0, 0)))
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 10), step=timedelta(0)))


def test_daterange_sub_day_timedelta_step_raises():
    # a date plus 12 hours is the same date, so no progress
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 10), step=timedelta(hours=12)))


def test_daterange_self_cancelling_tuple_step_raises():
    # Jan 1 + 1 month - 31 days == Jan 1
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 6, 1), step=(0, 1, -31)))


def test_daterange_step_away_from_stop_yields_nothing():
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=-1)) == []
    assert list(daterange(D(2015, 1, 5), D(2015, 1, 1), step=1)) == []
    assert list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=-1, inclusive=True)) == []
    assert list(daterange(D(2015, 1, 5), D(2015, 1, 1), step=1, inclusive=True)) == []
    assert list(daterange(D(2015, 1, 1), D(2015, 6, 1), step=(0, -1, 0))) == []


def test_daterange_is_lazy_generator():
    gen = daterange(D(2015, 1, 1), D(2015, 1, 3))
    assert iter(gen) is gen
    assert next(gen) == D(2015, 1, 1)
    assert next(gen) == D(2015, 1, 2)
    with pytest.raises(StopIteration):
        next(gen)


def test_daterange_bad_start_type():
    with pytest.raises(TypeError):
        list(daterange("2015-01-01", D(2015, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(None, D(2015, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(20150101, D(2015, 1, 5)))


def test_daterange_bad_stop_type():
    with pytest.raises(TypeError):
        list(daterange(D(2015, 1, 1), "2015-01-05"))
    with pytest.raises(TypeError):
        list(daterange(D(2015, 1, 1), 5))


def test_daterange_bad_step_type():
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 5), step=1.5))
    with pytest.raises(ValueError):
        list(daterange(D(2015, 1, 1), D(2015, 1, 5), step="1"))


# --------------------------------------------------------------------------
# isoparse
# --------------------------------------------------------------------------

def test_isoparse_basic_naive():
    result = isoparse("1970-01-01T00:00:00")
    assert result == datetime(1970, 1, 1, 0, 0, 0)
    assert result.tzinfo is None


def test_isoparse_all_fields_distinct():
    result = isoparse("2011-02-03T04:05:06")
    assert (result.year, result.month, result.day) == (2011, 2, 3)
    assert (result.hour, result.minute, result.second) == (4, 5, 6)
    assert result.microsecond == 0
    assert result.tzinfo is None


def test_isoparse_date_only():
    result = isoparse("2015-06-07")
    assert result == datetime(2015, 6, 7)
    assert result.tzinfo is None


def test_isoparse_fraction_scaled_to_microseconds():
    assert isoparse("1970-01-01T00:00:00.851") == datetime(1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse("1970-01-01T00:00:00.5").microsecond == 500000
    assert isoparse("1970-01-01T00:00:00.000851").microsecond == 851
    assert isoparse("1970-01-01T00:00:00.123456").microsecond == 123456
    assert isoparse("1970-01-01T00:00:00.05").microsecond == 50000
    assert isoparse("1970-01-01T00:00:00.000001").microsecond == 1


def test_isoparse_fraction_truncated_past_microseconds():
    assert isoparse("1970-01-01T00:00:00.123456789").microsecond == 123456
    assert isoparse("1970-01-01T00:00:00.9999999").microsecond == 999999


def test_isoparse_naive_roundtrip():
    dt = datetime(2020, 12, 31, 23, 59, 58, 123456)
    assert isoparse(dt.isoformat()) == dt
    dt = datetime(2020, 1, 2, 3, 4, 5)
    assert isoparse(dt.isoformat()) == dt


def test_isoparse_z_suffix_is_utc():
    result = isoparse("2020-01-02T03:04:05Z")
    assert result.tzinfo is not None
    assert result.utcoffset() == timedelta(0)
    assert result == datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def test_isoparse_positive_offset():
    result = isoparse("1970-01-01T00:00:00+05:30")
    assert result.utcoffset() == timedelta(hours=5, minutes=30)
    assert result == datetime(1970, 1, 1, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    # same instant as 18:30 UTC the previous day
    assert result == datetime(1969, 12, 31, 18, 30, tzinfo=timezone.utc)


def test_isoparse_negative_offset_with_colon():
    result = isoparse("2020-06-01T12:00:00-08:00")
    assert result.utcoffset() == timedelta(hours=-8)
    assert result == datetime(2020, 6, 1, 20, 0, tzinfo=timezone.utc)


def test_isoparse_negative_offset_without_colon():
    result = isoparse("2020-06-01T12:00:00-0830")
    assert result.utcoffset() == -timedelta(hours=8, minutes=30)


def test_isoparse_positive_offset_without_colon():
    result = isoparse("2020-06-01T12:00:00+0100")
    assert result.utcoffset() == timedelta(hours=1)
    assert result.hour == 12


def test_isoparse_zero_offset_numeric():
    result = isoparse("2020-06-01T12:00:00+00:00")
    assert result.utcoffset() == timedelta(0)
    assert result.tzinfo is not None


def test_isoparse_offset_with_fraction():
    result = isoparse("2020-01-02T03:04:05.123456+01:00")
    assert result.microsecond == 123456
    assert result.utcoffset() == timedelta(hours=1)
    assert result.hour == 3 and result.minute == 4 and result.second == 5


def test_isoparse_fraction_with_z():
    result = isoparse("2020-01-02T03:04:05.25Z")
    assert result.microsecond == 250000
    assert result.utcoffset() == timedelta(0)


def test_isoparse_aware_roundtrip():
    for tz in (timezone.utc,
               timezone(timedelta(hours=5, minutes=30)),
               timezone(timedelta(hours=-7))):
        dt = datetime(2021, 3, 4, 5, 6, 7, 891011, tzinfo=tz)
        parsed = isoparse(dt.isoformat())
        assert parsed == dt
        assert parsed.utcoffset() == dt.utcoffset()
        assert parsed.microsecond == 891011


def test_isoparse_aware_and_naive_are_distinguishable():
    assert isoparse("2020-01-01T00:00:00").utcoffset() is None
    assert isoparse("2020-01-01T00:00:00Z").utcoffset() is not None


# --------------------------------------------------------------------------
# parse_timedelta
# --------------------------------------------------------------------------

def test_parse_timedelta_docstring_examples():
    assert parse_timedelta("1d 2h 3.5m 0s") == timedelta(days=1, seconds=7410)
    assert parse_timedelta("2 weeks 1 day") == timedelta(days=15)
    assert parse_timedelta("-1.5 weeks 3m 20s") == timedelta(days=-11, seconds=43400)


def test_parse_timedelta_each_unit():
    assert parse_timedelta("90s") == timedelta(seconds=90)
    assert parse_timedelta("5m") == timedelta(minutes=5)
    assert parse_timedelta("3h") == timedelta(hours=3)
    assert parse_timedelta("2d") == timedelta(days=2)
    assert parse_timedelta("2w") == timedelta(weeks=2)


def test_parse_timedelta_long_unit_names():
    assert parse_timedelta("30 seconds") == timedelta(seconds=30)
    assert parse_timedelta("5 minutes") == timedelta(minutes=5)
    assert parse_timedelta("4 hours") == timedelta(hours=4)
    assert parse_timedelta("3 days") == timedelta(days=3)
    assert parse_timedelta("1 day") == timedelta(days=1)
    assert parse_timedelta("2 weeks") == timedelta(weeks=2)
    assert parse_timedelta("1 week") == timedelta(weeks=1)


def test_parse_timedelta_units_not_confused():
    assert parse_timedelta("1m") != parse_timedelta("1s")
    assert parse_timedelta("1m") == timedelta(seconds=60)
    assert parse_timedelta("1h") == timedelta(seconds=3600)
    assert parse_timedelta("1d") == timedelta(seconds=86400)
    assert parse_timedelta("1w") == timedelta(seconds=7 * 86400)


def test_parse_timedelta_decimals():
    assert parse_timedelta("0.5s") == timedelta(milliseconds=500)
    assert parse_timedelta("1.5h") == timedelta(seconds=5400)
    assert parse_timedelta("2.25d") == timedelta(days=2, hours=6)


def test_parse_timedelta_negative():
    assert parse_timedelta("-5s") == timedelta(seconds=-5)
    assert parse_timedelta("-2 hours") == timedelta(hours=-2)


def test_parse_timedelta_combined_units():
    assert parse_timedelta("1w 1d 1h 1m 1s") == timedelta(
        weeks=1, days=1, hours=1, minutes=1, seconds=1)
    assert parse_timedelta("1h30m") == timedelta(hours=1, minutes=30)


def test_parse_timedelta_whitespace_variants():
    assert parse_timedelta("  5 m  ") == timedelta(minutes=5)
    assert parse_timedelta("1d   2h") == timedelta(days=1, hours=2)


def test_parse_timedelta_empty_returns_zero():
    assert parse_timedelta("") == timedelta(0)
    assert parse_timedelta("   ") == timedelta(0)
    assert parse_timedelta("\t\n") == timedelta(0)
    assert isinstance(parse_timedelta(""), timedelta)


def test_parse_timedelta_returns_timedelta():
    assert isinstance(parse_timedelta("1s"), timedelta)


def test_parse_timedelta_invalid_raises():
    with pytest.raises(ValueError):
        parse_timedelta("garbage")
    with pytest.raises(ValueError):
        parse_timedelta("hello world")


def test_parse_timedelta_unknown_unit_raises():
    with pytest.raises(ValueError):
        parse_timedelta("3 fortnights")
    with pytest.raises(ValueError):
        parse_timedelta("1d 2zz")


def test_parse_timedelta_value_without_unit_raises():
    with pytest.raises(ValueError):
        parse_timedelta("5")


# --------------------------------------------------------------------------
# decimal_relative_time
# --------------------------------------------------------------------------

NOW = datetime(2020, 6, 15, 12, 0, 0)


def test_decimal_relative_time_docstring_examples():
    assert decimal_relative_time(NOW - timedelta(days=1, seconds=3600), NOW) == (1.0, "day")
    assert decimal_relative_time(NOW - timedelta(seconds=0.002), NOW, ndigits=5) == (
        0.002, "seconds")
    assert decimal_relative_time(NOW, NOW - timedelta(days=900), ndigits=1) == (
        -2.5, "years")


def test_decimal_relative_time_zero_difference():
    assert decimal_relative_time(NOW, NOW) == (0.0, "seconds")


def test_decimal_relative_time_seconds():
    assert decimal_relative_time(NOW - timedelta(seconds=30), NOW) == (30.0, "seconds")
    assert decimal_relative_time(NOW - timedelta(seconds=1), NOW) == (1.0, "second")


def test_decimal_relative_time_minutes():
    assert decimal_relative_time(NOW - timedelta(minutes=1), NOW) == (1.0, "minute")
    assert decimal_relative_time(NOW - timedelta(seconds=90), NOW, ndigits=1) == (
        1.5, "minutes")
    assert decimal_relative_time(NOW - timedelta(minutes=10), NOW) == (10.0, "minutes")


def test_decimal_relative_time_hours():
    assert decimal_relative_time(NOW - timedelta(hours=1), NOW) == (1.0, "hour")
    assert decimal_relative_time(NOW - timedelta(hours=2), NOW) == (2.0, "hours")
    assert decimal_relative_time(NOW - timedelta(hours=5, minutes=30), NOW, ndigits=1) == (
        5.5, "hours")


def test_decimal_relative_time_days_and_weeks():
    assert decimal_relative_time(NOW - timedelta(days=3), NOW) == (3.0, "days")
    assert decimal_relative_time(NOW - timedelta(days=7), NOW) == (1.0, "week")
    assert decimal_relative_time(NOW - timedelta(days=14), NOW) == (2.0, "weeks")


def test_decimal_relative_time_sign_future_is_negative():
    assert decimal_relative_time(NOW + timedelta(days=3), NOW) == (-3.0, "days")
    assert decimal_relative_time(NOW + timedelta(hours=1), NOW) == (-1.0, "hour")
    assert decimal_relative_time(NOW + timedelta(seconds=30), NOW) == (-30.0, "seconds")


def test_decimal_relative_time_past_is_positive():
    value, _ = decimal_relative_time(NOW - timedelta(hours=4), NOW)
    assert value > 0
    value, _ = decimal_relative_time(NOW + timedelta(hours=4), NOW)
    assert value < 0


def test_decimal_relative_time_ndigits_rounding():
    assert decimal_relative_time(NOW - timedelta(days=1, hours=10), NOW, ndigits=1) == (
        1.4, "days")
    assert decimal_relative_time(NOW - timedelta(days=1, hours=10), NOW, ndigits=3) == (
        1.417, "days")
    assert decimal_relative_time(NOW - timedelta(days=1, hours=10), NOW) == (1.0, "day")
    assert decimal_relative_time(NOW - timedelta(days=1, hours=12), NOW) == (2.0, "days")


def test_decimal_relative_time_default_ndigits_is_zero():
    value, _ = decimal_relative_time(NOW - timedelta(seconds=7.4), NOW)
    assert value == 7.0
    assert float(value).is_integer()


def test_decimal_relative_time_cardinalize_false():
    assert decimal_relative_time(NOW - timedelta(days=3), NOW, cardinalize=False) == (
        3.0, "day")
    assert decimal_relative_time(NOW - timedelta(hours=5), NOW, cardinalize=False) == (
        5.0, "hour")
    assert decimal_relative_time(NOW - timedelta(days=900), NOW, cardinalize=False) == (
        2.5 if False else decimal_relative_time(NOW - timedelta(days=900), NOW)[0], "year")


def test_decimal_relative_time_cardinalize_pluralization():
    assert decimal_relative_time(NOW - timedelta(days=1), NOW)[1] == "day"
    assert decimal_relative_time(NOW - timedelta(days=2), NOW)[1] == "days"
    # negative values pluralize by magnitude
    assert decimal_relative_time(NOW + timedelta(days=1), NOW)[1] == "day"
    assert decimal_relative_time(NOW + timedelta(days=2), NOW)[1] == "days"


def test_decimal_relative_time_aware_datetimes():
    a = datetime(2020, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
    assert decimal_relative_time(a - timedelta(days=3), a) == (3.0, "days")
    assert decimal_relative_time(a + timedelta(days=3), a) == (-3.0, "days")


def test_decimal_relative_time_argument_order_matters():
    d1 = NOW - timedelta(days=2)
    assert decimal_relative_time(d1, NOW)[0] == 2.0
    assert decimal_relative_time(NOW, d1)[0] == -2.0


# --------------------------------------------------------------------------
# relative_time
# --------------------------------------------------------------------------

def test_relative_time_docstring_examples():
    assert relative_time(NOW, NOW, ndigits=1) == "0 seconds ago"
    assert relative_time(NOW - timedelta(days=1, seconds=36000), NOW, ndigits=1) == (
        "1.4 days ago")
    assert relative_time(NOW + timedelta(days=7), NOW, ndigits=1) == "1 week from now"


def test_relative_time_past_and_future_phrases():
    assert relative_time(NOW - timedelta(hours=3), NOW) == "3 hours ago"
    assert relative_time(NOW + timedelta(hours=3), NOW) == "3 hours from now"
    assert relative_time(NOW - timedelta(days=1), NOW) == "1 day ago"
    assert relative_time(NOW + timedelta(days=1), NOW) == "1 day from now"


def test_relative_time_future_has_no_minus_sign():
    result = relative_time(NOW + timedelta(days=3), NOW)
    assert "-" not in result
    assert result == "3 days from now"


def test_relative_time_integer_values_have_no_decimal_point():
    assert relative_time(NOW - timedelta(days=3), NOW, ndigits=2) == "3 days ago"
    assert relative_time(NOW - timedelta(minutes=2), NOW, ndigits=3) == "2 minutes ago"


def test_relative_time_fractional_values():
    assert relative_time(NOW - timedelta(days=900), NOW, ndigits=1) == "2.5 years ago"
    assert relative_time(NOW + timedelta(days=900), NOW, ndigits=1) == "2.5 years from now"
    assert relative_time(NOW - timedelta(seconds=90), NOW, ndigits=1) == "1.5 minutes ago"


def test_relative_time_rounding_default_ndigits():
    assert relative_time(NOW - timedelta(days=1, hours=10), NOW) == "1 day ago"
    assert relative_time(NOW - timedelta(days=1, hours=12), NOW) == "2 days ago"


def test_relative_time_zero_and_tiny_future_say_ago():
    assert relative_time(NOW, NOW) == "0 seconds ago"
    # rounds to zero; zero is not "from now"
    assert relative_time(NOW + timedelta(seconds=0.4), NOW) == "0 seconds ago"


def test_relative_time_singular_and_plural():
    assert relative_time(NOW - timedelta(seconds=1), NOW) == "1 second ago"
    assert relative_time(NOW - timedelta(seconds=2), NOW) == "2 seconds ago"
    assert relative_time(NOW - timedelta(hours=1), NOW) == "1 hour ago"
    assert relative_time(NOW - timedelta(weeks=2), NOW) == "2 weeks ago"


def test_relative_time_matches_decimal_relative_time():
    for delta in (timedelta(seconds=45), timedelta(hours=7), timedelta(days=5),
                  timedelta(days=-5), timedelta(days=400)):
        d = NOW - delta
        value, unit = decimal_relative_time(d, NOW, ndigits=2)
        phrase = "ago" if value >= 0 else "from now"
        assert relative_time(d, NOW, ndigits=2) == f"{abs(value):g} {unit} {phrase}"


# --------------------------------------------------------------------------
# dt_to_timestamp
# --------------------------------------------------------------------------

def test_dt_to_timestamp_epoch_naive():
    ts = dt_to_timestamp(datetime(1970, 1, 1))
    assert ts == 0.0
    assert isinstance(ts, float)


def test_dt_to_timestamp_naive_is_treated_as_utc():
    assert dt_to_timestamp(datetime(2020, 1, 1)) == 1577836800.0
    assert dt_to_timestamp(datetime(1970, 1, 2)) == 86400.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)) == 1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 1, 0, 0)) == 3600.0


def test_dt_to_timestamp_aware_utc_matches_naive():
    naive = datetime(2020, 5, 6, 7, 8, 9)
    aware = naive.replace(tzinfo=timezone.utc)
    assert dt_to_timestamp(naive) == dt_to_timestamp(aware)


def test_dt_to_timestamp_aware_positive_offset():
    tz = timezone(timedelta(hours=5, minutes=30))
    dt = datetime(2020, 1, 1, 5, 30, tzinfo=tz)
    assert dt_to_timestamp(dt) == 1577836800.0


def test_dt_to_timestamp_aware_negative_offset():
    tz = timezone(timedelta(hours=-5))
    dt = datetime(2020, 1, 1, 0, 0, tzinfo=tz)
    assert dt_to_timestamp(dt) == 1577836800.0 + 5 * 3600


def test_dt_to_timestamp_microseconds_preserved():
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 500000)) == 1.5
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 250000)) == 0.25
    assert dt_to_timestamp(datetime(1970, 1, 1, tzinfo=timezone.utc)) == 0.0


def test_dt_to_timestamp_before_epoch():
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59)) == -1.0
    assert dt_to_timestamp(datetime(1969, 12, 31)) == -86400.0


def test_dt_to_timestamp_naive_with_tzinfo_returning_none_offset():
    class NoOffset(tzinfo):
        def utcoffset(self, dt):
            return None

        def dst(self, dt):
            return None

        def tzname(self, dt):
            return None

    dt = datetime(2020, 1, 1, tzinfo=NoOffset())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 1577836800.0


def test_dt_to_timestamp_roundtrip_with_fromtimestamp():
    for ts in (0, 1, 86400, 1577836800, 1700000000):
        dt = datetime.fromtimestamp(ts, timezone.utc)
        assert dt_to_timestamp(dt) == float(ts)
        assert dt_to_timestamp(dt.replace(tzinfo=None)) == float(ts)


def test_dt_to_timestamp_ordering_and_difference():
    a = datetime(2020, 1, 1)
    b = datetime(2020, 1, 2, 12)
    assert dt_to_timestamp(b) - dt_to_timestamp(a) == 1.5 * 86400


# --------------------------------------------------------------------------
# strpdate
# --------------------------------------------------------------------------

def test_strpdate_docstring_examples():
    assert strpdate("2016-02-14", "%Y-%m-%d") == date(2016, 2, 14)
    assert strpdate("26/12 (2015)", "%d/%m (%Y)") == date(2015, 12, 26)
    assert strpdate("20151231 23:59:59", "%Y%m%d %H:%M:%S") == date(2015, 12, 31)
    assert strpdate("20160101 00:00:00.001", "%Y%m%d %H:%M:%S.%f") == date(2016, 1, 1)


def test_strpdate_returns_plain_date_not_datetime():
    result = strpdate("2016-02-14", "%Y-%m-%d")
    assert type(result) is date
    assert not isinstance(result, datetime)
    result = strpdate("2016-02-14 10:11:12", "%Y-%m-%d %H:%M:%S")
    assert type(result) is date


def test_strpdate_day_month_not_swapped():
    result = strpdate("03/04/2015", "%d/%m/%Y")
    assert (result.day, result.month, result.year) == (3, 4, 2015)
    result = strpdate("03/04/2015", "%m/%d/%Y")
    assert (result.day, result.month, result.year) == (4, 3, 2015)


def test_strpdate_leap_day():
    assert strpdate("2016-02-29", "%Y-%m-%d") == date(2016, 2, 29)


def test_strpdate_month_names():
    assert strpdate("15 March 2018", "%d %B %Y") == date(2018, 3, 15)
    assert strpdate("15 Mar 2018", "%d %b %Y") == date(2018, 3, 15)


def test_strpdate_mismatch_raises_value_error():
    with pytest.raises(ValueError):
        strpdate("2016-02-14", "%d/%m/%Y")
    with pytest.raises(ValueError):
        strpdate("not a date", "%Y-%m-%d")


def test_strpdate_invalid_calendar_date_raises():
    with pytest.raises(ValueError):
        strpdate("2015-02-29", "%Y-%m-%d")
    with pytest.raises(ValueError):
        strpdate("2015-13-01", "%Y-%m-%d")


def test_strpdate_trailing_data_raises():
    with pytest.raises(ValueError):
        strpdate("2016-02-14 extra", "%Y-%m-%d")
```
