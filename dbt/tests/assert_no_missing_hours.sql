{{ config(severity=env_var('GAP_SEVERITY', 'error')) }}
-- The hourly series must not have gaps between its first and last hour.
with steps as (
    select ts_utc, lag(ts_utc) over (order by ts_utc) as previous
    from {{ ref('fct_power_hourly') }}
)

select * from steps where ts_utc - previous <> interval 1 hour
