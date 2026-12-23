select
    {{ make_key(['rider_id']) }} as rider_key,
    rider_id,
    rider_name,
    vehicle_type,
    started_on
from {{ ref('stg_riders') }}
