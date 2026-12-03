"""INV-24: arms/D/rep2/test_timeutils_r2.py::test_parse_timedelta_bad_value_exact_message_text"""

import pytest

from boltons.timeutils import parse_timedelta

def test_parse_timedelta_bad_value_exact_message_text():
    # Kills mutants that replace the message with None, change its text or
    # case, or swap "%" for "/" (which would raise TypeError instead).
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('d')
    assert type(excinfo.value) is ValueError
    assert excinfo.value.args == ("invalid time value for unit 'd': ''",)
    assert str(excinfo.value) != 'None'
