SHELL := /bin/bash
PYTHON ?= python3

.PHONY: help install test train build eval serve verify clean

help:
	@echo "Govah handoff targets:"
	@echo "  make install  - create .venv and install dependencies"
	@echo "  make test     - run pytest"
	@echo "  make train    - train review IE + skill CRF models"
	@echo "  make build    - rebuild precomputed artifacts"
	@echo "  make eval     - evaluate on held-out gold data"
	@echo "  make serve    - run FastAPI server on 127.0.0.1:8000"
	@echo "  make verify   - test + build + eval"
	@echo ""
	@echo "PYTHON defaults to python3. If using the project venv:"
	@echo "  source .venv/bin/activate && make verify"

install:
	bash scripts/setup.sh

test:
	cd govah && $(PYTHON) -m pytest -q

train:
	cd govah && $(PYTHON) -m govah.cli.main train

build:
	cd govah && $(PYTHON) -m govah.cli.main build

eval:
	cd govah && $(PYTHON) eval/run_eval.py

serve:
	cd govah && $(PYTHON) -m govah.cli.main serve

verify: test build eval

clean:
	find govah -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf govah/.pytest_cache
