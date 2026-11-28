PY := .venv/bin/python

.PHONY: install migrate seed seed-demo run test frontend-install frontend-run dev

install:
	python3 -m venv .venv
	$(PY) -m pip install -U pip
	$(PY) -m pip install -r requirements-dev.txt
	cd frontend && npm install

migrate:
	$(PY) -m alembic upgrade head

seed:
	$(PY) -m app.seed

seed-demo:
	$(PY) -m app.seed --demo

run:
	$(PY) -m uvicorn app.main:app --reload

frontend-install:
	cd frontend && npm install

frontend-run:
	cd frontend && npm run dev

dev:
	trap 'kill 0' EXIT; $(PY) -m uvicorn app.main:app --reload & (cd frontend && npm run dev) & wait

test:
	$(PY) -m pytest
