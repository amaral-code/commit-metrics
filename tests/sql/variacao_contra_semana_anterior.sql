-- O delta do top é commits da semana corrente menos os da anterior, com zero contando.
select t.repo, t.delta, t.commits - coalesce(anterior.commits, 0) as esperado
from mart_top_repos as t
left join mart_repo_weekly as anterior on t.repo = anterior.repo and anterior.week = t.week - interval 7 day
where t.delta is distinct from t.commits - coalesce(anterior.commits, 0)
