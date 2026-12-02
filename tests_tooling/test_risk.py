import pytest

from bt.risk import impact, likelihood


@pytest.mark.parametrize("missing, branches, params, expected", [
    (0, 0, 0, 1), (1, 7, 2, 1),
    (2, 7, 2, 2), (1, 8, 2, 2), (1, 7, 3, 2),
    (2, 8, 3, 3),
])
def test_likelihood(missing, branches, params, expected):
    assert likelihood(missing, branches, params) == expected


@pytest.mark.parametrize("uses, fixes, expected", [(1, 1, 1), (2, 1, 2), (1, 2, 2), (2, 2, 3)])
def test_impact(uses, fixes, expected):
    assert impact(uses, fixes) == expected
