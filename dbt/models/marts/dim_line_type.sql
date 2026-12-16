-- Dimension: ANAC line type of a flight leg. Natural key: line_type_code.
-- The labels are INFERRED from the data (N and I carry passenger flights between
-- Brazilian airports / to foreign airports; C and G are the cargo equivalents) and
-- are not an official ANAC definition. See docs/adjustments-plan.md, decision 7.
-- Reserved members: -1 not informed, -2 not applicable, -3 not found.

with codes as (

    select * from (
        values
            ('N', 'Domestic passenger',      'Passenger', 'Domestic'),
            ('I', 'International passenger', 'Passenger', 'International'),
            ('C', 'Domestic cargo',          'Cargo',     'Domestic'),
            ('G', 'International cargo',     'Cargo',     'International')
    ) as t (line_type_code, line_type_name, service_category, route_scope)

),

line_types as (

    select {{ surrogate_key('line_type_code') }} as line_type_sk, * from codes

),

unknown_members as (

    select * from (
        values
            (-1::bigint, '-1', 'NOT INFORMED',   'NOT INFORMED',   'NOT INFORMED'),
            (-2::bigint, '-2', 'NOT APPLICABLE', 'NOT APPLICABLE', 'NOT APPLICABLE'),
            (-3::bigint, '-3', 'NOT FOUND',      'NOT FOUND',      'NOT FOUND')
    ) as t (line_type_sk, line_type_code, line_type_name, service_category, route_scope)

)

select * from unknown_members
union all
select * from line_types
