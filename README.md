# commit-metrics

Gera, em SQL, o JSON que alimenta o meu **Commitfolio** a partir da minha atividade no GitHub:
- velas semanais de commits (OHLC) com marcadores de release;
- heatmap de 52 semanas;
- sequências de dias com commit (streaks);
- ranking de repositórios com variação semanal;
- mix de linguagens.

O pipeline roda todo dia no GitHub Actions e publica o JSON no GitHub Pages. Nada é commitado
automaticamente no repositório.

```mermaid
flowchart LR
    api[GitHub REST<br/>paginação, ETag, rate limit] --> ing[ingest/<br/>incremental]
    ing --> raw[(data/raw<br/>Parquet imutável<br/>dt=AAAA-MM-DD)]
    raw --> stg[sql/staging<br/>dedup por sha, dia local]
    stg --> marts[sql/marts<br/>ohlc, heatmap, streaks,<br/>top repos, releases, linguagens]
    marts --> chk{{tests/sql<br/>9 asserções}}
    chk --> exp[export/mapping.yml<br/>-> COPY ... FORMAT json]
    exp --> sch{{schema.json}}
    sch --> grd{{guarda do<br/>último JSON bom}}
    grd --> pages[(GitHub Pages<br/>commitfolio.json)]
```

## O SQL que interessa

| Mart | Técnica | Detalhe que importa |
|---|---|---|
| `mart_daily` | espinha de dias com `range()` + `LEFT JOIN` | dia sem commit existe e vale 0. A janela começa numa segunda e vai até `as_of`, não `current_date` (ADR 0002) |
| `mart_weekly_ohlc` | `arg_min`/`arg_max` por semana | abertura e fechamento são o primeiro e o último dia; a semana corrente sai marcada `is_partial` |
| `mart_heatmap_52w` | nível 0-4 por `quantile_cont` dos dias ativos | `ntile(4)` põe dias empatados em níveis diferentes, e de forma instável entre execuções; limiar fixo não tem esse problema |
| `mart_streaks` | gaps-and-islands: `dia - row_number()` | usa o histórico todo, não só a janela; a sequência atual continua viva se o último commit foi ontem |
| `mart_top_repos` | `lag()` + `QUALIFY` sobre repo x semana **densificado** | sem preencher as semanas vazias, o `lag()` compara com a última semana que teve commit (5 há três semanas e 2 agora daria −3, quando o real é +2) |
| `stg_commits` | `QUALIFY row_number() over (partition by sha ...)` | o mesmo sha vindo de execuções sobrepostas ou de dois repositórios conta uma vez |
| `stg_commits.day` | `timezone(tz, authored_at)::date` | 22h30 em São Paulo é o dia seguinte em UTC; sem o fuso, uma sequência real quebraria |

## Corretude e operação

- **9 asserções SQL** (`tests/sql/`, zero linhas = ok). Rodam nos testes e no pipeline, contra
  o warehouse real, antes do export. Exemplos:
  - a soma do heatmap é o total de commits;
  - as velas somam o mesmo que o diário;
  - mais commits nunca dão nível menor;
  - as sequências são disjuntas;
  - o delta do top conta a semana vazia.
- **44 testes** sem rede:
  - o cliente HTTP roda contra respostas roteirizadas: rate limit primário e secundário,
    backoff, paginação, 304;
  - um bruto sintético em que cada linha prova uma regra: fuso, dedup, repositório removido,
    autor alheio, tag sem release.
- **Idempotente**: duas execuções no mesmo dia geram o mesmo JSON byte a byte. Há teste para
  isso, e foi conferido com `cmp` nos dados reais.
- **Contrato**: `export/schema.json` com `additionalProperties: false` em todo nível. Um campo
  não declarado (um e-mail, por exemplo) não sai.
- **Último JSON bom**: se dias já publicados perderem commits (ingestão que falhou em
  silêncio), a publicação é recusada e o Pages continua com o anterior. Testado simulando uma
  listagem com 1 repositório: "commits em dias já publicados caíram de 161 para 17".
- **Privacidade**: só repositórios públicos entram, a não ser que `include_private: true`
  seja uma escolha consciente. Repositório que some da listagem some do JSON.

## Números

| Medida | Resultado |
|---|---|
| Ingestão real, 7 repositórios, primeira execução | 145 commits, 35 requisições, 4,7 s |
| Ingestão real, segunda execução | 28 requisições, **21 respondidas com 304** (não consomem rate limit), 3,9 s |
| Build + asserções + export, 100 repos x 3.000 commits (`scripts/bench.py`) | 0,18 s + 0,02 s + 0,01 s |
| Escrita do bruto, 300 mil commits | 1,8 s (era minutos com `executemany`) |

## Como rodar

```bash
pip install -r requirements.txt
make refresh   # ingestão -> build -> asserções -> export -> schema -> guarda
make serve     # http://localhost:8000/commitfolio.json, com CORS, para testar o Commitfolio local
make test      # 44 testes, sem rede
python -m cm.exportar --sql   # mostra o COPY gerado a partir do mapping.yml
```

`config.yml` define o login, o fuso, a sobreposição do cursor e os filtros. Sem token a
ingestão funciona para repositórios públicos, com limite menor; com `GITHUB_TOKEN` no
ambiente, o limite sobe.

## Apontar o Commitfolio para o JSON

1. Deixe este repositório **público**: o GitHub Pages no plano gratuito exige isso.
2. Em *Settings → Pages*, escolha *Source: GitHub Actions*.
3. Em *Actions → refresh*, rode o workflow uma vez (*Run workflow*). Depois ele roda sozinho,
   todo dia às 06:23 de São Paulo.
4. O JSON fica em `https://amaral-code.github.io/commit-metrics/commitfolio.json`. O Pages
   responde com CORS aberto, então o Framer consegue ler.
5. No template do Commitfolio, escolha a fonte "arquivo JSON" e cole essa URL.
6. **Confira os nomes dos campos** com o JSON de exemplo do template. Os de
   `export/mapping.yml` são uma proposta (ADR 0001). Ajuste esse arquivo e o `schema.json`; o
   SQL não muda.

## Decisões

| ADR | Decisão |
|---|---|
| [0001](docs/adr/0001-camada-de-adaptacao-do-formato-de-saida.md) | Marts, mapping e schema separados: o formato do template muda sem tocar no modelo |
| [0002](docs/adr/0002-data-de-referencia-cursor-e-identidade.md) | `as_of` explícito, cursor com 7 dias de sobreposição, dedup no SQL, identidade pelo login |
