```python
from datetime import date, datetime, timedelta

import pytest

from boltons.timeutils import (
    daterange,
    parse_timedelta,
    relative_time,
)


_BASE2 = datetime(2020, 6, 15, 12, 0, 0)


# ---------------------------------------------------------------- daterange

def test_daterange_start_type_error_message_exact():
    with pytest.raises(TypeError) as exc_info:
        list(daterange('2020-01-01', date(2020, 1, 2)))
    assert str(exc_info.value) == "start expected datetime.date instance"


def test_daterange_stop_type_error_message_exact():
    with pytest.raises(TypeError) as exc_info:
        list(daterange(date(2020, 1, 1), '2020-01-02'))
    assert str(exc_info.value) == (
        "stop expected datetime.date instance or None")


@pytest.mark.parametrize('bad_step, shown', [
    (1.5, '1.5'),
    (None, 'None'),
])
def test_daterange_invalid_step_type_message_exact(bad_step, shown):
    with pytest.raises(ValueError) as exc_info:
        list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=bad_step))
    assert str(exc_info.value) == (
        'step expected int, timedelta, or tuple'
        ' (year, month, day), not: ' + shown)


def test_daterange_zero_step_message_exact():
    with pytest.raises(ValueError) as exc_info:
        list(daterange(date(2020, 1, 1), date(2020, 1, 10), step=0))
    assert str(exc_info.value) == 'step does not advance: 0'


def test_daterange_cancelling_tuple_step_message_exact():
    with pytest.raises(ValueError) as exc_info:
        list(daterange(date(2020, 1, 1), date(2020, 12, 31),
                       step=(0, 1, -31)))
    assert str(exc_info.value) == 'step does not advance: (0, 1, -31)'


def test_daterange_step_stalls_midway_raises_with_message():
    # Jan 31 2021 -> Feb 28 - 30d = Jan 29; Jan 29 -> Feb 28 - 30d = Jan 29
    # The first advance moves, the second one does not.
    gen = daterange(date(2021, 1, 31), date(2020, 1, 1), step=(0, 1, -30))
    got = []
    with pytest.raises(ValueError) as exc_info:
        for d in gen:
            got.append(d)
    assert got == [date(2021, 1, 31), date(2021, 1, 29)]
    assert str(exc_info.value) == 'step does not advance: (0, 1, -30)'


# ---------------------------------------------------------- parse_timedelta

def test_parse_timedelta_unknown_unit_message():
    with pytest.raises(ValueError) as exc_info:
        parse_timedelta('3x')
    msg = str(exc_info.value)
    assert msg.startswith('invalid time unit ')
    assert 'expected one of' in msg
    assert msg != 'None'
    assert not msg.endswith('XX')
    assert msg == msg.lower() or 'dict_keys' in msg


def test_parse_timedelta_missing_value_message():
    with pytest.raises(ValueError) as exc_info:
        parse_timedelta('s')
    msg = str(exc_info.value)
    if msg.startswith('invalid time value for unit'):
        assert msg == "invalid time value for unit 's': ''"
    else:
        assert msg == "no time value and unit found in 's'"


@pytest.mark.parametrize('text', ['!!!', '???'])
def test_parse_timedelta_no_match_message_exact(text):
    with pytest.raises(ValueError) as exc_info:
        parse_timedelta(text)
    assert str(exc_info.value) == (
        'no time value and unit found in %r' % (text,))


# ------------------------------------------------------------ relative_time

def test_relative_time_default_ndigits_rounds_to_integer():
    d = _BASE2 - timedelta(days=1, seconds=36000)
    assert relative_time(d, _BASE2) == '1 day ago'
    assert relative_time(d, _BASE2, ndigits=1) == '1.4 days ago'
    assert relative_time(_BASE2 + timedelta(days=1, seconds=36000),
                         _BASE2) == '1 day from now'
```
