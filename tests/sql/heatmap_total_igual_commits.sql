-- A soma do heatmap é o total de commits da janela: nenhum dia sumiu nem contou duas vezes.
select h.total as heatmap, c.total as commits
from (select sum(commits) as total from mart_heatmap_52w) as h,
    (select count(*) as total from stg_commits where day between (select min(day) from mart_daily) and getvariable('as_of')) as c
where h.total <> c.total
