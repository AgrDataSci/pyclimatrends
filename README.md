# pyclimatrends

<!-- badges: start -->
[![tests](https://github.com/AgrDataSci/pyclimatrends/actions/workflows/tests.yml/badge.svg)](https://github.com/AgrDataSci/pyclimatrends/actions/workflows/tests.yml)
[![Project Status: WIP](https://www.repostatus.org/badges/latest/wip.svg)](https://www.repostatus.org/#wip)
[![Lifecycle: experimental](https://img.shields.io/badge/lifecycle-experimental-orange.svg)](https://lifecycle.r-lib.org/articles/stages.html#experimental)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
<!-- badges: end -->

Climate variability indices for ecological and crop models in Python. Temperature and rainfall indices, growing degree-days, late spring frost, crop sensitive indices and reference evapotranspiration.

## A port of the R package climatrends

pyclimatrends mirrors the R package [climatrends](https://github.com/AgrDataSci/climatrends) version 1.3.0. Functions, arguments, defaults and results follow the R package, so R code translates line by line. The tests are those of the R package and its help pages, run against values computed in R.

climatrends is the work of **Kauê de Sousa, Jacob van Etten, Magne Neby and Svein Ø. Solberg**. Please cite it when you use this package.

> de Sousa, K., van Etten, J., Neby, M. and Solberg, S. Ø. (2023). Climate variability indices for ecological and crop models in R: the climatrends package. *Journal of Open Source Software*, 8(85), 4405. <https://doi.org/10.21105/joss.04405>

pyclimatrends is part of the analysis layer of [maniva](https://github.com/AgrDataSci/maniva), an open commons for agricultural research. It computes the climate covariates of tricot trials in Python, for people and AI agents that cannot run R.

## Install

```bash
pip install git+https://github.com/AgrDataSci/pyclimatrends
```

It needs numpy and pandas. geopandas is optional, for points given as an `sf`-like GeoDataFrame.

## Use

```python
from pyclimatrends import GDD, temperature
from pyclimatrends.datasets import innlandet

i = innlandet()
temperature(i["tmax"], i["tmin"])
temperature(i["tmax"], i["tmin"], dates=i["dates"], timeseries=True, intervals=30)
GDD(i["tmax"], i["tmin"], tbase=2, equation="b")
```

A data frame of `lon` and `lat` fetches daily data from NASA POWER, as R does through the nasapower package.

```python
import pandas as pd
from pyclimatrends import rainfall

lonlat = pd.DataFrame({"lon": [-73.3, -74.5], "lat": [-6.1, -6.2]})
rainfall(lonlat, day_one="2018-11-01", last_day="2018-12-31")
```

The vignette in [docs/overview.md](docs/overview.md) runs every example of the R Overview vignette and shows how to build climate covariates for each plot of a tricot trial. [docs/r-to-python.md](docs/r-to-python.md) lists each R function with its Python counterpart.

## What is ported

All nine exported functions of climatrends: `temperature`, `rainfall`, `GDD`, `ETo`, `crop_sensitive`, `late_frost`, `get_timeseries`, `cumrain` and `cumdrought`, with the example data `innlandet`, `temp_dat`, `rain_dat`, `lonlatsf` and `commonbean`.

## How it differs from R

- Points by days by two layers, an array in R, are a `ClimaArray` in Python.
- NASA POWER is read through its public API, with no extra package. R uses nasapower.
- Results are pandas data frames. With a GeoDataFrame and `as_sf=True` the indices join its columns, as `as.sf` does in R.

## Validation

`tests/` runs the examples of the help pages, the Overview vignette and the tests of the R package against values from R (`tests/fixtures/make_fixtures.R`). Tests that call NASA POWER skip when it is out of reach.

```bash
pip install -e ".[test]"
pytest
```

## Licence

MIT, as the R package climatrends.
