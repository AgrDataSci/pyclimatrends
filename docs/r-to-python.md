# From R to Python

Each exported function of climatrends has a counterpart with the same name.
Dots in argument names become underscores (`day.one` becomes `day_one`).

| R | Python |
|---|---|
| `temperature(object, day.one, span, last.day, timeseries, intervals)` | `temperature(object, day_one=, span=, last_day=, timeseries=, intervals=)` |
| `rainfall()` | `rainfall()` |
| `GDD(..., degree.days, return.as, equation)` | `GDD(..., degree_days=, return_as=, equation=)` |
| `ETo(..., lat, Kc)` | `ETo(..., lat=, Kc=)` |
| `crop_sensitive(..., hts_max.threshold)` | `crop_sensitive(..., hts_max_threshold=)` |
| `late_frost()` | `late_frost()` |
| `get_timeseries()` | `get_timeseries()` |
| `cumrain()`, `cumdrought()` | `cumrain()`, `cumdrought()` |
| `rainfall(lonlat, ...)` with NASA POWER | `rainfall(from_environment_data("rain.parquet"), ...)` |
| `data("innlandet")` | `datasets.innlandet()` |
| `data("temp_dat")`, `data("rain_dat")` | `datasets.temp_dat()`, `datasets.rain_dat()` |
| `data("lonlatsf")`, `data("commonbean")` | `datasets.lonlatsf()`, `datasets.commonbean()` |

An R array of points by days by two layers becomes a `ClimaArray`. Build
one from two data frames with `ClimaArray.from_frames(tmax, tmin)`, whose
columns are dates and rows points.

In R, a data frame of `lon` and `lat` or an `sf` object fetches NASA POWER
through the nasapower package. pyclimatrends does not fetch data. Get daily
rainfall and temperature for points with
[environment-data](https://github.com/AgrDataSci/environment-data), the
environment layer of maniva, and read its output with
`from_environment_data()`, which returns the matrix or the `ClimaArray` the
index functions take. The `pars`, `as.sf` and `data.from` arguments are
therefore dropped.
