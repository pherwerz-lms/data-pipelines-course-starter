select
    {{ make_key(['product_id']) }} as product_key,
    product_id,
    product_name,
    upper(substr(category_name, 1, 1)) || lower(substr(category_name, 2)) as category_name,
    list_price
from {{ ref('stg_products') }}

union all

select
    {{ make_key(["'unknown'"]) }} as product_key,
    'unknown' as product_id,
    'Unknown product' as product_name,
    'Unknown' as category_name,
    null as list_price
