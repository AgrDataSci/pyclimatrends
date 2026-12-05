# Reference values from the R package climatrends for the Python tests.
#
# Each block reproduces an example, a vignette chunk or a test of the R
# package and stores the result. Run from the repository root with R and
# the packages climatrends and jsonlite installed:
#   Rscript tests/fixtures/make_fixtures.R

library(climatrends)
library(jsonlite)

out = list()
df = function(x) {
  x = as.data.frame(x)
  for (n in names(x)) {
    if (inherits(x[[n]], "Date")) x[[n]] = as.character(x[[n]])
    if (is.factor(x[[n]])) x[[n]] = as.character(x[[n]])
  }
  rownames(x) = NULL
  x
}

# test data of the R test suite (tests/test_data.rda)
load("tests/fixtures/test_data.rda")
write.csv(rain, "tests/fixtures/test_rain.csv")
write.csv(temp[, , 1], "tests/fixtures/test_tmax.csv")
write.csv(temp[, , 2], "tests/fixtures/test_tmin.csv")
out$test_d = as.character(d$day)
out$rain_local_ok = df(rainfall(rain, day.one = "2013-10-27", span = 15))
out$temp_local_ok = df(temperature(temp, day.one = "2013-10-27", span = 15))
out$temp_local_ts_ok = df(temperature(temp, day.one = "2013-10-27",
                                      last.day = "2013-11-10",
                                      timeseries = TRUE, intervals = 7))
out$eto_test = df(ETo(temp, day.one = d, span = 10, lat = rep(0, 10)))
out$gdd_ndays_test = df(GDD(temp, day.one = d, degree.days = 45, tbase = 10,
                            return.as = "ndays"))
out$gdd_daily_test = df(GDD(temp[1:2, , ], day.one = d[1:2, ], span = 5, tbase = 10,
                            return.as = "daily"))

# vignette Overview
data("innlandet", package = "climatrends")
out$vig_temp1 = df(temperature(innlandet$tmax, innlandet$tmin))
out$vig_temp2 = df(temperature(innlandet$tmax, innlandet$tmin, dates = innlandet$dates,
                               timeseries = TRUE, intervals = 30))
out$vig_gdd = df(GDD(innlandet$tmax, innlandet$tmin, tbase = 2, equation = "b"))
out$vig_latefrost = df(late_frost(innlandet$tmax, innlandet$tmin,
                                  dates = innlandet$dates, tbase = 2))
data("temp_dat", package = "climatrends")
out$vig_eto = df(ETo(temp_dat, day.one = "2013-10-28",
                     span = c(9, 10, 11, 12, 8, 10, 11, 11, 12, 10),
                     lat = rep(25, 10), Kc = 0.92))

# examples in the help pages
out$ex_gdd_default = df(GDD(innlandet$tmax, innlandet$tmin, tbase = 2))
out$ex_gdd_ndays = df(GDD(temp_dat, day.one = "2013-10-27", degree.days = 90,
                          return.as = "ndays", tbase_max = 32, equation = "c"))
set.seed(78); tmax = runif(50, 37, 47)
set.seed(79); tmin = runif(50, 31, 34)
out$ex_tmax = tmax
out$ex_tmin = tmin
out$ex_eto_default = df(ETo(tmax, tmin, lat = 22, month = 10))
out$ex_eto_array = df(ETo(temp_dat, day.one = "2013-10-28", span = 10, Kc = 0.92))
out$ex_crop_default = df(crop_sensitive(tmax, tmin))
out$ex_crop_array = df(crop_sensitive(temp_dat, day.one = "2013-10-27",
                                      last.day = "2013-11-04"))
out$ex_crop_array2 = df(crop_sensitive(temp_dat, day.one = "2013-10-27",
                                       last.day = "2013-11-04",
                                       hts_mean.threshold = c(24),
                                       hts_max.threshold = c(31, 33)))
data("rain_dat", package = "climatrends")
out$ex_rain_matrix = df(rainfall(rain_dat, day.one = "2013-10-27", span = 11))
out$ex_rain_matrix_ts = df(rainfall(rain_dat, day.one = "2013-10-27", span = 14,
                                    timeseries = TRUE, intervals = 7))
out$ex_temp_array = df(temperature(temp_dat, day.one = "2013-10-27", last.day = "2013-11-04"))
out$ex_temp_array_ts = df(temperature(temp_dat, day.one = "2013-10-27", span = 12,
                                      timeseries = TRUE, intervals = 4))
out$ex_latefrost_array = df(late_frost(temp_dat, day.one = "2013-10-27", tbase = 30))
out$ex_ts_matrix = df(get_timeseries(rain_dat, day.one = "2013-10-27", span = 5)[[1]])
out$ex_cumrain = cumrain(c(0,0.2,1.4,6.1,1.4,5.1,1.5,1.6,0.1,0,7,6,4,6,1.1,1.2,1.5,0))
out$ex_cumrain2 = cumrain(c(1,0,1,1,0,0,1,1,1,0,0,1,1))
out$ex_cumdrought = cumdrought(c(0,0.2,0.4,0.1,0.4,5.1,1.5,1.6,0.1,0,7,6,4,6,0.1,1.2,0.5,0))

# commonbean: indices over the vegetative period of each plot
data("commonbean", package = "climatrends")
cb = commonbean$trial_data
arr = commonbean[[2]]
out$commonbean_temp = df(temperature(arr[1:20, , ], day.one = cb$planting_date[1:20],
                                     span = 45))
out$commonbean_gdd = df(GDD(arr[1:20, , ], day.one = cb$planting_date[1:20],
                            degree.days = 300, return.as = "ndays", tbase = 10))

writeLines(toJSON(out, digits = NA, auto_unbox = TRUE, na = "null", pretty = TRUE),
           "tests/fixtures/r_reference.json")
cat("climatrends", as.character(packageVersion("climatrends")), "\n")
