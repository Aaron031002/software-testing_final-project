```python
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


def test_parse_timedelta_bad_value_message_is_lowercase_and_unpadded():
    with pytest.raises(ValueError) as excinfo:
        parse_timedelta('d')
    message = str(excinfo.value)
    assert message.startswith('invalid time value for unit ')
    assert not message.startswith('XX')
    assert not message.endswith('XX')
    assert message != message.upper()
    assert message.endswith(": ''")


def test_parse_timedelta_bad_value_is_value_error_not_type_error():
    # With "/" instead of "%" a TypeError would escape; the contract says
    # ValueError on parse failure.
    try:
        parse_timedelta('d')
    except ValueError:
        pass
    except Exception as exc:  # pragma: no cover
        pytest.fail("expected ValueError, got %r" % (exc,))
    else:  # pragma: no cover
        pytest.fail("expected ValueError")
```
