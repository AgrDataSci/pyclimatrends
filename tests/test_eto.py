"""Port of tests/testthat/test-ETo.R."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import ETo
from conftest import needs_power, same

E = [4.752, 4.898, 4.66, 3.948, 4.536, 4.231, 4.535, 4.39, 4.412, 4.124]


def test_give_correct_values(temp, d, ref):
    ev = ETo(temp, day_one=d, span=10, lat=[0] * 10)
    assert np.array_equal(np.round(ev["ETo"].to_numpy(), 3), E)
    same(ev, ref["eto_test"])


@needs_power
def test_nasapower_with_default_method():
    ll = pd.DataFrame({"lon": [-84.1, -83.6, -83.9], "lat": [9.9, 10.2, 10.0]})
    r = ETo(ll, day_one="2013-10-28", last_day="2013-11-17")
    assert len(r) == 3 and (r["ETo"] > 0).all()


def test_error_more_than_2_columns(d):
    xy = pd.DataFrame(np.ones((10, 4)))
    with pytest.raises(ValueError):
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
