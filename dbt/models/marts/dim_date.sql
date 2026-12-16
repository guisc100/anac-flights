-- Dimension: calendar date, one row per day from 2023-01-01 (start of the history) to 2030-12-31.
-- The SK is the date as a number (yyyymmdd), the usual convention for a date dimension.
-- Reserved members -1, -2 and -3 carry no date (date attributes stay NULL, so they never
-- distort counts by period).

with days as (

    select generate_series('2023-01-01'::date, '2030-12-31'::date, interval '1 day')::date as full_date

),

calendar as (

    select
        to_char(full_date, 'YYYYMMDD')::bigint            as date_sk,
        full_date,
        extract(year from full_date)::int                 as year_number,
        extract(quarter from full_date)::int              as quarter_number,
        extract(month from full_date)::int                as month_number,
        to_char(full_date, 'YYYY-MM')                     as year_month,
        extract(day from full_date)::int                  as day_of_month,
        extract(isodow from full_date)::int               as iso_day_of_week,
        (extract(isodow from full_date) in (6, 7))        as is_weekend
    from days

),

named as (

    select
        calendar.*,
        (array['January','February','March','April','May','June','July','August',
               'September','October','November','December'])[month_number]  as month_name,
        (array['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'])[iso_day_of_week] as day_name
    from calendar

),

unknown_members as (

    select * from (
        values
            (-1::bigint, null::date, null::int, null::int, null::int, 'NOT INFORMED',   null::int, null::int, null::boolean, 'NOT INFORMED',   'NOT INFORMED'),
            (-2::bigint, null::date, null::int, null::int, null::int, 'NOT APPLICABLE', null::int, null::int, null::boolean, 'NOT APPLICABLE', 'NOT APPLICABLE'),
            (-3::bigint, null::date, null::int, null::int, null::int, 'NOT FOUND',      null::int, null::int, null::boolean, 'NOT FOUND',      'NOT FOUND')
    ) as t (date_sk, full_date, year_number, quarter_number, month_number, year_month,
            day_of_month, iso_day_of_week, is_weekend, month_name, day_name)

)

select * from unknown_members
union all
select * from named
