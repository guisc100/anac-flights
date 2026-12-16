-- Dimension: one row per airline listed by ANAC (national and foreign lists) with an ICAO code.
-- Natural key: airline_icao. Current state only (SCD type 1).
-- Reserved members: -1 not informed, -2 not applicable, -3 not found.

with listed as (

    select
        icao_code,
        legal_name,
        service_type,
        is_foreign,
        is_active
    from {{ ref('stg_airlines') }}

),

airlines as (

    select
        {{ surrogate_key('listed.icao_code') }}              as airline_sk,
        listed.icao_code                                     as airline_icao,
        coalesce(names.display_name, listed.legal_name)      as airline_name,
        listed.legal_name                                    as airline_legal_name,
        listed.service_type                                  as service_type,
        listed.is_foreign                                    as is_foreign,
        listed.is_active                                     as is_active
    from listed
    left join {{ ref('airline_display_names') }} as names
        on names.icao_code = listed.icao_code

),

unknown_members as (

    select * from (
        values
            (-1::bigint, '-1', 'NOT INFORMED',   'NOT INFORMED',   'NOT INFORMED',   null::boolean, null::boolean),
            (-2::bigint, '-2', 'NOT APPLICABLE', 'NOT APPLICABLE', 'NOT APPLICABLE', null::boolean, null::boolean),
            (-3::bigint, '-3', 'NOT FOUND',      'NOT FOUND',      'NOT FOUND',      null::boolean, null::boolean)
    ) as t (airline_sk, airline_icao, airline_name, airline_legal_name, service_type, is_foreign, is_active)

)

select *, now() as loaded_at from unknown_members
union all
select *, now() as loaded_at from airlines
