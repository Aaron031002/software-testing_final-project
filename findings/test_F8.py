"""Regression test to add to boltons' tests/test_timeutils.py with the F8 patch."""

from datetime import timedelta

import pytest

from boltons.timeutils import parse_timedelta


@pytest.mark.parametrize("text, expected", [
    ("- 1d", timedelta(days=-1)),
    ("+ 6h", timedelta(hours=6)),
    ("-  1.5 weeks 3m", timedelta(weeks=-1.5, minutes=3)),
    ("-1d", timedelta(days=-1)),
])
def test_parse_timedelta_space_after_sign(text, expected):
    assert parse_timedelta(text) == expected
