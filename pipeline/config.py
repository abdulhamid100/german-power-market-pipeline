"""Paths and the list of SMARD series the pipeline loads."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "power_market.duckdb"
DOCS_DIR = ROOT / "docs"

# A frozen copy of the SMARD download, pinned to one commit so every run uses the same bytes.
SNAPSHOT_URL = (
    "https://raw.githubusercontent.com/Tjard-Kleine/day-ahead-price-forecast/"
    "11f1af46ab6f8d658347bd31d2dc109ca7f6dd71/data/raw/smard.parquet"
)
SNAPSHOT_SHA256 = "89185b6909ac917634167520641f3a5dd0bc8e3991ca183d145d6df142c44c0f"
FIRST_DAY = "2019-01-01"  # first full calendar year of the DE-LU bidding zone

# our column name -> (column in the snapshot, SMARD filter id, SMARD region)
SERIES = {
    "price_eur_mwh": ("Spot", 4169, "DE-LU"),
    "load_mwh": ("conso", 410, "DE"),
    "wind_onshore_mwh": ("onshore wind", 4067, "DE"),
    "wind_offshore_mwh": ("offshore wind", 1225, "DE"),
    "solar_mwh": ("solar", 4068, "DE"),
    "fc_load_mwh": ("forecast load", 411, "DE"),
    "fc_wind_onshore_mwh": ("forecast onshore wind", 123, "DE"),
    "fc_wind_offshore_mwh": ("forecast offshore wind", 3791, "DE"),
    "fc_solar_mwh": ("forecast solar", 125, "DE"),
}
