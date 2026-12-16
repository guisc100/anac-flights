{# Reference months that fct_flights must (re)load: months in staging that are not in the
   fact yet, or whose raw rows were loaded after the fact's copy. Used by the model and by
   its pre-hook, so a rerun with nothing new loads nothing (idempotent). #}
{% macro months_to_load(fact) -%}
    select s.ref_month
    from (
        select ref_month, max(loaded_at) as loaded_at
        from {{ ref('stg_vra_flights') }}
        group by ref_month
    ) as s
    left join (
        select ref_month, max(source_loaded_at) as loaded_at
        from {{ fact }}
        group by ref_month
    ) as f
        on f.ref_month = s.ref_month
    where f.loaded_at is null or s.loaded_at > f.loaded_at
{%- endmacro %}
