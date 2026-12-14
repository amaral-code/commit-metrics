"""Ingestão sem rede: a sessão HTTP é um roteiro de respostas, e o sono só é registrado."""

import pytest
import requests

from cm import raw
from cm.config import Config
from ingest.cliente import Cliente, ErroApi, LimiteExcedido
from ingest.estado import Estado
from ingest.github import commits_novos, condicional, novo_cursor

AGORA = 1_000_000.0


class Resp:
    def __init__(self, status=200, dados=None, headers=None):
        self.status_code, self._dados, self.headers = status, dados, headers or {}
        self.text = str(dados)

    def json(self):
        return self._dados


class Sessao:
    """Devolve as respostas na ordem e guarda cada chamada."""

    def __init__(self, *respostas):
        self.respostas, self.chamadas = list(respostas), []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params, "headers": headers})
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def cliente(*respostas, **kw):
    sonos: list[float] = []
    c = Cliente(sessao=Sessao(*respostas), dormir=sonos.append, agora=lambda: AGORA, sortear=lambda: 1.0, **kw)
    return c, sonos


def test_limite_primario_espera_ate_o_reset():
    c, sonos = cliente(
        Resp(403, {"message": "rate limit"}, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(AGORA + 30)}),
        Resp(200, [1]),
    )
    assert c.get("/x").dados == [1]
    assert sonos == [31]


def test_limite_secundario_respeita_retry_after():
    c, sonos = cliente(Resp(429, {}, {"Retry-After": "5"}), Resp(200, []))
    c.get("/x")
    assert sonos == [5]


def test_403_que_nao_e_limite_falha_sem_tentar_de_novo():
    c, sonos = cliente(Resp(403, {"message": "Resource not accessible"}))
    with pytest.raises(ErroApi) as erro:
        c.get("/x")
    assert erro.value.status == 403 and sonos == []


def test_5xx_e_queda_de_conexao_fazem_backoff_exponencial():
    c, sonos = cliente(Resp(502), requests.ConnectionError(), Resp(503), Resp(200, {"ok": True}))
    assert c.get("/x").dados == {"ok": True}
    assert sonos == [1, 2, 4]  # 2**n com jitter fixado no teto


def test_desiste_depois_do_numero_maximo_de_tentativas():
    c, sonos = cliente(Resp(500), Resp(500), Resp(500), tentativas=3)
    with pytest.raises(ErroApi, match="desistiu"):
        c.get("/x")
    assert len(sonos) == 3


def test_espera_longa_demais_aborta_para_manter_o_ultimo_json():
    c, _ = cliente(Resp(403, {}, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(AGORA + 3600)}))
    with pytest.raises(LimiteExcedido):
        c.get("/x")


def test_ultima_requisicao_do_limite_espera_antes_da_proxima():
    c, sonos = cliente(Resp(200, [], {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(AGORA + 10)}))
    c.get("/x")
    assert sonos == [11]


def test_paginacao_segue_o_link_next():
    proxima = {"Link": '<https://api.github.com/x?page=2>; rel="next", <https://api.github.com/x?page=2>; rel="last"'}
    c, _ = cliente(Resp(200, [1, 2], proxima), Resp(200, [3]))
    assert list(c.paginar("/x", {"per_page": 2})) == [1, 2, 3]
    assert c.sessao.chamadas[1]["url"] == "https://api.github.com/x?page=2"


def test_requisicao_condicional_304_nao_devolve_dados_nem_troca_etag():
    estado = Estado(etags={"/r?per_page=100": '"a"'})
    c, _ = cliente(Resp(304))
    assert condicional(c, estado, "/r", {"per_page": 100}) is None
    assert c.sessao.chamadas[0]["headers"]["If-None-Match"] == '"a"'
    assert c.nao_modificadas == 1 and estado.etags["/r?per_page=100"] == '"a"'


def test_requisicao_condicional_200_guarda_o_etag_novo():
    estado = Estado()
    c, _ = cliente(Resp(200, {"SQL": 10}, {"ETag": '"b"'}))
    assert condicional(c, estado, "/r/languages") == {"SQL": 10}
    assert estado.etags == {"/r/languages": '"b"'}


def _commit(sha, data):
    return {"sha": sha, "author": {"login": "eu"}, "parents": [{}],
            "commit": {"author": {"date": data}, "committer": {"date": data}, "message": "feat: x\n\ncorpo"}}


def test_commits_usam_cursor_menos_lookback_e_repo_vazio_vira_lista_vazia():
    cfg = Config(login="eu", lookback_days=7)
    vazio = Resp(409, {"message": "Git Repository is empty."})
    c, _ = cliente(Resp(200, [_commit("a", "2026-12-10T12:00:00Z")]), vazio)
    linhas = commits_novos(c, cfg, "eu/r", "2026-12-14T00:00:00+00:00", "agora")
    assert c.sessao.chamadas[0]["params"]["since"] == "2026-12-07T00:00:00Z"
    assert linhas[0]["headline"] == "feat: x" and linhas[0]["author_login"] == "eu"
    assert commits_novos(c, cfg, "eu/vazio", None, "agora") == []


def test_cursor_nunca_volta_no_tempo():
    antigo = [{"committed_at": "2026-12-01T00:00:00Z"}]
    assert novo_cursor("2026-12-14T00:00:00+00:00", antigo) == "2026-12-14T00:00:00+00:00"
    assert novo_cursor(None, []) is None


def test_camada_bruta_e_imutavel(tmp_path):
    linha = {"repo": "eu/r", "language": "SQL", "bytes": 1, "_ingested_at": "2026-12-14T00:00:00Z"}
    raw.gravar(tmp_path, "languages", [linha], "run1", "2026-12-14")
    with pytest.raises(FileExistsError):
        raw.gravar(tmp_path, "languages", [linha], "run1", "2026-12-14")
    assert raw.gravar(tmp_path, "languages", [], "run2", "2026-12-14") is None
