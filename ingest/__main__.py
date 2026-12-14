"""python -m ingest: uma execução de ingestão; grava um Parquet novo por entidade."""

import datetime as dt
import os
import time

from cm import raw
from cm.config import carregar
from ingest.cliente import Cliente
from ingest.estado import Estado
from ingest.github import listar_repos


def main() -> None:
    cfg = carregar()
    inicio = time.perf_counter()
    agora = dt.datetime.now(dt.UTC)
    run_id, dia, carimbo = agora.strftime("%Y%m%dT%H%M%S%fZ"), agora.date().isoformat(), agora.isoformat()
    cliente = Cliente(token=os.environ.get("GITHUB_TOKEN"))
    estado_arq = cfg.dados / "state.json"
    estado = Estado.ler(estado_arq)

    repos = listar_repos(cliente, cfg, carimbo)
    raw.gravar(cfg.raw, "repos", repos, run_id, dia)

    estado.gravar(estado_arq)
    print(f"ingestão {run_id}: {len(repos)} repos | {cliente.requisicoes} requisições | "
          f"{time.perf_counter() - inicio:.1f} s")


if __name__ == "__main__":
    main()
