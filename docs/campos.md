# Campos do metrics.json

URL: `https://amaral-code.github.io/commit-metrics/metrics.json`, atualizado todo dia.
Contrato formal: [`export/schema.json`](../export/schema.json). Mapeamento para as marts:
[`export/mapping.yml`](../export/mapping.yml).

Convenções:
- datas são `AAAA-MM-DD`, no fuso de São Paulo;
- "52w" é a janela que vai da segunda-feira de 52 semanas atrás até `asOf`;
- só entram commits do meu login, no branch padrão de repositórios públicos que não são fork.

## `formatVersion`
Inteiro. Muda quando um campo é renomeado ou removido. Versão atual: `2`.

## `profile`: resumo
| Campo | Tipo | Significado |
|---|---|---|
| `login` | texto | usuário do GitHub |
| `asOf` | data | dia de referência dos números |
| `commits52w` | inteiro | commits na janela de 52 semanas |
| `activeDays52w` | inteiro | dias com pelo menos um commit na janela |
| `repos` | inteiro | repositórios públicos considerados |
| `activeRepos52w` | inteiro | repositórios com algum commit na janela |
| `releases52w` | inteiro | releases e tags publicadas na janela |

## `streaks`: sequências de dias seguidos com commit
| Campo | Tipo | Significado |
|---|---|---|
| `current` | inteiro | sequência atual. Conta como viva se o último commit foi hoje ou ontem |
| `longest` | inteiro | maior sequência do histórico |
| `longestStart`, `longestEnd` | data ou null | início e fim da maior sequência |

## `candles`: 53 semanas (52 cheias + a corrente)
| Campo | Tipo | Significado |
|---|---|---|
| `week` | data | segunda-feira da semana |
| `open`, `close` | inteiro | commits no primeiro e no último dia da semana |
| `high`, `low` | inteiro | commits no melhor e no pior dia da semana |
| `volume` | inteiro | total de commits da semana |
| `partial` | booleano | `true` só na semana corrente, que ainda não terminou |

## `releaseMarkers`: versões publicadas na janela
| Campo | Tipo | Significado |
|---|---|---|
| `date` | data | data da release (ou do commit da tag, se não houver release) |
| `week` | data | semana em que cai, para alinhar com `candles` |
| `repo` | texto | nome curto do repositório |
| `tag`, `title` | texto | tag (ex. `v1.0.0`) e título da release |
| `prerelease` | booleano | marcada como pré-release |

## `heatmap`: um item por dia da janela (365 a 371)
| Campo | Tipo | Significado |
|---|---|---|
| `date` | data | o dia |
| `count` | inteiro | commits no dia |
| `level` | 0 a 4 | 0 = sem commit. De 1 a 4, o quartil do dia entre os dias com commit |

## `topRepos`: até 10, ordenados pelos commits de 52 semanas
| Campo | Tipo | Significado |
|---|---|---|
| `rank` | inteiro | posição (1 = mais ativo) |
| `name`, `description`, `url` | texto | nome, descrição e link do repositório |
| `language` | texto ou null | linguagem principal segundo o GitHub |
| `stars` | inteiro | estrelas |
| `commitsThisWeek` | inteiro | commits na semana corrente |
| `deltaVsLastWeek` | inteiro | diferença contra a semana anterior (semana vazia conta como 0) |
| `commits52w` | inteiro | commits na janela de 52 semanas |

## `languages`: mix por bytes de código
Até 8 itens: as 7 maiores linguagens e "Other" com o resto.

| Campo | Tipo | Significado |
|---|---|---|
| `name` | texto | linguagem (o GitHub classifica arquivos `.sql` com funções como PLpgSQL) |
| `bytes` | inteiro | bytes de código somados nos repositórios |
| `percent` | número | participação, com uma casa decimal |

## Para o currículo
Os números que costumam ir para o currículo, e de onde vêm:
- "N commits em 12 meses": `profile.commits52w`;
- "N dias ativos": `profile.activeDays52w`;
- "projetos": `topRepos[].name`, `description` e `url`;
- "linguagens": `languages[].name` e `percent`.
