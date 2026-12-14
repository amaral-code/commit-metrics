-- O cabeçalho repete números das marts; tem de repetir certo.
select *
from mart_summary
where commits_52w <> (select sum(commits) from mart_daily)
   or active_days_52w <> (select count(*) from mart_daily where commits > 0)
   or longest_days <> coalesce((select max(length_days) from mart_streaks), 0)
   or releases_52w <> (select count(*) from mart_release_markers)
