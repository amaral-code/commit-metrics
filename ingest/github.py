"""Extração: transforma respostas da API em linhas no schema da camada bruta (cm.raw.SCHEMAS)."""

from collections.abc import Iterator

from cm.config import Config
from ingest.cliente import Cliente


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
