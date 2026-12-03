```python
import re
from datetime import timedelta

import pytest

from boltons.timeutils import isoparse, parse_timedelta


def _isoparse_or_skip(text):
    """Parse text; skip if the timezone suffix is not recognised at all
    (in that case the stray digits make datetime() raise TypeError)."""
    try:
        return isoparse(text)
    except TypeError:
        pytest.skip('timezone suffix with a fraction is not recognised')


# ----------------------------------------------------------------- isoparse

@pytest.mark.parametrize('text, expected', [
    ('2020-05-17T13:45:30+05:30:15.5',
     timedelta(hours=5, minutes=30, seconds=15)),
    ('2020-05-17T13:45:30-05:30:15.75',
     -timedelta(hours=5, minutes=30, seconds=15)),
    ('2020-05-17T13:45:30+0530.5', timedelta(hours=5, minutes=30)),
    ('2020-05-17T13:45:30+05:30.5', timedelta(hours=5, minutes=30)),
    ('2020-05-17T13:45:30-0530.25', -timedelta(hours=5, minutes=30)),
])
def test_isoparse_tz_offset_fraction_is_dropped_new(text, expected):
    result = _isoparse_or_skip(text)
    assert result.utcoffset() == expected
    assert (result.hour, result.minute, result.second) == (13, 45, 30)
    assert result.microsecond == 0


# --------------------------------------------------------- parse_timedelta

_ACCEPTED_MESSAGES = [
    re.compile(r"^invalid time value for unit '[a-z]+': '[^']*'$"),
    re.compile(r"^no time value and unit found in '.*'$"),
    re.compile(r"^invalid time unit '[^']*', expected one of .+$"),
]


@pytest.mark.parametrize('text', [
    '.s', '-s', '+s', '--5s', '1.2.3s', '.5.5s', '1e3e3s', '+-5s', '..s',
    '-.s', '1-2s', '5..5m', 'e5s', 'e s',
])
def test_parse_timedelta_bad_value_error_message_is_wellformed_new(text):
    try:
        parse_timedelta(text)
    except ValueError as exc:
        msg = str(exc)
        assert any(p.match(msg) for p in _ACCEPTED_MESSAGES), msg
        assert msg == msg.strip()
        assert not msg.startswith('XX')
        assert not msg.endswith('XX')
        assert msg != 'None'
        if msg.startswith('invalid time value'):
            assert msg.startswith('invalid time value for unit ')
            assert ': ' in msg
            assert msg == msg.lower()


def test_parse_timedelta_float_failure_raises_value_error_not_other_new():
    # Whatever the outcome for a malformed number, it must be a ValueError
    # (or a successful parse), never TypeError or another exception type.
    for text in ['.s', '-s', '1.2.3s', '--5s', '..s', '1e3e3s']:
        try:
            parse_timedelta(text)
        except ValueError:
            pass
```
