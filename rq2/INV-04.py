"""INV-04: arms/B/rep1/test_timeutils.py::test_daterange_tuple_step_applies_months_then_days"""

import itertools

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

def test_daterange_tuple_step_applies_months_then_days():
    got = list(itertools.islice(daterange(date(2015, 1, 1), None, step=(0, 1, 1)), 4))
    assert got == [date(2015, 1, 1), date(2015, 2, 2),
                   date(2015, 3, 3), date(2015, 4, 3)]
