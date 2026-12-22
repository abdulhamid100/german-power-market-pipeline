"""Unit tests with small made-up data. They need no download."""
import duckdb
import pandas as pd
import pytest

from pipeline.config import SERIES
from pipeline.extract import parse_series
from pipeline.load import load


def write_hours(path, prices, start="2024-01-01"):
    df = pd.DataFrame({"ts_utc": pd.date_range(start, periods=len(prices), freq="h", tz="UTC")})
    for name in SERIES:
        df[name] = 1.0
    df["price_eur_mwh"] = prices
    df.to_parquet(path, index=False)
    return path


def test_parse_series_reads_epoch_milliseconds_and_keeps_missing_hours():
    series = parse_series(b'{"series": [[1704067200000, 12.5], [1704070800000, null]]}')
    assert str(series.index[0]) == "2024-01-01 00:00:00+00:00"
    assert series.iloc[0] == 12.5
    assert pd.isna(series.iloc[1])


def test_loading_the_same_file_twice_adds_nothing(tmp_path):
    con = duckdb.connect()
    path = write_hours(tmp_path / "a.parquet", [10.0, 20.0, 30.0])
    assert load(con, path) == 3
    assert load(con, path) == 3


def test_newer_file_updates_revised_hours(tmp_path):
    con = duckdb.connect()
    load(con, write_hours(tmp_path / "old.parquet", [10.0, 20.0]))
    load(con, write_hours(tmp_path / "new.parquet", [99.0], start="2024-01-01 01:00"))
    rows = con.execute("select price_eur_mwh, source_file from raw.smard_hourly order by ts_utc").fetchall()
    assert rows == [(10.0, "old.parquet"), (99.0, "new.parquet")]


def test_duplicate_hours_in_one_file_are_refused(tmp_path):
    path = write_hours(tmp_path / "dup.parquet", [1.0, 2.0])
    df = pd.read_parquet(path)
    pd.concat([df, df]).to_parquet(path, index=False)
    with pytest.raises(ValueError, match="2 duplicate hours"):
        load(duckdb.connect(), path)
