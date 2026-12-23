-- One row per product on an order, with the facts of the order beside it and the amount worked out.
select
    lines.order_id,
    lines.line_number,
    coalesce(orders.customer_id, 'unknown') as customer_id,
    coalesce(products.product_id, 'unknown') as product_id,
    orders.rider_id,
    orders.order_status,
    orders.ordered_at,
    cast(orders.ordered_at as date) as order_date,
    lines.quantity,
    lines.unit_price,
    lines.discount_amount,
    cast(lines.quantity * lines.unit_price - lines.discount_amount as decimal(12, 2)) as net_amount
from {{ ref('stg_order_lines') }} as lines
inner join {{ ref('int_orders_clean') }} as orders
    on lines.order_id = orders.order_id
left join {{ ref('stg_products') }} as products
    on lines.product_id = products.product_id
where lines.quantity > 0
