"""Port of tests/testthat/test-ETo.R."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import ETo
from conftest import same

E = [4.752, 4.898, 4.66, 3.948, 4.536, 4.231, 4.535, 4.39, 4.412, 4.124]


def test_give_correct_values(temp, d, ref):
    ev = ETo(temp, day_one=d, span=10, lat=[0] * 10)
    assert np.array_equal(np.round(ev["ETo"].to_numpy(), 3), E)
    same(ev, ref["eto_test"])


def test_coordinates_point_to_environment_data():
    # R fetches NASA POWER here; pyclimatrends takes data from maniva's
    # environment-data instead
    ll = pd.DataFrame({"lon": [-84.1, -83.6], "lat": [9.9, 10.2]})
    with pytest.raises(TypeError, match="environment-data"):
        ETo(ll, day_one="2013-10-28", last_day="2013-11-17")


def test_error_more_than_2_columns(d):
    xy = pd.DataFrame(np.ones((10, 4)))
    with pytest.raises(TypeError):
        ETo(xy, day_one=d, span=10, lat=[0] * 10)


def test_latitudes_beyond_60_degrees_use_the_60_degree_daylight_values():
    tmax = [10, 12, 14]
    tmin = [2, 3, 4]
    p60 = ETo(tmax, tmin, lat=60, month=6)["ETo"][0]
    with pytest.warns(UserWarning, match="60"):
        p78 = ETo(tmax, tmin, lat=78, month=6)["ETo"][0]
    assert not np.isnan(p78)
    assert p78 == p60
    with pytest.warns(UserWarning, match="60"):
        s78 = ETo(tmax, tmin, lat=-78, month=1)["ETo"][0]
    assert s78 == ETo(tmax, tmin, lat=-60, month=1)["ETo"][0]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ETo(tmax, tmin, lat=59, month=6)
