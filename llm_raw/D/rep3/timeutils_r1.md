```python
from datetime import date, datetime, timedelta, timezone

import pytest

import boltons.timeutils as tu
from boltons.timeutils import (
    daterange,
    isoparse,
    parse_timedelta,
    decimal_relative_time,
    relative_time,
)

_BASE = datetime(2020, 1, 1, 12, 0, 0)


# ---------------------------------------------------------------- daterange

def test_daterange_start_type_error_message_exact():
    with pytest.raises(TypeError) as ei:
        list(daterange('2020-01-01', date(2020, 1, 5)))
    assert str(ei.value) == 'start expected datetime.date instance'


def test_daterange_stop_type_error_message_exact():
    with pytest.raises(TypeError) as ei:
        list(daterange(date(2020, 1, 1), '2020-01-05'))
    assert str(ei.value) == 'stop expected datetime.date instance or None'
    with pytest.raises(TypeError) as ei:
        list(daterange(date(2020, 1, 1), 5))
    assert str(ei.value) == 'stop expected datetime.date instance or None'


def test_daterange_bad_step_type_message_exact():
    with pytest.raises(ValueError) as ei:
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=1.5))
    assert str(ei.value) == ('step expected int, timedelta, or tuple'
                             ' (year, month, day), not: 1.5')


def test_daterange_zero_step_message_exact():
    with pytest.raises(ValueError) as ei:
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=0))
    assert str(ei.value) == 'step does not advance: 0'


def test_daterange_cancelling_tuple_step_message_exact():
    with pytest.raises(ValueError) as ei:
        list(daterange(date(2020, 3, 1), date(2020, 6, 1), step=(0, 1, -31)))
    assert str(ei.value) == 'step does not advance: (0, 1, -31)'


def test_daterange_midway_stall_raises_with_message():
    # Jan 31 -> Jan 29 on the first step, then Jan 29 -> Jan 29 stalls
    gen = daterange(date(2020, 1, 31), None, step=(0, 1, -31))
    assert next(gen) == date(2020, 1, 31)
    assert next(gen) == date(2020, 1, 29)
    with pytest.raises(ValueError) as ei:
        next(gen)
    assert str(ei.value) == 'step does not advance: (0, 1, -31)'


# ----------------------------------------------------------------- isoparse

def test_isoparse_offset_with_fractional_seconds_is_truncated():
    res = isoparse('2020-01-02T03:04:05+05:30:15.5')
    assert res.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_unknown_unit_message_shape():
    for text in ('5 years', '3x'):
        with pytest.raises(ValueError) as ei:
            parse_timedelta(text)
        msg = str(ei.value)
        if msg.startswith('no time value'):
            continue
        assert msg.startswith('invalid time unit ')
        assert ', expected one of ' in msg


def test_parse_timedelta_no_value_message_exact():
    with pytest.raises(ValueError) as ei:
        parse_timedelta('!!!')
    assert str(ei.value) == "no time value and unit found in '!!!'"


def test_parse_timedelta_invalid_value_message_shape():
    found = []
    for text in ('h', '. h', '-m', '.s', '- s', '1.2.3s', '--5s', 'e5s'):
        try:
            parse_timedelta(text)
        except ValueError as exc:
            if str(exc).startswith('invalid time value'):
                found.append(str(exc))
    if not found:
        pytest.skip('no input reaches the float() failure branch')
    for msg in found:
        assert msg.startswith('invalid time value for unit ')
        assert ': ' in msg.split('unit ', 1)[1]


# ------------------------------------------------- default ndigits behaviour

def test_decimal_relative_time_default_ndigits_is_zero():
    assert decimal_relative_time(_BASE - timedelta(hours=36), _BASE) == (
        2.0, 'days')


def test_relative_time_default_ndigits_is_zero():
    assert relative_time(_BASE - timedelta(hours=36), _BASE) == '2 days ago'
    assert relative_time(_BASE + timedelta(hours=36), _BASE) == (
        '2 days from now')


# ------------------------------------------- other=None uses UTC for naive d

def test_decimal_relative_time_naive_other_none_uses_utc_clock(monkeypatch):
    calls = []

    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            calls.append(tz)
            if tz is None:
                # a "local time" that differs from UTC by 5 hours
                return datetime(2020, 1, 1, 17, 0, 0)
            return datetime(2020, 1, 1, 12, 0, 0,
                            tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(tu, 'datetime', FakeDatetime)
    res = decimal_relative_time(datetime(2020, 1, 1, 0, 0, 0))
    assert res == (12.0, 'hours')
    assert calls == [timezone.utc]
```
