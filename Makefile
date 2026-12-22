.PHONY: install build test report all

install:
	pip install -r requirements.txt

build:            ## download, load into DuckDB, run and test the dbt models
	python -m pipeline.extract
	python -m pipeline.load
	cd dbt && dbt build --profiles-dir .

test:             ## unit tests and the pandas cross-check
	ruff check .
	python -m pytest -q

report:           ## charts and docs/findings.json
	python -m pipeline.report

all: build test report
