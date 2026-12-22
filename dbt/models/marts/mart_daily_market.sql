-- One row per day: price level, spread and how many hours were negative.
select
    f.date_key,
    d.year,
    d.month_start,
    d.is_weekend,
    count(*) as hours,
    avg(f.price_eur_mwh) as avg_price,
    min(f.price_eur_mwh) as min_price,
    max(f.price_eur_mwh) as max_price,
    max(f.price_eur_mwh) - min(f.price_eur_mwh) as spread,
    count(*) filter (where f.is_negative_price) as negative_hours,
    sum(f.wind_mwh + f.solar_mwh) / sum(f.load_mwh) as wind_solar_share
from {{ ref('fct_power_hourly') }} as f
join {{ ref('dim_date') }} as d using (date_key)
group by all
