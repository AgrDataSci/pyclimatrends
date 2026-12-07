# AGENTS.md

Guidance for AI agents working in this repository.

## What this is

pyclimatrends is the Python port of the R package climatrends by Kauê de
Sousa, Jacob van Etten, Magne Neby and Svein Ø. Solberg. It is part of
the analysis layer of maniva (https://github.com/AgrDataSci/maniva), so
agents that cannot run R can compute climate covariates in Python.

## Rules

- The R package is the reference implementation. Every function mirrors
  an R function, with dots in names turned into underscores.
- A change in behaviour needs a matching value from R. Add it to
  `tests/fixtures/make_fixtures.R`, rerun it, and test against
  `tests/fixtures/r_reference.json`. Never edit the JSON by hand.
- Tests mirror `tests/testthat` of the R package, one Python file per R
  file. Keep the test names close to the R ones.
- The code is MIT, as the R package. The copyright line names the
  International Plant Genetic Resources Institute (IPGRI) and Kauê de
  Sousa. Keep it in LICENSE and the README.
- pyclimatrends does not fetch data. Daily weather for points comes from
  environment-data (https://github.com/AgrDataSci/environment-data), the
  environment layer of maniva, read with `from_environment_data()`. Do not
  add NASA POWER or other downloads here.
- Write maniva and tricot in lowercase, always, also at the start of a
  sentence. tricot stands for triadic comparison of technology options.
- Maps use the Equal Earth projection (EPSG:8857).
- Work on the branch `claude-<github username>` and open a pull request.
  Do not merge it.
