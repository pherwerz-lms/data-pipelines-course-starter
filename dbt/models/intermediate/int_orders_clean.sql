-- One row per order: repeats removed, and one spelling for each status.
with numbered as (
    select
        *,
        row_number() over (partition by order_id order by ordered_at) as copy_number
    from {{ ref('stg_orders') }}
)

select
    order_id,
    customer_id,
    rider_id,
    ordered_at,
    case lower(order_status)
        when 'canceled' then 'cancelled'
        else lower(order_status)
    end as order_status,
    delivery_fee
from numbered
where copy_number = 1
