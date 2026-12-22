-- One clean row per hour, with German local time next to UTC.
-- The UTC timestamp stays the key: local time repeats one hour every October.
with source as (
    select * from {{ source('raw', 'smard_hourly') }}
)

select
    ts_utc,
    timezone('Europe/Berlin', ts_utc) as ts_local,
    cast(timezone('Europe/Berlin', ts_utc) as date) as date_local,
    cast(extract(hour from timezone('Europe/Berlin', ts_utc)) as integer) as hour_local,
    price_eur_mwh,
    load_mwh,
    wind_onshore_mwh + wind_offshore_mwh as wind_mwh,
    solar_mwh,
    fc_load_mwh,
    fc_wind_onshore_mwh + fc_wind_offshore_mwh as fc_wind_mwh,
    fc_solar_mwh
from source
where price_eur_mwh is not null
