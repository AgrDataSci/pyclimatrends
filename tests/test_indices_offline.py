"""Port of tests/testthat/test-indices-offline.R and test-missing-days.R."""
import numpy as np
import pytest

from pyclimatrends import GDD, crop_sensitive, cumdrought, cumrain, rainfall, temperature
from pyclimatrends.datasets import temp_dat


def test_sdii_uses_rain_in_wet_days_only():
    r = rainfall([0.5, 0.5, 2, 4, 0, 6])
    assert r["SDII"].iloc[0] == pytest.approx((2 + 4 + 6) / 3)
    assert r["Rtotal"].iloc[0] == 12
    assert r["MLWS"].iloc[0] == 2
    assert r["MLDS"].iloc[0] == 2


def test_dtr_is_the_mean_diurnal_range_not_truncated():
    tmax = np.array([20.5, 21.5, 22.5])
    tmin = np.array([10, 10, 10])
    assert temperature(tmax, tmin)["DTR"].iloc[0] == pytest.approx(np.mean(tmax - tmin))


def test_timeseries_needs_valid_intervals():
    x = np.random.default_rng(1).uniform(size=10)
    with pytest.raises(ValueError, match="intervals"):
        rainfall(x, timeseries=True)
    with pytest.raises(ValueError, match="longer"):
        rainfall(x, timeseries=True, intervals=20)
    with pytest.raises(ValueError, match="longer"):
        temperature(x + 20, x, timeseries=True, intervals=20)


def test_gdd_equations_give_the_documented_values():
    tmax = [12, 8, 30]
    tmin = [2, 1, 20]
    assert list(GDD(tmax, tmin, tbase=10, return_as="daily")["gdd"]) == [0, 0, 15]
    assert list(GDD(tmax, tmin, tbase=10, equation="b", return_as="daily")["gdd"]) == [1, 0, 15]
    assert list(GDD(tmax, tmin, tbase=10, equation="c", tbase_max=25,
                    return_as="daily")["gdd"]) == [1, 0, 12.5]
    with pytest.raises(ValueError, match="tbase_max"):
        GDD(tmax, tmin, tbase=10, equation="c")
    assert list(GDD(tmax, tmin, tbase=10, equation="b")["gdd"]) == [1, 1, 16]


def test_crop_sensitive_proportions_ignore_missing_days():
    r = crop_sensitive([40, 40, np.nan, 30], [30, 30, np.nan, 20], hts_max_threshold=35)
    assert r["hts_max_35"].iloc[0] == pytest.approx(2 / 3)


def test_crop_duration_index_uses_the_right_temperature():
    tmax = np.array([32, 34, 36, 38])
    tmin = np.array([12, 14, 16, 18])
    r = crop_sensitive(tmax, tmin, cdi_mean_threshold=23, cdi_max_threshold=29)
    assert r["cdi_mean_23"].iloc[0] == pytest.approx(max(np.mean((tmax + tmin) / 2) - 23, 0))
    assert r["cdi_max_29"].iloc[0] == pytest.approx(max(np.mean(tmax) - 29, 0))


def test_cumrain_and_cumdrought_keep_the_input_length():
    assert list(cumrain([5])) == [1]
    assert list(cumdrought([0])) == [1]
    rain = [0, 0.2, 1.4, 6.1, 1.4, 5.1, 1.5, 1.6, 0.1, 0, 7, 6, 4, 6, 1.1, 1.2, 1.5, 0]
    assert list(cumrain(rain)) == [0, 0, 1, 2, 3, 4, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 7, 7]


def test_array_methods_use_the_last_day_when_no_span_is_given():
    t = temp_dat()
    first = t.dates[-3]
    g = GDD(t[0:2], day_one=first, tbase=0, return_as="daily")
    assert len(g) == 6


def test_sf_points_and_polygons_give_the_right_coordinates():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Polygon

    from pyclimatrends._timeseries import lonlat_from_sf

    p = gpd.GeoDataFrame({"value": [100, 200]},
                         geometry=gpd.points_from_xy([10.5, 11.25], [60.1, 59.8]))
    xy = lonlat_from_sf(p)
    assert list(xy["lon"]) == [10.5, 11.25]
    assert list(xy["lat"]) == [60.1, 59.8]
    pol = gpd.GeoDataFrame({"value": [5]}, geometry=[Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])])
    assert list(lonlat_from_sf(pol).iloc[0]) == [1, 1]


def test_a_missing_day_breaks_dry_and_wet_spells():
    assert rainfall([0, 0, np.nan, 0, 0, 5])["MLDS"].iloc[0] == 2
    assert rainfall([5, 5, np.nan, 5, 0])["MLWS"].iloc[0] == 2


def test_a_missing_day_breaks_a_run_of_frosty_days():
    r = temperature([5, 5, 5, 5, 10], [-1, -1, np.nan, -1, 5])
    assert r["CFD"].iloc[0] == 2


def test_warm_and_cold_spells_still_break_at_a_missing_day():
    tmax = [31, 31, np.nan, 31, 20, 20, 20, 20, 20, 20]
    tmin = [5, 5, np.nan, 5, 15, 15, 15, 15, 15, 15]
    r = temperature(tmax, tmin)
    assert r["WSDI"].iloc[0] == 2
    assert r["CSDI"].iloc[0] == 2


def test_heat_stress_events_with_a_missing_day_and_no_hot_day():
    r = crop_sensitive([20, np.nan, 22, 25], [10, 11, 12, 13])
    assert r["hse_31"].iloc[0] == 0
    assert r["hse_ms_31"].iloc[0] == 0


def test_heat_stress_events_count_only_the_days_with_data():
    r = crop_sensitive([32, 33, np.nan, 20], [20, 21, 22, 10])
    assert r["hse_31"].iloc[0] == pytest.approx(2 / 3)
    assert r["hse_ms_31"].iloc[0] == 2
    r = crop_sensitive([32, 20, np.nan, 20], [20, 10, 10, 10])
    assert r["hse_31"].iloc[0] == 0
    assert r["hse_ms_31"].iloc[0] == 0


def test_a_missing_day_breaks_a_heat_stress_event():
    r = crop_sensitive([32, 33, np.nan, 34, 35, 36, 20], [15] * 7)
    assert r["hse_ms_31"].iloc[0] == 3
    assert r["hse_31"].iloc[0] == pytest.approx(5 / 6)


def test_series_with_no_data_give_na():
    assert rainfall([np.nan, np.nan])["MLDS"].isna().iloc[0]
    assert temperature([np.nan, np.nan], [np.nan, np.nan])["CFD"].isna().iloc[0]
    r = crop_sensitive([np.nan, np.nan], [np.nan, np.nan])
    assert np.isnan(r["hse_31"].iloc[0])
    assert np.isnan(r["hse_ms_31"].iloc[0])
