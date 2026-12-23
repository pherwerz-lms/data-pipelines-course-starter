select
    order_id,
    cast(line as integer) as line_number,
    product_id,
    cast(qty as integer) as quantity,
    cast(unit_price as decimal(12, 2)) as unit_price,
    cast(discount as decimal(12, 2)) as discount_amount
from {{ source('raw', 'order_lines') }}
