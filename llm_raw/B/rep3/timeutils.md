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
    got = list(daterange(date(2015, 12, 25), date(2015, 12, 28)))
    assert got == [date(2015, 12, 25), date(2015, 12, 26), date(2015, 12, 27)]


def test_daterange_single_day():
    assert list(daterange(date(2015, 12, 25), date(2015, 12, 26))) == [date(2015, 12, 25)]


def test_daterange_crosses_year_boundary():
    got = list(daterange(date(2015, 12, 30), date(2016, 1, 2)))
    assert got == [date(2015, 12, 30), date(2015, 12, 31), date(2016, 1, 1)]


def test_daterange_inclusive_includes_stop():
    got = list(daterange(date(2015, 12, 25), date(2015, 12, 27), inclusive=True))
    assert got == [date(2015, 12, 25), date(2015, 12, 26), date(2015, 12, 27)]


def test_daterange_int_step_skips_days():
    got = list(daterange(date(2020, 1, 1), date(2020, 1, 8), step=2))
    assert got == [date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5), date(2020, 1, 7)]


def test_daterange_inclusive_only_when_step_lands_on_stop():
    start = date(2020, 1, 1)
    hit = list(daterange(start, date(2020, 1, 10), step=3, inclusive=True))
    assert hit == [date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7), date(2020, 1, 10)]
    miss = list(daterange(start, date(2020, 1, 10), step=4, inclusive=True))
    assert miss == [date(2020, 1, 1), date(2020, 1, 5), date(2020, 1, 9)]
    excl = list(daterange(start, date(2020, 1, 10), step=3))
    assert excl == [date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7)]


def test_daterange_start_equals_stop():
    d = date(2020, 3, 3)
    assert list(daterange(d, d)) == []
    assert list(daterange(d, d, inclusive=True)) == [d]


def test_daterange_stop_before_start_default_step_is_empty():
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1))) == []
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), inclusive=True)) == []


def test_daterange_negative_step():
    got = list(daterange(date(2015, 12, 31), date(2015, 12, 28), step=-1))
    assert got == [date(2015, 12, 31), date(2015, 12, 30), date(2015, 12, 29)]


def test_daterange_negative_step_inclusive():
    got = list(daterange(date(2015, 12, 31), date(2015, 12, 28), step=-1, inclusive=True))
    assert got == [date(2015, 12, 31), date(2015, 12, 30), date(2015, 12, 29),
                   date(2015, 12, 28)]


def test_daterange_step_away_from_stop_yields_nothing():
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=-1)) == []
    assert list(daterange(date(2020, 1, 10), date(2020, 1, 1), step=1)) == []
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=timedelta(days=-2),
                          inclusive=True)) == []


def test_daterange_timedelta_step():
    start = date(2020, 1, 1)
    got = list(daterange(start, date(2020, 1, 12), step=timedelta(days=5)))
    assert got == [date(2020, 1, 1), date(2020, 1, 6), date(2020, 1, 11)]


def test_daterange_tuple_day_step():
    got = list(daterange(date(2020, 1, 1), date(2020, 1, 20), step=(0, 0, 7)))
    assert got == [date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15)]


def test_daterange_month_step_docstring_example():
    got = list(daterange(date(2017, 5, 1), date(2017, 8, 1), step=(0, 1, 0), inclusive=True))
    assert got == [date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1), date(2017, 8, 1)]
    got = list(daterange(date(2017, 5, 1), date(2017, 8, 1), step=(0, 1, 0)))
    assert got == [date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1)]


def test_daterange_month_step_clamps_day_to_month_end():
    got = list(daterange(date(2017, 1, 31), date(2017, 5, 1), step=(0, 1, 0)))
    assert got == [date(2017, 1, 31), date(2017, 2, 28), date(2017, 3, 28),
                   date(2017, 4, 28)]


def test_daterange_month_step_rolls_over_year():
    got = list(daterange(date(2019, 11, 15), date(2020, 3, 1), step=(0, 1, 0)))
    assert got == [date(2019, 11, 15), date(2019, 12, 15), date(2020, 1, 15),
                   date(2020, 2, 15)]


def test_daterange_large_month_step_normalised_to_years():
    got = list(daterange(date(2019, 1, 10), date(2022, 1, 1), step=(0, 12, 0)))
    assert got == [date(2019, 1, 10), date(2020, 1, 10), date(2021, 1, 10)]


def test_daterange_year_step_leap_day():
    got = list(daterange(date(2016, 2, 29), date(2019, 1, 1), step=(1, 0, 0)))
    assert got == [date(2016, 2, 29), date(2017, 2, 28), date(2018, 2, 28)]


def test_daterange_year_step_inclusive_stop():
    got = list(daterange(date(2016, 2, 29), date(2018, 2, 28), step=(1, 0, 0),
                         inclusive=True))
    assert got == [date(2016, 2, 29), date(2017, 2, 28), date(2018, 2, 28)]


def test_daterange_year_and_month_combined():
    got = list(daterange(date(2020, 1, 1), date(2022, 1, 1), step=(1, 1, 0)))
    assert got == [date(2020, 1, 1), date(2021, 2, 1)]


def test_daterange_month_and_day_combined():
    got = list(daterange(date(2020, 1, 1), date(2020, 6, 1), step=(0, 1, 5)))
    assert got == [date(2020, 1, 1), date(2020, 2, 6), date(2020, 3, 11),
                   date(2020, 4, 16), date(2020, 5, 21)]


def test_daterange_negative_month_step():
    got = list(daterange(date(2015, 3, 31), date(2014, 12, 1), step=(0, -1, 0)))
    assert got == [date(2015, 3, 31), date(2015, 2, 28), date(2015, 1, 28),
                   date(2014, 12, 28)]


def test_daterange_negative_month_step_crosses_year():
    got = list(daterange(date(2020, 2, 10), date(2019, 10, 10), step=(0, -1, 0)))
    assert got == [date(2020, 2, 10), date(2020, 1, 10), date(2019, 12, 10),
                   date(2019, 11, 10)]


def test_daterange_stop_none_is_infinite():
    gen = daterange(date(2020, 1, 30), None)
    assert list(itertools.islice(gen, 4)) == [date(2020, 1, 30), date(2020, 1, 31),
                                              date(2020, 2, 1), date(2020, 2, 2)]


def test_daterange_stop_none_with_month_step():
    gen = daterange(date(2020, 1, 31), None, step=(0, 1, 0))
    assert list(itertools.islice(gen, 3)) == [date(2020, 1, 31), date(2020, 2, 29),
                                              date(2020, 3, 29)]


def test_daterange_stop_none_negative_step():
    gen = daterange(date(2020, 1, 2), None, step=-1)
    assert list(itertools.islice(gen, 3)) == [date(2020, 1, 2), date(2020, 1, 1),
                                              date(2019, 12, 31)]


@pytest.mark.parametrize('step', [0, timedelta(0), (0, 0, 0), (0, 1, -31), (1, -12, 0)])
def test_daterange_non_advancing_step_raises(step):
    with pytest.raises(ValueError):
        list(daterange(date(2015, 1, 1), date(2015, 6, 1), step=step))


def test_daterange_non_advancing_step_raises_with_stop_none():
    with pytest.raises(ValueError):
        next(daterange(date(2015, 1, 1), None, step=0))


@pytest.mark.parametrize('step', [1.5, 'x', None])
def test_daterange_bad_step_type_raises_value_error(step):
    with pytest.raises(ValueError):
        list(daterange(date(2015, 1, 1), date(2015, 1, 5), step=step))


def test_daterange_bad_start_type():
    with pytest.raises(TypeError):
        list(daterange('2015-01-01', date(2015, 1, 5)))
    with pytest.raises(TypeError):
        list(daterange(None, date(2015, 1, 5)))


def test_daterange_bad_stop_type():
    with pytest.raises(TypeError):
        list(daterange(date(2015, 1, 1), '2015-01-05'))
    with pytest.raises(TypeError):
        list(daterange(date(2015, 1, 1), 5))


def test_daterange_returns_date_objects():
    got = list(daterange(date(2020, 1, 1), date(2020, 1, 3)))
    assert all(type(d) is date for d in got)


# ---------------------------------------------------------------- isoparse

def test_isoparse_basic_naive():
    got = isoparse('1970-01-01T00:00:00')
    assert got == datetime(1970, 1, 1, 0, 0, 0)
    assert got.tzinfo is None


def test_isoparse_all_fields_distinct():
    got = isoparse('2021-03-04T05:06:07')
    assert (got.year, got.month, got.day) == (2021, 3, 4)
    assert (got.hour, got.minute, got.second, got.microsecond) == (5, 6, 7, 0)


def test_isoparse_fraction_milliseconds_scaled():
    assert isoparse('1970-01-01T00:00:00.851') == datetime(1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse('1970-01-01T00:00:00.851').microsecond == 851000


@pytest.mark.parametrize('frac,micro', [
    ('5', 500000),
    ('05', 50000),
    ('001', 1000),
    ('123456', 123456),
    ('000001', 1),
    ('1234567', 123456),
    ('123456789', 123456),
    ('9999999', 999999),
])
def test_isoparse_fraction_scaling_and_truncation(frac, micro):
    got = isoparse('2020-01-02T03:04:05.' + frac)
    assert got.microsecond == micro
    assert got.second == 5


def test_isoparse_roundtrip_naive_with_microseconds():
    dt = datetime(2019, 12, 31, 23, 59, 58, 123456)
    assert isoparse(dt.isoformat()) == dt


def test_isoparse_roundtrip_naive_without_microseconds():
    dt = datetime(2000, 2, 29, 1, 2, 3)
    assert isoparse(dt.isoformat()) == dt


def test_isoparse_z_suffix_is_utc():
    got = isoparse('2020-01-02T03:04:05Z')
    assert got.tzinfo is not None
    assert got.utcoffset() == timedelta(0)
    assert got == datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def test_isoparse_positive_offset_with_colon():
    got = isoparse('1970-01-01T00:00:00+05:30')
    assert got.utcoffset() == timedelta(hours=5, minutes=30)
    assert got.replace(tzinfo=None) == datetime(1970, 1, 1)


def test_isoparse_negative_offset_without_colon():
    got = isoparse('2020-01-02T03:04:05-0800')
    assert got.utcoffset() == timedelta(hours=-8)
    assert got.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)


def test_isoparse_negative_offset_with_minutes():
    got = isoparse('2020-01-02T03:04:05-03:30')
    assert got.utcoffset() == -timedelta(hours=3, minutes=30)


def test_isoparse_positive_offset_hours_only_digits():
    got = isoparse('2020-01-02T03:04:05+0100')
    assert got.utcoffset() == timedelta(hours=1)


def test_isoparse_offset_with_fraction():
    got = isoparse('2020-01-02T03:04:05.250+02:00')
    assert got.microsecond == 250000
    assert got.utcoffset() == timedelta(hours=2)


def test_isoparse_aware_converts_to_same_instant():
    got = isoparse('2020-01-02T03:00:00+03:00')
    assert got == datetime(2020, 1, 2, 0, 0, 0, tzinfo=timezone.utc)


def test_isoparse_roundtrip_aware_utc():
    dt = datetime(2021, 7, 8, 9, 10, 11, 121314, tzinfo=timezone.utc)
    got = isoparse(dt.isoformat())
    assert got == dt
    assert got.utcoffset() == timedelta(0)


def test_isoparse_roundtrip_aware_offsets():
    for hours, minutes in [(5, 30), (-8, 0), (-3, -30), (14, 0), (0, 45)]:
        tz = timezone(timedelta(hours=hours, minutes=minutes))
        dt = datetime(2021, 7, 8, 9, 10, 11, 5, tzinfo=tz)
        got = isoparse(dt.isoformat())
        assert got == dt
        assert got.utcoffset() == dt.utcoffset()
        assert got.replace(tzinfo=None) == dt.replace(tzinfo=None)


def test_isoparse_garbage_raises():
    with pytest.raises(ValueError):
        isoparse('not a date')
    with pytest.raises(ValueError):
        isoparse('')


def test_isoparse_invalid_values_raise():
    with pytest.raises(ValueError):
        isoparse('2020-13-01T00:00:00')
    with pytest.raises(ValueError):
        isoparse('2020-02-30T00:00:00')


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_docstring_mixed():
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)


def test_parse_timedelta_words_and_whitespace():
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)


def test_parse_timedelta_negative_fractional():
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(days=-11, seconds=43400)


@pytest.mark.parametrize('text,expected', [
    ('1w', timedelta(weeks=1)),
    ('1d', timedelta(days=1)),
    ('1h', timedelta(hours=1)),
    ('1m', timedelta(minutes=1)),
    ('1s', timedelta(seconds=1)),
    ('90s', timedelta(seconds=90)),
    ('2 hours', timedelta(hours=2)),
    ('3 days', timedelta(days=3)),
    ('45 minutes', timedelta(minutes=45)),
    ('10 seconds', timedelta(seconds=10)),
    ('1.5h', timedelta(minutes=90)),
    ('0.5d', timedelta(hours=12)),
    ('-2h', timedelta(hours=-2)),
    ('1h30m', timedelta(minutes=90)),
    ('1h 30m 15s', timedelta(seconds=5415)),
    ('1w 1d 1h 1m 1s', timedelta(weeks=1, days=1, hours=1, minutes=1, seconds=1)),
])
def test_parse_timedelta_units(text, expected):
    assert parse_timedelta(text) == expected


def test_parse_timedelta_units_not_confused():
    # minutes vs seconds vs hours must map to distinct fields
    assert parse_timedelta('1m') != parse_timedelta('1s')
    assert parse_timedelta('1m') == timedelta(seconds=60)
    assert parse_timedelta('1h') == timedelta(seconds=3600)
    assert parse_timedelta('1d') == timedelta(seconds=86400)
    assert parse_timedelta('1w') == timedelta(seconds=604800)


@pytest.mark.parametrize('text', ['', ' ', '   ', '\t\n'])
def test_parse_timedelta_empty_is_zero(text):
    assert parse_timedelta(text) == timedelta(0)


@pytest.mark.parametrize('text', ['abc', 'hello world', '5', '12', 'xyz 3'])
def test_parse_timedelta_unparseable_raises(text):
    with pytest.raises(ValueError):
        parse_timedelta(text)


def test_parse_timedelta_returns_timedelta():
    assert isinstance(parse_timedelta('3s'), timedelta)
    assert isinstance(parse_timedelta(''), timedelta)


# ------------------------------------------------- decimal_relative_time

def test_decimal_relative_time_one_day():
    got = decimal_relative_time(NOW - timedelta(days=1, seconds=3600), NOW)
    assert got == (1.0, 'day')


def test_decimal_relative_time_small_with_ndigits():
    got = decimal_relative_time(NOW - timedelta(seconds=0.002), NOW, ndigits=5)
    assert got == (0.002, 'seconds')


def test_decimal_relative_time_future_is_negative():
    got = decimal_relative_time(NOW, NOW - timedelta(days=900), ndigits=1)
    assert got == (-2.5, 'years')


def test_decimal_relative_time_zero():
    assert decimal_relative_time(NOW, NOW) == (0.0, 'seconds')


def test_decimal_relative_time_sign_flips_with_argument_order():
    past = decimal_relative_time(NOW - timedelta(hours=5), NOW)
    future = decimal_relative_time(NOW, NOW - timedelta(hours=5))
    assert past == (5.0, 'hours')
    assert future == (-5.0, 'hours')


@pytest.mark.parametrize('delta,expected', [
    (timedelta(seconds=10), (10.0, 'seconds')),
    (timedelta(minutes=30), (30.0, 'minutes')),
    (timedelta(hours=1), (1.0, 'hour')),
    (timedelta(hours=5), (5.0, 'hours')),
    (timedelta(days=1), (1.0, 'day')),
    (timedelta(days=4), (4.0, 'days')),
    (timedelta(days=7), (1.0, 'week')),
    (timedelta(weeks=3), (3.0, 'weeks')),
    (timedelta(days=30), (1.0, 'month')),
    (timedelta(days=90), (3.0, 'months')),
    (timedelta(days=365), (1.0, 'year')),
    (timedelta(days=365 * 5), (5.0, 'years')),
])
def test_decimal_relative_time_unit_selection(delta, expected):
    assert decimal_relative_time(NOW - delta, NOW) == expected


def test_decimal_relative_time_ndigits_rounding():
    got = decimal_relative_time(NOW - timedelta(hours=34), NOW, ndigits=2)
    assert got == (1.42, 'days')
    got0 = decimal_relative_time(NOW - timedelta(hours=34), NOW, ndigits=0)
    assert got0[0] == 1.0


def test_decimal_relative_time_cardinalize_false_returns_base_name():
    got = decimal_relative_time(NOW - timedelta(days=1, seconds=3600), NOW,
                                cardinalize=False)
    assert got == (1.0, 'day')


def test_decimal_relative_time_timezone_aware_with_other():
    tz = timezone(timedelta(hours=9))
    d = datetime(2020, 1, 1, 12, 0, tzinfo=tz)
    other = datetime(2020, 1, 1, 15, 0, tzinfo=tz)
    assert decimal_relative_time(d, other) == (3.0, 'hours')


# ------------------------------------------------------------ relative_time

def test_relative_time_zero():
    assert relative_time(NOW, NOW, ndigits=1) == '0 seconds ago'


def test_relative_time_past_fractional():
    assert relative_time(NOW - timedelta(days=1, seconds=36000), NOW, ndigits=1) == '1.4 days ago'


def test_relative_time_future_singular():
    assert relative_time(NOW + timedelta(days=7), NOW, ndigits=1) == '1 week from now'


def test_relative_time_past_vs_future_phrase():
    assert relative_time(NOW - timedelta(hours=5), NOW) == '5 hours ago'
    assert relative_time(NOW + timedelta(hours=5), NOW) == '5 hours from now'


def test_relative_time_uses_absolute_value():
    out = relative_time(NOW + timedelta(minutes=30), NOW)
    assert out == '30 minutes from now'
    assert '-' not in out


def test_relative_time_rounds_with_ndigits_zero():
    assert relative_time(NOW - timedelta(hours=36), NOW) == '2 days ago'


def test_relative_time_singular_unit():
    assert relative_time(NOW - timedelta(hours=1), NOW) == '1 hour ago'
    assert relative_time(NOW - timedelta(days=1), NOW) == '1 day ago'


def test_relative_time_years():
    assert relative_time(NOW - timedelta(days=365 * 5), NOW) == '5 years ago'


def test_relative_time_default_format_drops_trailing_zero():
    out = relative_time(NOW - timedelta(minutes=30), NOW, ndigits=2)
    assert out == '30 minutes ago'


# ------------------------------------------------------------ dt_to_timestamp

def test_dt_to_timestamp_naive_epoch():
    assert dt_to_timestamp(datetime(1970, 1, 1)) == 0.0


def test_dt_to_timestamp_naive_is_treated_as_utc():
    assert dt_to_timestamp(datetime(1970, 1, 2)) == 86400.0
    assert dt_to_timestamp(datetime(2000, 1, 1)) == 946684800.0


def test_dt_to_timestamp_returns_float():
    assert isinstance(dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)), float)


def test_dt_to_timestamp_fraction():
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 500000)) == 1.5


def test_dt_to_timestamp_aware_utc():
    dt = datetime(2000, 1, 1, tzinfo=timezone.utc)
    assert dt_to_timestamp(dt) == 946684800.0


def test_dt_to_timestamp_aware_offset_is_respected():
    tz = timezone(timedelta(hours=1))
    assert dt_to_timestamp(datetime(1970, 1, 1, 1, 0, tzinfo=tz)) == 0.0
    tz = timezone(timedelta(hours=-5))
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, tzinfo=tz)) == 18000.0


def test_dt_to_timestamp_before_epoch_negative():
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 0)) == -60.0


def test_dt_to_timestamp_naive_vs_aware_same_instant():
    naive = datetime(2015, 6, 7, 8, 9, 10)
    aware = naive.replace(tzinfo=timezone.utc)
    assert dt_to_timestamp(naive) == dt_to_timestamp(aware)


class _NoOffsetTZ(tzinfo):
    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_tzinfo_with_none_offset_is_naive():
    dt = datetime(1970, 1, 2, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 86400.0


def test_dt_to_timestamp_roundtrip_with_fromtimestamp():
    ts = 1234567890
    dt = datetime.fromtimestamp(ts, timezone.utc)
    assert dt_to_timestamp(dt) == ts


# ----------------------------------------------------------------- strpdate

def test_strpdate_iso():
    assert strpdate('2016-02-14', '%Y-%m-%d') == date(2016, 2, 14)


def test_strpdate_custom_format():
    assert strpdate('26/12 (2015)', '%d/%m (%Y)') == date(2015, 12, 26)


def test_strpdate_ignores_time_fields():
    assert strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S') == date(2015, 12, 31)
    assert strpdate('20160101 00:00:00.001', '%Y%m%d %H:%M:%S.%f') == date(2016, 1, 1)


def test_strpdate_returns_plain_date_not_datetime():
    got = strpdate('2016-02-14 10:11:12', '%Y-%m-%d %H:%M:%S')
    assert type(got) is date


def test_strpdate_day_month_order_matters():
    assert strpdate('03/04/2020', '%d/%m/%Y') == date(2020, 4, 3)
    assert strpdate('03/04/2020', '%m/%d/%Y') == date(2020, 3, 4)


def test_strpdate_mismatch_raises():
    with pytest.raises(ValueError):
        strpdate('2016-02-14', '%d/%m/%Y')
    with pytest.raises(ValueError):
        strpdate('2016-02-30', '%Y-%m-%d')
```
