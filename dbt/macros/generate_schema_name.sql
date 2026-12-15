{#
  Use the schema set in dbt_project.yml (staging, marts) as is.
  By default dbt prefixes it with the target schema (for example public_staging),
  which would not match the schemas created in docker/postgres/init.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
