select
    id as product_id,
    trim(name) as product_name,
    trim(cat) as category_name,
    cast(price as decimal(12, 2)) as list_price
from {{ source('raw', 'products') }}
