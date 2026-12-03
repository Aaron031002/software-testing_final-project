"""INV-28: arms/D/rep2/test_timeutils_r3.py::test_parse_timedelta_r3_bad_value_message_in_longer_text"""

import pytest

from boltons.timeutils import isoparse, parse_timedelta

def test_parse_timedelta_r3_bad_value_message_in_longer_text():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('1h d')
    message = str(excinfo.value)
    assert message == "invalid time value for unit 'd': ''"
    assert message != 'None'
    assert 'XX' not in message
    assert message == message.lower() or "'" in message
    assert message.startswith('invalid time value for unit ')
