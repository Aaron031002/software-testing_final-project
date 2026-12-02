```python
from datetime import date, timedelta

import pytest

from boltons.timeutils import daterange


def test_daterange_symmetric_overshoot_forward_r3():
    start, stop = date(2020, 1, 1), date(2020, 1, 4)
    assert list(daterange(start, stop, step=6)) == [start]
    assert list(daterange(start, stop, step=6, inclusive=True)) == [start]


def test_daterange_symmetric_overshoot_backward_r3():
    start, stop = date(2020, 1, 7), date(2020, 1, 4)
    assert list(daterange(start, stop, step=-6)) == [start]
    assert list(daterange(start, stop, step=-6, inclusive=True)) == [start]


@pytest.mark.parametrize('step', [1, -1, timedelta(days=2), (0, 1, 0)])
def test_daterange_equal_bounds_any_direction_r3(step):
    d = date(2020, 5, 5)
    assert list(daterange(d, d, step=step)) == []
    assert list(daterange(d, d, step=step, inclusive=True)) == [d]


def test_daterange_zero_step_equal_bounds_still_raises_r3():
    d = date(2020, 5, 5)
    with pytest.raises(ValueError):
        list(daterange(d, d, step=0))
```

All 14 mutants appear equivalent, so none of these tests is aimed at a killable mutant. They are extra boundary checks that should pass on the original code.

- daterange mutmut_106 (`>=` to `>`): equal distance to stop can only mean the same date, or a date past stop that `finished` already catches.
- daterange mutmut_66 (`False` to `None`): `not None` is `True`, so the loop behaves the same.
- daterange mutmut_68 (`<=` to `<`): with start equal to stop, both comparators give the same output.
- daterange mutmut_87 and mutmut_89: the changed comparisons are already guarded by `probe != start` and `start != stop`.
- isoparse mutmut_13 and mutmut_21: they only differ if a `.` sits at index 4 or 5 of the offset digits, and the existing '+0530.5' case did not kill them.
- isoparse mutmut_34 (`[4:6]` to `[4:7]`): the offset digits never exceed 6 characters.
- isoparse mutmut_69: `ljust(7)[:6]` equals `ljust(6)[:6]`.
- parse_timedelta mutmut_17 to mutmut_20: they change the message of the float-failure branch. The existing `'s'` test would have killed them if it were reachable, so that branch seems unreachable.
- relative_time mutmut_10: `cardinalize=True` is the default.
