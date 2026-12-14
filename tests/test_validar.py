"""O schema aceita o que o export gera e recusa o que o template não saberia mostrar."""

import copy
import json

import pytest

from cm import exportar, validar


@pytest.fixture(scope="module")
def gerado(wh, tmp_path_factory):
    return json.loads(exportar.exportar(wh, tmp_path_factory.mktemp("v") / "c.json").read_text())


def test_json_gerado_e_valido(gerado):
    assert validar.erros(gerado) == []


@pytest.mark.parametrize(
    ("estrago", "trecho"),
    [
        (lambda d: d["heatmap"][0].update(level=5), "heatmap/0/level"),
        (lambda d: d["profile"].pop("totalCommits"), "totalCommits"),
        (lambda d: d["profile"].update(email="x@y"), "email"),  # campo extra: vazamento barrado
        (lambda d: d.update(candles=d["candles"][:10]), "candles"),
        (lambda d: d["candles"][0].update(week="14/12/2026"), "candles/0/week"),
    ],
)
def test_schema_recusa(gerado, estrago, trecho):
    dados = copy.deepcopy(gerado)
    estrago(dados)
    assert any(trecho in e for e in validar.erros(dados))
