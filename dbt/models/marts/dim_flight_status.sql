-- Dimension: status of a flight leg. Natural key: flight_status_code (the ANAC value).
-- ANAC publishes only REALIZADO (flown) and CANCELADO (cancelled). The justification
-- column is always N/A since 2020 and is left out. See docs/adjustments-plan.md, decision 8.
-- Reserved members: -1 not informed, -2 not applicable, -3 not found.

with codes as (

    select * from (
        values
            ('REALIZADO', 'Flown'),
            ('CANCELADO', 'Cancelled')
    ) as t (flight_status_code, flight_status_name)

),

statuses as (

    select {{ surrogate_key('flight_status_code') }} as flight_status_sk, * from codes

),

unknown_members as (

    select * from (
        values
            (-1::bigint, '-1', 'NOT INFORMED'),
            (-2::bigint, '-2', 'NOT APPLICABLE'),
            (-3::bigint, '-3', 'NOT FOUND')
    ) as t (flight_status_sk, flight_status_code, flight_status_name)

)

select * from unknown_members
union all
select * from statuses
