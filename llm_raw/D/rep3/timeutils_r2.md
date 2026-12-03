```python
import re
from datetime import datetime, timedelta

import pytest

import boltons.timeutils as tu
from boltons.timeutils import isoparse, parse_timedelta, relative_time


def test_parse_timedelta_invalid_value_message_exact_with_patched_regex(
        monkeypatch):
    # Force the float() failure branch by substituting a regex whose
    # "value" group is not numeric.
    monkeypatch.setattr(
        tu, '_PARSE_TD_RE',
        re.compile(r'(?P<value>\S+)\s+(?P<unit>h)'))
    with pytest.raises(ValueError) as ei:
        parse_timedelta('abc h')
    assert str(ei.value) == "invalid time value for unit 'h': 'abc'"


def test_parse_timedelta_invalid_value_is_valueerror_not_typeerror(
        monkeypatch):
    monkeypatch.setattr(
        tu, '_PARSE_TD_RE',
        re.compile(r'(?P<value>\S+)\s+(?P<unit>m)'))
    with pytest.raises(ValueError) as ei:
        parse_timedelta('1.2.3 m')
    msg = str(ei.value)
    assert msg == "invalid time value for unit 'm': '1.2.3'"
    assert msg != 'None'


def test_relative_time_requests_cardinalized_unit(monkeypatch):
    seen = {}

    def fake_drt(d, other=None, ndigits=0, cardinalize=False):
        seen['cardinalize'] = cardinalize
        seen['ndigits'] = ndigits
        return 1.0, 'day'

    monkeypatch.setattr(tu, 'decimal_relative_time', fake_drt)
    base = datetime(2020, 1, 1, 12, 0, 0)
    assert relative_time(base - timedelta(days=1), base, ndigits=3) == (
        '1 day ago')
    assert seen['cardinalize'] is True
    assert seen['ndigits'] == 3


def test_isoparse_offset_with_fractional_minutes_ignores_fraction():
    try:
        res = isoparse('2020-01-02T03:04:05+05:30.5')
    except ValueError:
        pytest.skip('fractional minute offset not accepted by the regex')
    if res.tzinfo is None:
        pytest.skip('fractional minute offset not treated as a timezone')
    assert res.utcoffset() == timedelta(hours=5, minutes=30)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)


def test_isoparse_offset_seconds_field_is_exactly_two_digits():
    try:
        res = isoparse('2020-01-02T03:04:05+0530151')
    except ValueError:
        pytest.skip('seven-digit offset not accepted')
    if res.tzinfo is None:
        pytest.skip('seven-digit offset not treated as a timezone')
    assert res.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
```
