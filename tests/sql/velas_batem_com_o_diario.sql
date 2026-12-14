-- O volume das velas soma o mesmo que o diário, e cada vela é internamente coerente.
select 'volume' as regra, null as week
where (select sum(volume) from mart_weekly_ohlc) <> (select sum(commits) from mart_daily)
union all
select 'ohlc incoerente', week
from mart_weekly_ohlc
where not (low <= open and open <= high and low <= close and close <= high and high <= volume)
union all
select 'semana parcial fora do fim', week
from mart_weekly_ohlc
where is_partial and week <> (select max(week) from mart_weekly_ohlc)
