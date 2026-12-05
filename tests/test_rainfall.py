"""Port of tests/testthat/test-rainfall.R."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import get_timeseries, rainfall
from pyclimatrends.datasets import rain_dat
from conftest import needs_power, same


def test_rain_local_ok(rain, ref):
    r = rainfall(rain, day_one="2013-10-27", span=15)
    same(r, ref["rain_local_ok"])
    idx = list(rain.columns).index("2013-10-27")
    sub = rain.iloc[:, idx:idx + 15].to_numpy()
    sdii = [x[x >= 1].mean() if (x >= 1).any() else 0 for x in sub]
    assert np.allclose(r["SDII"], sdii)


@needs_power
def test_nasapower_ok():
    ll = pd.DataFrame({"lon": [-84.1, -83.6], "lat": [9.9, 10.2]})
    r = rainfall(ll, day_one="2013-01-01", last_day="2013-01-10")
    ts = get_timeseries(ll, day_one="2013-01-01", last_day="2013-01-10",
                        pars="PRECTOTCORR")["PRECTOTCORR"]
    expected = pd.concat([rainfall(x["value"].to_numpy()) for _, x in ts.groupby("id")])
    assert len(r) == len(ll)
    assert np.allclose(r.to_numpy(float), expected.to_numpy(float))
    assert (r["Rtotal"] >= 0).all()


def test_larger_span():
    with pytest.raises(ValueError):
        rainfall(rain_dat(), day_one="2013-10-27", span=16)


def test_non_valid_date():
    with pytest.raises(ValueError):
        rainfall(rain_dat(), day_one="2013-02-31", span=11)
