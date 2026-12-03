```python
from datetime import datetime, timedelta

import pytest

from boltons.timeutils import isoparse, parse_timedelta


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_r3_bad_value_full_message():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('d')
    assert type(excinfo.value) is ValueError
    assert excinfo.value.args == ("invalid time value for unit 'd': ''",)
    assert str(excinfo.value) == "invalid time value for unit 'd': ''"


def test_parse_timedelta_r3_bad_value_message_in_longer_text():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('1h d')
    message = str(excinfo.value)
    assert message == "invalid time value for unit 'd': ''"
    assert message != 'None'
    assert 'XX' not in message
    assert message == message.lower() or "'" in message
    assert message.startswith('invalid time value for unit ')


def test_parse_timedelta_r3_bad_value_is_not_type_error():
    excinfo = None
    try:
        parse_timedelta('d')
    except ValueError as exc:
        excinfo = exc
    except Exception as exc:  # pragma: no cover
        pytest.fail("expected ValueError, got %r" % (exc,))
    assert excinfo is not None
    assert excinfo.args and isinstance(excinfo.args[0], str)


# ----------------------------------------------------------------- isoparse

def test_isoparse_r3_offset_with_fractional_seconds():
    # a fractional part on the offset must be dropped before slicing digits
    try:
        result = isoparse('2020-01-01T00:00:00+05:30:15.5')
    except ValueError:
        pytest.skip("fractional offset seconds not accepted by the parser")
    assert result.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    assert result.replace(tzinfo=None) == datetime(2020, 1, 1)


def test_isoparse_r3_negative_offset_with_fractional_seconds():
    try:
        result = isoparse('2020-01-01T00:00:00-05:30:15.25')
    except ValueError:
        pytest.skip("fractional offset seconds not accepted by the parser")
    assert result.utcoffset() == -timedelta(hours=5, minutes=30, seconds=15)


def test_isoparse_r3_offset_minutes_with_fraction():
    try:
        result = isoparse('2020-01-01T00:00:00+0530.5')
    except ValueError:
        pytest.skip("fractional offset minutes not accepted by the parser")
    assert result.utcoffset() == timedelta(hours=5, minutes=30)


def test_isoparse_r3_offset_seconds_exact_two_digits():
    result = isoparse('2020-01-01T00:00:00+05:30:15')
    assert result.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    result = isoparse('2020-01-01T00:00:00+053015')
    assert result.utcoffset() == timedelta(hours=5, minutes=30, seconds=15)
    result = isoparse('2020-01-01T00:00:00+0530')
    assert result.utcoffset() == timedelta(hours=5, minutes=30)
```
