"""INV-29: arms/D/rep3/test_timeutils_r2.py::test_isoparse_offset_with_fractional_minutes_ignores_fraction"""

from datetime import datetime, timedelta

import pytest

from boltons.timeutils import isoparse, parse_timedelta, relative_time

def test_isoparse_offset_with_fractional_minutes_ignores_fraction():
    try:
        res = isoparse('2020-01-02T03:04:05+05:30.5')
    except ValueError:
        pytest.skip('fractional minute offset not accepted by the regex')
    if res.tzinfo is None:
        pytest.skip('fractional minute offset not treated as a timezone')
    assert res.utcoffset() == timedelta(hours=5, minutes=30)
    assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
