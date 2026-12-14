-- Sequências de dias seguidos com commit (gaps-and-islands).
-- Em uma sequência, dia - posição é constante: 10/12 - 1, 11/12 - 2 e 12/12 - 3 dão todos 9/12.
-- Esse valor identifica a ilha. Usa todo o histórico até as_of, não só a janela de 52 semanas:
-- uma sequência que começou antes da janela continua sendo uma sequência só.
create or replace table mart_streaks as
with ativos as (
    select distinct day
    from stg_commits
    where day <= getvariable('as_of')
),

ilhas as (
    select day, day - cast(row_number() over (order by day) as integer) as ilha
    from ativos
)

select
    min(day) as start_day,
    max(day) as end_day,
    count(*) as length_days
from ilhas
group by ilha
order by start_day;

comment on table mart_streaks is 'Uma linha por sequência de dias consecutivos com commit, até as_of.';

-- A sequência atual continua viva se o último dia ativo é hoje ou ontem: o dia de hoje ainda
-- não acabou, e zerar a sequência de manhã seria mentir.
create or replace table mart_streak_summary as
select
    coalesce((
        select length_days from mart_streaks
        order by length_days desc, end_day desc
        limit 1
    ), 0) as longest_days,
    (
        select start_day from mart_streaks
        order by length_days desc, end_day desc
        limit 1
    ) as longest_start,
    (
        select end_day from mart_streaks
        order by length_days desc, end_day desc
        limit 1
    ) as longest_end,
    coalesce((
        select length_days from mart_streaks
        where end_day >= getvariable('as_of') - 1
    ), 0) as current_days;

comment on table mart_streak_summary is 'Maior sequência e sequência atual (viva se terminou hoje ou ontem).';
