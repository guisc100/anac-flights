-- Dimension: departure delay bands, ordered for dashboards (band_order sorts the bars).
-- "On time" is a departure delay of 15 minutes or less (early departures included),
-- the usual airline convention; the longer bands follow ANAC's published categories
-- (30-60, 60-120, 120-240, over 240 minutes) with a 15-30 band in between so that no
-- delay falls outside a band. See docs/adjustments-plan.md, decision 9.
-- Reserved members: -1 not informed, -2 not applicable (unplanned, cancelled or outlier legs),
-- -3 not found.

with bands as (

    select * from (
        values
            ('ON_TIME',  'On time (up to 15 min)', 1),
            ('15_30',    'Delayed 15-30 min',      2),
            ('30_60',    'Delayed 30-60 min',      3),
            ('60_120',   'Delayed 60-120 min',     4),
            ('120_240',  'Delayed 120-240 min',    5),
            ('240_PLUS', 'Delayed over 240 min',   6)
    ) as t (band_code, band_name, band_order)

),

keyed as (

    select {{ surrogate_key('band_code') }} as delay_band_sk, * from bands

),

unknown_members as (

    select * from (
        values
            (-1::bigint, '-1', 'NOT INFORMED',   -1),
            (-2::bigint, '-2', 'NOT APPLICABLE', -2),
            (-3::bigint, '-3', 'NOT FOUND',      -3)
    ) as t (delay_band_sk, band_code, band_name, band_order)

)

select * from unknown_members
union all
select * from keyed
