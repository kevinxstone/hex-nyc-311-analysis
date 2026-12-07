# Who calls 311, about what, and how fast does New York answer?

I build voice AI that answers inbound calls for law firms, so I wanted to look at the largest inbound
request line I could find: **NYC 311**, the city's non-emergency number. Every request is public: what it
was about, when it arrived, which agency took it and when it was closed.

**Live Hex app:** _link coming_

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

The notebook imports into Hex directly. It reads the data file from this repo's raw GitHub URL, so no
upload is needed. In the Hex version, each DuckDB query is a SQL cell on the `df` DataFrame, `borough` is a
Dropdown input, and the App view shows the four charts and their findings.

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
