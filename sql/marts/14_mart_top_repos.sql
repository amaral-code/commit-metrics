-- Commits por repositório e semana, com as semanas sem commit preenchidas com zero.
-- Sem preencher, o lag() da variação compararia com a última semana EM QUE HOUVE commit: um
-- repo com 5 commits há três semanas e 2 agora mostraria -3, quando a variação real é +2.
create or replace table mart_repo_weekly as
with semanas as (
    select distinct week from mart_daily
),

contagem as (
    select repo, cast(date_trunc('week', day) as date) as week, count(*) as commits
    from stg_commits
    group by all
)

select r.repo, s.week, coalesce(c.commits, 0) as commits
from stg_repos as r
cross join semanas as s
left join contagem as c on r.repo = c.repo and s.week = c.week
order by r.repo, s.week;

comment on table mart_repo_weekly is 'Repositório x semana da janela, densificado com zeros.';

create or replace table mart_top_repos as
with semana_atual as (
    select
        repo,
        week,
        commits,
        commits - lag(commits) over (partition by repo order by week) as delta,
        cast(sum(commits) over (partition by repo) as bigint) as commits_52w
    from mart_repo_weekly
    qualify week = max(week) over ()
)

select
    row_number() over (order by s.commits desc, s.commits_52w desc, s.repo) as rank,
    s.repo,
    r.name,
    r.language,
    r.stars,
    r.html_url,
    s.week,
    s.commits,
    s.delta,
    s.commits_52w
from semana_atual as s
inner join stg_repos as r on s.repo = r.repo
where s.commits_52w > 0
qualify rank <= 10
order by rank;

comment on table mart_top_repos is 'Top 10 da semana corrente; delta contra a semana anterior (zero conta).';
