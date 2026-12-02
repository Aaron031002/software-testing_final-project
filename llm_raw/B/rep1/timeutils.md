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

NOW = datetime(2020, 6, 15, 12, 0, 0)


# ---------------------------------------------------------------- daterange

def test_daterange_default_excludes_stop():
    got = list(daterange(date(2015, 12, 25), date(2016, 1, 1)))
    assert got == [date(2015, 12, 25) + timedelta(days=i) for i in range(7)]
    assert got[-1] == date(2015, 12, 31)


def test_daterange_single_day_range():
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 26))) == [date(2015, 12, 25)]


def test_daterange_start_equals_stop():
    d = date(2015, 12, 25)
    assert list(daterange(d, d)) == []
    assert list(daterange(d, d, inclusive=True)) == [d]


def test_daterange_inclusive_default_step():
    got = list(daterange(date(2015, 12, 25), date(2015, 12, 28), inclusive=True))
    assert got == [date(2015, 12, 25), date(2015, 12, 26),
                   date(2015, 12, 27), date(2015, 12, 28)]


def test_daterange_int_step_not_landing_on_stop():
    got = list(daterange(date(2015, 12, 1), date(2015, 12, 5), step=2))
    assert got == [date(2015, 12, 1), date(2015, 12, 3)]
    got = list(daterange(date(2015, 12, 1), date(2015, 12, 6), step=2, inclusive=True))
    assert got == [date(2015, 12, 1), date(2015, 12, 3), date(2015, 12, 5)]


def test_daterange_inclusive_step_landing_on_stop():
    got = list(daterange(date(2015, 12, 1), date(2015, 12, 5), step=2, inclusive=True))
    assert got == [date(2015, 12, 1), date(2015, 12, 3), date(2015, 12, 5)]


def test_daterange_step_larger_than_span():
    assert list(daterange(date(2015, 12, 1), date(2015, 12, 5), step=10)) == [date(2015, 12, 1)]
    assert list(daterange(date(2015, 12, 1), date(2015, 12, 5), step=10,
                          inclusive=True)) == [date(2015, 12, 1)]


def test_daterange_timedelta_step():
    got = list(daterange(date(2015, 12, 1), date(2015, 12, 8), step=timedelta(days=3)))
    assert got == [date(2015, 12, 1), date(2015, 12, 4), date(2015, 12, 7)]


def test_daterange_negative_step():
    start, stop = date(2015, 12, 28), date(2015, 12, 25)
    assert list(daterange(start, stop, step=-1)) == [
        date(2015, 12, 28), date(2015, 12, 27), date(2015, 12, 26)]
    assert list(daterange(start, stop, step=-1, inclusive=True)) == [
        date(2015, 12, 28), date(2015, 12, 27), date(2015, 12, 26), date(2015, 12, 25)]
    assert list(daterange(start, stop, step=timedelta(days=-2))) == [
        date(2015, 12, 28), date(2015, 12, 26)]


def test_daterange_step_pointing_away_from_stop_yields_nothing():
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 28), step=-1)) == []
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 28), step=-1,
                          inclusive=True)) == []
    assert list(daterange(date(2015, 12, 28), date(2015, 12, 25), step=1)) == []
    assert list(daterange(date(2015, 12, 28), date(2015, 12, 25), step=1,
                          inclusive=True)) == []
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 28),
                          step=timedelta(days=-1))) == []
    assert list(daterange(date(2015, 1, 1), date(2016, 1, 1), step=(0, -1, 0))) == []


@pytest.mark.parametrize('step', [
    0,
    timedelta(0),
    (0, 0, 0),
    (0, 1, -31),
])
def test_daterange_non_advancing_step_raises(step):
    with pytest.raises(ValueError):
        list(daterange(date(2015, 1, 1), date(2016, 1, 1), step=step))


def test_daterange_zero_step_raises_even_when_start_equals_stop():
    d = date(2015, 1, 1)
    with pytest.raises(ValueError):
        list(daterange(d, d, step=0))


def test_daterange_zero_step_raises_with_infinite_stop():
    with pytest.raises(ValueError):
        next(daterange(date(2015, 1, 1), None, step=0))


@pytest.mark.parametrize('step', [1.5, 'x', object(), None])
def test_daterange_bad_step_type_raises_valueerror(step):
    with pytest.raises(ValueError):
        list(daterange(date(2015, 1, 1), date(2015, 2, 1), step=step))


def test_daterange_start_type_checked():
    with pytest.raises(TypeError):
        list(daterange('2015-01-01', date(2015, 2, 1)))
    with pytest.raises(TypeError):
        list(daterange(None, date(2015, 2, 1)))


def test_daterange_stop_type_checked():
    with pytest.raises(TypeError):
        list(daterange(date(2015, 1, 1), '2015-02-01'))
    with pytest.raises(TypeError):
        list(daterange(date(2015, 1, 1), 5))


def test_daterange_stop_none_is_infinite():
    got = list(itertools.islice(daterange(date(2015, 12, 30), None), 4))
    assert got == [date(2015, 12, 30), date(2015, 12, 31),
                   date(2016, 1, 1), date(2016, 1, 2)]
    got = list(itertools.islice(daterange(date(2015, 1, 2), None, step=-1), 3))
    assert got == [date(2015, 1, 2), date(2015, 1, 1), date(2014, 12, 31)]
    got = list(itertools.islice(daterange(date(2015, 1, 1), None, step=(0, 1, 0)), 3))
    assert got == [date(2015, 1, 1), date(2015, 2, 1), date(2015, 3, 1)]


def test_daterange_is_lazy_generator():
    gen = daterange(date(2015, 1, 1), date(2015, 1, 3))
    assert iter(gen) is gen
    assert next(gen) == date(2015, 1, 1)
    assert next(gen) == date(2015, 1, 2)
    with pytest.raises(StopIteration):
        next(gen)


def test_daterange_month_step_docstring_example():
    got = list(daterange(date(2017, 5, 1), date(2017, 8, 1),
                         step=(0, 1, 0), inclusive=True))
    assert got == [date(2017, 5, 1), date(2017, 6, 1),
                   date(2017, 7, 1), date(2017, 8, 1)]
    got = list(daterange(date(2017, 5, 1), date(2017, 8, 1), step=(0, 1, 0)))
    assert got == [date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1)]


def test_daterange_month_step_clamps_day_to_month_end():
    got = list(daterange(date(2015, 1, 31), date(2015, 5, 1), step=(0, 1, 0)))
    assert got == [date(2015, 1, 31), date(2015, 2, 28),
                   date(2015, 3, 28), date(2015, 4, 28)]


def test_daterange_month_step_clamps_to_leap_day():
    got = list(daterange(date(2016, 1, 31), date(2016, 5, 1), step=(0, 1, 0)))
    assert got == [date(2016, 1, 31), date(2016, 2, 29),
                   date(2016, 3, 29), date(2016, 4, 29)]


def test_daterange_month_step_crosses_year_boundary():
    got = list(daterange(date(2015, 11, 15), date(2016, 3, 1), step=(0, 1, 0)))
    assert got == [date(2015, 11, 15), date(2015, 12, 15),
                   date(2016, 1, 15), date(2016, 2, 15)]


def test_daterange_negative_month_step():
    got = list(daterange(date(2015, 3, 31), date(2014, 12, 1), step=(0, -1, 0)))
    assert got == [date(2015, 3, 31), date(2015, 2, 28),
                   date(2015, 1, 28), date(2014, 12, 28)]


def test_daterange_negative_month_step_across_january():
    got = list(daterange(date(2015, 2, 10), date(2014, 11, 10), step=(0, -1, 0),
                         inclusive=True))
    assert got == [date(2015, 2, 10), date(2015, 1, 10),
                   date(2014, 12, 10), date(2014, 11, 10)]


def test_daterange_year_step():
    start, stop = date(2015, 6, 15), date(2018, 6, 15)
    assert list(daterange(start, stop, step=(1, 0, 0))) == [
        date(2015, 6, 15), date(2016, 6, 15), date(2017, 6, 15)]
    assert list(daterange(start, stop, step=(1, 0, 0), inclusive=True)) == [
        date(2015, 6, 15), date(2016, 6, 15), date(2017, 6, 15), date(2018, 6, 15)]


def test_daterange_year_step_from_leap_day():
    got = list(daterange(date(2016, 2, 29), date(2019, 1, 1), step=(1, 0, 0)))
    assert got == [date(2016, 2, 29), date(2017, 2, 28), date(2018, 2, 28)]


def test_daterange_year_and_month_steps_combine():
    got = list(daterange(date(2015, 1, 31), date(2016, 12, 31), step=(0, 13, 0)))
    assert got == [date(2015, 1, 31), date(2016, 2, 29)]
    got = list(daterange(date(2015, 1, 1), date(2018, 1, 1), step=(1, 1, 0)))
    assert got == [date(2015, 1, 1), date(2016, 2, 1), date(2017, 3, 1)]


def test_daterange_tuple_step_applies_months_then_days():
    got = list(itertools.islice(daterange(date(2015, 1, 1), None, step=(0, 1, 1)), 4))
    assert got == [date(2015, 1, 1), date(2015, 2, 2),
                   date(2015, 3, 3), date(2015, 4, 3)]


def test_daterange_tuple_step_days_only():
    got = list(daterange(date(2015, 1, 1), date(2015, 1, 8), step=(0, 0, 3)))
    assert got == [date(2015, 1, 1), date(2015, 1, 4), date(2015, 1, 7)]


def test_daterange_datetime_start_and_stop():
    got = list(daterange(datetime(2015, 1, 1, 6), datetime(2015, 1, 3, 6)))
    assert got == [datetime(2015, 1, 1, 6), datetime(2015, 1, 2, 6)]


# ----------------------------------------------------------------- isoparse

def test_isoparse_naive_basic():
    got = isoparse('2020-02-29T12:34:56')
    assert got == datetime(2020, 2, 29, 12, 34, 56)
    assert got.tzinfo is None
    assert (got.year, got.month, got.day) == (2020, 2, 29)
    assert (got.hour, got.minute, got.second, got.microsecond) == (12, 34, 56, 0)


def test_isoparse_epoch():
    assert isoparse('1970-01-01T00:00:00') == datetime(1970, 1, 1, 0, 0)


def test_isoparse_space_separator():
    assert isoparse('2020-01-02 03:04:05') == datetime(2020, 1, 2, 3, 4, 5)


@pytest.mark.parametrize('text, micro', [
    ('2020-01-02T03:04:05.851', 851000),
    ('2020-01-02T03:04:05.5', 500000),
    ('2020-01-02T03:04:05.05', 50000),
    ('2020-01-02T03:04:05.0001', 100),
    ('2020-01-02T03:04:05.000001', 1),
    ('2020-01-02T03:04:05.123456', 123456),
    ('2020-01-02T03:04:05.1234567', 123456),
    ('2020-01-02T03:04:05.123456789', 123456),
    ('2020-01-02T03:04:05.999999999', 999999),
])
def test_isoparse_fractional_seconds_scaled_to_microseconds(text, micro):
    got = isoparse(text)
    assert got.microsecond == micro
    assert got.second == 5
    assert got.tzinfo is None


def test_isoparse_docstring_fraction():
    assert isoparse('1970-01-01T00:00:00.851') == datetime(1970, 1, 1, 0, 0, 0, 851000)


def test_isoparse_z_suffix_is_utc():
    got = isoparse('2020-01-02T03:04:05Z')
    assert got.tzinfo is not None
    assert got.utcoffset() == timedelta(0)
    assert got == datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    assert (got.hour, got.minute, got.second) == (3, 4, 5)


@pytest.mark.parametrize('text, offset', [
    ('2020-01-02T03:04:05+05:30', timedelta(hours=5, minutes=30)),
    ('2020-01-02T03:04:05+0530', timedelta(hours=5, minutes=30)),
    ('2020-01-02T03:04:05-08:00', timedelta(hours=-8)),
    ('2020-01-02T03:04:05-0800', timedelta(hours=-8)),
    ('2020-01-02T03:04:05-03:30', -timedelta(hours=3, minutes=30)),
    ('2020-01-02T03:04:05+00:00', timedelta(0)),
    ('2020-01-02T03:04:05+14:00', timedelta(hours=14)),
])
def test_isoparse_numeric_offsets(text, offset):
    got = isoparse(text)
    assert got.utcoffset() == offset
    # wall-clock fields are kept as written
    assert (got.year, got.month, got.day) == (2020, 1, 2)
    assert (got.hour, got.minute, got.second) == (3, 4, 5)


def test_isoparse_docstring_offset():
    got = isoparse('1970-01-01T00:00:00+05:30')
    assert got == datetime(1970, 1, 1, tzinfo=timezone(timedelta(seconds=19800)))
    assert got.utcoffset() == timedelta(seconds=19800)


def test_isoparse_offset_with_fraction():
    got = isoparse('2020-01-02T03:04:05.250-0800')
    assert got.microsecond == 250000
    assert got.utcoffset() == timedelta(hours=-8)
    got = isoparse('2020-01-02T03:04:05.250Z')
    assert got.microsecond == 250000
    assert got.utcoffset() == timedelta(0)


def test_isoparse_offset_denotes_instant():
    a = isoparse('2020-01-02T03:04:05+05:00')
    b = isoparse('2020-01-01T22:04:05Z')
    assert a == b
    assert a != isoparse('2020-01-02T03:04:05Z')


def test_isoparse_roundtrip_naive():
    for dt in (datetime(2001, 2, 3, 4, 5, 6),
               datetime(2001, 2, 3, 4, 5, 6, 7),
               datetime(1999, 12, 31, 23, 59, 59, 999999),
               datetime(2024, 2, 29, 0, 0, 0, 100000)):
        assert isoparse(dt.isoformat()) == dt


def test_isoparse_roundtrip_aware():
    for tz in (timezone.utc,
               timezone(timedelta(hours=-7)),
               timezone(timedelta(hours=5, minutes=30)),
               timezone(-timedelta(hours=9, minutes=45))):
        dt = datetime(2020, 5, 6, 7, 8, 9, 123456, tzinfo=tz)
        got = isoparse(dt.isoformat())
        assert got == dt
        assert got.utcoffset() == dt.utcoffset()
        dt0 = datetime(2020, 5, 6, 7, 8, 9, tzinfo=tz)
        got0 = isoparse(dt0.isoformat())
        assert got0 == dt0
        assert got0.utcoffset() == dt0.utcoffset()


# --------------------------------------------------------- parse_timedelta

def test_parse_timedelta_docstring_examples():
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(days=-11, seconds=43400)


@pytest.mark.parametrize('text, expected', [
    ('90s', timedelta(seconds=90)),
    ('1s', timedelta(seconds=1)),
    ('1m', timedelta(minutes=1)),
    ('1h', timedelta(hours=1)),
    ('1d', timedelta(days=1)),
    ('1w', timedelta(weeks=1)),
    ('1.5h', timedelta(seconds=5400)),
    ('0.5d', timedelta(hours=12)),
    ('1 hour 30 minutes', timedelta(hours=1, minutes=30)),
    ('2 hours', timedelta(hours=2)),
    ('45 seconds', timedelta(seconds=45)),
    ('3 days 4 hours', timedelta(days=3, hours=4)),
    ('-30s', timedelta(seconds=-30)),
    ('-1d', timedelta(days=-1)),
    ('10d5s', timedelta(days=10, seconds=5)),
    ('0s', timedelta(0)),
])
def test_parse_timedelta_values(text, expected):
    assert parse_timedelta(text) == expected


def test_parse_timedelta_minutes_is_not_months_or_seconds():
    assert parse_timedelta('1m') == timedelta(seconds=60)
    assert parse_timedelta('1m') != timedelta(seconds=1)


def test_parse_timedelta_returns_timedelta():
    assert isinstance(parse_timedelta('1d'), timedelta)
    assert isinstance(parse_timedelta(''), timedelta)


@pytest.mark.parametrize('text', ['', ' ', '   ', '\t\n'])
def test_parse_timedelta_blank_is_zero(text):
    assert parse_timedelta(text) == timedelta(0)


@pytest.mark.parametrize('text', ['abc', '5', 'hello world', '5x', '5 parsecs', 'd'])
def test_parse_timedelta_garbage_raises(text):
    with pytest.raises(ValueError):
        parse_timedelta(text)


# ---------------------------------------------------- decimal_relative_time

def test_decimal_relative_time_docstring_examples():
    assert decimal_relative_time(NOW - timedelta(days=1, seconds=3600), NOW) == (1.0, 'day')
    assert decimal_relative_time(NOW - timedelta(seconds=0.002), NOW,
                                 ndigits=5) == (0.002, 'seconds')
    assert decimal_relative_time(NOW, NOW - timedelta(days=900), ndigits=1) == (-2.5, 'years')


def test_decimal_relative_time_sign_past_positive_future_negative():
    past = decimal_relative_time(NOW - timedelta(days=3), NOW)
    future = decimal_relative_time(NOW + timedelta(days=3), NOW)
    assert past == (3.0, 'days')
    assert future == (-3.0, 'days')


def test_decimal_relative_time_zero():
    val, unit = decimal_relative_time(NOW, NOW)
    assert val == 0
    assert unit == 'seconds'


@pytest.mark.parametrize('delta, expected', [
    (timedelta(seconds=30), (30.0, 'seconds')),
    (timedelta(minutes=5), (5.0, 'minutes')),
    (timedelta(hours=1), (1.0, 'hour')),
    (timedelta(hours=5), (5.0, 'hours')),
    (timedelta(days=1), (1.0, 'day')),
    (timedelta(days=3), (3.0, 'days')),
    (timedelta(days=7), (1.0, 'week')),
    (timedelta(days=14), (2.0, 'weeks')),
])
def test_decimal_relative_time_units(delta, expected):
    assert decimal_relative_time(NOW - delta, NOW) == expected
    val, unit = expected
    assert decimal_relative_time(NOW + delta, NOW) == (-val, unit)


def test_decimal_relative_time_ndigits_rounding():
    # 122400 s = 1.41666.. days
    d = NOW - timedelta(days=1, seconds=36000)
    assert decimal_relative_time(d, NOW, ndigits=1) == (1.4, 'days')
    assert decimal_relative_time(d, NOW, ndigits=3) == (1.417, 'days')
    assert decimal_relative_time(d, NOW, ndigits=0) == (1.0, 'day')


def test_decimal_relative_time_year_unit_is_365_days():
    assert decimal_relative_time(NOW - timedelta(days=400), NOW, ndigits=1) == (1.1, 'years')
    assert decimal_relative_time(NOW - timedelta(days=730), NOW, ndigits=1) == (2.0, 'years')


def test_decimal_relative_time_cardinalize_flag():
    d = NOW - timedelta(days=1, seconds=3600)
    assert decimal_relative_time(d, NOW, cardinalize=False) == (1.0, 'day')
    assert decimal_relative_time(d, NOW, cardinalize=True) == (1.0, 'day')
    # plural only when the rounded magnitude is not one
    assert decimal_relative_time(NOW - timedelta(days=3), NOW, cardinalize=True)[1] == 'days'


def test_decimal_relative_time_singular_depends_on_rounded_value():
    # 1.4 days rounds to 1.0 with ndigits=0 -> singular; with ndigits=1 -> plural
    d = NOW - timedelta(days=1, seconds=36000)
    assert decimal_relative_time(d, NOW, ndigits=0)[1] == 'day'
    assert decimal_relative_time(d, NOW, ndigits=1)[1] == 'days'


def test_decimal_relative_time_aware_inputs_respect_offsets():
    d = datetime(2020, 1, 1, 12, tzinfo=timezone.utc)
    other = datetime(2020, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5)))  # 17:00 UTC
    assert decimal_relative_time(d, other) == (5.0, 'hours')
    assert decimal_relative_time(other, d) == (-5.0, 'hours')


def test_decimal_relative_time_default_other_naive():
    past = decimal_relative_time(datetime(2000, 1, 1))
    assert past[0] > 20
    assert past[1] == 'years'
    future = decimal_relative_time(datetime(2999, 1, 1))
    assert future[0] < -900
    assert future[1] == 'years'


def test_decimal_relative_time_default_other_aware():
    past = decimal_relative_time(datetime(2000, 1, 1, tzinfo=timezone.utc))
    assert past[0] > 20
    assert past[1] == 'years'
    future = decimal_relative_time(datetime(2999, 1, 1, tzinfo=timezone.utc))
    assert future[0] < -900


def test_decimal_relative_time_mixed_naive_aware_with_explicit_other_raises():
    with pytest.raises(TypeError):
        decimal_relative_time(datetime(2020, 1, 1, tzinfo=timezone.utc),
                              datetime(2020, 1, 1))


# ------------------------------------------------------------ relative_time

def test_relative_time_docstring_examples():
    assert relative_time(NOW, NOW, ndigits=1) == '0 seconds ago'
    assert relative_time(NOW - timedelta(days=1, seconds=36000), NOW,
                         ndigits=1) == '1.4 days ago'
    assert relative_time(NOW + timedelta(days=7), NOW, ndigits=1) == '1 week from now'


@pytest.mark.parametrize('delta, expected_ago, expected_future', [
    (timedelta(seconds=30), '30 seconds ago', '30 seconds from now'),
    (timedelta(minutes=5), '5 minutes ago', '5 minutes from now'),
    (timedelta(hours=1), '1 hour ago', '1 hour from now'),
    (timedelta(hours=2), '2 hours ago', '2 hours from now'),
    (timedelta(days=1), '1 day ago', '1 day from now'),
    (timedelta(days=3), '3 days ago', '3 days from now'),
    (timedelta(days=7), '1 week ago', '1 week from now'),
    (timedelta(days=14), '2 weeks ago', '2 weeks from now'),
])
def test_relative_time_past_and_future(delta, expected_ago, expected_future):
    assert relative_time(NOW - delta, NOW) == expected_ago
    assert relative_time(NOW + delta, NOW) == expected_future


def test_relative_time_zero_is_ago_not_from_now():
    assert relative_time(NOW, NOW) == '0 seconds ago'


def test_relative_time_ndigits_formatting():
    d = NOW - timedelta(days=1, seconds=36000)
    assert relative_time(d, NOW) == '1 day ago'
    assert relative_time(d, NOW, ndigits=1) == '1.4 days ago'
    assert relative_time(d, NOW, ndigits=2) == '1.42 days ago'
    assert relative_time(NOW + timedelta(days=1, seconds=36000), NOW,
                         ndigits=1) == '1.4 days from now'


def test_relative_time_years():
    assert relative_time(NOW - timedelta(days=400), NOW, ndigits=1) == '1.1 years ago'
    assert relative_time(NOW + timedelta(days=900), NOW, ndigits=1) == '2.5 years from now'


def test_relative_time_aware_inputs():
    d = datetime(2020, 1, 1, 12, tzinfo=timezone.utc)
    same_instant = datetime(2020, 1, 1, 15, tzinfo=timezone(timedelta(hours=3)))
    assert relative_time(d, same_instant) == '0 seconds ago'
    later = datetime(2020, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5)))
    assert relative_time(d, later) == '5 hours ago'
    assert relative_time(later, d) == '5 hours from now'


def test_relative_time_default_other():
    assert relative_time(datetime(2000, 1, 1)).endswith(' years ago')
    assert relative_time(datetime(2999, 1, 1)).endswith(' years from now')
    assert relative_time(datetime(2000, 1, 1, tzinfo=timezone.utc)).endswith(' years ago')
    assert relative_time(datetime(2999, 1, 1, tzinfo=timezone.utc)).endswith(' years from now')


# --------------------------------------------------------- dt_to_timestamp

class _NoOffsetTZ(tzinfo):
    """tzinfo object whose utcoffset() is None, so datetimes using it are naive."""

    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_epoch_naive():
    got = dt_to_timestamp(datetime(1970, 1, 1))
    assert got == 0.0
    assert isinstance(got, float)


def test_dt_to_timestamp_known_values_naive_is_utc():
    assert dt_to_timestamp(datetime(1970, 1, 2)) == 86400.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)) == 1.0
    assert dt_to_timestamp(datetime(2000, 1, 1)) == 946684800.0
    assert dt_to_timestamp(datetime(2001, 9, 9, 1, 46, 40)) == 1000000000.0


def test_dt_to_timestamp_before_epoch_negative():
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59)) == -1.0
    assert dt_to_timestamp(datetime(1969, 12, 31)) == -86400.0


def test_dt_to_timestamp_fractional_seconds():
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 500000)) == 0.5
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 250000)) == 1.25


def test_dt_to_timestamp_aware_utc():
    assert dt_to_timestamp(datetime(1970, 1, 2, tzinfo=timezone.utc)) == 86400.0
    assert dt_to_timestamp(datetime(2000, 1, 1, tzinfo=timezone.utc)) == 946684800.0


def test_dt_to_timestamp_aware_offsets_are_honoured():
    plus = timezone(timedelta(hours=5, minutes=30))
    assert dt_to_timestamp(datetime(1970, 1, 1, 5, 30, tzinfo=plus)) == 0.0
    minus = timezone(timedelta(hours=-8))
    assert dt_to_timestamp(datetime(1969, 12, 31, 16, tzinfo=minus)) == 0.0
    assert dt_to_timestamp(datetime(1970, 1, 1, tzinfo=minus)) == 8 * 3600.0
    assert dt_to_timestamp(datetime(1970, 1, 1, tzinfo=plus)) == -(5 * 3600 + 1800.0)


def test_dt_to_timestamp_naive_equals_aware_utc():
    naive = datetime(2015, 6, 7, 8, 9, 10, 11)
    aware = naive.replace(tzinfo=timezone.utc)
    assert dt_to_timestamp(naive) == dt_to_timestamp(aware)


def test_dt_to_timestamp_tzinfo_with_none_offset_is_naive():
    dt = datetime(1970, 1, 2, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 86400.0


def test_dt_to_timestamp_roundtrip():
    for ts in (0, 1, 86399, 1234567890, 2000000000):
        dt = datetime.fromtimestamp(ts, timezone.utc)
        assert dt_to_timestamp(dt) == float(ts)
        assert dt_to_timestamp(dt.replace(tzinfo=None)) == float(ts)


# ----------------------------------------------------------------- strpdate

def test_strpdate_docstring_examples():
    assert strpdate('2016-02-14', '%Y-%m-%d') == date(2016, 2, 14)
    assert strpdate('26/12 (2015)', '%d/%m (%Y)') == date(2015, 12, 26)
    assert strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S') == date(2015, 12, 31)
    assert strpdate('20160101 00:00:00.001', '%Y%m%d %H:%M:%S.%f') == date(2016, 1, 1)


def test_strpdate_returns_date_not_datetime():
    got = strpdate('2016-02-14 10:20:30', '%Y-%m-%d %H:%M:%S')
    assert type(got) is date
    assert not isinstance(got, datetime)


def test_strpdate_leap_day():
    assert strpdate('2016-02-29', '%Y-%m-%d') == date(2016, 2, 29)


def test_strpdate_day_month_order_follows_format():
    assert strpdate('03/04/2015', '%d/%m/%Y') == date(2015, 4, 3)
    assert strpdate('03/04/2015', '%m/%d/%Y') == date(2015, 3, 4)


def test_strpdate_month_name():
    assert strpdate('14 Feb 2016', '%d %b %Y') == date(2016, 2, 14)
    assert strpdate('December 5, 1999', '%B %d, %Y') == date(1999, 12, 5)


@pytest.mark.parametrize('text, fmt', [
    ('2015-02-29', '%Y-%m-%d'),      # not a leap year
    ('2015-13-01', '%Y-%m-%d'),      # bad month
    ('2015-01-32', '%Y-%m-%d'),      # bad day
    ('not a date', '%Y-%m-%d'),
    ('2015/01/01', '%Y-%m-%d'),      # wrong separator
    ('2015-01-01 extra', '%Y-%m-%d'),  # trailing data
    ('', '%Y-%m-%d'),
])
def test_strpdate_invalid_raises_valueerror(text, fmt):
    with pytest.raises(ValueError):
        strpdate(text, fmt)
```
