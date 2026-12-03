"""INV-27: arms/D/rep2/test_timeutils_r3.py::test_parse_timedelta_r3_bad_value_full_message"""

import pytest

from boltons.timeutils import isoparse, parse_timedelta

def test_parse_timedelta_r3_bad_value_full_message():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('d')
    assert type(excinfo.value) is ValueError
    assert excinfo.value.args == ("invalid time value for unit 'd': ''",)
    assert str(excinfo.value) == "invalid time value for unit 'd': ''"
