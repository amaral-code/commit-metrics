"""Mede build + asserções + export com bruto sintético: N repositórios, M commits cada.

    python scripts/bench.py --repos 100 --commits 3000

O requisito é a execução diária completa abaixo de 2 min para até 100 repositórios. A parte
de rede depende da API; esta mede a parte que é deste projeto (SQL e JSON).
"""

import argparse
import datetime as dt
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cm import checar, exportar, raw, runner  # noqa: E402
from cm.config import Config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos", type=int, default=100)
    ap.add_argument("--commits", type=int, default=3000)
    args = ap.parse_args()
    rng = random.Random(42)
    as_of = dt.date(2026, 12, 14)
    with tempfile.TemporaryDirectory() as pasta:
        cfg = Config(login="eu", dados=Path(pasta))
        agora = "2026-12-14T10:00:00Z"
        inicio = time.perf_counter()
        repos = [{"repo_id": i, "full_name": f"eu/r{i:03d}", "name": f"r{i:03d}", "is_fork": False,
                  "is_private": False, "is_archived": False, "language": "SQL", "stars": i, "forks": 0,
                  "description": None, "html_url": f"https://github.com/eu/r{i:03d}",
                  "created_at": "2024-01-01T00:00:00Z", "pushed_at": agora, "_ingested_at": agora}
                 for i in range(args.repos)]
        raw.gravar(cfg.raw, "repos", repos, "run", "2026-12-14")
        commits = []
        for r in repos:
            for j in range(args.commits):
                quando = dt.datetime(2026, 12, 14, tzinfo=dt.UTC) - dt.timedelta(minutes=rng.randrange(60 * 24 * 730))
                commits.append({"repo": r["full_name"], "sha": f"{r['repo_id']:03d}{j:06d}", "author_login": "eu",
                                "authored_at": quando.isoformat(), "committed_at": quando.isoformat(), "parents": 1,
                                "headline": "x", "_ingested_at": agora})
        raw.gravar(cfg.raw, "commits", commits, "run", "2026-12-14")
        print(f"bruto: {len(commits):,} commits em {args.repos} repos ({time.perf_counter() - inicio:.1f} s)")

        etapas = {}
        t = time.perf_counter()
        con = runner.conectar(cfg, as_of)
        runner.construir(con)
        etapas["build"] = time.perf_counter() - t
        t = time.perf_counter()
        assert checar.violacoes(con) == {}
        etapas["asserções"] = time.perf_counter() - t
        t = time.perf_counter()
        destino = exportar.exportar(con, Path(pasta) / "site" / "commitfolio.json")
        etapas["export"] = time.perf_counter() - t
        print(" | ".join(f"{k} {v:.2f} s" for k, v in etapas.items()), f"| JSON {destino.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
