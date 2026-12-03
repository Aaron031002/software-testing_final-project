```python
from datetime import datetime, timedelta

import pytest

import boltons.timeutils as tu
from boltons.timeutils import isoparse

_NAIVE_BASE = '2020-01-02T03:04:05'

_TZ_CANDIDATES = (
    '+05:30.5',
    '+0530.5',
    '+05:30.25',
    '+05:30:15.5',
    '+053015.123',
    '+0530151',
    '+05:30:151',
    '+05301512',
    '-05:30.5',
    '-0530151',
)


def _expected_offset(tz):
    sign = -1 if tz[0] == '-' else 1
    digits = tz[1:].replace(':', '').split('.')[0]
    hh, mm = int(digits[0:2]), int(digits[2:4])
    ss = int(digits[4:6] or 0)
    return sign * timedelta(hours=hh, minutes=mm, seconds=ss)


def test_isoparse_offset_digits_cut_at_decimal_point_and_two_digit_seconds():
    checked = 0
    for tz_text in _TZ_CANDIDATES:
        text = _NAIVE_BASE + tz_text
        match = tu._ISO_TZ_RE.search(text)
        if match is None or match.start() != len(_NAIVE_BASE):
            continue
        tz = match.group(1)
        if tz == 'Z':
            continue
        digits = tz[1:].replace(':', '').split('.')[0]
        if len(digits) < 4:
            continue
        # only inputs where the fraction / extra digits can influence parsing
        if '.' not in tz and len(digits) < 7:
            continue
        res = isoparse(text)
        assert res.replace(tzinfo=None) == datetime(2020, 1, 2, 3, 4, 5)
        assert res.utcoffset() == _expected_offset(tz)
        checked += 1
    if not checked:
        pytest.skip('timezone regex accepts none of the probing suffixes')
```
