select distinct
    date_local as date_key,
    cast(extract(year from date_local) as integer) as year,
    cast(extract(quarter from date_local) as integer) as quarter,
    cast(extract(month from date_local) as integer) as month,
    cast(date_trunc('month', date_local) as date) as month_start,
    cast(extract(isodow from date_local) as integer) as iso_weekday,
    extract(isodow from date_local) >= 6 as is_weekend
from {{ ref('stg_smard_hourly') }}
