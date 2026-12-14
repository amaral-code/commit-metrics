"""Guarda do último JSON bom: crescimento passa, sumiço de commits passados não."""

import copy

from cm.guarda import problemas


def json_(as_of="2026-12-14", contagens=(3, 0, 2), repos=5):
    dias = [f"2026-12-{12 + i:02d}" for i in range(len(contagens))]
    return {"profile": {"asOf": as_of, "repos": repos},
            "heatmap": [{"date": d, "count": c, "level": 0} for d, c in zip(dias, contagens, strict=True)]}


def test_dia_novo_e_crescimento_passam():
    bom = json_()
    novo = json_(as_of="2026-12-15", contagens=(3, 0, 4, 1))
    assert problemas(novo, bom) == []


def test_commits_passados_sumindo_bloqueiam():
    achados = problemas(json_(contagens=(0, 0, 0)), json_())
    assert len(achados) == 1 and "caíram de 5 para 0" in achados[0]


def test_queda_dentro_da_tolerancia_passa():
    bom = json_(contagens=(100, 0, 0))
    assert problemas(json_(contagens=(96, 0, 0)), bom) == []
    assert problemas(json_(contagens=(94, 0, 0)), bom) != []


def test_as_of_voltando_e_repos_sumindo_bloqueiam():
    bom = json_()
    novo = copy.deepcopy(bom)
    novo["profile"].update(asOf="2026-12-13", repos=2)
    assert len(problemas(novo, bom)) == 2
