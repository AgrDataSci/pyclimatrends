# Compatibility with R climatrends

pyclimatrends is a native Python port. It needs no R at run time. R is used only to generate the reference values in `tests/fixtures/` with `tests/fixtures/make_fixtures.R`.

## Reference

| | Version | Source |
|---|---|---|
| climatrends | 1.3.0.9000 (development) | AgrDataSci/climatrends `master` at bb28d99 |
| R | 4.5.3 | conda-forge |

The development version differs from the 1.3.0 release (tag v1.3.0, 233c43f) in two ways, and pyclimatrends follows the development version.

- A missing day ends a spell in every spell index (MLDS and MLWS in `rainfall()`, CFD in `temperature()`). In 1.3.0 they skipped missing days and joined the days on either side.
- `ETo()` beyond 72.5 degrees takes the daylight coefficient at 60 degrees, with a warning. In 1.3.0 it returned NA.

Results agree with 1.3.0 for series without missing days and latitudes up to 72.5 degrees.

## Status of each R export

**Verified** means a test compares the Python result with R values in the fixtures, from the examples, the vignette and the tests of the R package, or with hand-calculated values.

| R | Status | Notes |
|---|---|---|
| `rainfall()` | Verified, 1e-8 | all ten indices; `timeseries` and `intervals`; ten hand-calculated cases (`tests/test_rainfall_cases.py`), from all-missing series to threshold equality |
| `temperature()` | Verified, 1e-8 | all indices, `timeseries`, missing days |
| `GDD()` | Verified, 1e-8 | every `equation`, `tbase`, `tbase_max`, `return.as` daily, acc and ndays |
| `ETo()` | Verified, 1e-8 | `lat`, `Kc`, months and high latitudes |
| `crop_sensitive()` | Verified, 1e-8 | default and changed thresholds, missing days |
| `late_frost()` | Verified, 1e-8 | events, durations and degree-days |
| `get_timeseries()` | Verified, exact | `span`, `last.day`, `days.before`, boundaries and date alignment |
| `cumrain()`, `cumdrought()` | Verified, exact | |
| Coordinates (`data.frame` and `sf` methods, NASA POWER) | Not ported, by design | see below |

Every index function takes the same inputs as the R default, matrix and array methods: vectors with `dates`, a data frame of points by days, or a `ClimaArray` (points by days by maximum and minimum temperature).

## Climate data for coordinates

In R, a data frame of `lon` and `lat` or an `sf` object downloads NASA POWER through nasapower. pyclimatrends does not download data. Daily weather for points comes from [environment-data](https://github.com/AgrDataSci/environment-data), the environment layer of maniva, and `from_environment_data()` turns its output into a matrix or a `ClimaArray`. Coordinates raise an error that points there, and the `pars`, `as.sf` and `data.from` arguments are dropped. Retrieval and computation stay separate, so a frozen file of weather gives the same indices on every run.

## Not compared yet

- Leap years and unsorted or duplicated dates in `get_timeseries()`.
- Incomplete final intervals with `timeseries = TRUE` for every index, beyond those in the R tests.

## Tolerances

Exact for counts, spell lengths, dates and labels. 1e-8 for continuous indices.
