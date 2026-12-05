"""from_environment_data turns the long output of maniva's environment-data
into the matrix and array inputs, with the same indices as the wide data."""
import numpy as np
import pandas as pd
import pytest

from pyclimatrends import ClimaArray, from_environment_data, rainfall, temperature
from pyclimatrends.datasets import rain_dat, temp_dat


def long_frame(wide, name):
    w = wide.copy()
    w.insert(0, "id", [f"p{i}" for i in range(1, len(w) + 1)])
    return w.melt(id_vars="id", var_name="date", value_name=name)


def test_rainfall_from_chirps_output(tmp_path):
    r = rain_dat()
    # environment-data writes one block of days per point; mix the days
    long = long_frame(r, "precip_mm").sample(frac=1, random_state=1).sort_values("id", key=lambda x: x.str[1:].astype(int), kind="stable")
    long["cell_lat"], long["cell_lon"] = 0.0, 0.0
    m = from_environment_data(long)
    assert list(m.index) == [f"p{i}" for i in range(1, len(r) + 1)]
    a = rainfall(m, day_one="2013-10-27", span=11)
    b = rainfall(r, day_one="2013-10-27", span=11)
    assert np.allclose(a.to_numpy(float), b.to_numpy(float),
                       equal_nan=True)
    path = tmp_path / "rain.csv"
    long.to_csv(path, index=False)
    assert from_environment_data(path).equals(m)


def test_temperature_from_chirts_output():
    t = temp_dat()
    tmax = long_frame(t.layer(0), "tmax_c")
    tmin = long_frame(t.layer(1), "tmin_c")
    long = tmax.merge(tmin, on=["id", "date"])
    ca = from_environment_data(long)
    assert isinstance(ca, ClimaArray) and ca.shape == t.shape
    a = temperature(ca, day_one="2013-10-27", span=12)
    b = temperature(t, day_one="2013-10-27", span=12)
    assert np.allclose(a.to_numpy(float), b.to_numpy(float),
                       equal_nan=True)


def test_missing_days_become_nan():
    long = pd.DataFrame({"id": [1, 1, 2], "date": ["2020-01-01", "2020-01-03", "2020-01-02"],
                         "precip_mm": [1.0, 3.0, 2.0]})
    m = from_environment_data(long)
    assert list(m.columns) == ["2020-01-01", "2020-01-02", "2020-01-03"]
    assert np.isnan(m.loc[1, "2020-01-02"]) and m.loc[2, "2020-01-02"] == 2


def test_unknown_columns_need_value():
    with pytest.raises(ValueError):
        from_environment_data(pd.DataFrame({"id": [1], "date": ["2020-01-01"], "x": [1]}))
    m = from_environment_data(pd.DataFrame({"id": [1], "date": ["2020-01-01"], "x": [1]}),
                              value="x")
    assert m.iloc[0, 0] == 1
