```python
import re
from datetime import date, datetime, timedelta, timezone

import pytest

import boltons.timeutils as timeutils
from boltons.timeutils import (
    daterange,
    decimal_relative_time,
    parse_timedelta,
    relative_time,
)


def _exact(message):
    return "^" + re.escape(message) + "$"


# ---------------------------------------------------------------- daterange

def test_daterange_start_type_error_message():
    with pytest.raises(TypeError,
                       match=_exact("start expected datetime.date instance")):
        list(daterange("2020-01-01", date(2020, 1, 5)))


def test_daterange_stop_type_error_message():
    with pytest.raises(
            TypeError,
            match=_exact("stop expected datetime.date instance or None")):
        list(daterange(date(2020, 1, 1), 5))


def test_daterange_bad_step_type_message():
    with pytest.raises(
            ValueError,
            match=_exact("step expected int, timedelta, or tuple"
                         " (year, month, day), not: 1.5")):
        list(daterange(date(2020, 1, 1), date(2020, 1, 5), step=1.5))


def test_daterange_probe_step_does_not_advance_message():
    start = date(2015, 1, 1)
    stop = date(2015, 6, 1)
    with pytest.raises(ValueError,
                       match=_exact("step does not advance: 0")):
        list(daterange(start, stop, step=0))
    with pytest.raises(ValueError,
                       match=_exact("step does not advance: (0, 1, -31)")):
        list(daterange(start, stop, step=(0, 1, -31)))


def test_daterange_step_stalls_midway_message():
    # Jan 30 -> Feb 28 (clamped) -> minus 28 days = Jan 31; from Jan 31 the
    # same step lands on Jan 31 again, so the sequence stalls after two items.
    got = []
    with pytest.raises(
            ValueError,
            match=_exact("step does not advance: (0, 1, -28)")):
        for d in daterange(date(2021, 1, 30), date(2021, 6, 1),
                           step=(0, 1, -28)):
            got.append(d)
    assert got == [date(2021, 1, 30), date(2021, 1, 31)]


# ------------------------------------------------- decimal / relative time

def test_decimal_relative_time_default_ndigits_is_zero():
    base = datetime(2020, 1, 1, 12, 0, 0)
    d = base - timedelta(days=1, hours=10)
    assert decimal_relative_time(d, base) == (1.0, 'day')


def test_relative_time_default_ndigits_is_zero():
    base = datetime(2020, 1, 1, 12, 0, 0)
    d = base - timedelta(days=1, hours=10)
    assert relative_time(d, base) == '1 day ago'


def test_decimal_relative_time_default_other_uses_utc(monkeypatch):
    real_dt = datetime

    class FakeDT(real_dt):
        @classmethod
        def now(cls, tz=None):
            base = real_dt(2020, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
            if tz is None:
                # simulate a local clock five hours ahead of UTC
                return (base + timedelta(hours=5)).replace(tzinfo=None)
            return base.astimezone(tz)

    monkeypatch.setattr(timeutils, "datetime", FakeDT)
    result = decimal_relative_time(real_dt(2020, 1, 1, 10, 0, 0))
    assert result == (2.0, 'hours')


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_unknown_unit_message():
    with pytest.raises(ValueError,
                       match=r"^invalid time unit 'x', expected one of "):
        parse_timedelta('3x')


def test_parse_timedelta_invalid_value_message():
    with pytest.raises(
            ValueError,
            match=r"^invalid time value for unit 'd': "):
        parse_timedelta('d')


def test_parse_timedelta_no_value_and_unit_message():
    with pytest.raises(
            ValueError,
            match=_exact("no time value and unit found in '!!!'")):
        parse_timedelta('!!!')
```
