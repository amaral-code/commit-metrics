import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Config:
    login: str
    timezone: str = "America/Sao_Paulo"
    lookback_days: int = 7
    include_forks: bool = False
    exclude_repos: tuple[str, ...] = ()
    repos: tuple[str, ...] = ()
    dados: Path = field(default=RAIZ / "data")

    @property
    def raw(self) -> Path:
        return self.dados / "raw"

    @property
    def warehouse(self) -> Path:
        return self.dados / "warehouse.duckdb"


def carregar(caminho: Path = RAIZ / "config.yml") -> Config:
    bruto = yaml.safe_load(caminho.read_text()) or {}
    return Config(
        login=os.environ.get("GITHUB_LOGIN") or bruto["login"],
        timezone=bruto.get("timezone", "America/Sao_Paulo"),
        lookback_days=int(bruto.get("lookback_days", 7)),
        include_forks=bool(bruto.get("include_forks", False)),
        exclude_repos=tuple(bruto.get("exclude_repos") or ()),
        repos=tuple(bruto.get("repos") or ()),
        dados=Path(os.environ.get("CM_DATA", RAIZ / "data")),
    )
