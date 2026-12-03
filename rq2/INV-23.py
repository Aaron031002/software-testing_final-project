"""INV-23: arms/D/rep2/test_timeutils_r1.py::test_parse_timedelta_invalid_value_message"""

import pytest

from boltons.timeutils import (
    daterange,
    decimal_relative_time,
    parse_timedelta,
    relative_time,
)

def test_parse_timedelta_invalid_value_message():
    with pytest.raises(
            ValueError,
            match=r"^invalid time value for unit 'd': "):
        parse_timedelta('d')
