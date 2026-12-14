"""Gera o JSON público (metrics.json): o mapping.yml vira UM comando SQL, e o DuckDB escreve o arquivo.

    COPY (SELECT (SELECT {...} FROM mart_summary) AS profile,
                 (SELECT list({...} ORDER BY week) FROM mart_weekly_ohlc) AS candles, ...)
    TO 'site/metrics.json' (FORMAT json)

Toda lista tem ORDER BY declarado no mapping e o arquivo não carrega horário de geração: o mesmo
warehouse gera o mesmo JSON byte a byte. `python -m cm.exportar --sql` mostra o comando.
"""

import argparse
import re
from pathlib import Path

import duckdb
import yaml

from cm.config import RAIZ, carregar

MAPPING = RAIZ / "export" / "mapping.yml"
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _chave(nome: str) -> str:
    if not _IDENT.match(nome):
        raise ValueError(f"chave inválida no mapping: {nome!r}")
    return nome


def sql_secao(nome: str, secao: dict) -> str:
    campos = ", ".join(f"'{_chave(k)}': {v}" for k, v in secao["fields"].items())
    fonte = _chave(secao["source"])
    if secao["shape"] == "object":
        return f"(select {{{campos}}} from {fonte})"
    if secao["shape"] == "list":
        if not secao.get("order_by"):
            raise ValueError(f"seção {nome}: lista sem order_by não é determinística")
        # list() de zero linhas é NULL; o JSON tem de trazer [] para o template não quebrar
        return f"(select coalesce(list({{{campos}}} order by {secao['order_by']}), []) from {fonte})"
    raise ValueError(f"seção {nome}: shape {secao['shape']!r} desconhecido")


def sql_export(mapping: dict, destino: Path) -> str:
    colunas = ",\n    ".join(f"{sql_secao(n, s)} as {_chave(n)}" for n, s in mapping["sections"].items())
    return (
        f"copy (\n  select\n    {mapping['format_version']} as formatVersion,\n    {colunas}\n)"
        f" to '{destino}' (format json)"
    )


def exportar(con: duckdb.DuckDBPyConnection, destino: Path, mapping_arq: Path = MAPPING) -> Path:
    mapping = yaml.safe_load(mapping_arq.read_text())
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(destino.name + ".tmp")
    con.execute(sql_export(mapping, temporario))
    temporario.replace(destino)
    return destino


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saida", type=Path, default=RAIZ / "site" / "metrics.json")
    ap.add_argument("--sql", action="store_true", help="só mostra o SQL gerado")
    args = ap.parse_args()
    if args.sql:
        print(sql_export(yaml.safe_load(MAPPING.read_text()), args.saida))
        return
    cfg = carregar()
    con = duckdb.connect(str(cfg.warehouse), read_only=True)
    destino = exportar(con, args.saida)
    print(f"{destino} ({destino.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
