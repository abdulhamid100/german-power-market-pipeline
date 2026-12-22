-- Three marts count negative hours in different ways. All three must agree.
with totals as (
    select
        (select sum(negative_hours) from {{ ref('mart_daily_market') }}) as daily,
        (select sum(negative_hours) from {{ ref('mart_capture_prices') }}) as yearly,
        (select sum(duration_hours) from {{ ref('mart_negative_price_periods') }}) as periods
)

select * from totals where daily <> yearly or daily <> periods
