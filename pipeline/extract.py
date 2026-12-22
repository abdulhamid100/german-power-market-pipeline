"""Extract: get hourly German power market data.

    python -m pipeline.extract                 # frozen snapshot (reproducible, used for the README)
    python -m pipeline.extract --live 14       # last 14 days straight from the SMARD.de API

Source: Bundesnetzagentur | SMARD.de, licence CC BY 4.0.
"""
import argparse
import hashlib
import json
import urllib.request
from datetime import UTC, datetime, timedelta

import pandas as pd

from pipeline.config import FIRST_DAY, RAW_DIR, SERIES, SNAPSHOT_SHA256, SNAPSHOT_URL

SMARD_API = "https://www.smard.de/app/chart_data"


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def snapshot() -> pd.DataFrame:
    """Download the pinned snapshot once, verify its checksum and keep only the columns we need."""
    cache = RAW_DIR / "smard_snapshot.parquet"
    if not cache.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(_get(SNAPSHOT_URL))
    digest = hashlib.sha256(cache.read_bytes()).hexdigest()
    if digest != SNAPSHOT_SHA256:
        raise ValueError(f"snapshot checksum differs: {digest}")

    raw = pd.read_parquet(cache)
    df = raw[[column for column, _, _ in SERIES.values()]].copy()
    df.columns = list(SERIES)
    df.insert(0, "ts_utc", pd.to_datetime(raw["Date"], utc=True))
    start = pd.Timestamp(FIRST_DAY, tz="Europe/Berlin")
    return df[df["ts_utc"] >= start].reset_index(drop=True)


def parse_series(chunk: bytes) -> pd.Series:
    """SMARD returns {"series": [[epoch_ms, value], ...]}; hours that are not published yet are null."""
    rows = json.loads(chunk)["series"]
    index = pd.to_datetime([ts for ts, _ in rows], unit="ms", utc=True)
    return pd.Series([value for _, value in rows], index=index, dtype="float64")


def live(days: int) -> pd.DataFrame:
    """Read the newest weekly files of every series from the SMARD API."""
    since = datetime.now(UTC) - timedelta(days=days)
    columns = {}
    for name, (_, filter_id, region) in SERIES.items():
        base = f"{SMARD_API}/{filter_id}/{region}"
        weeks = json.loads(_get(f"{base}/index_hour.json"))["timestamps"]
        first = max((w for w in weeks if w <= since.timestamp() * 1000), default=weeks[0])
        parts = [
            parse_series(_get(f"{base}/{filter_id}_{region}_hour_{week}.json"))
            for week in weeks
            if week >= first
        ]
        columns[name] = pd.concat(parts)
    df = pd.DataFrame(columns).rename_axis("ts_utc").reset_index()
    # only finished hours: price and measured load must both be there
    df = df[df["ts_utc"] >= since].dropna(subset=["price_eur_mwh", "load_mwh"])
    return df.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=int, metavar="DAYS", help="read the last DAYS days from the SMARD API")
    args = parser.parse_args()

    df = live(args.live) if args.live else snapshot()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / ("smard_live.parquet" if args.live else "smard_hourly.parquet")
    df.to_parquet(target, index=False)
    print(f"{target.name}: {len(df):,} hours, {df['ts_utc'].min()} to {df['ts_utc'].max()}")


if __name__ == "__main__":
    main()
