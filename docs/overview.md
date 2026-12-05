# Climate variability indices in Python

This vignette follows the Overview vignette of the R package climatrends
(de Sousa, van Etten, Neby and Solberg) and runs each example with
pyclimatrends. The numbers match the R output.

Every index function takes the same kinds of input as in R.

- Two vectors or data frames of daily maximum and minimum temperature, or
  one of daily rainfall, with `dates`.
- A `ClimaArray` of points by days by two layers (maximum and minimum
  temperature), the Python form of the R array, with `day_one` and `span`
  or `last_day`.

In R, a data frame of `lon` and `lat` also fetches the data from NASA POWER.
pyclimatrends does not fetch data. Daily rainfall and temperature for
points come from [environment-data](https://github.com/AgrDataSci/environment-data),
the environment layer of maniva, and `from_environment_data()` turns its
output into the matrix or the `ClimaArray` these functions take.

```sh
# points.csv has the columns id, lat, lon
uv run environment-data/skills/chirps-rainfall/scripts/fetch.py points.csv rain.parquet \
    --start 2018-11-01 --end 2018-12-31
uv run environment-data/skills/chirts-temperature/scripts/fetch.py points.csv temp.parquet \
    --start 2018-11-01 --end 2018-12-31
```

Code blocks marked `py` below read such files, so they need the fetch first.

## Temperature

Temperature indices for the first half of 2019 in Innlandet county, Norway.

```python
from pyclimatrends import ETo, GDD, crop_sensitive, late_frost, rainfall, temperature
from pyclimatrends.datasets import innlandet, temp_dat

i = innlandet()
temp1 = temperature(i["tmax"], i["tmin"])
temp1
```

Set `timeseries=True` to compute the indices for windows of `intervals`
days.

```python
temp2 = temperature(i["tmax"], i["tmin"], dates=i["dates"], timeseries=True, intervals=30)
temp2
```

## Growing degree-days

GDD with the equation adjusted for cold regions.

```python
gdd = GDD(i["tmax"], i["tmin"], tbase=2, equation="b")
gdd
```

`return_as="daily"` gives the daily degree-days and `return_as="ndays"`
the number of days to reach a heat sum. The Korean pine needs 105 degree-days
above 5 °C to start photosynthesis.

```py
from pyclimatrends import from_environment_data

# temp.parquet from chirts-temperature for a point at lon 129.19, lat 36.39
temp = from_environment_data("temp.parquet")
GDD(temp, day_one="2019-04-01", last_day="2019-10-01", tbase=5,
    degree_days=105, return_as="ndays")
```

## Late spring frost

Frost events after warmth, with their duration, the degree-days during
frost, and the latency and warming periods.

```python
lf = late_frost(i["tmax"], i["tmin"], dates=i["dates"], tbase=2)
lf
```

## Rainfall

Rainfall indices for ten points from a matrix of CHIRPS rainfall, points by
days with dates as column names.

```python
from pyclimatrends.datasets import rain_dat

rain = rainfall(rain_dat(), day_one="2013-10-27", span=11)
rain
```

The same for two points in Peru, with rainfall from environment-data.

```py
rain = from_environment_data("rain.parquet")
rainfall(rain, day_one="2018-11-01", last_day="2018-12-31")
```

## Crop sensitive indices

Heat stress, frost and cold indices for each point.
Thresholds change with the `*_threshold` arguments, such as
`hts_max_threshold=[35, 38]`.

```python
crop_sensitive(temp_dat(), day_one="2013-10-27", last_day="2013-11-04")
```

For the five points of `datasets.lonlatsf()` in Sinop, Brazil, fetch their
temperature with environment-data and pass it the same way.

```py
temp = from_environment_data("temp.parquet")
crop_sensitive(temp, day_one="2018-12-01", last_day="2019-01-31")
```

## Reference evapotranspiration

Blaney-Criddle evapotranspiration for ten points, each with its own span.

```python
eto = ETo(temp_dat(), day_one="2013-10-28",
          span=[9, 10, 11, 12, 8, 10, 11, 11, 12, 10],
          lat=[25] * 10, Kc=0.92)
eto
```

## Climate covariates for a tricot trial

In maniva analyses each tricot plot gets climate indices from its own
planting date. The commonbean data hold 842 tricot plots of common bean in
Central America (van Etten et al. 2019, PNAS) with their
planting dates and daily land surface temperature from MODIS.

```python
from pyclimatrends.datasets import commonbean

cb = commonbean()
trial, arr = cb["trial_data"], cb["temperature"]
d1 = trial["planting_date"].dt.strftime("%Y-%m-%d").tolist()

# temperature indices for the first 45 days after planting
covars = temperature(arr, day_one=d1, span=45)

# days to reach 300 degree-days above 10 °C
covars["gdd_days"] = GDD(arr, day_one=d1, degree_days=300, return_as="ndays", tbase=10)["gdd"]
covars.head()
```

These covariates join the rankings in pygosset and pyPlackettLuce, for a
Plackett-Luce tree that splits plots by climate. For a new trial, fetch
each plot's window from its own planting date with environment-data
(`--date-col planting_date --days 45`) and read it with
`from_environment_data()`.
