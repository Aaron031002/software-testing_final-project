```python
import calendar
from datetime import date, datetime, timedelta, timezone, tzinfo
from itertools import islice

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


# ---------------------------------------------------------------- daterange

def test_daterange_positive_step_excludes_stop():
    """DR-EP1"""
    assert list(daterange(date(2015, 12, 25), date(2016, 1, 1))) == [
        date(2015, 12, 25), date(2015, 12, 26), date(2015, 12, 27),
        date(2015, 12, 28), date(2015, 12, 29), date(2015, 12, 30),
        date(2015, 12, 31),
    ]
    assert list(daterange(date(2015, 12, 25), date(2016, 1, 1), step=2)) == [
        date(2015, 12, 25), date(2015, 12, 27), date(2015, 12, 29),
        date(2015, 12, 31),
    ]


def test_daterange_negative_step_excludes_stop():
    """DR-EP2"""
    assert list(daterange(date(2015, 12, 31), date(2015, 12, 25), step=-1)) == [
        date(2015, 12, 31), date(2015, 12, 30), date(2015, 12, 29),
        date(2015, 12, 28), date(2015, 12, 27), date(2015, 12, 26),
    ]
    assert list(daterange(date(2015, 12, 31), date(2015, 12, 25), step=-2)) == [
        date(2015, 12, 31), date(2015, 12, 29), date(2015, 12, 27),
    ]


def test_daterange_timedelta_step():
    """DR-EP3"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 10),
                          step=timedelta(days=3))) == [
        date(2020, 1, 1), date(2020, 1, 4), date(2020, 1, 7),
    ]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 30),
                          step=timedelta(weeks=1))) == [
        date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15),
        date(2020, 1, 22), date(2020, 1, 29),
    ]


def test_daterange_tuple_step():
    """DR-EP4"""
    # docstring example: monthly, inclusive
    assert list(daterange(date(2017, 5, 1), date(2017, 8, 1),
                          step=(0, 1, 0), inclusive=True)) == [
        date(2017, 5, 1), date(2017, 6, 1), date(2017, 7, 1),
        date(2017, 8, 1),
    ]
    # yearly
    assert list(daterange(date(2015, 3, 1), date(2018, 3, 1),
                          step=(1, 0, 0))) == [
        date(2015, 3, 1), date(2016, 3, 1), date(2017, 3, 1),
    ]
    # month and day combined
    assert list(daterange(date(2020, 1, 1), date(2020, 4, 30),
                          step=(0, 1, 1))) == [
        date(2020, 1, 1), date(2020, 2, 2), date(2020, 3, 3),
        date(2020, 4, 4),
    ]


def test_daterange_stop_none_is_infinite():
    """DR-EP5"""
    assert list(islice(daterange(date(2020, 1, 30), None), 3)) == [
        date(2020, 1, 30), date(2020, 1, 31), date(2020, 2, 1),
    ]
    assert list(islice(daterange(date(2020, 1, 1), None, step=7), 3)) == [
        date(2020, 1, 1), date(2020, 1, 8), date(2020, 1, 15),
    ]
    assert list(islice(daterange(date(2020, 3, 1), None, step=-1), 3)) == [
        date(2020, 3, 1), date(2020, 2, 29), date(2020, 2, 28),
    ]
    # really endless: can take many more than a bounded range would give
    assert len(list(islice(daterange(date(2020, 1, 1), None), 1000))) == 1000


def test_daterange_start_not_date_raises_type_error():
    """DR-EP6"""
    with pytest.raises(TypeError):
        list(daterange('2020-01-01', date(2020, 1, 2)))
    with pytest.raises(TypeError):
        list(daterange(None, date(2020, 1, 2)))
    with pytest.raises(TypeError):
        list(daterange(20200101, date(2020, 1, 2)))


def test_daterange_stop_not_date_raises_type_error():
    """DR-EP7"""
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), '2020-01-02'))
    with pytest.raises(TypeError):
        list(daterange(date(2020, 1, 1), 5))


def test_daterange_non_advancing_step_raises_value_error():
    """DR-EP8"""
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=0))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=0,
                       inclusive=True))
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 1, 10),
                       step=timedelta(0)))
    with pytest.raises(ValueError):
        list(islice(daterange(date(2020, 1, 1), None, step=0), 5))
    # January has 31 days: +1 month -31 days returns to the start
    with pytest.raises(ValueError):
        list(daterange(date(2020, 1, 1), date(2020, 12, 31),
                       step=(0, 1, -31)))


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
    start = date(2015, 12, 25)
    assert list(daterange(start, date(2015, 12, 26))) == [start]
    assert list(daterange(start, start + timedelta(days=1),
                          inclusive=False)) == [start]


def test_daterange_inclusive_step_lands_on_stop():
    """DR-BV3"""
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5),
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 3),
        date(2020, 1, 4), date(2020, 1, 5),
    ]
    assert list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=2,
                          inclusive=True)) == [
        date(2020, 1, 1), date(2020, 1, 3), date(2020, 1, 5),
    ]
    assert list(daterange(date(2020, 1, 5), date(2020, 1, 1), step=-2,
                          inclusive=True)) == [
        date(2020, 1, 5), date(2020, 1, 3), date(2020, 1, 1),
    ]
    # the exclusive form of the same range leaves stop out
    assert date(2020, 1, 5) not in list(
        daterange(date(2020, 1, 1), date(2020, 1, 5), step=2))


def test_daterange_inclusive_step_misses_stop_by_one_day():
    """DR-BV4"""
    stop = date(2020, 1, 4)
    fwd = list(daterange(date(2020, 1, 1), stop, step=2, inclusive=True))
    assert fwd == [date(2020, 1, 1), date(2020, 1, 3)]
    assert stop not in fwd
    assert all(d <= stop for d in fwd)

    stop = date(2020, 1, 1)
    back = list(daterange(date(2020, 1, 4), stop, step=-2, inclusive=True))
    assert back == [date(2020, 1, 4), date(2020, 1, 2)]
    assert stop not in back
    assert all(d >= stop for d in back)


def test_daterange_month_step_from_day_31_clamps_to_month_end():
    """DR-BV5"""
    # non-leap year: every date is valid, one per consecutive month
    result = list(daterange(date(2021, 1, 31), date(2021, 6, 1),
                            step=(0, 1, 0)))
    assert len(result) == 5
    assert result[0] == date(2021, 1, 31)
    assert result[1] == date(2021, 2, 28)
    assert [d.month for d in result] == [1, 2, 3, 4, 5]
    for d in result:
        assert d.day <= calendar.monthrange(d.year, d.month)[1]
    # leap year: clamps to Feb 29
    assert list(daterange(date(2020, 1, 31), date(2020, 3, 15),
                          step=(0, 1, 0))) == [
        date(2020, 1, 31), date(2020, 2, 29),
    ]


def test_daterange_daily_across_feb_28_leap_and_common_year():
    """DR-BV6"""
    assert list(daterange(date(2020, 2, 27), date(2020, 3, 2))) == [
        date(2020, 2, 27), date(2020, 2, 28), date(2020, 2, 29),
        date(2020, 3, 1),
    ]
    assert list(daterange(date(2021, 2, 27), date(2021, 3, 2))) == [
        date(2021, 2, 27), date(2021, 2, 28), date(2021, 3, 1),
    ]


def test_daterange_monthly_across_december_increments_year():
    """DR-BV7"""
    assert list(daterange(date(2020, 11, 15), date(2021, 2, 16),
                          step=(0, 1, 0))) == [
        date(2020, 11, 15), date(2020, 12, 15), date(2021, 1, 15),
        date(2021, 2, 15),
    ]
    # backwards across January to December decrements the year
    assert list(daterange(date(2021, 2, 15), date(2020, 11, 1),
                          step=(0, -1, 0))) == [
        date(2021, 2, 15), date(2021, 1, 15), date(2020, 12, 15),
        date(2020, 11, 15),
    ]


# ----------------------------------------------------------------- isoparse

def test_isoparse_naive_roundtrip():
    """IP-EP1"""
    dt = datetime(2020, 5, 17, 13, 45, 30, 123456)
    result = isoparse(dt.isoformat())
    assert result == dt
    assert result.tzinfo is None
    dt2 = datetime(2020, 5, 17, 13, 45, 30)
    assert isoparse(dt2.isoformat()) == dt2
    assert isoparse('1970-01-01T00:00:00') == datetime(1970, 1, 1, 0, 0)


def test_isoparse_z_suffix_is_utc():
    """IP-EP2"""
    result = isoparse('2020-05-17T13:45:30Z')
    assert result.tzinfo == timezone.utc
    assert result.utcoffset() == timedelta(0)
    assert result == datetime(2020, 5, 17, 13, 45, 30, tzinfo=timezone.utc)
    assert (result.hour, result.minute, result.second) == (13, 45, 30)


def test_isoparse_numeric_offsets():
    """IP-EP3"""
    plus = isoparse('2020-05-17T13:45:30+05:30')
    assert plus.utcoffset() == timedelta(hours=5, minutes=30)
    assert plus.hour == 13
    assert plus == datetime(2020, 5, 17, 13, 45, 30,
                            tzinfo=timezone(timedelta(hours=5, minutes=30)))

    minus = isoparse('2020-05-17T13:45:30-0800')
    assert minus.utcoffset() == timedelta(hours=-8)
    assert minus.hour == 13
    assert minus == datetime(2020, 5, 17, 13, 45, 30,
                             tzinfo=timezone(timedelta(hours=-8)))

    # aware isoformat output round-trips
    aware = datetime(2020, 5, 17, 13, 45, 30, 123456,
                     tzinfo=timezone(timedelta(hours=-3, minutes=-30)))
    assert isoparse(aware.isoformat()) == aware
    assert isoparse(aware.isoformat()).utcoffset() == timedelta(hours=-3,
                                                                 minutes=-30)


def test_isoparse_invalid_text_raises_value_error():
    """IP-EP4"""
    with pytest.raises(ValueError):
        isoparse('garbage')
    with pytest.raises(ValueError):
        isoparse('')


def test_isoparse_fraction_digit_counts():
    """IP-BV1"""
    assert isoparse('1970-01-01T00:00:00.851') == datetime(
        1970, 1, 1, 0, 0, 0, 851000)
    assert isoparse('1970-01-01T00:00:00.851').microsecond == 851000
    assert isoparse('1970-01-01T00:00:00.123456').microsecond == 123456
    assert isoparse('1970-01-01T00:00:00.5').microsecond == 500000
    assert isoparse('1970-01-01T00:00:00.000001').microsecond == 1


def test_isoparse_fraction_beyond_microseconds_truncated():
    """IP-BV2"""
    assert isoparse('1970-01-01T00:00:00.1234567').microsecond == 123456
    assert isoparse('1970-01-01T00:00:00.123456789').microsecond == 123456
    # truncated, not rounded
    assert isoparse('1970-01-01T00:00:00.9999999').microsecond == 999999


def test_isoparse_timezone_offset_extremes():
    """IP-BV3"""
    zero = isoparse('2020-05-17T13:45:30+00:00')
    assert zero.tzinfo is not None
    assert zero.utcoffset() == timedelta(0)

    high = isoparse('2020-05-17T13:45:30+23:59')
    assert high.utcoffset() == timedelta(hours=23, minutes=59)

    low = isoparse('2020-05-17T13:45:30-23:59')
    assert low.utcoffset() == -timedelta(hours=23, minutes=59)


def test_isoparse_timezone_offset_with_seconds():
    """IP-BV4"""
    result = isoparse('2020-05-17T13:45:30+05:30:15')
    assert result.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    assert result.hour == 13
    assert result.second == 30


def test_isoparse_time_of_day_upper_boundary():
    """IP-BV5"""
    assert isoparse('2020-01-01T23:59:59') == datetime(2020, 1, 1, 23, 59, 59)
    with pytest.raises(ValueError):
        isoparse('2020-01-01T24:00:00')


# --------------------------------------------------------- parse_timedelta

@pytest.mark.parametrize('text, expected', [
    ('2w', timedelta(weeks=2)),
    ('3d', timedelta(days=3)),
    ('4h', timedelta(hours=4)),
    ('5m', timedelta(minutes=5)),
    ('6s', timedelta(seconds=6)),
])
def test_parse_timedelta_single_abbreviations(text, expected):
    """PT-EP1"""
    assert parse_timedelta(text) == expected


def test_parse_timedelta_combined_abbreviations():
    """PT-EP1"""
    assert parse_timedelta('1d 2h 3.5m 0s') == timedelta(days=1, seconds=7410)
    assert parse_timedelta('1w 1d 1h 1m 1s') == timedelta(
        weeks=1, days=1, hours=1, minutes=1, seconds=1)


def test_parse_timedelta_full_words_and_whitespace():
    """PT-EP2"""
    assert parse_timedelta('2 weeks 1 day') == timedelta(days=15)
    assert parse_timedelta('2 hours 3 minutes 4 seconds') == timedelta(
        hours=2, minutes=3, seconds=4)


def test_parse_timedelta_decimal_values():
    """PT-EP3"""
    assert parse_timedelta('3.5m') == timedelta(seconds=210)
    assert parse_timedelta('.5h') == timedelta(minutes=30)
    assert parse_timedelta('1.5d') == timedelta(hours=36)


def test_parse_timedelta_negative_values():
    """PT-EP4"""
    assert parse_timedelta('-1.5 weeks 3m 20s') == timedelta(
        days=-11, seconds=43400)
    assert parse_timedelta('-2h') == timedelta(hours=-2)
    # only the signed term is negative
    assert parse_timedelta('-2h 30m') == timedelta(hours=-2, minutes=30)


@pytest.mark.parametrize('text', ['5 years', '3x'])
def test_parse_timedelta_unknown_unit_raises(text):
    """PT-EP5"""
    with pytest.raises(ValueError):
        parse_timedelta(text)


@pytest.mark.parametrize('text', ['abc', '5', 'hello world'])
def test_parse_timedelta_no_value_and_unit_raises(text):
    """PT-EP6"""
    with pytest.raises(ValueError):
        parse_timedelta(text)


def test_parse_timedelta_empty_and_whitespace_is_zero():
    """PT-BV1"""
    assert parse_timedelta('') == timedelta(0)
    assert parse_timedelta('   ') == timedelta(0)
    assert parse_timedelta(' \t\n ') == timedelta(0)


def test_parse_timedelta_zero_values():
    """PT-BV2"""
    assert parse_timedelta('0s') == timedelta(0)
    assert parse_timedelta('0.0d') == timedelta(0)


def test_parse_timedelta_scientific_notation():
    """PT-BV3"""
    assert parse_timedelta('1e3s') == timedelta(seconds=1000)


# ----------------------------------------------- decimal_relative_time

_BASE = datetime(2020, 6, 15, 12, 0, 0)


@pytest.mark.parametrize('delta, expected', [
    (timedelta(seconds=45), (45.0, 'seconds')),
    (timedelta(minutes=5), (5.0, 'minutes')),
    (timedelta(hours=2), (2.0, 'hours')),
    (timedelta(days=3), (3.0, 'days')),
    (timedelta(days=14), (2.0, 'weeks')),
])
def test_decimal_relative_time_d_before_other_is_positive(delta, expected):
    """DT-EP1"""
    assert decimal_relative_time(_BASE - delta, _BASE) == expected


@pytest.mark.parametrize('delta, expected', [
    (timedelta(seconds=45), (-45.0, 'seconds')),
    (timedelta(minutes=5), (-5.0, 'minutes')),
    (timedelta(hours=2), (-2.0, 'hours')),
    (timedelta(days=3), (-3.0, 'days')),
    (timedelta(days=14), (-2.0, 'weeks')),
])
def test_decimal_relative_time_d_after_other_is_negative(delta, expected):
    """DT-EP2"""
    assert decimal_relative_time(_BASE + delta, _BASE) == expected


def test_decimal_relative_time_cardinalize_false_keeps_singular():
    """DT-EP3"""
    assert decimal_relative_time(_BASE - timedelta(days=3), _BASE,
                                 cardinalize=False) == (3.0, 'day')
    assert decimal_relative_time(_BASE - timedelta(hours=2), _BASE,
                                 cardinalize=False) == (2.0, 'hour')
    assert decimal_relative_time(_BASE - timedelta(seconds=30), _BASE,
                                 cardinalize=False) == (30.0, 'second')
    assert decimal_relative_time(_BASE + timedelta(days=3), _BASE,
                                 cardinalize=False) == (-3.0, 'day')
    # default pluralises
    assert decimal_relative_time(_BASE - timedelta(days=3), _BASE) == (
        3.0, 'days')


def test_decimal_relative_time_other_none_naive_uses_utc_now():
    """DT-EP4"""
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    value, unit = decimal_relative_time(utc_now - timedelta(minutes=30))
    assert (value, unit) == (30.0, 'minutes')

    value, unit = decimal_relative_time(utc_now + timedelta(minutes=30))
    assert (value, unit) == (-30.0, 'minutes')


def test_decimal_relative_time_other_none_aware_does_not_raise():
    """DT-EP4"""
    tz = timezone(timedelta(hours=-7))
    aware = datetime.now(tz) - timedelta(minutes=30)
    assert decimal_relative_time(aware) == (30.0, 'minutes')

    tz2 = timezone(timedelta(hours=9))
    aware2 = datetime.now(tz2) - timedelta(hours=2)
    assert decimal_relative_time(aware2) == (2.0, 'hours')


def test_decimal_relative_time_zero_difference():
    """DT-BV1"""
    assert decimal_relative_time(_BASE, _BASE) == (0.0, 'seconds')
    assert decimal_relative_time(_BASE, _BASE, cardinalize=False)[0] == 0.0


def test_decimal_relative_time_exactly_one_unit_is_singular():
    """DT-BV2"""
    assert decimal_relative_time(_BASE - timedelta(seconds=1),
                                 _BASE) == (1.0, 'second')
    assert decimal_relative_time(_BASE - timedelta(hours=1),
                                 _BASE) == (1.0, 'hour')
    assert decimal_relative_time(_BASE - timedelta(days=1),
                                 _BASE) == (1.0, 'day')
    assert decimal_relative_time(_BASE + timedelta(days=1),
                                 _BASE) == (-1.0, 'day')


def test_decimal_relative_time_ndigits_rounding():
    """DT-BV3"""
    other = _BASE - timedelta(days=900)
    assert decimal_relative_time(_BASE, other, ndigits=1) == (-2.5, 'years')
    assert decimal_relative_time(_BASE, other, ndigits=0) == (-2.0, 'years')
    assert decimal_relative_time(_BASE, other) == (-2.0, 'years')


def test_decimal_relative_time_unit_switch_points():
    """DT-BV4"""
    assert decimal_relative_time(_BASE - timedelta(seconds=59),
                                 _BASE) == (59.0, 'seconds')
    assert decimal_relative_time(_BASE - timedelta(seconds=60),
                                 _BASE) == (1.0, 'minute')
    assert decimal_relative_time(_BASE - timedelta(seconds=61),
                                 _BASE) == (1.0, 'minute')
    assert decimal_relative_time(_BASE - timedelta(minutes=59),
                                 _BASE) == (59.0, 'minutes')
    assert decimal_relative_time(_BASE - timedelta(minutes=60),
                                 _BASE) == (1.0, 'hour')


# ------------------------------------------------------------ relative_time

def test_relative_time_past_ends_with_ago():
    """RT-EP1"""
    assert relative_time(_BASE - timedelta(days=3), _BASE) == '3 days ago'
    assert relative_time(_BASE - timedelta(hours=5), _BASE) == '5 hours ago'
    assert relative_time(_BASE - timedelta(minutes=10),
                         _BASE) == '10 minutes ago'


def test_relative_time_future_ends_with_from_now_without_sign():
    """RT-EP2"""
    result = relative_time(_BASE + timedelta(days=3), _BASE)
    assert result == '3 days from now'
    assert '-' not in result
    assert relative_time(_BASE + timedelta(hours=5),
                         _BASE) == '5 hours from now'


def test_relative_time_zero_difference():
    """RT-BV1"""
    assert relative_time(_BASE, _BASE) == '0 seconds ago'
    assert relative_time(_BASE, _BASE, ndigits=1) == '0 seconds ago'


def test_relative_time_singular_and_plural():
    """RT-BV2"""
    assert relative_time(_BASE - timedelta(days=1), _BASE) == '1 day ago'
    assert relative_time(_BASE - timedelta(days=2), _BASE) == '2 days ago'
    assert relative_time(_BASE - timedelta(hours=1), _BASE) == '1 hour ago'
    assert relative_time(_BASE - timedelta(hours=2), _BASE) == '2 hours ago'
    assert relative_time(_BASE + timedelta(days=1),
                         _BASE) == '1 day from now'
    assert relative_time(_BASE + timedelta(days=2),
                         _BASE) == '2 days from now'


def test_relative_time_ndigits_integer_value_has_no_decimal_point():
    """RT-BV3"""
    assert relative_time(_BASE + timedelta(days=7), _BASE,
                         ndigits=1) == '1 week from now'
    assert relative_time(_BASE - timedelta(days=2), _BASE,
                         ndigits=1) == '2 days ago'
    # a genuinely fractional value keeps its digit
    assert relative_time(_BASE - timedelta(days=1, seconds=36000), _BASE,
                         ndigits=1) == '1.4 days ago'


# ---------------------------------------------------------- dt_to_timestamp

class _NoOffsetTZ(tzinfo):
    """A tzinfo whose utcoffset() is None, so datetimes using it are naive."""

    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return None


def test_dt_to_timestamp_naive_is_utc():
    """TS-EP1"""
    assert dt_to_timestamp(datetime(2000, 1, 1, 12, 0, 0)) == 946728000.0
    assert dt_to_timestamp(datetime(2000, 1, 1, 0, 0, 0)) == 946684800.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0)) == 0.0


def test_dt_to_timestamp_aware_non_utc_converted():
    """TS-EP2"""
    plus2 = timezone(timedelta(hours=2))
    assert dt_to_timestamp(
        datetime(2000, 1, 1, 12, 0, 0, tzinfo=plus2)) == 946720800.0
    minus5 = timezone(timedelta(hours=-5))
    assert dt_to_timestamp(
        datetime(1970, 1, 1, 0, 0, 0, tzinfo=minus5)) == 18000.0
    assert dt_to_timestamp(
        datetime(1970, 1, 1, 5, 30, tzinfo=timezone(
            timedelta(hours=5, minutes=30)))) == 0.0
    assert dt_to_timestamp(
        datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)) == 946728000.0


def test_dt_to_timestamp_tzinfo_with_none_offset_treated_as_naive():
    """TS-EP3"""
    dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=_NoOffsetTZ())
    assert dt.utcoffset() is None
    assert dt_to_timestamp(dt) == 946728000.0


def test_dt_to_timestamp_around_epoch():
    """TS-BV1"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0)) == 0.0
    assert dt_to_timestamp(datetime(1969, 12, 31, 23, 59, 59)) == -1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1)) == 1.0
    assert dt_to_timestamp(datetime(1970, 1, 1, tzinfo=timezone.utc)) == 0.0
    assert dt_to_timestamp(
        datetime(1969, 12, 31, 23, 59, 59, tzinfo=timezone.utc)) == -1.0


def test_dt_to_timestamp_keeps_microseconds():
    """TS-BV2"""
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 0, 1)) == 1e-06
    assert dt_to_timestamp(datetime(1970, 1, 1, 0, 0, 1, 500000)) == 1.5
    assert dt_to_timestamp(
        datetime(1970, 1, 1, 0, 0, 0, 1, tzinfo=timezone.utc)) == 1e-06


# ------------------------------------------------------------------ strpdate

def test_strpdate_returns_date_not_datetime():
    """SD-EP1"""
    result = strpdate('2016-02-14', '%Y-%m-%d')
    assert result == date(2016, 2, 14)
    assert type(result) is date
    assert not isinstance(result, datetime)
    assert strpdate('26/12 (2015)', '%d/%m (%Y)') == date(2015, 12, 26)


def test_strpdate_ignores_time_fields():
    """SD-EP2"""
    result = strpdate('20151231 23:59:59', '%Y%m%d %H:%M:%S')
    assert result == date(2015, 12, 31)
    assert type(result) is date
    assert strpdate('20160101 00:00:00.001',
                    '%Y%m%d %H:%M:%S.%f') == date(2016, 1, 1)


def test_strpdate_mismatched_string_raises_value_error():
    """SD-EP3"""
    with pytest.raises(ValueError):
        strpdate('not a date', '%Y-%m-%d')
    with pytest.raises(ValueError):
        strpdate('2016/02/14', '%Y-%m-%d')


def test_strpdate_leap_day_validity():
    """SD-BV1"""
    assert strpdate('2016-02-29', '%Y-%m-%d') == date(2016, 2, 29)
    with pytest.raises(ValueError):
        strpdate('2015-02-29', '%Y-%m-%d')


def test_strpdate_end_of_day_does_not_roll_over():
    """SD-BV2"""
    assert strpdate('20161231 23:59:59.999999',
                    '%Y%m%d %H:%M:%S.%f') == date(2016, 12, 31)
    assert strpdate('2016-02-28 23:59:59.999999',
                    '%Y-%m-%d %H:%M:%S.%f') == date(2016, 2, 28)
```
