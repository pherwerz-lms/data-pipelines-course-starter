-- Lines whose order was never sent to us. They are left out of the fact table.
{{ config(severity='warn') }}

select lines.order_id, lines.line_number
from {{ ref('stg_order_lines') }} as lines
left join {{ ref('stg_orders') }} as orders
    on lines.order_id = orders.order_id
where orders.order_id is null
