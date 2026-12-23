select
    id as customer_id,
    full_name as customer_name,
    phone,
    area,
    cast(created as timestamp) as signed_up_at,
    cast(updated as timestamp) as updated_at
from {{ source('raw', 'customers') }}
