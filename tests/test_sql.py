"""Asserções SQL (tests/sql/*.sql: zero linhas = passou) e valores esperados do bruto sintético."""

from pathlib import Path

import pytest

from cm import runner
from tests.conftest import AS_OF

ASSERCOES = sorted((Path(__file__).parent / "sql").glob("*.sql"))


@pytest.mark.parametrize("arquivo", ASSERCOES, ids=lambda p: p.stem)
def test_assercao(wh, arquivo):
    violacoes = wh.execute(arquivo.read_text()).fetchall()
    assert violacoes == [], f"{arquivo.name}: {violacoes[:5]}"


def um(wh, sql):
    return wh.execute(sql).fetchall()[0][0]


def test_dedup_por_sha_e_filtros_de_autor_e_repositorio(wh):
    shas = {r[0] for r in wh.execute("select sha from stg_commits").fetchall()}
    assert "alheio" not in shas and "rem" not in shas
    assert um(wh, "select repo from stg_commits where sha = 'a14'") == "eu/a"  # menor nome vence
    assert um(wh, "select count(*) from stg_repos") == 2


def test_dia_e_o_dia_local_do_autor(wh):
    assert str(um(wh, "select day from stg_commits where sha = 'fuso'")) == "2026-12-09"


def test_sequencias(wh):
    assert wh.execute("select longest_days, current_days from mart_summary").fetchall() == [(5, 2)]
    assert wh.execute("select length_days from mart_streaks where start_day = '2026-12-08'").fetchall() == [(2,)]


def test_vela_da_semana_corrente_e_parcial(wh):
    linha = wh.execute("select open, high, low, close, volume, is_partial from mart_weekly_ohlc "
                       "where week = '2026-12-14'").fetchall()
    assert linha == [(5, 5, 5, 5, 5, True)]  # 3 do eu/a + 2 do eu/b, só a segunda-feira
    semana = wh.execute("select open, high, low, close, volume from mart_weekly_ohlc where week = '2026-11-30'")
    assert semana.fetchall() == [(0, 1, 0, 0, 5)]  # seg 30/11 e dom 6/12 vazios; ter a sáb com 1


def test_variacao_conta_a_semana_vazia(wh):
    assert wh.execute("select commits, delta from mart_top_repos where repo = 'eu/b'").fetchall() == [(2, 2)]


def test_marcadores_de_release(wh):
    marcadores = wh.execute("select tag_name, day::varchar, source from mart_release_markers").fetchall()
    assert marcadores == [("v0.1.0", "2026-12-02", "tag"), ("v1.0.0", "2026-12-05", "release")]


def test_mix_de_linguagens(wh):
    assert wh.execute("select language, share_pct from mart_language_mix").fetchall() == [("SQL", 85.0),
                                                                                          ("Python", 15.0)]


def test_build_e_deterministico(cfg, tmp_path):
    def foto(con):
        tabelas = con.execute("select table_name from duckdb_tables() where table_name like 'mart_%'").fetchall()
        return {t: con.execute(f"select * from {t} order by all").fetchall() for (t,) in tabelas}

    a = runner.conectar(cfg, AS_OF, banco=tmp_path / "a.duckdb")
    runner.construir(a)
    b = runner.conectar(cfg, AS_OF, banco=tmp_path / "b.duckdb")
    runner.construir(b)
    assert foto(a) == foto(b)
