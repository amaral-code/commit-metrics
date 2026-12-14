"""Valida o JSON gerado contra export/schema.json. Sai com 1 se houver erro: o deploy não acontece
e o JSON publicado antes continua no ar."""

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

from cm.config import RAIZ

SCHEMA = RAIZ / "export" / "schema.json"


def erros(dados: dict, schema_arq: Path = SCHEMA) -> list[str]:
    schema = json.loads(schema_arq.read_text())
    Draft202012Validator.check_schema(schema)
    validador = Draft202012Validator(schema)
    return [f"{'/'.join(map(str, e.absolute_path)) or '(raiz)'}: {e.message}"
            for e in sorted(validador.iter_errors(dados), key=lambda e: list(map(str, e.absolute_path)))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("arquivo", type=Path, nargs="?", default=RAIZ / "site" / "commitfolio.json")
    args = ap.parse_args()
    achados = erros(json.loads(args.arquivo.read_text()))
    for e in achados[:20]:
        print(f"  {e}")
    print(f"{args.arquivo}: {'inválido, ' + str(len(achados)) + ' erros' if achados else 'válido'}")
    sys.exit(1 if achados else 0)


if __name__ == "__main__":
    main()
