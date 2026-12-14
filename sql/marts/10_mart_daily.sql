-- Espinha de dias da janela, com zero onde não houve commit.
-- A janela vai da segunda-feira de 52 semanas atrás até as_of: 52 semanas cheias mais a
-- semana corrente, o mesmo recorte do gráfico de contribuições do GitHub. as_of é uma variável,
-- não current_date: o mesmo bruto com o mesmo as_of gera o mesmo resultado (ADR 0002).
create or replace table mart_daily as
with janela as (
    select
        cast(date_trunc('week', getvariable('as_of')) - interval 52 week as date) as inicio,
        getvariable('as_of') as fim
),

dias as (
    select cast(t.d as date) as day
    from janela, range(janela.inicio, janela.fim + interval 1 day, interval 1 day) as t (d)
),

por_dia as (
    select day, count(*) as commits, count(distinct repo) as repos
    from stg_commits
    group by day
)

select
    d.day,
    cast(date_trunc('week', d.day) as date) as week,
    isodow(d.day) as dow,
    coalesce(p.commits, 0) as commits,
    coalesce(p.repos, 0) as repos
from dias as d
left join por_dia as p on d.day = p.day
order by d.day;

comment on table mart_daily is 'Um dia por linha na janela de 52 semanas + semana corrente; zero onde não houve commit.';
