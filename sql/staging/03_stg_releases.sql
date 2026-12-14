-- Marcadores de versão: releases publicadas e, para tags sem release, a data do commit da tag.
-- A data da tag sai do bruto de commits (qualquer autor), sem requisição extra à API.
create or replace table stg_releases as
with releases as (
    select
        repo,
        tag_name,
        coalesce(nullif(name, ''), tag_name) as title,
        published_at as released_at,
        is_prerelease,
        'release' as source
    from raw_releases
    where not is_draft and published_at is not null
    qualify row_number() over (partition by repo, tag_name order by _ingested_at desc) = 1
),

tags as (
    select t.repo, t.tag_name, t.sha
    from raw_tags as t
    qualify row_number() over (partition by t.repo, t.tag_name order by t._ingested_at desc) = 1
),

datas_commit as (
    select sha, min(authored_at) as authored_at
    from raw_commits
    group by sha
),

tags_sem_release as (
    select
        t.repo,
        t.tag_name,
        t.tag_name as title,
        d.authored_at as released_at,
        false as is_prerelease,
        'tag' as source
    from tags as t
    inner join datas_commit as d on t.sha = d.sha
    where not exists (select 1 from releases as r where r.repo = t.repo and r.tag_name = t.tag_name)
)

select
    u.*,
    cast(timezone(getvariable('tz'), u.released_at) as date) as day
from (select * from releases union all select * from tags_sem_release) as u
inner join stg_repos as r on u.repo = r.repo;

comment on table stg_releases is 'Uma linha por (repo, tag): release publicada, ou tag sem release datada pelo commit.';
