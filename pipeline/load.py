"""Load: upsert the extracted hours into DuckDB (table raw.smard_hourly).

The load is idempotent. Loading a file twice changes nothing; a newer file updates hours that SMARD revised.
"""
import duckdb

from pipeline.config import DB_PATH, RAW_DIR, SERIES

COLUMNS = ", ".join(SERIES)
DDL = f"""
create schema if not exists raw;
create table if not exists raw.smard_hourly (
    ts_utc timestamptz primary key,
    {", ".join(f"{name} double" for name in SERIES)},
    source_file varchar not null,
    loaded_at timestamptz not null default current_timestamp
);
"""


def load(con: duckdb.DuckDBPyConnection, path) -> int:
    con.execute(DDL)
    duplicates = con.execute(
        "select count(*) - count(distinct ts_utc) from read_parquet(?)", [str(path)]
    ).fetchone()[0]
    if duplicates:
        # "on conflict" would silently keep one of the rows, so stop instead
        raise ValueError(f"{path.name}: {duplicates} duplicate hours")
    updates = ", ".join(f"{name} = excluded.{name}" for name in SERIES)
    con.execute(
        f"""
        insert into raw.smard_hourly (ts_utc, {COLUMNS}, source_file)
        select ts_utc, {COLUMNS}, ? from read_parquet(?)
        on conflict (ts_utc) do update set {updates}, source_file = excluded.source_file,
                                           loaded_at = excluded.loaded_at
        """,
        [path.name, str(path)],
    )
    return con.execute("select count(*) from raw.smard_hourly").fetchone()[0]


def main() -> None:
    # the frozen snapshot first, then live hours on top if they were extracted
    files = [RAW_DIR / name for name in ("smard_hourly.parquet", "smard_live.parquet")]
    files = [f for f in files if f.exists()]
    if not files:
        raise SystemExit("nothing to load, run `python -m pipeline.extract` first")
    with duckdb.connect(str(DB_PATH)) as con:
        for f in files:
            print(f"{f.name}: table now has {load(con, f):,} hours")


if __name__ == "__main__":
    main()
