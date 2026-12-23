with recursive days as (
    select cast('2026-01-01' as date) as date_day
    union all
    select cast(date_day + interval 1 day as date)
    from days
    where date_day < cast('2026-12-31' as date)
)

select
    days.date_day,
    extract(year from days.date_day) as year_number,
    extract(quarter from days.date_day) as quarter_number,
    extract(month from days.date_day) as month_number,
    extract(isodow from days.date_day) as day_of_week,
    extract(isodow from days.date_day) >= 6 as is_weekend,
    holidays.holiday_name is not null as is_public_holiday,
    holidays.holiday_name
from days
left join {{ ref('public_holidays') }} as holidays
    on days.date_day = holidays.holiday_date
