"""Executa sql/staging/*.sql e depois sql/marts/*.sql, em ordem de nome, num banco DuckDB.

Cada arquivo é idempotente (create or replace). Duas variáveis entram em todo SQL:
  getvariable('as_of')  data de referência: o "hoje" das janelas de 52 semanas (ADR 0002)
  getvariable('tz')     fuso usado para decidir o dia de cada commit
  getvariable('login')  de quem são os commits contados
"""

import argparse
import datetime as dt
import time
from pathlib import Path

import duckdb

from cm import raw
from cm.config import RAIZ, Config, carregar

CAMADAS = ("staging", "marts")


def conectar(cfg: Config, as_of: dt.date, banco: Path | None = None) -> duckdb.DuckDBPyConnection:
    destino = banco or cfg.warehouse
    destino.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(destino))
    con.execute(f"set variable as_of = date '{as_of.isoformat()}'")
    con.execute("set variable tz = ?", [cfg.timezone])
    con.execute("set variable login = ?", [cfg.login])
    con.execute("set TimeZone = 'UTC'")  # o fuso local só entra onde o SQL pede, explicitamente
    raw.criar_views(con, cfg.raw)
    return con


def arquivos_sql(raiz: Path = RAIZ / "sql") -> list[Path]:
    return [p for camada in CAMADAS for p in sorted((raiz / camada).glob("*.sql"))]


def construir(con: duckdb.DuckDBPyConnection, raiz: Path = RAIZ / "sql", verboso: bool = False) -> None:
    for arquivo in arquivos_sql(raiz):
        inicio = time.perf_counter()
        con.execute(arquivo.read_text())
        if verboso:
            print(f"  {arquivo.relative_to(raiz)}  {1000 * (time.perf_counter() - inicio):.0f} ms")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--as-of", type=dt.date.fromisoformat, help="data de referência (padrão: hoje no fuso)")
    args = ap.parse_args()
    cfg = carregar()
    as_of = args.as_of or hoje(cfg.timezone)
    con = conectar(cfg, as_of)
    print(f"build as_of={as_of} tz={cfg.timezone} -> {cfg.warehouse}")
    construir(con, verboso=True)


def hoje(timezone: str) -> dt.date:
    from zoneinfo import ZoneInfo

    return dt.datetime.now(ZoneInfo(timezone)).date()


if __name__ == "__main__":
    main()
