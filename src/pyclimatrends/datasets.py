"""Example data sets of the R package climatrends.

* ``rain_dat``: CHIRPS rainfall for 10 points over 15 days (a data frame
  with dates as columns, the matrix input of :func:`rainfall`)
* ``temp_dat``: maximum and minimum temperature for 10 points over 15 days
  (a :class:`ClimaArray`)
* ``innlandet``: daily temperature of one point in Innlandet, Norway, from
  2019-01-01 to 2019-07-01
* ``lonlatsf``: five points near Sinop, Brazil (a GeoDataFrame when
  geopandas is installed, else a data frame of lon and lat)
* ``commonbean``: tricot trials of common bean in Nicaragua with MODIS
  temperature (van Etten et al. 2019)

Sources: Funk, C. et al. (2015) Scientific Data 2, 150066,
doi:10.1038/sdata.2015.66; van Etten, J. et al. (2019) PNAS 116 (10),
4194-4199, doi:10.1073/pnas.1813720116.
"""
from __future__ import annotations

from importlib import resources

import numpy as np
import pandas as pd

from ._timeseries import ClimaArray

__all__ = ["rain_dat", "temp_dat", "innlandet", "lonlatsf", "commonbean"]


def _open(name):
    return resources.files("pyclimatrends").joinpath("data", name).open("rb")


def _read(name, **kw):
    with _open(name) as f:
        return pd.read_csv(f, **kw)


def rain_dat():
    """Rainfall (mm) for 10 points (rows) and 15 days (columns)."""
    return _read("rain_dat.csv", index_col=0)


def temp_dat():
    """Maximum and minimum temperature for 10 points and 15 days."""
    return ClimaArray.from_frames(_read("temp_dat_tmax.csv", index_col=0),
                                  _read("temp_dat_tmin.csv", index_col=0))


def innlandet():
    """Daily temperature of one point in Innlandet, Norway (id, dates, tmax,
    tmin)."""
    df = _read("innlandet.csv")
    df["dates"] = pd.to_datetime(df["dates"])
    return df


def lonlatsf():
    """Five points near Sinop, Brazil."""
    df = _read("lonlatsf.csv")
    try:
        import geopandas as gpd

        return gpd.GeoDataFrame(geometry=gpd.points_from_xy(df["lon"], df["lat"]))
    except ImportError:
        return df


def commonbean():
    """Tricot trials of common bean in Nicaragua with daily temperature.

    Returns a dict with ``trial_data`` (lon, lat, season, year,
    planting_date and, when pyplackettluce is installed, ``G``, the grouped
    rankings) and ``temperature``, a :class:`ClimaArray` of 842 plots by
    639 days.
    """
    trial = _read("commonbean_trial_data.csv").drop(columns="G")
    trial["season"] = pd.Categorical(trial["season"],
                                     categories=["Pr15", "Po15", "Ap15", "Po16", "Ap16"])
    trial["planting_date"] = pd.to_datetime(trial["planting_date"])
    try:
        from pyplackettluce import Rankings, group

        rk = _read("commonbean_rankings.csv")
        R = Rankings(rk.drop(columns="index").to_numpy(), list(rk.columns[1:]))
        trial.insert(0, "G", list(group(R, rk["index"].to_numpy())))
    except ImportError:
        pass
    tmax = _read("commonbean_tmax.csv.gz", index_col=0, compression="gzip")
    tmin = _read("commonbean_tmin.csv.gz", index_col=0, compression="gzip")
    return {"trial_data": trial, "temperature": ClimaArray.from_frames(tmax, tmin)}
