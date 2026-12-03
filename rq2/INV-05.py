"""INV-05: arms/B/rep1/test_timeutils.py::test_parse_timedelta_values[10d5s-expected14]"""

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
