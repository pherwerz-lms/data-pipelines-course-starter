select
    id as rider_id,
    full_name as rider_name,
    vehicle as vehicle_type,
    cast(started as date) as started_on
from {{ source('raw', 'riders') }}
