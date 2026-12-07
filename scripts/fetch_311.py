"""Download a 10% sample of NYC 311 service requests for one calendar year.

Source: NYC Open Data, "311 Service Requests from 2010 to Present" (dataset erm2-nwe9).
https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9

The sample keeps every request whose unique_key ends in 0. Keys are assigned in
sequence, so this is a deterministic, evenly spread 10% sample: re-running the
script returns the same rows.

Usage:
    uv run python scripts/fetch_311.py                 # 2025, writes data/nyc311_2025_sample.csv.gz
    uv run python scripts/fetch_311.py --year 2024
    uv run python scripts/fetch_311.py --cached-only   # rebuild from the months downloaded so far

The API is often slow and returns 503s. Each finished month is cached in data/cache/, so a run
that fails resumes from the month it stopped at.
"""

import argparse
import io
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ENDPOINT = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
COLUMNS = ["unique_key", "created_date", "closed_date", "agency", "complaint_type", "borough"]
ROW_LIMIT = 50_000
CACHE = Path(__file__).resolve().parent.parent / "data" / "cache"


def fetch_window(start: date, end: date) -> pd.DataFrame:
    """One query for one week. A week of the 10% sample is ~8,000 rows, well under the limit,
    so no paging or sort is needed, which keeps each query cheap for the public API."""
    params = {
        "$select": ",".join(COLUMNS),
        "$where": (
            f"created_date >= '{start.isoformat()}T00:00:00' AND created_date < '{end.isoformat()}T00:00:00'"
            " AND unique_key like '%0'"
        ),
        "$limit": ROW_LIMIT,
    }
    url = f"{ENDPOINT}?{urllib.parse.urlencode(params)}"
    for attempt in range(8):
        try:
            with urllib.request.urlopen(url, timeout=180) as resp:
                df = pd.read_csv(io.BytesIO(resp.read()), dtype=str)
            if len(df) >= ROW_LIMIT:
                raise RuntimeError(f"{start}: hit the {ROW_LIMIT:,} row limit, use a smaller window")
            return df
        except OSError as exc:  # timeouts and 503s from a busy public API
            if attempt == 7:
                raise
            wait = min(15 * 2**attempt, 300)
            print(f"  {start}: {exc}, retrying in {wait}s", flush=True)
            time.sleep(wait)
    raise AssertionError("unreachable")


def fetch_month(year: int, month: int) -> pd.DataFrame:
    """A month, fetched a week at a time and cached, so a failed run resumes where it stopped."""
    cached = CACHE / f"{year}-{month:02d}.csv"
    if cached.exists():
        return pd.read_csv(cached, dtype=str)
    first = date(year, month, 1)
    last = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    parts = []
    start = first
    while start < last:
        end = min(start + timedelta(days=7), last)
        parts.append(fetch_window(start, end))
        start = end
    df = pd.concat(parts, ignore_index=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_csv(cached, index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument(
        "--cached-only",
        action="store_true",
        help="build the data file from the months already downloaded, without calling the API",
    )
    args = parser.parse_args()

    months = []
    for month in range(1, 13):
        if args.cached_only and not (CACHE / f"{args.year}-{month:02d}.csv").exists():
            continue
        df = fetch_month(args.year, month)
        print(f"{args.year}-{month:02d}: {len(df):,} rows", flush=True)
        months.append(df)

    data = pd.concat(months, ignore_index=True)
    out = Path(__file__).resolve().parent.parent / "data" / f"nyc311_{args.year}_sample.csv.gz"
    data.to_csv(out, index=False, compression="gzip")
    print(f"Wrote {len(data):,} rows to {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
