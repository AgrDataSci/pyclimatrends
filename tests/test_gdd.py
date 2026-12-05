"""Port of tests/testthat/test-GDD.R."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import GDD, get_timeseries
from conftest import same


def test_right_values_array_method(temp, d, ref):
    dg = GDD(temp, day_one=d, degree_days=45, tbase=10, return_as="ndays")
    assert list(dg.iloc[:, 0]) == [4, 3, 4, 10, 4, 6, 4, 5, 5, 7]
    same(dg, ref["gdd_ndays_test"])


def test_return_gdd(temp, d, ref):
    g = GDD(temp[0:2], day_one=d[:2], span=5, tbase=10, return_as="daily")["gdd"]
    assert list(np.round(g)) == [11, 11, 11, 11, 11, 12, 12, 12, 12, 12]
    same(GDD(temp[0:2], day_one=d[:2], span=5, tbase=10, return_as="daily"),
         ref["gdd_daily_test"])


def test_coordinates_point_to_environment_data():
    # R fetches NASA POWER here; pyclimatrends takes data from maniva's
    # environment-data instead
    ll = pd.DataFrame({"lon": [-84.1, -83.6], "lat": [9.9, 10.2]})
    with pytest.raises(TypeError, match="environment-data"):
        GDD(ll, day_one="2013-10-28", last_day="2013-11-27", degree_days=30, tbase=5,
            return_as="ndays")


def test_missing_degree_days_return_as_ndays(temp, d):
    with pytest.raises(ValueError):
        GDD(temp, day_one=d, tbase=10, return_as="ndays")
