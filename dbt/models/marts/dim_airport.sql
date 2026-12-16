-- Dimension: one row per airport ICAO code. One dimension serves both roles in the
-- fact (origin and destination). Natural key: airport_icao. Current state only (SCD type 1).
-- Sources: the ANAC public aerodrome registry (Brazil, takes precedence) and the
-- world-airports seed (everything else). Reserved members: -1 not informed,
-- -2 not applicable, -3 not found.
-- For foreign airports, the state columns are -2 / NOT APPLICABLE (the concept does not apply).
-- Brazilian airports that are only in the world list (not in the registry) have the state -1 / NOT INFORMED.

with brazilian as (

    select
        a.oaci_code                                   as airport_icao,
        coalesce(a.aerodrome_name, 'NOT INFORMED')    as airport_name,
        coalesce(a.municipality, 'NOT INFORMED')      as municipality,
        coalesce(s.state_code, '-1')                  as state_code,
        coalesce(a.state_name, 'NOT INFORMED')        as state_name,
        'BR'                                          as country_code,
        true                                          as is_brazilian,
        a.latitude,
        a.longitude,
        a.altitude_m,
        a.registry_status                             as registry_status,
        'ANAC aerodrome registry'                     as data_source
    from {{ ref('stg_aerodromes') }} as a
    left join {{ ref('brazil_states') }} as s
        on s.state_name = a.state_name

),

foreign_airports as (

    select
        w.icao_code                                   as airport_icao,
        coalesce(nullif(w.airport_name, ''), 'NOT INFORMED') as airport_name,
        coalesce(nullif(w.municipality, ''), 'NOT INFORMED') as municipality,
        case when w.country_code = 'BR' then '-1' else '-2' end                          as state_code,
        case when w.country_code = 'BR' then 'NOT INFORMED' else 'NOT APPLICABLE' end   as state_name,
        coalesce(nullif(w.country_code, ''), '-1')    as country_code,
        (w.country_code = 'BR')                       as is_brazilian,
        w.latitude::numeric(9, 6)                     as latitude,
        w.longitude::numeric(9, 6)                    as longitude,
        null::numeric(8, 1)                           as altitude_m,
        null::text                                    as registry_status,
        'OurAirports'                                 as data_source
    from {{ ref('world_airports') }} as w
    where not exists (
        select 1 from {{ ref('stg_aerodromes') }} as a where a.oaci_code = w.icao_code
    )

),

airports as (

    select {{ surrogate_key('airport_icao') }} as airport_sk, * from brazilian
    union all
    select {{ surrogate_key('airport_icao') }} as airport_sk, * from foreign_airports

),

unknown_members as (

    select * from (
        values
            (-1::bigint, '-1', 'NOT INFORMED',   'NOT INFORMED',   '-1', 'NOT INFORMED',   '-1', null::boolean, null::numeric(9,6), null::numeric(9,6), null::numeric(8,1), null::text, 'Reserved member'),
            (-2::bigint, '-2', 'NOT APPLICABLE', 'NOT APPLICABLE', '-2', 'NOT APPLICABLE', '-2', null::boolean, null::numeric(9,6), null::numeric(9,6), null::numeric(8,1), null::text, 'Reserved member'),
            (-3::bigint, '-3', 'NOT FOUND',      'NOT FOUND',      '-3', 'NOT FOUND',      '-3', null::boolean, null::numeric(9,6), null::numeric(9,6), null::numeric(8,1), null::text, 'Reserved member')
    ) as t (airport_sk, airport_icao, airport_name, municipality, state_code, state_name, country_code,
            is_brazilian, latitude, longitude, altitude_m, registry_status, data_source)

)

select *, now() as loaded_at from unknown_members
union all
select *, now() as loaded_at from airports
