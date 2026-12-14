-- Nível 0 se e só se zero commits; e mais commits nunca dão nível menor.
select 'zero x nivel' as regra, day, null as outro
from mart_heatmap_52w
where (commits = 0) <> (level = 0) or level not between 0 and 4
union all
select 'nao monotonico', a.day, b.day
from mart_heatmap_52w as a
inner join mart_heatmap_52w as b on a.commits > b.commits and a.level < b.level
