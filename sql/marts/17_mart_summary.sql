-- Números do cabeçalho, uma linha. Tudo derivado das outras marts, para os totais baterem
-- por construção (e os testes conferem mesmo assim).
create or replace table mart_summary as
select
    getvariable('as_of') as as_of,
    getvariable('login') as login,
    (select cast(sum(commits) as bigint) from mart_daily) as commits_52w,
    (select count(*) from mart_daily where commits > 0) as active_days_52w,
    (select count(*) from stg_repos) as repos,
    (select count(*) from mart_top_repos where commits_52w > 0) as repos_active,
    (select count(*) from mart_release_markers) as releases_52w,
    s.longest_days,
    s.longest_start,
    s.longest_end,
    s.current_days
from mart_streak_summary as s;

comment on table mart_summary is 'Totais do período, sequências e contagens para o cabeçalho do Commitfolio.';
