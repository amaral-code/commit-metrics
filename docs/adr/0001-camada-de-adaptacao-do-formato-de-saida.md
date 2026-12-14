# 0001: camada de adaptação entre as marts e o formato do JSON público

- Status: aceito
- Data: 2026-12-14

## Contexto
O JSON publicado é lido por um site (o meu), que mostra as métricas e de onde elas vão para o
currículo. Quem consome um JSON quer nomes estáveis e autoexplicativos (`commits52w`,
`deltaVsLastWeek`). As marts, por outro lado, são o modelo de dados: `mart_weekly_ohlc`,
`mart_heatmap_52w` e as demais têm nomes e tipos escolhidos para a análise e para os testes.

Se o SQL das marts produzisse direto os nomes do JSON, toda mudança de apresentação viraria
mudança de modelo, com reexecução de testes de dados que nada têm a ver com ela.

## Decisão
Três peças, cada uma com um só motivo para mudar:
- **marts** (`sql/marts/`): o modelo. Nomes em snake_case e testes de consistência
  (`tests/sql/`).
- **`export/mapping.yml`**: o formato. Diz, para cada chave do JSON, de qual mart e de qual
  coluna ela vem, a forma (objeto ou lista) e a ordenação. É o único arquivo que conhece os
  nomes públicos.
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
- O formato tem versão (`formatVersion`). Renomear ou remover campo muda a versão; adicionar
  campo não. A versão 2 padronizou o sufixo `52w` nas contagens da janela e trocou o nome do
  arquivo para `metrics.json`.
