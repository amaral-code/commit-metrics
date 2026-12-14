-- Velas semanais: abertura e fechamento são os commits do primeiro e do último dia da semana,
-- máxima e mínima são o melhor e o pior dia, volume é o total da semana.
-- A semana corrente é parcial: fecha no dia as_of, e is_partial avisa o gráfico.
create or replace table mart_weekly_ohlc as
select
    week,
    arg_min(commits, day) as open,
    max(commits) as high,
    min(commits) as low,
    arg_max(commits, day) as close,
    cast(sum(commits) as bigint) as volume,
    count(*) filter (where commits > 0) as active_days,
    count(*) < 7 as is_partial
from mart_daily
group by week
order by week;

comment on table mart_weekly_ohlc is 'OHLC de commits diários por semana (segunda a domingo).';
