"""Extração: transforma respostas da API em linhas no schema da camada bruta (cm.raw.SCHEMAS)."""

import datetime as dt
from collections.abc import Iterator

from cm.config import Config
from ingest.cliente import Cliente, ErroApi
from ingest.estado import Estado


def _repo(r: dict, agora: str) -> dict:
    return {
        "repo_id": r["id"],
        "full_name": r["full_name"],
        "name": r["name"],
        "is_fork": r["fork"],
        "is_private": r["private"],
        "is_archived": r.get("archived", False),
        "language": r.get("language"),
        "stars": r.get("stargazers_count", 0),
        "forks": r.get("forks_count", 0),
        "description": r.get("description"),
        "html_url": r["html_url"],
        "created_at": r["created_at"],
        "pushed_at": r.get("pushed_at"),
        "_ingested_at": agora,
    }


def listar_repos(cliente: Cliente, cfg: Config, agora: str) -> list[dict]:
    """Repositórios do usuário. Lista explícita no config, ou descoberta paginada pela API."""
    if cfg.repos:
        brutos: Iterator[dict] = (cliente.get(f"/repos/{nome}").dados for nome in cfg.repos)
    else:
        brutos = cliente.paginar(
            f"/users/{cfg.login}/repos", {"type": "owner", "sort": "full_name", "per_page": 100}
        )
    linhas = []
    for r in brutos:
        if r["fork"] and not cfg.include_forks:
            continue
        if r["private"] and not cfg.include_private:
            continue
        if r["name"] in cfg.exclude_repos or r["full_name"] in cfg.exclude_repos:
            continue
        linhas.append(_repo(r, agora))
    return sorted(linhas, key=lambda linha: linha["full_name"])


def _commit(repo: str, c: dict, agora: str) -> dict:
    return {
        "repo": repo,
        "sha": c["sha"],
        "author_login": (c.get("author") or {}).get("login"),  # nulo se o e-mail não está ligado à conta
        "authored_at": c["commit"]["author"]["date"],
        "committed_at": c["commit"]["committer"]["date"],
        "parents": len(c.get("parents") or []),
        "headline": c["commit"]["message"].split("\n", 1)[0][:200],
        "_ingested_at": agora,
    }


def commits_novos(cliente: Cliente, cfg: Config, repo: str, cursor: str | None, agora: str) -> list[dict]:
    """Commits do branch padrão desde o cursor, com sobreposição de lookback_days.

    Sem o filtro `author` da API: na prática ele devolveu lista vazia para o login enquanto o
    filtro por e-mail funcionava. O bruto guarda o que a API devolveu, e o staging escolhe o
    autor em SQL; mudar a regra de identidade não exige ingerir de novo.

    O `since` da API filtra pela data do committer. Um rebase ou um push atrasado pode trazer
    commit com data anterior ao cursor; a sobreposição pega esses casos, e o staging remove as
    repetições pelo sha (ADR 0002).
    """
    params: dict = {"per_page": 100}
    if cursor:
        desde = dt.datetime.fromisoformat(cursor) - dt.timedelta(days=cfg.lookback_days)
        params["since"] = desde.strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        return [_commit(repo, c, agora) for c in cliente.paginar(f"/repos/{repo}/commits", params)]
    except ErroApi as e:
        if e.status == 409:  # repositório vazio: "Git Repository is empty"
            return []
        raise


def novo_cursor(cursor: str | None, commits: list[dict]) -> str | None:
    datas = [dt.datetime.fromisoformat(c["committed_at"]) for c in commits]
    if cursor:
        datas.append(dt.datetime.fromisoformat(cursor))
    return max(datas).astimezone(dt.UTC).isoformat() if datas else None


def condicional(cliente: Cliente, estado: Estado, url: str, params: dict | None = None) -> list | dict | None:
    """GET com If-None-Match. None quando nada mudou (304): o bruto anterior continua valendo."""
    chave = url + ("?" + "&".join(f"{k}={v}" for k, v in sorted(params.items())) if params else "")
    r = cliente.get(url, params=params, etag=estado.etags.get(chave))
    if r.status == 304:
        return None
    dados = r.dados
    if isinstance(dados, list) and r.proxima:
        dados = dados + list(cliente.paginar(r.proxima))
    if r.etag:
        estado.etags[chave] = r.etag
    return dados


def releases(cliente: Cliente, estado: Estado, repo: str, agora: str) -> list[dict] | None:
    dados = condicional(cliente, estado, f"/repos/{repo}/releases", {"per_page": 100})
    if dados is None:
        return None
    return [
        {
            "repo": repo,
            "tag_name": r["tag_name"],
            "name": r.get("name"),
            "is_prerelease": r.get("prerelease", False),
            "is_draft": r.get("draft", False),
            "published_at": r.get("published_at"),
            "html_url": r.get("html_url"),
            "_ingested_at": agora,
        }
        for r in dados
    ]


def tags(cliente: Cliente, estado: Estado, repo: str, agora: str) -> list[dict] | None:
    """Tags sem release também marcam versão. A data sai do commit da tag, no SQL (sem requisição extra)."""
    dados = condicional(cliente, estado, f"/repos/{repo}/tags", {"per_page": 100})
    if dados is None:
        return None
    return [{"repo": repo, "tag_name": t["name"], "sha": t["commit"]["sha"], "_ingested_at": agora} for t in dados]


def linguagens(cliente: Cliente, estado: Estado, repo: str, agora: str) -> list[dict] | None:
    dados = condicional(cliente, estado, f"/repos/{repo}/languages")
    if dados is None:
        return None
    return [{"repo": repo, "language": nome, "bytes": n, "_ingested_at": agora} for nome, n in dados.items()]
