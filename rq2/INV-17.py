"""INV-17: arms/B/rep3/test_timeutils.py::test_decimal_relative_time_unit_selection[delta8-expected8]"""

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
