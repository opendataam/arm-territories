# The checks need only Python 3.11+; build and compare (budget part) need duckdb.
# With uv nothing has to be installed: `uv run --with duckdb` provides it.
ifeq ($(OS),Windows_NT)
PY ?= python
else
PY ?= python3
endif
UV := $(shell command -v uv 2>/dev/null)
ifdef UV
RUN := uv run --no-project --with duckdb --with pytest python -X utf8
else
RUN := $(PY) -X utf8
endif
export PYTHONPATH := src

.PHONY: check compare build test all clean

check:            ## validate the CSV files
	$(RUN) -m arm_territories.check

compare:          ## differences with the source repositories checked out next to this one
	$(RUN) -m arm_territories.compare

build: check      ## dist/: DuckDB, Parquet and JSON
	$(RUN) -m arm_territories.build

test:
	$(RUN) -m pytest -q tests

all: check compare test build

clean:
	rm -rf dist dist.building
