-- One row per customer and version: history comes from the snapshot.
-- The first version that we saw counts from the beginning, so that an older order finds it.
select
    {{ make_key(['customers.customer_id', 'customers.dbt_valid_from']) }} as customer_key,
    customers.customer_id,
    customers.customer_name,
    customers.area,
    zones.zone,
    cast(customers.signed_up_at as date) as signed_up_on,
    case
        when row_number() over (partition by customers.customer_id order by customers.dbt_valid_from) = 1
            then cast('1900-01-01' as timestamp)
        else customers.dbt_valid_from
    end as valid_from,
    customers.dbt_valid_to as valid_to,
    customers.dbt_valid_to is null as is_current
from {{ ref('customers_history') }} as customers
left join {{ ref('area_zones') }} as zones
    on customers.area = zones.area

union all

select
    {{ make_key(["'unknown'"]) }} as customer_key,
    'unknown' as customer_id,
    'Unknown customer' as customer_name,
    'Unknown' as area,
    'Unknown' as zone,
    cast(null as date) as signed_up_on,
    cast('1900-01-01' as timestamp) as valid_from,
    cast(null as timestamp) as valid_to,
    true as is_current
