"""Guarda do último JSON bom: o schema diz se o JSON é bem formado, esta guarda diz se ele é
plausível comparado ao que já está publicado.

Um dia que já passou não perde commits. Se a soma dos dias em comum com o último JSON bom
caiu, o mais provável é a ingestão ter falhado em silêncio (API devolveu lista vazia, token
sem acesso, repositório que sumiu da listagem). Nesse caso a publicação é recusada, o job
falha e o Pages continua com o JSON anterior.

Remover um repositório de propósito também derruba a soma: CM_FORCAR=1 publica mesmo assim
(no workflow, a entrada "forcar" do disparo manual).
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from cm.config import RAIZ, carregar


def problemas(novo: dict, bom: dict, tolerancia: float = 0.05) -> list[str]:
    achados = []
    if novo["profile"]["asOf"] < bom["profile"]["asOf"]:
        achados.append(f"asOf voltou no tempo: {bom['profile']['asOf']} -> {novo['profile']['asOf']}")
    antes = {d["date"]: d["count"] for d in bom["heatmap"]}
    comuns = [d for d in novo["heatmap"] if d["date"] in antes]
    soma_nova, soma_antiga = sum(d["count"] for d in comuns), sum(antes[d["date"]] for d in comuns)
    if soma_nova < soma_antiga * (1 - tolerancia):
        achados.append(
            f"commits em dias já publicados caíram de {soma_antiga} para {soma_nova} "
            f"(tolerância {tolerancia:.0%}): ingestão incompleta?"
        )
    if novo["profile"]["repos"] < bom["profile"]["repos"] * 0.8:
        achados.append(f"repositórios caíram de {bom['profile']['repos']} para {novo['profile']['repos']}")
    return achados


def main() -> None:
    cfg = carregar()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("novo", type=Path, nargs="?", default=RAIZ / "site" / "commitfolio.json")
    ap.add_argument("--ultimo-bom", type=Path, default=cfg.dados / "last_good.json")
    ap.add_argument("--tolerancia", type=float, default=0.05)
    args = ap.parse_args()

    novo = json.loads(args.novo.read_text())
    if args.ultimo_bom.exists():
        achados = problemas(novo, json.loads(args.ultimo_bom.read_text()), args.tolerancia)
        if achados and os.environ.get("CM_FORCAR") == "1":
            print("CM_FORCAR=1: publicando apesar de:", *achados, sep="\n  ")
        elif achados:
            print("publicação recusada; o último JSON bom continua no ar:", *achados, sep="\n  ")
            sys.exit(1)
    else:
        print("sem JSON bom anterior: primeira publicação")
    args.ultimo_bom.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.novo, args.ultimo_bom)
    print(f"aceito: {args.ultimo_bom} atualizado")


if __name__ == "__main__":
    main()
