SHELL := /bin/bash
PY ?= python

.PHONY: help ingest build check test lint

help:    ## lista os alvos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

ingest:  ## ingestão incremental do GitHub para data/raw (Parquet)
	$(PY) -m ingest

build:   ## staging + marts no DuckDB (AS_OF=AAAA-MM-DD para fixar a data)
	$(PY) -m cm.runner $(if $(AS_OF),--as-of $(AS_OF))

check:   ## asserções de tests/sql no warehouse real (portão do export)
	$(PY) -m cm.checar

test:    ## testes (sem rede)
	$(PY) -m pytest -q tests

lint:    ## ruff
	ruff check .
