{#
  One row per flight leg of the VRA files, with fixed types and English names.
  Kept as a view. Adds no business rules beyond flags that restate the source:
  planned or not, flown or cancelled, and a flag for extreme delays.

  Times are Brasília time (as published by ANAC), without a time zone.
  Delays are in minutes: actual minus scheduled time.
#}

with numbered as (

    select
        *,
        -- Hash of the reference month and the 12 source columns. No natural key is
        -- unique, so identical rows are told apart by a counter inside the hash.
        md5(concat_ws('|',
            ref_month::text, icao_airline, flight_number, di_code, line_type_code,
            origin_icao, destination_icao, scheduled_departure, actual_departure,
            scheduled_arrival, actual_arrival, flight_status, justification_code
        )) as row_hash
    from {{ source('raw', 'vra_flights') }}

),

cleaned as (

    select
        md5(row_hash || '|' || row_number() over (partition by row_hash order by source_row)::text)
            as flight_key,
        ref_month,

        upper(nullif(trim(icao_airline), ''))            as airline_icao,
        nullif(trim(flight_number), '')                  as flight_number,
        nullif(trim(di_code), '')                        as di_code,
        upper(nullif(trim(line_type_code), ''))          as line_type_code,
        upper(nullif(trim(origin_icao), ''))             as origin_icao,
        upper(nullif(trim(destination_icao), ''))        as destination_icao,

        {{ parse_vra_timestamp('scheduled_departure') }} as scheduled_departure_at,
        {{ parse_vra_timestamp('actual_departure') }}    as actual_departure_at,
        {{ parse_vra_timestamp('scheduled_arrival') }}   as scheduled_arrival_at,
        {{ parse_vra_timestamp('actual_arrival') }}      as actual_arrival_at,

        upper(nullif(trim(flight_status), ''))           as flight_status,
        -- Always 'N/A' in the files (ANAC stopped requiring it in April 2020).
        nullif(nullif(trim(justification_code), ''), 'N/A') as justification_code,

        source_file,
        source_updated_on,
        source_row,
        loaded_at
    from numbered

),

with_delays as (

    select
        *,
        round(extract(epoch from (actual_departure_at - scheduled_departure_at)) / 60)::integer
            as departure_delay_minutes,
        round(extract(epoch from (actual_arrival_at - scheduled_arrival_at)) / 60)::integer
            as arrival_delay_minutes
    from cleaned

)

select
    flight_key,
    ref_month,

    airline_icao,
    flight_number,
    di_code,
    line_type_code,
    origin_icao,
    destination_icao,

    flight_status,
    flight_status = 'REALIZADO'                          as is_flown,
    flight_status = 'CANCELADO'                          as is_cancelled,
    -- Legs flown without a schedule have no scheduled times.
    scheduled_departure_at is not null                   as is_planned,
    justification_code,

    scheduled_departure_at,
    actual_departure_at,
    scheduled_arrival_at,
    actual_arrival_at,

    departure_delay_minutes,
    arrival_delay_minutes,
    -- Delays beyond 24 hours, in either direction, look like recording errors.
    coalesce(abs(departure_delay_minutes) > 1440 or abs(arrival_delay_minutes) > 1440, false)
        as is_delay_outlier,

    source_file,
    source_updated_on,
    source_row,
    loaded_at
from with_delays
