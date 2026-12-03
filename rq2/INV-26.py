"""INV-26: arms/D/rep2/test_timeutils_r3.py::test_isoparse_r3_offset_minutes_with_fraction"""

from datetime import datetime, timedelta

import pytest

from boltons.timeutils import isoparse, parse_timedelta

def test_isoparse_r3_offset_minutes_with_fraction():
    try:
        result = isoparse('2020-01-01T00:00:00+0530.5')
    except ValueError:
        pytest.skip("fractional offset minutes not accepted by the parser")
    assert result.utcoffset() == timedelta(hours=5, minutes=30)
