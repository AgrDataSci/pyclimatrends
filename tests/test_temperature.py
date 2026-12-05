"""Port of tests/testthat/test-temperature.R."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import temperature
from conftest import same


def test_local_ok(temp, ref):
    x = temperature(temp, day_one="2013-10-27", span=15)
    same(x, ref["temp_local_ok"])
    idx = temp.dates.index("2013-10-27")
    dtr = np.nanmean(temp.values[:, idx:idx + 15, 0] - temp.values[:, idx:idx + 15, 1], axis=1)
    assert np.allclose(x["DTR"], dtr)
    assert x["DTR"].dtype == float


def test_timeseries(temp, ref):
    x = temperature(temp, day_one="2013-10-27", last_day="2013-11-10", timeseries=True,
                    intervals=7)
    same(x, ref["temp_local_ts_ok"])


def test_coordinates_point_to_environment_data():
    # R fetches NASA POWER here; pyclimatrends takes data from maniva's
    # environment-data instead
    ll = pd.DataFrame({"lon": [-84.1, -83.6], "lat": [9.9, 10.2]})
    with pytest.raises(TypeError, match="environment-data"):
        temperature(ll, day_one="2013-10-28", span=25)
