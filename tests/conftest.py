"""Shared data for the tests: the objects of tests/test_data.rda of the R
package and the reference values computed in R
(tests/fixtures/make_fixtures.R)."""
import json
import pathlib
import socket

import numpy as np
import pandas as pd
import pytest

from pyclimatrends import ClimaArray

FIX = pathlib.Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def ref():
    with open(FIX / "r_reference.json") as f:
        return json.load(f)


@pytest.fixture
def rain():
    return pd.read_csv(FIX / "test_rain.csv", index_col=0)


@pytest.fixture
def temp():
    return ClimaArray.from_frames(pd.read_csv(FIX / "test_tmax.csv", index_col=0),
                                  pd.read_csv(FIX / "test_tmin.csv", index_col=0))


@pytest.fixture
def d(ref):
    return ref["test_d"]


def same(py, r, atol=1e-8):
    """Compare a data frame with one serialised from R."""
    r = pd.DataFrame(r)
    py = py.reset_index(drop=True)
    assert list(py.columns) == list(r.columns)
    for c in r.columns:
        a, b = py[c], r[c]
        if pd.api.types.is_datetime64_any_dtype(a):
            assert list(a.dt.strftime("%Y-%m-%d")) == list(b)
        elif b.dtype == object or pd.api.types.is_string_dtype(b):
            assert [str(v) for v in a] == [str(v) for v in b]
        else:
            assert np.allclose(a.astype(float), b.astype(float), atol=atol, equal_nan=True), c


def online():
    try:
        socket.create_connection(("power.larc.nasa.gov", 443), timeout=5).close()
        return True
    except OSError:
        return False


needs_power = pytest.mark.skipif(not online(), reason="NASA POWER not reachable")
