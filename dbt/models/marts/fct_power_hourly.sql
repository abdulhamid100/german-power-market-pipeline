-- Fact table, grain: one hour.
select
    ts_utc,
    date_local as date_key,
    hour_local,
    price_eur_mwh,
    load_mwh,
    wind_mwh,
    solar_mwh,
    load_mwh - wind_mwh - solar_mwh as residual_load_mwh,
    (wind_mwh + solar_mwh) / load_mwh as wind_solar_share,
    price_eur_mwh < 0 as is_negative_price,
    -- forecast errors of the grid operators, positive = forecast was too high
    fc_load_mwh - load_mwh as load_fc_error_mwh,
    fc_wind_mwh - wind_mwh as wind_fc_error_mwh,
    fc_solar_mwh - solar_mwh as solar_fc_error_mwh
from {{ ref('stg_smard_hourly') }}
