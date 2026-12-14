"""Estado da ingestão incremental: cursor e pushed_at por repositório, ETag por URL.

Fica em data/state.json, ao lado do bruto. Perder o arquivo não perde dado: a próxima execução
só faz uma ingestão completa, e o staging deduplica pelo sha.
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Estado:
    repos: dict[str, dict] = field(default_factory=dict)  # full_name -> {pushed_at, cursor}
    etags: dict[str, str] = field(default_factory=dict)  # url -> ETag

    @classmethod
    def ler(cls, caminho: Path) -> "Estado":
        if not caminho.exists():
            return cls()
        return cls(**json.loads(caminho.read_text()))

    def gravar(self, caminho: Path) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(".tmp")
        temporario.write_text(json.dumps(asdict(self), indent=2, sort_keys=True))
        temporario.replace(caminho)
