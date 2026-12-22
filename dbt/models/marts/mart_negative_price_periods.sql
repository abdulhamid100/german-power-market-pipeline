-- Consecutive hours with a negative price ("gaps and islands").
-- Hours of one period share the same value of (hour - row number).
with negative as (
    select
        ts_utc,
        price_eur_mwh,
        ts_utc - to_hours(cast(row_number() over (order by ts_utc) as integer)) as island
    from {{ ref('fct_power_hourly') }}
    where is_negative_price
)

select
    min(ts_utc) as start_utc,
    max(ts_utc) + interval 1 hour as end_utc,
    count(*) as duration_hours,
    min(price_eur_mwh) as lowest_price,
    avg(price_eur_mwh) as avg_price,
    rank() over (order by count(*) desc) as length_rank
from negative
group by island
