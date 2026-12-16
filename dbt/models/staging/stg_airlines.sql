-- One row per ANAC-listed airline that has an ICAO code (the VRA join key).
-- Combines the national and foreign lists. Names are legal names, not display names.

with source as (

    select
        source_list,
        upper(nullif(btrim(icao_code), ''))      as icao_code,
        nullif(btrim(legal_name), '')            as legal_name,
        nullif(btrim(service_type), '')          as service_type,
        upper(nullif(btrim(active_status), ''))  as active_status,
        source_file,
        source_updated_on,
        source_row,
        loaded_at
    from {{ source('raw', 'airlines') }}

)

select
    icao_code,
    legal_name,
    service_type,
    (source_list = 'foreign')       as is_foreign,
    (active_status = 'ATIVA')       as is_active,
    source_list,
    source_file,
    source_updated_on,
    source_row,
    loaded_at
from source
where icao_code is not null
