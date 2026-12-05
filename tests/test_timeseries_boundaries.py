"""Port of tests/testthat/test-timeseries-boundaries.R."""
import numpy as np

from pyclimatrends._timeseries import st_span


def test_staggered_windows_use_the_actual_last_requested_day():
    x = st_span(day_one=["2020-01-01", "2020-01-20"], span=[40, 2])
    assert str(x["dates"][0]) == "2020-01-01"
    assert str(x["dates"][1]) == "2020-02-09"
    assert x["maxend"] == max(x["end"])
    assert list(x["span"]) == [40, 2]


def test_days_before_does_not_truncate_requested_dates():
    x = st_span(day_one="2020-03-01", span=3, days_before=2)
    assert [str(v) for v in x["dates"]] == ["2020-02-28", "2020-03-03"]
    assert list(x["span"]) == [5]
