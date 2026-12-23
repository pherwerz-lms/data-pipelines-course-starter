-- One row per delivery.
select
    delivery_id,
    order_id,
    case when rider_id is not null then {{ make_key(['rider_id']) }} end as rider_key,
    cast(delivered_at as date) as delivery_date,
    from_area,
    to_area,
    distance_km,
    cast(date_diff('second', picked_up_at, delivered_at) / 60.0 as decimal(6, 1)) as minutes_on_the_road,
    rating
from {{ ref('stg_deliveries') }}
