-- Estado atual de cada repositório: o snapshot mais recente da ingestão.
-- O que sumiu da última listagem (ficou privado, foi excluído no config, foi apagado) sai daqui
-- e, por causa dos joins abaixo, de todo o resto: o JSON é público.
create or replace table stg_repos as
with ultima as (
    select max(_ingested_at) as em from raw_repos
)
select
    repo_id,
    full_name as repo,
    name,
    is_fork,
    is_archived,
    language,
    stars,
    forks,
    description,
    html_url,
    created_at,
    pushed_at
from raw_repos
where _ingested_at = (select em from ultima)
qualify row_number() over (partition by repo_id order by _ingested_at desc) = 1;

comment on table stg_repos is 'Repositórios presentes na listagem mais recente; um por repo_id.';
