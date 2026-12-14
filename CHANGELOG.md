# Changelog

Formato: [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões: [SemVer](https://semver.org/lang/pt-BR/).

## [2.0.0] - 2026-12-14
### Alterado (quebra o formato)
- Arquivo publicado: `metrics.json` (era `commitfolio.json`); `formatVersion` 2.
- `profile`: `totalCommits`, `activeDays`, `activeRepos`, `releases` viram `commits52w`,
  `activeDays52w`, `activeRepos52w`, `releases52w`, o mesmo sufixo que `topRepos` já usava.
- `topRepos` ordenado pelos commits de 52 semanas, estável entre dias; antes, pela semana corrente.
### Adicionado
- `topRepos[].description`.
- Dicionário de campos em `docs/campos.md`.

## [1.0.0] - 2026-12-14
### Adicionado
- Workflow diário com cache do bruto e do cursor, e deploy no GitHub Pages em um job separado.
- Guarda do último JSON bom: recusa a publicação se dias já publicados perderam commits.
- `make serve` com CORS para testar o site contra o JSON local.
- Benchmark de 100 repositórios (`scripts/bench.py`).
### Alterado
- Escrita do bruto em lote (NDJSON + `read_json`): 300 mil commits em 1,8 s.

## [0.3.0] - 2026-12-14
### Adicionado
- `export/mapping.yml` vira um único `COPY ... (FORMAT json)`; listas com ordem obrigatória.
- `export/schema.json` e validação antes de publicar.
- ADR 0001 (camada de adaptação) e ADR 0002 (as_of, cursor, identidade).

## [0.2.0] - 2026-12-14
### Adicionado
- Staging com dedup por sha e dia local do autor.
- Marts: velas OHLC, heatmap com níveis por quartil, sequências, top repos com variação,
  marcadores de release, mix de linguagens e resumo.
- 9 asserções SQL, também usadas como portão do pipeline (`make check`).

## [0.1.0] - 2026-12-14
### Adicionado
- Runner DuckDB que executa `sql/staging` e `sql/marts` em ordem.
- Ingestão incremental: repositórios paginados, commits com cursor, releases, tags e
  linguagens com ETag.
- Cliente HTTP com rate limit primário e secundário, backoff e testes sem rede.
