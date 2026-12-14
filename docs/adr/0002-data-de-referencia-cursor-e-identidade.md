# 0002: data de referência explícita, cursor com sobreposição e identidade por login

- Status: aceito
- Data: 2026-12-14

## Contexto
Três requisitos puxam em direções diferentes:
1. **Idempotência.** Rodar duas vezes no mesmo dia tem de gerar o mesmo JSON, byte a byte.
2. **Custo.** A execução diária completa tem de caber em 2 minutos para até 100 repositórios,
   e sem token o limite é de 60 requisições por hora.
3. **Corretude.** Nenhum commit pode sumir nem contar duas vezes.

## Decisão
**Data de referência (`as_of`) em vez de `current_date`.** Toda janela é calculada a partir de
uma variável DuckDB (`getvariable('as_of')`), que o runner define como "hoje no fuso
configurado". Com o mesmo bruto e o mesmo `as_of`, o resultado é o mesmo. Isso vale também nos
testes, que fixam `as_of` numa segunda-feira e conhecem cada número esperado. O JSON não leva
horário de geração.

**Dia local do autor.** O dia de um commit é `timezone(tz, authored_at)::date`, com
`tz = America/Sao_Paulo`. Em UTC, um commit às 22h30 de São Paulo cairia no dia seguinte e
quebraria uma sequência que existiu.

**Ingestão incremental em três níveis:**
- repositório sem `pushed_at` novo: zero requisições de commits;
- commits: `since = cursor − 7 dias`. O `since` da API filtra pela data do committer, e um
  rebase ou push atrasado traz commit "do passado". A sobreposição pega esses casos;
- releases, tags e linguagens: requisição condicional (`If-None-Match`). Um 304 não consome o
  rate limit, e nada é gravado.

**Deduplicação no SQL, não na ingestão.** O bruto é imutável (um Parquet novo por execução) e
pode repetir commits de propósito. `stg_commits` mantém um por sha, atribuído ao repositório
de menor nome quando o sha aparece em mais de um. A asserção `tests/sql/sha_unico.sql`
garante isso.

**Identidade pelo login, aplicada no staging.** A ingestão traz todos os commits do branch
padrão e o staging filtra `author_login = login`. O filtro `author=` da API devolveu lista
vazia para o login, enquanto o filtro por e-mail funcionava. Além disso, filtrar no bruto
obrigaria a ingerir tudo de novo se a regra de identidade mudar.

## Consequências
- O cursor só avança depois de o Parquet estar gravado. Se a execução cair no meio, a próxima
  repete o trabalho, e repetir é seguro.
- Commits em branches que não são o padrão não contam. O gráfico de contribuições do GitHub
  usa o mesmo critério.
- Com 100 repositórios e um dia comum (poucos com push novo), a execução custa cerca de 100
  requisições de listagem e condicionais, quase todas 304, mais as de commits dos repositórios
  que mudaram.
