"""INV-11: arms/B/rep2/test_timeutils.py::test_parse_timedelta_combined_units"""

from datetime import date, datetime, timedelta, timezone, tzinfo

from boltons.timeutils import (
    daterange,
    decimal_relative_time,
    dt_to_timestamp,
    isoparse,
    parse_timedelta,
    relative_time,
    strpdate,
)

def test_parse_timedelta_combined_units():
    assert parse_timedelta("1w 1d 1h 1m 1s") == timedelta(
        weeks=1, days=1, hours=1, minutes=1, seconds=1)
    assert parse_timedelta("1h30m") == timedelta(hours=1, minutes=30)
