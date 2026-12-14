"""python -m ingest: uma execução de ingestão; grava um Parquet novo por entidade."""

import datetime as dt
import os
import time

from cm import raw
from cm.config import carregar
from ingest.cliente import Cliente
from ingest.estado import Estado
from ingest.github import commits_novos, listar_repos, novo_cursor


def main() -> None:
    cfg = carregar()
    inicio = time.perf_counter()
    agora = dt.datetime.now(dt.UTC)
    run_id, dia, carimbo = agora.strftime("%Y%m%dT%H%M%S%fZ"), agora.date().isoformat(), agora.isoformat()
    cliente = Cliente(token=os.environ.get("GITHUB_TOKEN"))
    estado_arq = cfg.dados / "state.json"
    estado = Estado.ler(estado_arq)

    repos = listar_repos(cliente, cfg, carimbo)
    commits: list[dict] = []
    pulados = 0
    for r in repos:
        nome, anterior = r["full_name"], estado.repos.get(r["full_name"], {})
        # sem push desde a última execução, nada mudou no repositório: zero requisições
        if anterior.get("pushed_at") and anterior["pushed_at"] == r["pushed_at"]:
            pulados += 1
            continue
        novos = commits_novos(cliente, cfg, nome, anterior.get("cursor"), carimbo)
        commits += novos
        estado.repos[nome] = {"pushed_at": r["pushed_at"], "cursor": novo_cursor(anterior.get("cursor"), novos)}

    # o bruto é gravado antes do estado: se cair no meio, a próxima execução repete o trabalho,
    # e repetir é seguro (sobreposição + dedup por sha); o contrário perderia commits
    raw.gravar(cfg.raw, "repos", repos, run_id, dia)
    raw.gravar(cfg.raw, "commits", commits, run_id, dia)
    estado.gravar(estado_arq)
    print(
        f"ingestão {run_id}: {len(repos)} repos ({pulados} sem push novo) | {len(commits)} commits | "
        f"{cliente.requisicoes} requisições | {time.perf_counter() - inicio:.1f} s"
    )


if __name__ == "__main__":
    main()
