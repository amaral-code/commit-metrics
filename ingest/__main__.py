"""python -m ingest: uma execução de ingestão; grava um Parquet novo por entidade."""

import datetime as dt
import os
import time
from concurrent.futures import ThreadPoolExecutor

from cm import raw
from cm.config import Config, carregar
from ingest.cliente import Cliente
from ingest.estado import Estado
from ingest.github import commits_novos, linguagens, listar_repos, novo_cursor, releases, tags

ENTIDADES = ("commits", "releases", "tags", "languages")


def coletar(cliente: Cliente, cfg: Config, estado: Estado, repo: dict, agora: str) -> dict[str, list[dict]]:
    """Tudo de um repositório. Releases, tags e linguagens vão sempre, condicionais (304 é de graça);
    commits só quando houve push desde a última execução."""
    nome, anterior = repo["full_name"], estado.repos.get(repo["full_name"], {})
    lotes: dict[str, list[dict]] = {e: [] for e in ENTIDADES}
    for entidade, funcao in (("releases", releases), ("tags", tags), ("languages", linguagens)):
        lotes[entidade] = funcao(cliente, estado, nome, agora) or []
    if anterior.get("pushed_at") and anterior["pushed_at"] == repo["pushed_at"]:
        return lotes
    lotes["commits"] = commits_novos(cliente, cfg, nome, anterior.get("cursor"), agora)
    cursor = novo_cursor(anterior.get("cursor"), lotes["commits"])
    estado.repos[nome] = {"pushed_at": repo["pushed_at"], "cursor": cursor}
    return lotes


def main() -> None:
    cfg = carregar()
    inicio = time.perf_counter()
    agora = dt.datetime.now(dt.UTC)
    run_id, dia, carimbo = agora.strftime("%Y%m%dT%H%M%S%fZ"), agora.date().isoformat(), agora.isoformat()
    cliente = Cliente(token=os.environ.get("GITHUB_TOKEN"))
    estado_arq = cfg.dados / "state.json"
    estado = Estado.ler(estado_arq)

    repos = listar_repos(cliente, cfg, carimbo)
    with ThreadPoolExecutor(max_workers=8) as pool:
        resultados = list(pool.map(lambda r: coletar(cliente, cfg, estado, r, carimbo), repos))
    lotes = {e: [linha for res in resultados for linha in res[e]] for e in ENTIDADES}

    # o bruto é gravado antes do estado: se cair no meio, a próxima execução repete o trabalho,
    # e repetir é seguro (sobreposição + dedup por sha); o contrário perderia commits
    raw.gravar(cfg.raw, "repos", repos, run_id, dia)
    for entidade, linhas in lotes.items():
        raw.gravar(cfg.raw, entidade, linhas, run_id, dia)
    estado.gravar(estado_arq)
    resumo = " | ".join(f"{len(v)} {k}" for k, v in lotes.items())
    print(
        f"ingestão {run_id}: {len(repos)} repos | {resumo} | {cliente.requisicoes} requisições "
        f"({cliente.nao_modificadas} não modificadas) | {time.perf_counter() - inicio:.1f} s"
    )


if __name__ == "__main__":
    main()
