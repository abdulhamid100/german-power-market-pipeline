"""Recompute the main results in pandas, straight from the raw file, and compare them with the dbt marts."""
import duckdb
import pandas as pd
import pytest

from pipeline.config import DB_PATH, RAW_DIR

RAW = RAW_DIR / "smard_hourly.parquet"
pytestmark = pytest.mark.skipif(not (DB_PATH.exists() and RAW.exists()), reason="run `make build` first")


@pytest.fixture(scope="module")
def raw():
    df = pd.read_parquet(RAW)
    df["year"] = df["ts_utc"].dt.tz_convert("Europe/Berlin").dt.year
    df["wind"] = df["wind_onshore_mwh"] + df["wind_offshore_mwh"]
    return df


@pytest.fixture(scope="module")
def con():
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        yield connection


def test_capture_prices_match_pandas(raw, con):
    mart = con.execute("select * from marts.mart_capture_prices order by year").df().set_index("year")
    for year, g in raw.groupby("year"):
        assert mart.loc[year, "avg_price"] == pytest.approx(g["price_eur_mwh"].mean())
        solar = (g["price_eur_mwh"] * g["solar_mwh"]).sum() / g["solar_mwh"].sum()
        wind = (g["price_eur_mwh"] * g["wind"]).sum() / g["wind"].sum()
        assert mart.loc[year, "solar_capture_price"] == pytest.approx(solar)
        assert mart.loc[year, "wind_capture_price"] == pytest.approx(wind)
        assert mart.loc[year, "negative_hours"] == (g["price_eur_mwh"] < 0).sum()


def test_longest_negative_period_matches_pandas(raw, con):
    negative = raw["price_eur_mwh"] < 0
    lengths = negative.groupby((~negative).cumsum()).sum()
    longest = con.execute("select max(duration_hours) from marts.mart_negative_price_periods").fetchone()[0]
    assert longest == lengths.max()
