PY := .venv/bin/python

.PHONY: install migrate seed seed-demo run test

install:
	python3 -m venv .venv
	$(PY) -m pip install -U pip
	$(PY) -m pip install -r requirements-dev.txt

migrate:
	$(PY) -m alembic upgrade head

seed:
	$(PY) -m app.seed

seed-demo:
	$(PY) -m app.seed --demo

run:
	$(PY) -m uvicorn app.main:app --reload

test:
	$(PY) -m pytest
