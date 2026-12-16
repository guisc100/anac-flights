{{
    config(
        materialized='incremental',
        unique_key='flight_key',
        incremental_strategy='delete+insert',
        pre_hook="{% if is_incremental() %}delete from {{ this }} where ref_month in ({{ months_to_load(this) }}){% endif %}"
    )
}}
{#
  Fact: one row per flight leg of an ANAC VRA monthly file (the flight_key from staging).
  Built only from the dimensions: every SK is a dimension row, never NULL.
    NULL in the source          -> -1 (not informed)
    does not apply to the leg   -> -2 (not applicable): no schedule, or cancelled
    informed but not in the dim -> -3 (not found)
  Incremental by reference month: a month that is new, or whose raw rows were reloaded,
  is deleted and inserted again (pre-hook + delete+insert); rerunning with nothing new
  changes nothing. Use --full-refresh to rebuild everything.
  Delays are in minutes. is_on_time is NULL when it cannot be judged (unplanned,
  cancelled, missing time or extreme delay).
#}

with legs as (

    select * from {{ ref('stg_vra_flights') }}
    {% if is_incremental() %}
    where ref_month in ({{ months_to_load(this) }})
    {% endif %}

),

measured as (

    select
        *,
        (is_flown and is_planned and departure_delay_minutes is not null and not is_delay_outlier) as can_judge
    from legs

)

select
    m.flight_key,
    m.ref_month,

    -- Dimension keys
    case when m.airline_icao is null then -1 else coalesce(al.airline_sk, -3) end                  as airline_sk,
    case when m.origin_icao is null then -1 else coalesce(ao.airport_sk, -3) end                   as origin_airport_sk,
    case when m.destination_icao is null then -1 else coalesce(ad.airport_sk, -3) end              as destination_airport_sk,
    case when m.line_type_code is null then -1 else coalesce(lt.line_type_sk, -3) end              as line_type_sk,
    case when m.flight_status is null then -1 else coalesce(fs.flight_status_sk, -3) end           as flight_status_sk,
    case when m.scheduled_departure_at is null then -2
         else coalesce(ds.date_sk, -3) end                                                         as scheduled_departure_date_sk,
    case when m.actual_departure_at is null then (case when m.is_cancelled then -2 else -1 end)
         else coalesce(da.date_sk, -3) end                                                         as actual_departure_date_sk,
    case when not m.can_judge then
             (case when m.is_cancelled or not m.is_planned or m.is_delay_outlier then -2 else -1 end)
         else db.delay_band_sk end                                                                 as delay_band_sk,

    -- Degenerate attributes (identifiers that belong to the leg itself)
    m.flight_number,
    m.di_code,

    -- Flags
    m.is_planned,
    m.is_delay_outlier,
    case when m.can_judge then m.departure_delay_minutes <= 15 end                                 as is_on_time,

    -- Measures (minutes)
    m.departure_delay_minutes,
    m.arrival_delay_minutes,

    -- Dates and times
    m.scheduled_departure_at,
    m.actual_departure_at,
    m.scheduled_arrival_at,
    m.actual_arrival_at,

    -- Control
    m.source_file,
    m.loaded_at as source_loaded_at,
    now()       as loaded_at
from measured as m
left join {{ ref('dim_airline') }}       as al on al.airline_icao = m.airline_icao
left join {{ ref('dim_airport') }}       as ao on ao.airport_icao = m.origin_icao
left join {{ ref('dim_airport') }}       as ad on ad.airport_icao = m.destination_icao
left join {{ ref('dim_line_type') }}     as lt on lt.line_type_code = m.line_type_code
left join {{ ref('dim_flight_status') }} as fs on fs.flight_status_code = m.flight_status
left join {{ ref('dim_date') }}          as ds on ds.full_date = m.scheduled_departure_at::date
left join {{ ref('dim_date') }}          as da on da.full_date = m.actual_departure_at::date
left join {{ ref('dim_delay_band') }}    as db on db.band_code = case
        when m.departure_delay_minutes <= 15  then 'ON_TIME'
        when m.departure_delay_minutes <= 30  then '15_30'
        when m.departure_delay_minutes <= 60  then '30_60'
        when m.departure_delay_minutes <= 120 then '60_120'
        when m.departure_delay_minutes <= 240 then '120_240'
        else '240_PLUS' end
