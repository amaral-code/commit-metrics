"""Camada bruta: Parquet imutável, um arquivo por execução, particionado por dia de ingestão.

data/raw/<entidade>/dt=AAAA-MM-DD/<run_id>.parquet

Nada aqui é sobrescrito. A deduplicação é trabalho do staging, em SQL, onde dá para testar.
"""

import json
from pathlib import Path

import duckdb

# Schema de cada entidade bruta. É também o que o runner usa quando ainda não há arquivo:
# uma view vazia com os tipos certos, para o staging não depender de a ingestão já ter rodado.
SCHEMAS: dict[str, dict[str, str]] = {
    "repos": {
        "repo_id": "BIGINT",
        "full_name": "VARCHAR",
        "name": "VARCHAR",
        "is_fork": "BOOLEAN",
        "is_private": "BOOLEAN",
        "is_archived": "BOOLEAN",
        "language": "VARCHAR",
        "stars": "INTEGER",
        "forks": "INTEGER",
        "description": "VARCHAR",
        "html_url": "VARCHAR",
        "created_at": "TIMESTAMPTZ",
        "pushed_at": "TIMESTAMPTZ",
        "_ingested_at": "TIMESTAMPTZ",
    },
    "commits": {
        "repo": "VARCHAR",
        "sha": "VARCHAR",
        "author_login": "VARCHAR",
        "authored_at": "TIMESTAMPTZ",
        "committed_at": "TIMESTAMPTZ",
        "parents": "INTEGER",
        "headline": "VARCHAR",
        "_ingested_at": "TIMESTAMPTZ",
    },
    "releases": {
        "repo": "VARCHAR",
        "tag_name": "VARCHAR",
        "name": "VARCHAR",
        "is_prerelease": "BOOLEAN",
        "is_draft": "BOOLEAN",
        "published_at": "TIMESTAMPTZ",
        "html_url": "VARCHAR",
        "_ingested_at": "TIMESTAMPTZ",
    },
    "tags": {
        "repo": "VARCHAR",
        "tag_name": "VARCHAR",
        "sha": "VARCHAR",
        "_ingested_at": "TIMESTAMPTZ",
    },
    "languages": {
        "repo": "VARCHAR",
        "language": "VARCHAR",
        "bytes": "BIGINT",
        "_ingested_at": "TIMESTAMPTZ",
    },
}


def arquivos(raw: Path, entidade: str) -> list[str]:
    return sorted(str(p) for p in (raw / entidade).glob("dt=*/*.parquet"))


def gravar(raw: Path, entidade: str, linhas: list[dict], run_id: str, dia: str) -> Path | None:
    """Grava as linhas de uma execução num Parquet novo. Sem linhas, não cria arquivo."""
    if not linhas:
        return None
    destino = raw / entidade / f"dt={dia}" / f"{run_id}.parquet"
    if destino.exists():
        raise FileExistsError(f"camada bruta é imutável: {destino} já existe")
    destino.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMAS[entidade]
    temporario = destino.with_suffix(".tmp")
    ndjson = destino.with_suffix(".ndjson")
    # NDJSON + read_json em lote: executemany insere linha a linha e levava minutos com 300 mil commits
    with ndjson.open("w") as f:
        for linha in linhas:
            f.write(json.dumps({c: linha.get(c) for c in schema}, default=str) + "\n")
    colunas = "{" + ", ".join(f"'{c}': '{t}'" for c, t in schema.items()) + "}"
    try:
        duckdb.connect().execute(
            f"copy (select * from read_json('{ndjson}', format = 'newline_delimited', columns = {colunas})) "
            f"to '{temporario}' (format parquet, compression zstd)"
        )
    finally:
        ndjson.unlink(missing_ok=True)
    temporario.rename(destino)  # rename atômico: leitor nunca vê arquivo pela metade
    return destino


def criar_views(con: duckdb.DuckDBPyConnection, raw: Path) -> dict[str, int]:
    """raw_<entidade> para cada entidade: os Parquets que existirem, ou uma view vazia tipada."""
    contagem = {}
    for entidade, schema in SCHEMAS.items():
        lista = arquivos(raw, entidade)
        colunas = ", ".join(f"{c}::{t} as {c}" for c, t in schema.items())
        if lista:
            fonte = "read_parquet([" + ", ".join(f"'{a}'" for a in lista) + "], union_by_name = true)"
            con.execute(f"create or replace view raw_{entidade} as select {colunas} from {fonte}")
        else:
            nulos = ", ".join(f"null::{t} as {c}" for c, t in schema.items())
            con.execute(f"create or replace view raw_{entidade} as select {nulos} where false")
        contagem[entidade] = len(lista)
    return contagem
