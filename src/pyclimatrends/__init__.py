"""pyclimatrends: climate variability indices for ecological and crop models.

A Python port of the R package climatrends by Kauê de Sousa, Jacob van
Etten, Magne Neby and Svein Ø. Solberg.
"""
from ._timeseries import ClimaArray, coerce2date, from_environment_data, get_timeseries
from .indices import (ETo, GDD, crop_sensitive, cumdrought, cumrain, late_frost, rainfall,
                      temperature)
from . import datasets

__version__ = "1.3.0.0"
__all__ = ["ClimaArray", "get_timeseries", "rainfall", "temperature", "GDD", "ETo",
           "crop_sensitive", "late_frost", "cumrain", "cumdrought", "datasets", "coerce2date",
           "from_environment_data"]
