"""Hand-calculated rainfall cases, so the tests do not take R as the only
ground truth. Each expected value follows from the definitions in
climatrends and was confirmed with climatrends 1.3.0 in R.

MLDS and MLWS are the longest runs of days below 1 mm and of at least 1 mm,
broken by a missing day. R10mm counts days with 10 <= rain < 20, R20mm days
with rain >= 20. Rx5day is the largest 5-day sum, 0 for series shorter than
5 days. R95p and R99p sum the rain above the 95th and 99th percentiles
(type 7). Rtotal and SDII are the total and mean of wet days (>= 1 mm).
"""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import rainfall

IDX = ["MLDS", "MLWS", "R10mm", "R20mm", "Rx1day", "Rx5day", "R95p", "R99p", "Rtotal", "SDII"]
NA = np.nan
CASES = [
    ([0, 0, 0, 0], [4, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    ([0.1, 0.2, 0.3], [3, 0, 0, 0, 0.3, 0, 0.3, 0.3, 0, 0]),
    ([0, 1, 5, 9], [1, 3, 0, 0, 9, 0, 9, 9, 15, 5]),
    ([NA, NA, NA], [NA] * 10),
    ([0, 0, NA, 0, 0], [2, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    ([2, 2, NA, 2, 2], [0, 2, 0, 0, 2, 8, 0, 0, 8, 2]),
    ([10, 15, 20, 25], [0, 4, 2, 2, 25, 0, 25, 25, 70, 17.5]),
    ([0.5, 1, 2, 3], [1, 3, 0, 0, 3, 0, 3, 3, 6, 2]),
    ([1, 2, 3, 4], [0, 4, 0, 0, 4, 0, 4, 4, 10, 2.5]),
    ([1, 2, 3, 4, 5, 6], [0, 6, 0, 0, 6, 20, 6, 6, 21, 3.5]),
]


@pytest.mark.parametrize("x,expected", CASES, ids=[str(c[0]) for c in CASES])
def test_rainfall_indices_by_hand(x, expected):
    dates = pd.date_range("2020-01-01", periods=len(x)).strftime("%Y-%m-%d").tolist()
    r = rainfall(np.array(x, float), dates=dates)
    got = r[IDX].iloc[0].astype(float).to_numpy()
    assert np.array_equal(np.isnan(got), np.isnan(expected))
    assert np.allclose(got, expected, atol=1e-12, equal_nan=True)
