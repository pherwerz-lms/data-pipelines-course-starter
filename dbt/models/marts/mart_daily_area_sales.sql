-- One row per day and area. Only delivered orders count as sales.
select
    lines.order_date,
    customers.area,
    customers.zone,
    count(distinct lines.order_id) as order_count,
    sum(lines.quantity) as item_count,
    sum(lines.quantity * lines.unit_price) as gross_sales,
    sum(lines.discount_amount) as discounts,
    sum(lines.net_amount) as net_sales
from {{ ref('fct_order_lines') }} as lines
inner join {{ ref('dim_customer') }} as customers
    on lines.customer_key = customers.customer_key
where lines.order_status = 'delivered'
group by lines.order_date, customers.area, customers.zone
