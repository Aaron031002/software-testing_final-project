"""INV-19: arms/C/rep2/test_timeutils.py::test_daterange_monthly_across_year_end"""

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

def test_daterange_monthly_across_year_end():
    """DR-BV7"""
    result = list(daterange(date(2020, 11, 15), date(2021, 3, 1),
                            step=(0, 1, 0)))
    assert result == [date(2020, 11, 15), date(2020, 12, 15),
                      date(2021, 1, 15), date(2021, 2, 15)]
    # 12 months is one year
    assert list(daterange(date(2020, 12, 1), date(2022, 6, 1),
                          step=(0, 12, 0))) == [
        date(2020, 12, 1), date(2021, 12, 1)]
    # going backwards over January to December
    assert list(daterange(date(2021, 2, 10), date(2020, 11, 1),
                          step=(0, -1, 0))) == [
        date(2021, 2, 10), date(2021, 1, 10), date(2020, 12, 10)]
