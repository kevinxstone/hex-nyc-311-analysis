# Who calls 311, about what, and how fast does New York answer?

I build voice AI that answers inbound calls for law firms, so I wanted to look at the largest inbound
request line I could find: **NYC 311**, the city's non-emergency number. Every request is public: what it
was about, when it arrived, which agency took it and when it was closed.

**Live Hex app:** [NYC 311 in 2025](https://app.hex.tech/01a251bf-7eb7-725d-875a-d425964e15d1/app/NYC-311-in-2025-035Ah5ssoUObY6BXGLJ4Vi/latest). It is a view-only report with a borough filter, and no
sign-in is needed.

![When requests come in](images/1_when.png)

## What the data shows

Covers all of 2025 in every borough: about 3.66 million requests, estimated from a 10% sample of 365,715.

- **311 is a weekday-morning service.** Volume peaks around 10am Monday to Thursday. The one late-night
  hotspot is Saturday from 10pm to midnight, when about two-thirds of requests are
  noise complaints (against under a quarter across the week).
- **Two-thirds of requests fall into 15 types.** Illegal parking leads, ahead of residential noise and
  heat or hot water.
- **Response time depends almost entirely on which agency gets the request.** The median request closes in
  under 7 hours. Police requests close in about an hour, Buildings takes about 12 days, and helicopter
  noise complaints, which go to Economic Development, take most of a year.
- **Heat complaints follow the heating season.** They fall below 1,000 a week from June to September,
  return in October and reach about 17,000 a week in December. Illegal parking barely moves all year.
- **Residential noise comes in Bronx-heavy bursts.** Early January, mid-October and early December run at
  several times the usual level. In December and January about 70% of residential noise requests come
  from the Bronx, against under 25% in summer, and fewer of them arrive late at night, when ordinary noise
  complaints peak. That looks like bursts of repeat reports from a limited area rather than a citywide
  change. Confirming it would need the address fields, which the sample leaves out.

| | |
|---|---|
| ![Top complaint types](images/2_what.png) | ![Time to close by agency](images/3_how_fast.png) |

![Weekly volume for the top three types](images/4_seasonal.png)

## How it is built

[`analysis.ipynb`](analysis.ipynb) is one notebook in a pandas, SQL and matplotlib flow:

1. **Load and clean with pandas.** Parse timestamps, flag requests stamped exactly at midnight (date-only
   records that would fake a midnight spike) and drop impossible close times.
2. **Filter.** One `borough` input. Every chart and number recalculates from it.
3. **Aggregate with SQL.** Each question is one SQL query over the cleaned DataFrame: DuckDB when it runs
   locally, a SQL cell in Hex.
4. **Plot with matplotlib.**

Every title and date range is computed from the data, so the same notebook covers whatever months the data
file holds.

### In Hex

[NYC 311 in 2025](https://app.hex.tech/01a251bf-7eb7-725d-875a-d425964e15d1/app/NYC-311-in-2025-035Ah5ssoUObY6BXGLJ4Vi/latest) is a report with the code hidden. A viewer sees the title and intro, a
**Borough** dropdown, the year in three numbers (estimated requests, median time to close, share closed
within 24 hours), the four questions with their charts, the residential-noise-by-month table from "Bursts
worth checking", and the findings and caveats. The dropdown offers All (the default), Bronx, Brooklyn,
Manhattan, Queens and Staten Island. Changing it recalculates every number and chart except the
noise-by-month table, which always covers all boroughs, as it does in the notebook:

| Borough | Sampled requests | Estimated requests | Median time to close | Busiest hour |
|---|---|---|---|---|
| All | 365,715 | about 3,657,150 | 6.6 hours | Monday 10:00 |
| Bronx | 83,577 | about 835,770 | 9.3 hours | Saturday 22:00 |

#### From Jupyter to Hex

The Hex project started as this notebook, imported unchanged. It ran as it was: the data loads from this
repo's raw GitHub URL, and DuckDB was already available in Hex. Then:

- **SQL cells.** The six DuckDB queries are Hex SQL cells with Dataframes as their source, querying `df`
  (`calls`, for `noise_by_month`). The Python cells lost their `duckdb.sql(...).df()` calls and kept the
  charts.
- **Jinja.** `{SAMPLE_RATE}` in the f-strings became `{{ SAMPLE_RATE }}`.
- **Output names.** Each SQL cell keeps the notebook's variable name except `headline`, which is
  `headline_df`. Its Python cell starts with `headline = headline_df.iloc[0]`, because a SQL cell returns a
  DataFrame and the print lines need a single row.
- **`weekly`, dates.** Jinja can't format dates inline, so a new Python cell above the query computes
  `first_week`, `last_week_end`, `first_week_str` and `last_week_end_str`. The first two moved out of the
  chart cell, because Hex doesn't let two cells define the same variable.
- **`weekly`, parameters.** Hex passes Jinja values as bound query parameters, so `'{{ first_week_str }}'`
  in quotes fails with "Parameter argument/count mismatch". `CAST({{ first_week_str }} AS TIMESTAMP)` works.
- **`weekly`, week column.** `DATE_TRUNC('week', created_date)` came back as plain dates in Hex, which broke
  the chart's comparison with `pd.Timestamp`. The column is now
  `CAST(DATE_TRUNC('week', created_date) AS TIMESTAMP) AS week`.
- **Borough input.** `borough` is a Dropdown input above the Filter cell, and `borough = "All"` is deleted
  from that cell so it no longer overrides the dropdown.
- **The app.** A classic app with the code hidden. It leaves out the Setup, Load, Clean and Filter sections
  and the raw SQL result tables.
- **This repo.** `analysis.ipynb` is unchanged: it still uses DuckDB and runs locally as described below. The
  Hex project has not been exported back into the repo.

## Run it locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run jupyter lab analysis.ipynb
```

## Data

[311 Service Requests from 2010 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9),
NYC Open Data. [`scripts/fetch_311.py`](scripts/fetch_311.py) downloads a **deterministic 10% sample**: every
request whose ID ends in 0. It keeps six columns: ID, created and closed times, agency, complaint type and
borough. Counts marked *est.* are divided by `SAMPLE_RATE` (0.10), set once in the notebook's load cell,
to estimate the city's real totals.

```bash
uv run python scripts/fetch_311.py                 # download 2025 (slow: the public API often returns 503s)
uv run python scripts/fetch_311.py --cached-only   # rebuild the data file from the months downloaded so far
```

**Caveats.** A 10% sample makes small categories noisy, especially with the borough filter on. Time to close
is when the city marked a request closed, not when the problem was fixed, and covers closed requests
only, so the slowest agencies' medians are probably understated. And request volume is not problem
volume: one loud party can produce dozens of calls, and some neighborhoods use 311 more than others.
