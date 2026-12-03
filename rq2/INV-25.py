"""INV-25: arms/D/rep2/test_timeutils_r2.py::test_parse_timedelta_bad_value_message_is_lowercase_and_unpadded"""

import pytest

from boltons.timeutils import parse_timedelta

def test_parse_timedelta_bad_value_message_is_lowercase_and_unpadded():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('d')
    message = str(excinfo.value)
    assert message.startswith('invalid time value for unit ')
    assert not message.startswith('XX')
    assert not message.endswith('XX')
    assert message != message.upper()
    assert message.endswith(": ''")
