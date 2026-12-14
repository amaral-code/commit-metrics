-- Mix de linguagens por bytes de código. As 7 maiores aparecem; o resto vira "Other", para o
-- gráfico não virar uma lista de 20 fatias de 0,1%.
create or replace table mart_language_mix as
with total as (
    select language, cast(sum(bytes) as bigint) as bytes
    from stg_languages
    group by language
),

ordenado as (
    select language, bytes, row_number() over (order by bytes desc, language) as posicao
    from total
)

select
    case when posicao <= 7 then language else 'Other' end as language,
    cast(sum(bytes) as bigint) as bytes,
    round(100 * sum(bytes) / sum(sum(bytes)) over (), 1) as share_pct,
    min(posicao) as ordem
from ordenado
group by 1
order by ordem;

comment on table mart_language_mix is 'Bytes e participação por linguagem; da 8a em diante somadas em Other.';
