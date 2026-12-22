"""Report: read the marts and write docs/findings.json plus the charts used in the README."""
import json

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pipeline.config import DB_PATH, DOCS_DIR

SOLAR, WIND, GREY = "#d98a00", "#2a6fb0", "#6b7280"
plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "svg.fonttype": "none", "svg.hashsalt": "power",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
})


def findings(con: duckdb.DuckDBPyConnection) -> dict:
    yearly = con.execute("select * from marts.mart_capture_prices order by year").df()
    hours, first, last = con.execute(
        "select count(*), min(ts_utc), max(ts_utc) from marts.fct_power_hourly"
    ).fetchone()
    longest = con.execute(
        "select start_utc, duration_hours, lowest_price from marts.mart_negative_price_periods "
        "order by duration_hours desc, start_utc limit 1"
    ).fetchone()
    weekend = con.execute(
        "select d.is_weekend, avg(cast(f.is_negative_price as integer)) from marts.fct_power_hourly f "
        "join marts.dim_date d using (date_key) where d.year >= 2024 group by 1 order by 1"
    ).fetchall()
    fc_error = con.execute(
        "select avg(abs(load_fc_error_mwh)), avg(abs(wind_fc_error_mwh)), avg(abs(solar_fc_error_mwh)) "
        "from marts.fct_power_hourly"
    ).fetchone()
    return {
        "hours": hours,
        "first_hour_utc": str(first),
        "last_hour_utc": str(last),
        "years": {
            int(r.year): {
                "avg_price": round(r.avg_price, 1),
                "solar_capture_rate": round(r.solar_capture_rate, 3),
                "wind_capture_rate": round(r.wind_capture_rate, 3),
                "negative_hours": int(r.negative_hours),
                "solar_share_at_negative_price": round(r.solar_share_at_negative_price, 3),
            }
            for r in yearly.itertuples()
        },
        "longest_negative_period": {
            "start_utc": str(longest[0]), "hours": longest[1], "lowest_price": longest[2],
        },
        "negative_hour_share_since_2024": {"weekday": round(weekend[0][1], 3), "weekend": round(weekend[1][1], 3)},
        "mean_abs_forecast_error_mwh": dict(zip(("load", "wind", "solar"), (round(v) for v in fc_error))),
    }


def chart_capture(con) -> None:
    df = con.execute("select year, solar_capture_rate, wind_capture_rate from marts.mart_capture_prices order by year").df()
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for column, color, label in (("wind_capture_rate", WIND, "Wind"), ("solar_capture_rate", SOLAR, "Solar")):
        ax.plot(df["year"], df[column] * 100, color=color, marker="o", linewidth=2)
        ax.annotate(f"{label} {df[column].iloc[-1]:.0%}", (df["year"].iloc[-1], df[column].iloc[-1] * 100),
                    xytext=(8, -3), textcoords="offset points", color=color)
    ax.axhline(100, color=GREY, linewidth=0.8, linestyle="--")
    ax.set(title="What wind and solar earn, in % of the average price", ylim=(0, 115), xticks=df["year"])
    ax.set_xlim(df["year"].min() - 0.2, df["year"].max() + 1.1)
    fig.tight_layout()
    fig.savefig(DOCS_DIR / "capture_rates.svg", metadata={"Date": None})
    plt.close(fig)


def chart_negative_hours(con) -> None:
    df = con.execute(
        "select hour_local, count(*) as n from marts.fct_power_hourly f join marts.dim_date d using (date_key) "
        "where is_negative_price and d.year >= 2024 group by 1 order by 1"
    ).df().set_index("hour_local").reindex(range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.bar(df.index, df["n"], color=SOLAR, width=0.8)
    ax.set(title="Hours with a negative price by time of day, since January 2024",
           xlabel="Hour (German local time)", xticks=range(0, 24, 3))
    fig.tight_layout()
    fig.savefig(DOCS_DIR / "negative_hours_by_time.svg", metadata={"Date": None})
    plt.close(fig)


def main() -> None:
    DOCS_DIR.mkdir(exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        con.execute("set TimeZone = 'UTC'")
        result = findings(con)
        chart_capture(con)
        chart_negative_hours(con)
    (DOCS_DIR / "findings.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
