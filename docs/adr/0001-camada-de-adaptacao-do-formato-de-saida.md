# 0001: camada de adaptação entre as marts e o formato do Commitfolio

- Status: aceito
- Data: 2026-12-14

## Contexto
O Commitfolio é um template (Framer) que lê um JSON. O formato desse JSON é do template, não
deste projeto: pode mudar numa versão nova, e nem estava disponível para conferência quando o
export foi escrito. As marts, por outro lado, são o modelo de dados: `mart_weekly_ohlc`,
`mart_heatmap_52w` e as demais têm nomes e tipos escolhidos para a análise e para os testes.

Se o SQL das marts produzisse direto os nomes do template (`totalCommits`, `deltaVsLastWeek`),
toda mudança de formato viraria mudança de modelo, com reexecução de testes de dados que nada
têm a ver com a mudança.

## Decisão
Três peças, cada uma com um só motivo para mudar:
- **marts** (`sql/marts/`): o modelo. Nomes em snake_case e testes de consistência
  (`tests/sql/`).
- **`export/mapping.yml`**: o formato. Diz, para cada chave do JSON, de qual mart e de qual
  coluna ela vem, a forma (objeto ou lista) e a ordenação. É o único arquivo que conhece os
  nomes do template.
- **`export/schema.json`**: o contrato. JSON Schema com `additionalProperties: false` em todo
  nível: um campo novo só sai se alguém o declarar, o que também impede que um dado que não
  devia ser público (um e-mail, um repositório privado) escape por acidente.

`cm/exportar.py` transforma o mapping em um único `COPY (SELECT ...) TO ... (FORMAT json)`. O
Python só monta o comando; quem serializa é o DuckDB.

## Consequências
- Trocar o formato é editar `mapping.yml` e `schema.json`. Nenhuma mart muda, nenhum teste de
  dados quebra.
- Lista sem `order_by` é recusada na geração. Sem ordem declarada, o JSON mudaria de uma
  execução para outra sem que os dados mudassem.
- O mapping aceita expressão SQL nos valores (ex.: `split_part(repo, '/', 2)`). As chaves são
  validadas como identificadores; os valores, não, porque o arquivo é código do repositório, não
  entrada de usuário.
- Os nomes atuais são uma proposta. Antes de apontar o Commitfolio para o JSON, confira-os com o
  exemplo do template (README, "Apontar o Commitfolio").
