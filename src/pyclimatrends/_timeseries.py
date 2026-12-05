"""Dates, time spans and the extraction of time series (``get_timeseries``)."""
from __future__ import annotations

import datetime as _dt
import sys
import warnings

import numpy as np
import pandas as pd

__all__ = ["get_timeseries", "ClimaArray", "coerce2date", "from_environment_data"]

ENVIRONMENT_DATA = "https://github.com/AgrDataSci/environment-data"

_EPOCH = np.datetime64("1970-01-01", "D")


def _message(text):
    print(text, file=sys.stderr)


def _no_coordinates():
    raise TypeError(
        "pyclimatrends does not fetch data for coordinates, unlike the R package with "
        "nasapower. Get daily data for the points with the environment layer of maniva "
        f"({ENVIRONMENT_DATA}), then pass them through from_environment_data().")


def coerce2date(x):
    """Coerce dates as R's internal ``.coerce2Date``.

    Accepts dates, datetimes, strings in ISO format ("YYYY-MM-DD") and
    numbers of days since 1970-01-01. Raises an error for invalid dates.
    """
    arr = np.atleast_1d(np.asarray(x, dtype=object))
    out = []
    for v in arr:
        if isinstance(v, (np.datetime64,)):
            out.append(np.datetime64(v, "D"))
        elif isinstance(v, (pd.Timestamp, _dt.datetime)):
            out.append(np.datetime64(pd.Timestamp(v).date(), "D"))
        elif isinstance(v, _dt.date):
            out.append(np.datetime64(v, "D"))
        elif isinstance(v, str):
            try:
                d = _dt.datetime.strptime(v, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError("Visible method to coerce given dates to as.Date returning NAs \n")
            out.append(np.datetime64(d, "D"))
        elif isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v):
            out.append(_EPOCH + np.timedelta64(int(v), "D"))
        else:
            raise ValueError("No visible method to coerce given dates to as.Date \n")
    return np.array(out, dtype="datetime64[D]")


class ClimaArray:
    """Daily maximum and minimum temperature for several points.

    Python counterpart of the R arrays such as ``temp_dat``, with dimension
    points x days x 2. ``values[:, :, 0]`` is the maximum and
    ``values[:, :, 1]`` the minimum temperature, and ``dates`` names the
    days.

    Parameters
    ----------
    values : array, shape (n_points, n_days, 2)
    dates : list of str or dates
    """

    def __init__(self, values, dates, rownames=None):
        values = np.asarray(values, dtype=float)
        if values.ndim != 3 or values.shape[2] != 2:
            raise ValueError("values must have shape (points, days, 2)")
        dates = [str(d) for d in coerce2date(dates)]
        if len(dates) != values.shape[1]:
            raise ValueError("dates must name every day")
        self.values = values
        self.dates = dates
        self.rownames = rownames

    @classmethod
    def from_frames(cls, tmax, tmin):
        """Build from two data frames with dates as column names."""
        if list(tmax.columns) != list(tmin.columns):
            raise ValueError("tmax and tmin must have the same dates")
        return cls(np.stack([tmax.to_numpy(float), tmin.to_numpy(float)], axis=2),
                   list(tmax.columns), list(tmax.index))

    def __getitem__(self, key):
        return ClimaArray(self.values[key], self.dates)

    @property
    def shape(self):
        return self.values.shape

    def layer(self, k):
        return pd.DataFrame(self.values[:, :, k], columns=self.dates)


def _is_date_label(v):
    try:
        coerce2date(str(v))
        return True
    except ValueError:
        return False


def classify(object):
    """Which R method applies: default, matrix, array or lonlat (coordinates,
    which pyclimatrends does not fetch)."""
    if isinstance(object, ClimaArray):
        return "array"
    if isinstance(object, (tuple, list)) and len(object) == 2 and all(
            isinstance(o, pd.DataFrame) for o in object):
        return "array"
    if isinstance(object, pd.DataFrame):
        if object.shape[1] and all(_is_date_label(c) for c in object.columns):
            return "matrix"
        return "lonlat"
    arr = np.asarray(object)
    if arr.ndim == 3:
        return "array"
    if arr.ndim == 2:
        return "lonlat"
    return "default"


def as_clima_array(object, dates=None):
    if isinstance(object, ClimaArray):
        return object
    if isinstance(object, (tuple, list)):
        return ClimaArray.from_frames(object[0], object[1])
    if dates is None:
        raise ValueError("`dates` must name the days of a 3-dimensional array")
    return ClimaArray(object, dates)


def from_environment_data(data, id="id", date="date", value=None):
    """Turn the long output of maniva's environment-data into the input of
    the index functions.

    environment-data (https://github.com/AgrDataSci/environment-data)
    returns one row per point and day. Rainfall from CHIRPS
    (``precip_mm``) or any single variable becomes a data frame of points
    by days with dates as column names, the matrix input of ``rainfall``.
    Temperature from CHIRTS-ERA5 (``tmax_c`` and ``tmin_c``) becomes a
    :class:`ClimaArray`, the array input of ``temperature``, ``GDD``,
    ``ETo``, ``crop_sensitive`` and ``late_frost``.

    Parameters
    ----------
    data : DataFrame or path to a parquet or CSV file
    id, date : str
        Columns of the point and the day.
    value : str or (str, str), optional
        Column of the values, or the columns of maximum and minimum
        temperature. By default ``("tmax_c", "tmin_c")`` when present, then
        ``"precip_mm"``.

    Returns
    -------
    DataFrame or ClimaArray, with points in the order of first appearance
    and every day from the first to the last date (missing days are NaN).
    """
    if isinstance(data, (str, bytes)) or hasattr(data, "__fspath__"):
        path = str(data)
        data = pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)
    if value is None:
        if {"tmax_c", "tmin_c"} <= set(data.columns):
            value = ("tmax_c", "tmin_c")
        elif "precip_mm" in data.columns:
            value = "precip_mm"
        else:
            raise ValueError("give `value`, the column (or tmax and tmin columns) to use")
    ids = list(pd.unique(data[id]))
    d = pd.to_datetime(data[date]).dt.normalize()
    days = pd.date_range(d.min(), d.max(), freq="D")
    cols = [str(x.date()) for x in days]

    def wide(col):
        w = (data.assign(**{date: d}).pivot_table(index=id, columns=date, values=col,
                                                   aggfunc="first", dropna=False)
             .reindex(index=ids, columns=days))
        w.columns = cols
        return w

    if isinstance(value, str):
        return wide(value)
    tmax, tmin = wide(value[0]), wide(value[1])
    return ClimaArray(np.stack([tmax.to_numpy(float), tmin.to_numpy(float)], axis=2), cols, ids)


def st_span(day_one, span=None, last_day=None, days_before=0):
    """Begin and end dates of each time window (``.st_span``)."""
    day_one = coerce2date(day_one)
    if span is None and last_day is None:
        raise ValueError("No visible time span, either argument 'span' or 'last.day' "
                         "should be provided \n")
    if span is not None and last_day is not None:
        raise ValueError("No visible bound for conflicting arguments, please provide either "
                         "'span' or 'last.day'\n")
    if span is not None:
        span = np.atleast_1d(np.asarray(span)).astype(int)
    if last_day is not None:
        last_day = coerce2date(last_day)
        if len(last_day) > 1:
            warnings.warn("argument 'last.day' has length > 1 and only the first element will be used")
        if len(day_one) > 1:
            warnings.warn("argument 'day.one' has length > 1 and only the first element will be used")
        span = np.array([int((last_day[0] - day_one[0]).astype(int)) + 1])
    days_before = 0 if days_before is None else int(days_before)
    b = day_one - np.timedelta64(days_before, "D")
    e = day_one + (span - 1).astype("timedelta64[D]")
    span = (e - b).astype(int) + 1
    return dict(dates=np.array([b.min(), e.max()]), begin=b, end=e, maxend=e.max(),
                day_one=day_one, span=span, maxspan=int(np.max(span)))


def st_ts(values, dates, days, span):
    """Long series for each point between its begin date and span (``.st_ts``)."""
    values = np.asarray(values, dtype=float)
    n = values.shape[0]
    dates = [str(d) for d in dates]
    span = np.resize(np.atleast_1d(span), n) if len(np.atleast_1d(span)) < n else np.atleast_1d(span)
    days = np.atleast_1d(days)
    days = np.resize(days, n) if len(days) < n else days
    pos = {d: k for k, d in enumerate(dates)}
    rows = []
    for i in range(n):
        start = pos.get(str(days[i]))
        if start is None:
            raise ValueError(f"day {days[i]} is not among the dates of the data")
        end = start + int(span[i])
        if end > len(dates):
            raise ValueError("subscript out of bounds")
        for k in range(start, end):
            rows.append((i + 1, dates[k], values[i, k]))
    out = pd.DataFrame(rows, columns=["id", "date", "value"])
    out["date"] = pd.to_datetime(out["date"])
    out["id"] = out["id"].astype(int)
    return out


def _matrix_timeseries(values, dates, day_one, span=None, last_day=None, days_before=0):
    dmo = values.shape[1]
    if span is not None and np.max(span) > dmo:
        raise ValueError("subscript out of bounds,'span' is larger than the dim[2] of provided "
                         "'object' \n")
    sts = st_span(day_one, span, last_day, days_before)
    return st_ts(values, dates, sts["begin"], sts["span"])


def get_timeseries(object, day_one, span=None, last_day=None, days_before=0, dates=None):
    """Time series of each point from a start date (``get_timeseries`` in R).

    Parameters
    ----------
    object : DataFrame or ClimaArray
        A matrix of values (points x days, with dates as column names) or an
        array of maximum and minimum temperature (:class:`ClimaArray`). See
        :func:`from_environment_data`. Coordinates are not fetched.
    day_one : date or list of dates
        First day of each time series.
    span : int or list of int, optional
        Length of each time series, in days.
    last_day : date, optional
        Last day of the time series, instead of ``span``.
    days_before : int
        Days to include before ``day_one``.

    Returns
    -------
    A list of data frames with columns id, date and value: one for a
    matrix, two (maximum then minimum temperature) for an array.
    """
    kind = classify(object)
    if kind == "matrix":
        return [_matrix_timeseries(object.to_numpy(float), list(object.columns), day_one, span,
                                   last_day, days_before)]
    if kind == "array":
        ca = as_clima_array(object, dates)
        return [_matrix_timeseries(ca.values[:, :, k], ca.dates, day_one, span, last_day,
                                   days_before) for k in (0, 1)]
    if kind == "lonlat":
        _no_coordinates()
    raise TypeError("object must be a matrix or an array")
