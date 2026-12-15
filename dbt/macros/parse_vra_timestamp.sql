{#
  Convert a VRA time column (text) to a timestamp.
  Values look like '2024-11-21 17:35:00', sometimes with a fraction of a second
  ('2024-11-21 17:35:00.100000000'), or the text 'null'. The fraction is cut off,
  and anything that does not look like a timestamp becomes NULL instead of an error.
  ANAC publishes these times in Brasília time, so no time zone is attached.
  PostgreSQL syntax; the BigQuery version comes with the production target.
#}
{% macro parse_vra_timestamp(column_name) -%}
    case
        when trim({{ column_name }}) ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}'
            then left(trim({{ column_name }}), 19)::timestamp
    end
{%- endmacro %}
