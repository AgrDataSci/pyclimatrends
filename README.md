# pyclimatrends

<!-- badges: start -->
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25200125.svg)](https://doi.org/10.5281/zenodo.25200125)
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

Cite this port as

> de Sousa, K. (2026). pyclimatrends. Climate variability indices for ecological and crop models in Python. Version 1.3.0.0. Zenodo. <https://doi.org/10.5281/zenodo.25200125>

## Install

```bash
pip install git+https://github.com/AgrDataSci/pyclimatrends
```

It needs numpy and pandas, and pyarrow to read parquet files (`pyclimatrends[parquet]`).

## Use

```python
from pyclimatrends import GDD, temperature
from pyclimatrends.datasets import innlandet

i = innlandet()
temperature(i["tmax"], i["tmin"])
temperature(i["tmax"], i["tmin"], dates=i["dates"], timeseries=True, intervals=30)
GDD(i["tmax"], i["tmin"], tbase=2, equation="b")
```

## Climate data for points

pyclimatrends does not download data. Daily rainfall and temperature for farms and trial sites come from [environment-data](https://github.com/AgrDataSci/environment-data), the environment layer of maniva, with CHIRPS, CHIRTS-ERA5 and AgERA5. `from_environment_data()` reads its output into the inputs of the index functions.

```sh
uv run environment-data/skills/chirps-rainfall/scripts/fetch.py points.csv rain.parquet \
    --date-col planting_date --days 45
```

```py
from pyclimatrends import from_environment_data, rainfall

rain = from_environment_data("rain.parquet")
rainfall(rain, day_one=planting_dates, span=45)
```

The vignette in [docs/overview.md](docs/overview.md) runs every example of the R Overview vignette and shows how to build climate covariates for each plot of a tricot trial. [docs/r-to-python.md](docs/r-to-python.md) lists each R function with its Python counterpart. [docs/compatibility.md](docs/compatibility.md) gives the status of each function against R: verified, deliberately different or not ported.

## What is ported

All nine exported functions of climatrends, `temperature`, `rainfall`, `GDD`, `ETo`, `crop_sensitive`, `late_frost`, `get_timeseries`, `cumrain` and `cumdrought`, with the example data `innlandet`, `temp_dat`, `rain_dat`, `lonlatsf` and `commonbean`. `from_environment_data()` is new, to read the output of environment-data.

## How it differs from R

- Points by days by two layers, an array in R, are a `ClimaArray` in Python.
- Coordinates are not fetched. In R a data frame of `lon` and `lat`, or an `sf` object, fetches NASA POWER through nasapower. Here data come from environment-data, so `pars`, `as.sf` and `data.from` are dropped, and a data frame of coordinates raises an error that points to it.
- Results are pandas data frames.

## Validation

`tests/` runs the examples of the help pages, the Overview vignette and the tests of the R package against values from R (`tests/fixtures/make_fixtures.R`). The R tests that call NASA POWER check instead that coordinates point to environment-data, and `tests/test_environment_data.py` checks that its output gives the same indices as the R example data.

```bash
pip install -e ".[test]"
pytest
```

## Licence

MIT, as the R package climatrends. Copyright International Plant Genetic Resources Institute (IPGRI) and Kauê de Sousa.

