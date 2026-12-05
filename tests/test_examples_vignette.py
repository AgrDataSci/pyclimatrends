"""The examples of the help pages and the Overview vignette of the R
package, compared with the output of R."""
import numpy as np

from pyclimatrends import (ETo, GDD, crop_sensitive, cumdrought, cumrain, get_timeseries,
                           late_frost, rainfall, temperature)
from pyclimatrends.datasets import commonbean, innlandet, rain_dat, temp_dat
from conftest import same


def test_vignette_overview(ref):
    i = innlandet()
    same(temperature(i["tmax"], i["tmin"]), ref["vig_temp1"])
    same(temperature(i["tmax"], i["tmin"], dates=i["dates"], timeseries=True, intervals=30),
         ref["vig_temp2"])
    same(GDD(i["tmax"], i["tmin"], tbase=2, equation="b"), ref["vig_gdd"])
    same(late_frost(i["tmax"], i["tmin"], dates=i["dates"], tbase=2), ref["vig_latefrost"])
    same(ETo(temp_dat(), day_one="2013-10-28", span=[9, 10, 11, 12, 8, 10, 11, 11, 12, 10],
             lat=[25] * 10, Kc=0.92), ref["vig_eto"])


def test_help_page_examples(ref):
    i = innlandet()
    t = temp_dat()
    same(GDD(i["tmax"], i["tmin"], tbase=2), ref["ex_gdd_default"])
    same(GDD(t, day_one="2013-10-27", degree_days=90, return_as="ndays", tbase_max=32,
             equation="c"), ref["ex_gdd_ndays"])
    tmax, tmin = np.array(ref["ex_tmax"]), np.array(ref["ex_tmin"])
    same(ETo(tmax, tmin, lat=22, month=10), ref["ex_eto_default"])
    same(ETo(t, day_one="2013-10-28", span=10, Kc=0.92), ref["ex_eto_array"])
    same(crop_sensitive(tmax, tmin), ref["ex_crop_default"])
    same(crop_sensitive(t, day_one="2013-10-27", last_day="2013-11-04"), ref["ex_crop_array"])
    same(crop_sensitive(t, day_one="2013-10-27", last_day="2013-11-04", hts_mean_threshold=[24],
                        hts_max_threshold=[31, 33]), ref["ex_crop_array2"])
    r = rain_dat()
    same(rainfall(r, day_one="2013-10-27", span=11), ref["ex_rain_matrix"])
    same(rainfall(r, day_one="2013-10-27", span=14, timeseries=True, intervals=7),
         ref["ex_rain_matrix_ts"])
    same(temperature(t, day_one="2013-10-27", last_day="2013-11-04"), ref["ex_temp_array"])
    same(temperature(t, day_one="2013-10-27", span=12, timeseries=True, intervals=4),
         ref["ex_temp_array_ts"])
    same(late_frost(t, day_one="2013-10-27", tbase=30), ref["ex_latefrost_array"])
    same(get_timeseries(r, day_one="2013-10-27", span=5)[0], ref["ex_ts_matrix"])
    assert list(cumrain([0, 0.2, 1.4, 6.1, 1.4, 5.1, 1.5, 1.6, 0.1, 0, 7, 6, 4, 6, 1.1, 1.2, 1.5,
                         0])) == ref["ex_cumrain"]
    assert list(cumrain([1, 0, 1, 1, 0, 0, 1, 1, 1, 0, 0, 1, 1])) == ref["ex_cumrain2"]
    assert list(cumdrought([0, 0.2, 0.4, 0.1, 0.4, 5.1, 1.5, 1.6, 0.1, 0, 7, 6, 4, 6, 0.1, 1.2,
                            0.5, 0])) == ref["ex_cumdrought"]


def test_commonbean(ref):
    cb = commonbean()
    trial, arr = cb["trial_data"], cb["temperature"]
    d1 = trial["planting_date"].iloc[:20].dt.strftime("%Y-%m-%d").tolist()
    same(temperature(arr[0:20], day_one=d1, span=45), ref["commonbean_temp"])
    same(GDD(arr[0:20], day_one=d1, degree_days=300, return_as="ndays", tbase=10),
         ref["commonbean_gdd"])
