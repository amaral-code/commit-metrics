-- Marcadores de versão no gráfico de velas: cada release cai na vela da sua semana.
create or replace table mart_release_markers as
select
    r.day,
    cast(date_trunc('week', r.day) as date) as week,
    r.repo,
    r.tag_name,
    r.title,
    r.is_prerelease,
    r.source
from stg_releases as r
where r.day between (select min(day) from mart_daily) and getvariable('as_of')
order by r.day, r.repo, r.tag_name;

comment on table mart_release_markers is 'Releases e tags datadas dentro da janela, com a semana da vela.';
