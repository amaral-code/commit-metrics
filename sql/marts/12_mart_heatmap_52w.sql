-- Heatmap de 52 semanas com nível 0 a 4.
-- Nível 0 é dia sem commit. Os níveis 1 a 4 saem dos quartis dos dias COM commit: o mesmo
-- critério relativo do GitHub, que adapta a escala ao volume de cada pessoa.
-- ntile(4) seria mais curto e errado: com empates ele põe dias de mesma contagem em níveis
-- diferentes, e a ordem dos empates nem é estável entre execuções. Limiar fixo não tem esse problema.
create or replace table mart_heatmap_52w as
with limiares as (
    select quantile_cont(commits, [0.25, 0.5, 0.75]) as q
    from mart_daily
    where commits > 0
)

select
    d.day,
    d.week,
    d.dow,
    d.commits,
    case
        when d.commits = 0 then 0
        else 1 + cast(d.commits > l.q[1] as integer)
            + cast(d.commits > l.q[2] as integer)
            + cast(d.commits > l.q[3] as integer)
    end as level
from mart_daily as d
cross join limiares as l
order by d.day;

comment on table mart_heatmap_52w is 'Dia, semana, dia da semana (1 = segunda), commits e nível 0-4 por quartis dos dias ativos.';
