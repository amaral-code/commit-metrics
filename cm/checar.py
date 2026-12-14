"""Roda as asserções de tests/sql contra o warehouse real. Portão antes do export: qualquer
linha devolvida é violação, e o pipeline para antes de publicar."""

import sys

import duckdb

from cm.config import RAIZ, carregar


def violacoes(con: duckdb.DuckDBPyConnection) -> dict[str, list]:
    achados = {}
    for arquivo in sorted((RAIZ / "tests" / "sql").glob("*.sql")):
        linhas = con.execute(arquivo.read_text()).fetchall()
        if linhas:
            achados[arquivo.stem] = linhas[:5]
    return achados


def main() -> None:
    cfg = carregar()
    con = duckdb.connect(str(cfg.warehouse), read_only=True)
    # as variáveis não persistem no arquivo: o as_of e o login vêm do próprio build
    as_of, login = con.execute("select as_of, login from mart_summary").fetchall()[0]
    con.execute(f"set variable as_of = date '{as_of}'")
    con.execute("set variable login = ?", [login])
    achados = violacoes(con)
    for nome, linhas in achados.items():
        print(f"FALHOU {nome}: {linhas}")
    print(f"asserções: {len(list((RAIZ / 'tests' / 'sql').glob('*.sql'))) - len(achados)} ok, {len(achados)} falharam")
    sys.exit(1 if achados else 0)


if __name__ == "__main__":
    main()
