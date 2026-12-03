"""INV-18: arms/B/rep3/test_timeutils.py::test_parse_timedelta_units[1h30m-expected13]"""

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
