"""Cliente mínimo da API REST do GitHub: paginação, requisição condicional e rate limit.

Regras (docs.github.com, "Rate limits for the REST API"):
- limite primário: X-RateLimit-Remaining chega a 0 -> esperar até X-RateLimit-Reset;
- limite secundário: 403/429 com Retry-After -> esperar esse tanto;
- 304 em requisição condicional (If-None-Match) não consome o limite.
Erros 5xx e de conexão: backoff exponencial com jitter. Tempo e sono são injetáveis para os
testes rodarem sem rede e sem esperar.
"""

import random
import re
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import requests

API = "https://api.github.com"
_PROXIMA = re.compile(r'<([^>]+)>;\s*rel="next"')


class LimiteExcedido(RuntimeError):
    """O limite só volta depois do tempo máximo de espera: melhor falhar e manter o último JSON."""


class ErroApi(RuntimeError):
    def __init__(self, status: int, url: str, corpo: str):
        super().__init__(f"{status} em {url}: {corpo[:200]}")
        self.status = status


@dataclass
class Resposta:
    status: int
    dados: Any
    etag: str | None
    proxima: str | None


class Cliente:
    def __init__(
        self,
        token: str | None = None,
        sessao: Any = None,
        dormir: Callable[[float], None] = time.sleep,
        agora: Callable[[], float] = time.time,
        sortear: Callable[[], float] = random.random,
        tentativas: int = 5,
        espera_max: float = 900,
    ):
        self.sessao = sessao or requests.Session()
        self.cabecalhos = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            self.cabecalhos["Authorization"] = f"Bearer {token}"
        self.dormir, self.agora, self.sortear = dormir, agora, sortear
        self.tentativas, self.espera_max = tentativas, espera_max
        self.requisicoes = 0  # quantas foram de fato à rede (para o relatório da ingestão)
        self.nao_modificadas = 0  # 304: não consomem rate limit
        self._trava = threading.Lock()

    def get(self, url: str, params: dict | None = None, etag: str | None = None) -> Resposta:
        if not url.startswith("http"):
            url = API + url
        cabecalhos = dict(self.cabecalhos)
        if etag:
            cabecalhos["If-None-Match"] = etag
        for tentativa in range(self.tentativas):
            try:
                r = self.sessao.get(url, params=params, headers=cabecalhos, timeout=30)
            except (requests.ConnectionError, requests.Timeout):
                self._backoff(tentativa)
                continue
            with self._trava:
                self.requisicoes += 1
                self.nao_modificadas += r.status_code == 304
            if r.status_code == 304:
                return Resposta(304, None, etag, None)
            if r.status_code in (403, 429) and self._limitado(r):
                continue
            if r.status_code >= 500:
                self._backoff(tentativa)
                continue
            if r.status_code >= 400:
                raise ErroApi(r.status_code, url, r.text)
            self._respeitar_restante(r)
            m = _PROXIMA.search(r.headers.get("Link", ""))
            return Resposta(r.status_code, r.json(), r.headers.get("ETag"), m.group(1) if m else None)
        raise ErroApi(0, url, f"desistiu depois de {self.tentativas} tentativas")

    def paginar(self, url: str, params: dict | None = None) -> Iterator[dict]:
        resposta = self.get(url, params=params)
        while True:
            yield from resposta.dados
            if not resposta.proxima:
                return
            resposta = self.get(resposta.proxima)  # a URL de "next" já traz os parâmetros

    def _limitado(self, r: requests.Response) -> bool:
        """Espera o limite que a resposta indicar. False se o 403 não era de limite (é erro de verdade)."""
        if "Retry-After" in r.headers:
            self._esperar(float(r.headers["Retry-After"]))
            return True
        if r.headers.get("X-RateLimit-Remaining") == "0":
            self._esperar(float(r.headers.get("X-RateLimit-Reset", self.agora())) - self.agora() + 1)
            return True
        return False

    def _respeitar_restante(self, r: requests.Response) -> None:
        # a próxima chamada já seria recusada: espera agora em vez de gastar uma requisição
        if r.headers.get("X-RateLimit-Remaining") == "0" and "X-RateLimit-Reset" in r.headers:
            self._esperar(float(r.headers["X-RateLimit-Reset"]) - self.agora() + 1)

    def _esperar(self, segundos: float) -> None:
        segundos = max(segundos, 0)
        if segundos > self.espera_max:
            raise LimiteExcedido(f"rate limit só volta em {segundos:.0f} s (máximo {self.espera_max:.0f} s)")
        self.dormir(segundos)

    def _backoff(self, tentativa: int) -> None:
        self.dormir(min(60, 2**tentativa) * (0.5 + self.sortear() / 2))
