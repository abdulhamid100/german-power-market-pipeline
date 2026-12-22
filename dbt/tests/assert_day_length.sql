{{ config(severity=env_var('GAP_SEVERITY', 'error')) }}
-- A full local day has 24 hours, 23 when the clock goes forward and 25 when it goes back.
-- The first and last day of the data may be incomplete.
select date_key, hours
from {{ ref('mart_daily_market') }}
where hours not in (23, 24, 25)
  and date_key > (select min(date_key) from {{ ref('mart_daily_market') }})
  and date_key < (select max(date_key) from {{ ref('mart_daily_market') }})
