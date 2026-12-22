-- What does a MWh of solar or wind earn compared with the average price?
-- Capture price = price weighted by generation. Capture rate = capture price / average price.
with yearly as (
    select
        d.year,
        count(*) as hours,
        avg(f.price_eur_mwh) as avg_price,
        sum(f.price_eur_mwh * f.solar_mwh) / sum(f.solar_mwh) as solar_capture_price,
        sum(f.price_eur_mwh * f.wind_mwh) / sum(f.wind_mwh) as wind_capture_price,
        count(*) filter (where f.is_negative_price) as negative_hours,
        sum(f.solar_mwh) filter (where f.is_negative_price) / sum(f.solar_mwh) as solar_share_at_negative_price
    from {{ ref('fct_power_hourly') }} as f
    join {{ ref('dim_date') }} as d using (date_key)
    group by d.year
)

select
    *,
    solar_capture_price / avg_price as solar_capture_rate,
    wind_capture_price / avg_price as wind_capture_rate,
    solar_capture_price / avg_price
        - lag(solar_capture_price / avg_price) over (order by year) as solar_capture_rate_change
from yearly
