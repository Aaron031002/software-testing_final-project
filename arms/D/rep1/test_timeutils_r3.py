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
