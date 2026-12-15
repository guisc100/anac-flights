{#
  One row per aerodrome of the ANAC public registry, with fixed types and English names.
  Kept as a view. States are still full names here; the 2-letter code comes later.
  The registration validity date is kept as text (dd/mm/yyyy) because a single
  impossible date must not break the whole view.
#}

select
    upper(trim(oaci_code))                                       as oaci_code,
    nullif(trim(ciad_code), '')                                  as ciad_code,
    nullif(trim(aerodrome_name), '')                             as aerodrome_name,
    nullif(trim(municipality), '')                               as municipality,
    nullif(trim(state), '')                                      as state_name,
    nullif(trim(served_municipality), '')                        as served_municipality,
    nullif(trim(served_state), '')                               as served_state_name,

    case when trim(latitude_decimal) ~ '^-?\d+(\.\d+)?$'
         then trim(latitude_decimal)::numeric(9, 6) end          as latitude,
    case when trim(longitude_decimal) ~ '^-?\d+(\.\d+)?$'
         then trim(longitude_decimal)::numeric(9, 6) end         as longitude,
    -- Decimal comma in the source ('193,0'); the unit is meters.
    case when replace(trim(altitude), ',', '.') ~ '^-?\d*\.?\d+$'
         then replace(trim(altitude), ',', '.')::numeric(8, 1) end as altitude_m,

    nullif(trim(day_operation), '')                              as day_operation,
    nullif(trim(night_operation), '')                            as night_operation,
    nullif(trim(registry_status), '')                            as registry_status,
    nullif(trim(registration_valid_until), '')                   as registration_valid_until_text,
    nullif(trim(registration_decree), '')                        as registration_decree,
    nullif(trim(decree_link), '')                                as decree_link,

    source_file,
    source_updated_on,
    source_row,
    loaded_at
from {{ source('raw', 'aerodromes') }}
