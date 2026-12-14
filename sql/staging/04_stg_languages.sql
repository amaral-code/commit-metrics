-- Bytes por linguagem, do snapshot mais recente de cada repositório. Um 304 na ingestão não
-- grava nada, então o snapshot mais recente pode ser de dias atrás, e continua correto.
create or replace table stg_languages as
select l.repo, l.language, l.bytes
from raw_languages as l
inner join stg_repos as r on l.repo = r.repo
where not r.is_fork
qualify l._ingested_at = max(l._ingested_at) over (partition by l.repo);

comment on table stg_languages is 'Linguagens do snapshot mais recente por repositório; forks não entram.';
