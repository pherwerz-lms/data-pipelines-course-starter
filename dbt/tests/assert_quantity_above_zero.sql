-- Lines with a quantity of 0 or less. They are left out of the fact table.
{{ config(severity='warn') }}

select order_id, line_number, quantity
from {{ ref('stg_order_lines') }}
where quantity <= 0
