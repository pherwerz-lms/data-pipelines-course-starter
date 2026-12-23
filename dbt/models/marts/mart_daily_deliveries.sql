-- One row per day.
select
    delivery_date,
    count(*) as delivery_count,
    sum(distance_km) as distance_km,
    cast(avg(minutes_on_the_road) as decimal(6, 1)) as average_minutes,
    cast(avg(rating) as decimal(3, 2)) as average_rating
from {{ ref('fct_deliveries') }}
group by delivery_date
