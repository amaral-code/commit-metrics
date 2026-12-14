"""Warehouse de teste: bruto sintético em que cada linha existe para provar uma regra."""

import datetime as dt

import duckdb
import pytest

from cm import raw, runner
from cm.config import Config

AS_OF = dt.date(2026, 12, 14)  # uma segunda-feira


def _repo(nome, rid, run):
    return {"repo_id": rid, "full_name": nome, "name": nome.split("/")[1], "is_fork": False, "is_private": False,
            "is_archived": False, "language": "SQL", "stars": rid, "forks": 0, "description": None,
            "html_url": f"https://github.com/{nome}", "created_at": "2025-01-01T00:00:00Z",
            "pushed_at": "2026-12-14T00:00:00Z", "_ingested_at": run}


def _commit(repo, sha, quando, autor="eu", run="2026-12-14T10:00:00Z"):
    return {"repo": repo, "sha": sha, "author_login": autor, "authored_at": quando, "committed_at": quando,
            "parents": 1, "headline": "feat: x", "_ingested_at": run}


def bruto(pasta):
    r1, r2 = "2026-12-13T10:00:00Z", "2026-12-14T10:00:00Z"
    # listagem antiga tem eu/removido; a atual não: ele e seus commits têm de sumir
    raw.gravar(pasta, "repos", [_repo("eu/a", 1, r1), _repo("eu/b", 2, r1), _repo("eu/removido", 3, r1)], "r1", "d1")
    raw.gravar(pasta, "repos", [_repo("eu/a", 1, r2), _repo("eu/b", 2, r2)], "r2", "d2")

    commits = []
    # sequência de 5 dias (1 a 5/12), uma de 2 (8 e 9/12) e a atual de 2 (13 e 14/12); 15h UTC = 12h local
    for dia in (1, 2, 3, 4, 5, 8, 13, 14):
        commits.append(_commit("eu/a", f"a{dia:02d}", f"2026-12-{dia:02d}T15:00:00Z"))
    commits.append(_commit("eu/a", "a14b", "2026-12-14T16:00:00Z"))  # 2o commit do dia 14
    commits.append(_commit("eu/a", "a14c", "2026-12-14T17:00:00Z"))  # 3o commit do dia 14
    # 01:30 UTC de 10/12 ainda é 22:30 de 9/12 em São Paulo: fecha a sequência 8-9
    commits.append(_commit("eu/a", "fuso", "2026-12-10T01:30:00Z"))
    # eu/b: 5 commits na semana de 23/11, nada na de 07/12, 2 na de 14/12 -> delta +2, não -3
    commits += [_commit("eu/b", f"b{i}", "2026-11-24T15:00:00Z") for i in range(5)]
    commits += [_commit("eu/b", f"b-hoje-{i}", f"2026-12-14T1{i}:00:00Z") for i in (2, 3)]
    commits.append(_commit("eu/a", "alheio", "2026-12-11T15:00:00Z", autor="outra-pessoa"))
    commits.append(_commit("eu/removido", "rem", "2026-12-11T15:00:00Z"))
    commits.append(_commit("eu/a", "antigo", "2025-01-06T15:00:00Z"))  # fora da janela de 52 semanas
    raw.gravar(pasta, "commits", commits, "r1", "d1")
    # a execução seguinte releu dois commits (sobreposição do cursor) e achou o mesmo sha no eu/b
    raw.gravar(pasta, "commits", [_commit("eu/a", "a13", "2026-12-13T15:00:00Z", run=r2),
                                  _commit("eu/a", "a14", "2026-12-14T15:00:00Z", run=r2),
                                  _commit("eu/b", "a14", "2026-12-14T15:00:00Z", run=r2)], "r2", "d2")

    raw.gravar(pasta, "releases", [
        {"repo": "eu/a", "tag_name": "v1.0.0", "name": "Primeira", "is_prerelease": False, "is_draft": False,
         "published_at": "2026-12-05T18:00:00Z", "html_url": None, "_ingested_at": r1},
        {"repo": "eu/a", "tag_name": "v2.0.0", "name": "Rascunho", "is_prerelease": False, "is_draft": True,
         "published_at": None, "html_url": None, "_ingested_at": r1},
    ], "r1", "d1")
    raw.gravar(pasta, "tags", [{"repo": "eu/a", "tag_name": "v1.0.0", "sha": "a05", "_ingested_at": r1},
                               {"repo": "eu/a", "tag_name": "v0.1.0", "sha": "a02", "_ingested_at": r1}], "r1", "d1")
    raw.gravar(pasta, "languages", [
        {"repo": "eu/a", "language": "SQL", "bytes": 700, "_ingested_at": r1},
        {"repo": "eu/a", "language": "Python", "bytes": 300, "_ingested_at": r1},
        {"repo": "eu/b", "language": "SQL", "bytes": 1000, "_ingested_at": r1},
    ], "r1", "d1")


@pytest.fixture(scope="session")
def cfg(tmp_path_factory):
    dados = tmp_path_factory.mktemp("dados")
    c = Config(login="eu", timezone="America/Sao_Paulo", dados=dados)
    bruto(c.raw)
    return c


@pytest.fixture(scope="session")
def wh(cfg) -> duckdb.DuckDBPyConnection:
    con = runner.conectar(cfg, AS_OF)
    runner.construir(con)
    return con
