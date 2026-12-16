{# Stable integer surrogate key from a natural key expression.
   First 15 hex characters of the md5 (60 bits) read as a positive bigint: the same
   natural key always gives the same SK, on every run and every machine, and the
   chance of a collision among a few thousand keys is negligible (a unique test
   on every SK guards it). The reserved members -1, -2 and -3 are never produced. #}
{% macro surrogate_key(expression) -%}
    (('x' || substr(md5(({{ expression }})::text), 1, 15))::bit(60)::bigint)
{%- endmacro %}
