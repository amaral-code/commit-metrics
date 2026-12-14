-- Commits do usuário, um por sha.
-- Duplicatas vêm de duas fontes e as duas são esperadas: a sobreposição do cursor incremental
-- (o mesmo commit lido em execuções seguidas) e o mesmo sha em mais de um repositório (histórico
-- copiado, template). Em ambos os casos o commit conta uma vez, atribuído ao repositório de nome
-- menor, para a escolha ser estável entre execuções.
create or replace table stg_commits as
select
    c.sha,
    c.repo,
    c.author_login,
    c.authored_at,
    c.committed_at,
    -- o "dia" de um commit é o dia no fuso do autor; meia-noite UTC cortaria a noite de quem
    -- programa no Brasil em dois dias
    cast(timezone(getvariable('tz'), c.authored_at) as date) as day,
    c.parents > 1 as is_merge,
    c.headline
from raw_commits as c
inner join stg_repos as r on c.repo = r.repo
where c.author_login = getvariable('login')
qualify row_number() over (partition by c.sha order by c.repo, c._ingested_at desc) = 1;

comment on table stg_commits is 'Um commit por sha, só do login configurado e só de repositórios da listagem atual.';
comment on column stg_commits.day is 'Dia local do autor (variável tz), base de todas as contagens diárias.';
