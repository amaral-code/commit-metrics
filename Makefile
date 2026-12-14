SHELL := /bin/bash
PY ?= python

.PHONY: help refresh serve ingest build check export validate guard test lint

help:    ## lista os alvos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

refresh: ingest build check export validate guard ## pipeline completo, o mesmo do workflow diário

serve:   ## serve site/ em localhost:8000 com CORS, para testar o Commitfolio local
	$(PY) -m cm.servir

ingest:  ## ingestão incremental do GitHub para data/raw (Parquet)
	$(PY) -m ingest

build:   ## staging + marts no DuckDB (AS_OF=AAAA-MM-DD para fixar a data)
	$(PY) -m cm.runner $(if $(AS_OF),--as-of $(AS_OF))

check:   ## asserções de tests/sql no warehouse real (portão do export)
	$(PY) -m cm.checar

export:  ## gera site/commitfolio.json a partir das marts e do export/mapping.yml
	$(PY) -m cm.exportar
	cp export/index.html export/schema.json site/
	touch site/.nojekyll

validate: ## valida site/commitfolio.json contra export/schema.json
	$(PY) -m cm.validar

guard:   ## recusa JSON em que dias já publicados perderam commits (CM_FORCAR=1 ignora)
	$(PY) -m cm.guarda

test:    ## testes (sem rede)
	$(PY) -m pytest -q tests

lint:    ## ruff
	ruff check .
