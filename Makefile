SHELL := /bin/bash
PY ?= python

.PHONY: help ingest build check export validate test lint

help:    ## lista os alvos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

ingest:  ## ingestão incremental do GitHub para data/raw (Parquet)
	$(PY) -m ingest

build:   ## staging + marts no DuckDB (AS_OF=AAAA-MM-DD para fixar a data)
	$(PY) -m cm.runner $(if $(AS_OF),--as-of $(AS_OF))

check:   ## asserções de tests/sql no warehouse real (portão do export)
	$(PY) -m cm.checar

export:  ## gera site/commitfolio.json a partir das marts e do export/mapping.yml
	$(PY) -m cm.exportar

validate: ## valida site/commitfolio.json contra export/schema.json
	$(PY) -m cm.validar

test:    ## testes (sem rede)
	$(PY) -m pytest -q tests

lint:    ## ruff
	ruff check .
