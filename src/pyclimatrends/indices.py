"""Climate indices: rainfall, temperature, growing degree-days,
evapotranspiration, crop sensitive indices and late frost.

Each function takes the same kinds of input as the R generic of the same
name:

* vectors of daily values (the R default method),
* a matrix of values for several points, a data frame with dates as column
  names (the matrix method, rainfall only),
* an array of maximum and minimum temperature, a :class:`ClimaArray` (the
  array method),
* coordinates, a data frame with two columns (lon, lat), or a geopandas
  GeoDataFrame (the data.frame and sf methods), which fetch the data from
  NASA POWER.
"""
from __future__ import annotations

import math
import warnings
from importlib import resources

import numpy as np
import pandas as pd

from ._timeseries import (ClimaArray, as_clima_array, classify, coerce2date, get_timeseries,
                          lonlat_from_sf, _message)

__all__ = ["rainfall", "temperature", "GDD", "ETo", "crop_sensitive", "late_frost",
           "cumrain", "cumdrought"]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _run_lengths(x):
    """Lengths of runs of True; a missing value ends a run (``.run_lengths``)."""
    x = np.asarray(x, dtype=object)
    b = np.array([bool(v) if v is not None and not (isinstance(v, float) and np.isnan(v)) else False
                  for v in x])
    out, run = [], 0
    for v in b:
        if v:
            run += 1
        elif run:
            out.append(run)
            run = 0
    if run:
        out.append(run)
    return np.array(out, dtype=int)


def _cmp(x, op, t):
    """Elementwise comparison keeping NaN as missing."""
    x = np.asarray(x, dtype=float)
    with np.errstate(invalid="ignore"):
        r = {"<": x < t, ">=": x >= t, "<=": x <= t, ">": x > t}[op]
    out = r.astype(object)
    out[np.isnan(x)] = None
    return out


def _longest_run(x):
    r = _run_lengths(x)
    return 0 if len(r) == 0 else int(r.max())


def _all_na(x):
    return bool(np.all(np.isnan(np.asarray(x, dtype=float))))


def _quantile(x, q):
    x = np.asarray(x, dtype=float)
    return float(np.quantile(x[~np.isnan(x)], q))


# rainfall --------------------------------------------------------------------
def _dryspell(x):
    return np.nan if _all_na(x) else _longest_run(_cmp(x, "<", 1))


def _wetspell(x):
    return np.nan if _all_na(x) else _longest_run(_cmp(x, ">=", 1))


def _r_ten_mm(x):
    x = np.asarray(x, float)
    return np.nan if _all_na(x) else int(np.nansum((x >= 10) & (x < 20)))


def _r_twenty_mm(x):
    x = np.asarray(x, float)
    return np.nan if _all_na(x) else int(np.nansum(x >= 20))


def _sdii(x):
    x = np.asarray(x, float)
    if _all_na(x):
        return np.nan
    wet = x[~np.isnan(x) & (x >= 1)]
    return 0 if len(wet) == 0 else wet.sum() / len(wet)


def _r_five_day(x):
    x = np.asarray(x, float)
    if _all_na(x):
        return np.nan
    if len(x) < 5:
        return 0
    return max(np.nansum(x[i:i + 5]) for i in range(len(x) - 4))


def _r_one_day(x):
    x = np.asarray(x, float)
    return np.nan if _all_na(x) else np.nanmax(x)


def _r_total(x):
    x = np.asarray(x, float)
    if _all_na(x):
        return np.nan
    return np.nansum(x[x >= 1])


def _wet_days(x, q):
    x = np.asarray(x, float)
    if _all_na(x):
        return np.nan
    thr = _quantile(x, q)
    return np.nansum(x[x > thr])


RAIN_INDEX = ["MLDS", "MLWS", "R10mm", "R20mm", "Rx1day", "Rx5day", "R95p", "R99p", "Rtotal",
              "SDII"]


def _rain_values(y):
    return [_dryspell(y), _wetspell(y), _r_ten_mm(y), _r_twenty_mm(y), _r_one_day(y),
            _r_five_day(y), _wet_days(y, 0.95), _wet_days(y, 0.99), _r_total(y), _sdii(y)]


def _bins(df, intervals):
    if intervals is None:
        raise ValueError("argument 'intervals' is required when timeseries = TRUE")
    out = []
    for i, x in df.groupby("id", sort=True):
        r = len(x)
        nb = r // intervals
        if nb < 1:
            raise ValueError(f"'intervals' ({intervals} days) is longer than the time series "
                             f"({r} days)")
        x = x.iloc[:nb * intervals].copy()
        x["bin"] = np.repeat(np.arange(1, nb + 1), intervals)
        out.append(x)
    return pd.concat(out)


def _int_cols(df, cols):
    for c in cols:
        if df[c].notna().all():
            df[c] = df[c].astype(int)
        else:
            df[c] = df[c].astype("Int64")
    return df


def _rainfall_indices(rain, timeseries=False, intervals=None):
    if timeseries:
        b = _bins(rain, intervals)
        rows = []
        for (i, k), x in b.groupby(["id", "bin"], sort=True):
            d = x["date"].iloc[0]
            for name, v in zip(RAIN_INDEX, _rain_values(x["value"].to_numpy())):
                rows.append((int(i), d, name, float(v)))
        out = pd.DataFrame(rows, columns=["id", "date", "index", "value"])
        return out
    rows = [_rain_values(x["value"].to_numpy()) for _, x in rain.groupby("id", sort=True)]
    out = pd.DataFrame(rows, columns=RAIN_INDEX)
    out = _int_cols(out, ["MLDS", "MLWS", "R10mm", "R20mm"])
    out.index = np.arange(1, len(out) + 1)
    return out


def _series_frame(object, dates):
    x = np.asarray(object, dtype=float)
    if dates is not None:
        d = coerce2date(dates)
    else:
        d = coerce2date(np.arange(1, len(x) + 1))
    return pd.DataFrame({"id": 1, "value": x, "date": pd.to_datetime(d)})


def rainfall(object, day_one=None, span=None, last_day=None, timeseries=False,
             intervals=None, dates=None, pars=None, as_sf=True, days_before=None, **kwargs):
    """Precipitation indices (``rainfall`` in R).

    Returns MLDS (longest dry spell, days with rain < 1 mm), MLWS (longest
    wet spell), R10mm and R20mm (days with 10 to 20 mm, and 20 mm or more),
    Rx1day and Rx5day (largest one-day and five-day rain), R95p and R99p
    (rain on days above the 95th and 99th percentiles), Rtotal (rain on wet
    days) and SDII (mean rain on wet days).

    Parameters
    ----------
    object : vector, DataFrame of rain with dates as columns, coordinates or
        GeoDataFrame
    day_one, span, last_day :
        First day and length of the period (not for vectors).
    timeseries : bool
        Return the indices for successive periods of ``intervals`` days.
    intervals : int
    dates : list, optional
        Dates of the values of a vector, used with ``timeseries``.
    pars : str, optional
        NASA POWER parameter. ``"PRECTOTCORR"`` by default.
    as_sf : bool
        For a GeoDataFrame, add the indices to it.
    """
    kind = classify(object)
    if kind == "default":
        setnull = dates is None and timeseries
        rain = _series_frame(object, dates)
        ind = _rainfall_indices(rain, timeseries, intervals)
        if setnull:
            _message("Intervals set with no visible dates, returning NAs \n")
            ind["date"] = pd.NaT
        return ind
    if kind == "matrix":
        rain = get_timeseries(object, day_one, span=span, last_day=last_day,
                              days_before=days_before)[0]
        return _rainfall_indices(rain, timeseries, intervals)
    if kind == "lonlat" and np.asarray(object).shape[1] != 2:
        raise ValueError("Subscript out of bounds. In rainfall.data.frame(), only lonlat should "
                         "be provided. \n")
    pars = "PRECTOTCORR" if pars is None else pars
    rain = list(get_timeseries(object, day_one, span=span, last_day=last_day, pars=[pars],
                               **kwargs).values())[0]
    ind = _rainfall_indices(rain, timeseries, intervals)
    if kind == "sf":
        if as_sf and not timeseries:
            return pd.concat([object.reset_index(drop=True), ind.reset_index(drop=True)], axis=1)
        if not as_sf and timeseries:
            xy = lonlat_from_sf(object)
            xy["id"] = np.arange(1, len(xy) + 1)
            return xy.merge(ind, on="id", how="right")
    return ind


# temperature ----------------------------------------------------------------
TEMP_INDEX = ["maxDT", "minDT", "maxNT", "minNT", "DTR", "SU", "TR", "CFD", "WSDI", "CSDI",
              "T10p", "T90p"]


def _temp_values(tmax, tmin):
    tmax = np.asarray(tmax, float)
    tmin = np.asarray(tmin, float)

    def mx(x):
        return np.nan if _all_na(x) else np.nanmax(x)

    def mn(x):
        return np.nan if _all_na(x) else np.nanmin(x)

    def dtr(x, y):
        if _all_na(np.r_[x, y]):
            return np.nan
        return np.nanmean(x - y)

    def count(x, t):
        return np.nan if _all_na(x) else int(np.nansum(x > t))

    def cfd(x):
        return np.nan if _all_na(x) else _longest_run(_cmp(x, "<=", 0))

    def wsdi(x):
        return np.nan if _all_na(x) else _longest_run(_cmp(x, ">=", _quantile(x, 0.9)))

    def csdi(x):
        return np.nan if _all_na(x) else _longest_run(_cmp(x, "<=", _quantile(x, 0.1)))

    def q(x, p):
        return np.nan if _all_na(x) else _quantile(x, p)

    return [mx(tmax), mn(tmax), mx(tmin), mn(tmin), dtr(tmax, tmin), count(tmax, 30),
            count(tmin, 25), cfd(tmin), wsdi(tmax), csdi(tmin), q(tmin, 0.1), q(tmax, 0.9)]


def _temperature_indices(temp, timeseries=False, intervals=None):
    if timeseries:
        b = _bins(temp, intervals)
        rows = []
        for (i, k), x in b.groupby(["id", "bin"], sort=True):
            d = x["date"].iloc[0]
            for name, v in zip(TEMP_INDEX, _temp_values(x["tmax"], x["tmin"])):
                rows.append((int(i), d, name, float(v)))
        return pd.DataFrame(rows, columns=["id", "date", "index", "value"])
    rows = [_temp_values(x["tmax"], x["tmin"]) for _, x in temp.groupby("id", sort=True)]
    out = pd.DataFrame(rows, columns=TEMP_INDEX)
    out = _int_cols(out, ["SU", "TR", "CFD", "WSDI", "CSDI"])
    out.index = np.arange(1, len(out) + 1)
    return out


def _temp_frame(object, tmin, dates=None):
    x = np.asarray(object, dtype=float)
    d = coerce2date(dates) if dates is not None else coerce2date(np.arange(1, len(x) + 1))
    return pd.DataFrame({"id": 1, "tmax": x, "tmin": np.asarray(tmin, dtype=float),
                         "date": pd.to_datetime(d)})


def _temp_series(object, day_one, span, last_day, pars, dates=None, to_end=False, **kwargs):
    """Long frame with id, date, tmax and tmin for array, lonlat and sf input.

    With ``to_end`` an array without span or last day runs to its last day,
    as the array methods of GDD, ETo and late_frost do in R.
    """
    kind = classify(object)
    if kind == "array":
        ca = as_clima_array(object, dates)
        if to_end and span is None and last_day is None:
            d1 = coerce2date(day_one)
            do = ca.dates.index(str(d1.max()))
            span = len(ca.dates) - do
        ts = get_timeseries(ca, day_one, span=span, last_day=last_day,
                            days_before=kwargs.get("days_before"))
        t1, t2 = ts
    else:
        if kind == "lonlat" and np.asarray(object).shape[1] != 2:
            raise ValueError("Subscript out of bounds. Only lonlat should be provided. \n")
        pars = ["T2M_MAX", "T2M_MIN"] if pars is None else list(pars)
        ts = get_timeseries(object, day_one, span=span, last_day=last_day, pars=pars, **kwargs)
        t1, t2 = ts[pars[0]], ts[pars[1]]
    out = t1.rename(columns={"value": "tmax"})
    out["tmin"] = t2["value"].to_numpy()
    return out


def temperature(object, tmin=None, day_one=None, span=None, last_day=None, timeseries=False,
                intervals=None, dates=None, pars=None, as_sf=True, **kwargs):
    """Temperature indices (``temperature`` in R).

    Returns maxDT and minDT (highest and lowest day temperature), maxNT and
    minNT (highest and lowest night temperature), DTR (mean diurnal range),
    SU (summer days, above 30 C), TR (tropical nights, above 25 C), CFD
    (longest run of frosty nights), WSDI and CSDI (longest warm and cold
    spells), and T10p and T90p (10th percentile of night and 90th
    percentile of day temperature).

    Parameters
    ----------
    object : vector of maximum temperature, ClimaArray, coordinates or
        GeoDataFrame
    tmin : vector of minimum temperature, for the default method
    """
    kind = classify(object)
    if kind == "default":
        setnull = dates is None and timeseries
        temp = _temp_frame(object, tmin, dates)
        ind = _temperature_indices(temp, timeseries, intervals)
        if setnull:
            _message("Intervals set with no visible dates, returning NAs\n")
            ind["date"] = pd.NaT
        return ind
    temp = _temp_series(object, day_one, span, last_day, pars, dates=dates, **kwargs)
    ind = _temperature_indices(temp, timeseries, intervals)
    if kind == "sf":
        if as_sf and not timeseries:
            return pd.concat([object.reset_index(drop=True), ind.reset_index(drop=True)], axis=1)
        if not as_sf and timeseries:
            xy = lonlat_from_sf(object)
            xy["id"] = np.arange(1, len(xy) + 1)
            return xy.merge(ind, on="id", how="right")
    return ind


# growing degree-days ---------------------------------------------------------
def gdd(tmax, tmin, tbase, tbase_max=45, degree_days=None, equation="default",
        return_as="acc"):
    """Growing degree-days of one series (internal ``gdd`` in R)."""
    eq = ["default", "a", "b", "c"]
    ret = ["acc", "daily", "ndays"]
    if equation not in eq:
        raise ValueError(f"No visible method to compute GDD with equation = '{equation}', "
                         "please provide one of the options: 'default', 'a', 'b', 'c'\n")
    if return_as not in ret:
        raise ValueError(f"No visible method to return GDD as '{return_as}', please provide "
                         "one of the options: 'acc', 'daily', 'ndays'")
    if return_as == "ndays" and degree_days is None:
        raise ValueError("Please provide a value for the argument 'degree.days' \n")
    tmax = np.array(tmax, dtype=float)
    tmin = np.array(tmin, dtype=float)
    with np.errstate(invalid="ignore"):
        if equation in ("default", "a"):
            g = (tmax + tmin) / 2 - tbase
        elif equation == "b":
            tmin[tmin < tbase] = tbase
            tmax[tmax < tbase] = tbase
            g = (tmax + tmin) / 2 - tbase
        else:
            if tbase_max is None:
                raise ValueError("argument 'tbase_max' is required when equation = 'c'")
            tmax[tmax > tbase_max] = tbase_max
            tmin[tmin < tbase] = tbase
            g = (tmax + tmin) / 2 - tbase
        g[g < 0] = 0
    if return_as == "ndays":
        g = np.where(np.isnan(g), 0, g)
        return int(np.sum(np.cumsum(g) <= degree_days))
    if return_as == "daily":
        return g
    return np.cumsum(g)


def GDD(object, tmin=None, day_one=None, tbase=10, span=None, last_day=None,
        equation="default", return_as="acc", degree_days=None, tbase_max=None, pars=None,
        dates=None, as_sf=True, **kwargs):
    """Growing degree-days (``GDD`` in R).

    Parameters
    ----------
    object : vector of maximum temperature, ClimaArray, coordinates or
        GeoDataFrame
    tmin : vector of minimum temperature, for the default method
    tbase : float
        Base temperature.
    equation : {"default", "a", "b", "c"}
        "default" and "a" use the mean temperature minus ``tbase``. "b" sets
        tmax and tmin below ``tbase`` to ``tbase``. "c" also caps tmax at
        ``tbase_max``.
    return_as : {"acc", "daily", "ndays"}
        Accumulated or daily degree-days, or the number of days needed to
        reach ``degree_days``.
    """
    kind = classify(object)
    if kind == "default":
        res = gdd(object, tmin, tbase=tbase, tbase_max=tbase_max, degree_days=degree_days,
                  equation=equation, return_as=return_as)
        return pd.DataFrame({"gdd": np.atleast_1d(res)})
    if return_as == "ndays" and degree_days is None:
        raise ValueError("Please provide a value for the argument 'degree.days' \n")
    temp = _temp_series(object, day_one, span, last_day, pars, dates=dates, to_end=True, **kwargs)
    frames = []
    for i, x in temp.groupby("id", sort=True):
        g = gdd(x["tmax"], x["tmin"], tbase=tbase, tbase_max=tbase_max, degree_days=degree_days,
                equation=equation, return_as=return_as)
        if return_as == "ndays":
            frames.append(pd.DataFrame({"gdd": [g]}))
        else:
            frames.append(pd.DataFrame({"id": i, "dates": x["date"].to_numpy(), "gdd": g}))
    out = pd.concat(frames, ignore_index=True)
    if kind == "sf" and as_sf and return_as == "ndays":
        return pd.concat([object.reset_index(drop=True), out], axis=1)
    return out


# evapotranspiration -----------------------------------------------------------
def _daylight():
    with resources.files("pyclimatrends").joinpath("data/daylight.csv").open() as f:
        return pd.read_csv(f)


def _round_half_even(x, base):
    return base * np.round(np.asarray(x, dtype=float) / base)


def _p_daytime(lat, month):
    """Mean daily percentage of annual daytime hours (Blaney-Criddle table)."""
    lat = np.array(np.atleast_1d(lat), dtype=float)
    beyond = ~np.isnan(lat) & (np.abs(lat) > 60)
    if beyond.any():
        warnings.warn("latitude beyond 60 degrees: the Blaney-Criddle daylight table stops at 60, "
                      "so p is taken at 60 degrees")
        lat[beyond] = np.sign(lat[beyond]) * 60
    tab = _daylight()
    l = _round_half_even(lat, 5)
    month = np.resize(np.atleast_1d(month).astype(int), len(l))
    out = []
    for li, m in zip(l, month):
        row = tab.index[tab["y"] == li]
        out.append(tab.loc[row[0], str(m)] if len(row) else np.nan)
    return np.array(out)


def _eto(temp, Kc=1, p=0.27):
    tmean = np.array([(np.nanmean(x["tmax"]) + np.nanmean(x["tmin"])) / 2
                      for _, x in temp.groupby("id", sort=True)])
    return pd.DataFrame({"ETo": p * (0.46 * tmean + 8) * Kc})


def ETo(object, tmin=None, day_one=None, Kc=1, lat=None, month=None, p=None, span=None,
        last_day=None, pars=None, dates=None, as_sf=True, **kwargs):
    """Reference evapotranspiration, Blaney-Criddle method (``ETo`` in R).

    ETo = p * (0.46 * Tmean + 8) * Kc, where p is the mean daily percentage
    of annual daytime hours, taken from the FAO table by latitude and month
    (0.27 when no latitude is given).

    Parameters
    ----------
    object : vector of maximum temperature, ClimaArray, coordinates or
        GeoDataFrame
    tmin : vector of minimum temperature, for the default method
    Kc : float
        Crop factor.
    lat : float or list, optional
        Latitude of each point, to look up p.
    month : int, optional
        Month, for the default method.
    """
    kind = classify(object)
    if kind == "default":
        if lat is not None and month is not None:
            p = _p_daytime(lat, month)
        if p is None:
            p = 0.27
        temp = pd.DataFrame({"id": 1, "tmax": np.asarray(object, float),
                             "tmin": np.asarray(tmin, float)})
        return _eto(temp, Kc, p)
    d1 = coerce2date(day_one)
    m = np.array([int(str(x)[5:7]) for x in d1])
    if kind == "array":
        if lat is not None:
            p = _p_daytime(lat, m)
        if p is None:
            p = 0.27
        temp = _temp_series(object, day_one, span, last_day, pars, dates=dates, to_end=True)
        return _eto(temp, Kc, p)
    if kind == "sf":
        lat_ = lonlat_from_sf(object)["lat"].to_numpy()
    else:
        arr = np.asarray(object, float)
        if arr.shape[1] != 2:
            raise ValueError("Subscript out of bounds. In ETo.default(), only lonlat should be "
                             "provided. \n")
        lat_ = arr[:, 1]
    p = _p_daytime(lat_, m)
    temp = _temp_series(object, day_one, span, last_day, pars, **kwargs)
    res = _eto(temp, Kc, p)
    if kind == "sf" and as_sf:
        return pd.concat([object.reset_index(drop=True), res], axis=1)
    return res


# crop sensitive indices -------------------------------------------------------
def _hts(x, y=None, threshold=None):
    x = np.asarray(x, float)
    if y is not None:
        x = (x + np.asarray(y, float)) / 2
    n = np.sum(~np.isnan(x))
    if n == 0:
        return np.nan
    return np.nansum(x > threshold) / n


def _hse(x, threshold=31):
    if _all_na(x):
        return np.nan
    a = _longest_run(_cmp(x, ">=", threshold))
    return 0 if a == 1 else a


def _hse2(x, threshold=31):
    if _all_na(x):
        return np.nan
    a = _run_lengths(_cmp(x, ">=", threshold))
    return a[a >= 2].sum() / np.sum(~np.isnan(np.asarray(x, float)))


def _cdi(x, y=None, threshold=None):
    x = np.asarray(x, float)
    if y is not None:
        x = (x + np.asarray(y, float)) / 2
    if _all_na(x):
        return np.nan
    return max(np.nanmean(x) - threshold, 0)


def _crop_sensitive(temp, hts_mean_threshold=None, hts_max_threshold=None, hse_threshold=None,
                    cdi_mean_threshold=None, cdi_max_threshold=None, lethal_threshold=None):
    hts_mean = [32, 35, 38] if hts_mean_threshold is None else list(np.atleast_1d(hts_mean_threshold))
    hts_max = [36, 39, 42] if hts_max_threshold is None else list(np.atleast_1d(hts_max_threshold))
    hse = [31] if hse_threshold is None else list(np.atleast_1d(hse_threshold))
    cdi_mean = [22, 23, 24] if cdi_mean_threshold is None else list(np.atleast_1d(cdi_mean_threshold))
    cdi_max = [27, 28, 29] if cdi_max_threshold is None else list(np.atleast_1d(cdi_max_threshold))
    lethal = [43, 46, 49] if lethal_threshold is None else list(np.atleast_1d(lethal_threshold))

    def fmt(v):
        return f"{v:g}"

    names = ([f"hts_mean_{fmt(t)}" for t in hts_mean] + [f"hts_max_{fmt(t)}" for t in hts_max]
             + [f"hse_{fmt(t)}" for t in hse] + [f"hse_ms_{fmt(t)}" for t in hse]
             + [f"cdi_mean_{fmt(t)}" for t in cdi_mean] + [f"cdi_max_{fmt(t)}" for t in cdi_max]
             + [f"lethal_{fmt(t)}" for t in lethal])
    rows = []
    for _, y in temp.groupby("id", sort=True):
        mx, mn = y["tmax"].to_numpy(float), y["tmin"].to_numpy(float)
        rows.append([_hts(mx, mn, t) for t in hts_mean] + [_hts(mx, None, t) for t in hts_max]
                    + [_hse2(mx, t) for t in hse] + [_hse(mx, t) for t in hse]
                    + [_cdi(mx, mn, t) for t in cdi_mean] + [_cdi(mx, None, t) for t in cdi_max]
                    + [_hts(mx, mn, t) for t in lethal])
    out = pd.DataFrame(rows, columns=names)
    out.index = np.arange(1, len(out) + 1)
    return out


def crop_sensitive(object, tmin=None, day_one=None, span=None, last_day=None,
                   hts_mean_threshold=None, hts_max_threshold=None, hse_threshold=None,
                   cdi_mean_threshold=None, cdi_max_threshold=None, lethal_threshold=None,
                   pars=None, dates=None, as_sf=True, **kwargs):
    """Crop sensitive temperature indices (``crop_sensitive`` in R).

    hts_mean and hts_max are the share of days with mean or maximum
    temperature above each threshold; hse the share of days in heat stress
    events of two days or more; hse_ms the longest heat stress event; cdi
    the crop duration index of mean or maximum temperature; lethal the
    share of days with mean temperature above lethal thresholds.
    """
    kind = classify(object)
    thr = dict(hts_mean_threshold=hts_mean_threshold, hts_max_threshold=hts_max_threshold,
               hse_threshold=hse_threshold, cdi_mean_threshold=cdi_mean_threshold,
               cdi_max_threshold=cdi_max_threshold, lethal_threshold=lethal_threshold)
    if kind == "default":
        temp = pd.DataFrame({"id": 1, "tmax": np.asarray(object, float),
                             "tmin": np.asarray(tmin, float)})
        return _crop_sensitive(temp, **thr)
    temp = _temp_series(object, day_one, span, last_day, pars, dates=dates, **kwargs)
    res = _crop_sensitive(temp, **thr)
    if kind == "sf" and as_sf:
        return pd.concat([object.reset_index(drop=True), res.reset_index(drop=True)], axis=1)
    return res


# late frost -------------------------------------------------------------------
def _latefrost(tmax, tmin, dates, tbase, tfrost, equation="b"):
    g = gdd(tmax, tmin, tbase=tbase, equation=equation, return_as="daily")
    tmin = np.asarray(tmin, float)
    with np.errstate(invalid="ignore"):
        frost = ((tmin <= tfrost) & (g == 0)).astype(int)
    ids = np.zeros(len(frost), dtype=int)
    k = 0
    for i in range(len(frost)):
        if i == 0 or frost[i] != frost[i - 1]:
            k += 1
        ids[i] = k
    rows = []
    for k in np.unique(ids):
        sel = ids == k
        first = np.flatnonzero(sel)[0]
        total = np.nansum(g[sel])
        is_frost = frost[first] == 1
        event = "frost" if is_frost else ("latent" if total == 0 else "warming")
        rows.append((dates[first], total, event, int(sel.sum())))
    out = pd.DataFrame(rows, columns=["date", "gdd", "event", "duration"])
    out["event"] = pd.Categorical(out["event"], categories=["frost", "latent", "warming"])
    out.index = np.arange(1, len(out) + 1)
    return out


def late_frost(object, tmin=None, day_one=None, tbase=4, tfrost=-2, span=None, last_day=None,
               equation="b", dates=None, pars=None, **kwargs):
    """Late spring frost events (``late_frost`` in R).

    Splits the season into frost events (minimum temperature at or below
    ``tfrost`` with no degree-days), latent events (no frost and no
    degree-days) and warming events, with the degree-days and duration of
    each.
    """
    kind = classify(object)
    if kind == "default":
        d = coerce2date(dates) if dates is not None else np.full(len(object), np.datetime64("NaT"))
        return _latefrost(object, tmin, pd.to_datetime(d), tbase, tfrost, equation)
    temp = _temp_series(object, day_one, span, last_day, pars, dates=dates, to_end=True,
                        **kwargs)
    frames = []
    for i, x in temp.groupby("id", sort=True):
        lf = _latefrost(x["tmax"].to_numpy(), x["tmin"].to_numpy(), x["date"].to_numpy(), tbase,
                        tfrost, equation)
        lf.insert(0, "id", i)
        frames.append(lf)
    out = pd.concat(frames, ignore_index=True)
    out.index = np.arange(1, len(out) + 1)
    return out


# cumulative rain ---------------------------------------------------------------
def cumrain(x):
    """Maximum length of consecutive days with rain >= 1 mm so far (``cumrain``)."""
    a = (np.asarray(x, float) >= 1).astype(float)
    for i in range(1, len(a)):
        a[i] = a[i - 1] + a[i] if a[i] == 1 else 0
    return np.maximum.accumulate(a) if len(a) else a


def cumdrought(x):
    """Maximum length of consecutive days with rain < 1 mm so far (``cumdrought``)."""
    a = (np.asarray(x, float) < 1).astype(float)
    for i in range(1, len(a)):
        a[i] = a[i - 1] + a[i] if a[i] == 1 else 0
    return np.maximum.accumulate(a) if len(a) else a
