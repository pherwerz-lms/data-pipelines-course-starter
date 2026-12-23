select
    id as order_id,
    cust_id as customer_id,
    rider_id,
    cast(created as timestamp) as ordered_at,
    status as order_status,
    cast(fee as decimal(12, 2)) as delivery_fee,
    cast(updated as timestamp) as updated_at
from {{ source('raw', 'orders') }}
