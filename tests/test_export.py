"""Export: o mapping vira SQL, o JSON sai igual byte a byte e lista vazia sai como []."""

import json

import pytest
import yaml

from cm import exportar


def test_mesmo_warehouse_gera_o_mesmo_json_byte_a_byte(wh, tmp_path):
    a = exportar.exportar(wh, tmp_path / "a.json").read_bytes()
    b = exportar.exportar(wh, tmp_path / "b.json").read_bytes()
    assert a == b


def test_json_reflete_as_marts(wh, tmp_path):
    dados = json.loads(exportar.exportar(wh, tmp_path / "c.json").read_text())
    assert list(dados) == ["formatVersion", "profile", "streaks", "candles", "releaseMarkers", "heatmap",
                           "topRepos", "languages"]
    assert dados["profile"]["totalCommits"] == sum(d["count"] for d in dados["heatmap"])
    assert dados["streaks"] == {"current": 2, "longest": 5, "longestStart": "2026-12-01", "longestEnd": "2026-12-05"}
    assert [m["tag"] for m in dados["releaseMarkers"]] == ["v0.1.0", "v1.0.0"]
    assert dados["releaseMarkers"][0]["repo"] == "a"  # sem o dono: o template mostra o nome curto


def test_lista_vazia_sai_como_lista(wh, tmp_path):
    mapping = yaml.safe_load(exportar.MAPPING.read_text())
    wh.execute("create or replace temp view mart_vazia as select * from mart_daily where false")
    mapping["sections"] = {"vazia": {"source": "mart_vazia", "shape": "list", "order_by": "day",
                                     "fields": {"d": "day"}}}
    arq = tmp_path / "m.yml"
    arq.write_text(yaml.safe_dump(mapping))
    assert json.loads(exportar.exportar(wh, tmp_path / "v.json", arq).read_text())["vazia"] == []


def test_mapping_invalido_e_recusado():
    with pytest.raises(ValueError, match="order_by"):
        exportar.sql_secao("x", {"source": "t", "shape": "list", "fields": {"a": "a"}})
    with pytest.raises(ValueError, match="chave inválida"):
        exportar.sql_secao("x", {"source": "t", "shape": "object", "fields": {"a'; drop": "a"}})
