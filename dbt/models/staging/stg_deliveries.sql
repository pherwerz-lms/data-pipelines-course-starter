select
    delivery_id,
    order_id,
    rider_id,
    cast(picked_up_at as timestamp) as picked_up_at,
    cast(delivered_at as timestamp) as delivered_at,
    cast(distance_km as decimal(6, 1)) as distance_km,
    from_area,
    to_area,
    cast(rating as integer) as rating
from {{ source('raw', 'deliveries') }}
