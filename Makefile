PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
PORT ?= 8856

.PHONY: help install install-api build serve test verify examples smoke
help:
	@echo "make install      Install the local Python toolkit"
	@echo "make install-api  Install optional model API support"
	@echo "make build        Build the project website, docs and demo"
	@echo "make serve        Serve dist/ at http://127.0.0.1:$(PORT)"
	@echo "make examples     Replay examples and export Alpaca data"
	@echo "make smoke        Exercise the search engine offline"
	@echo "make test         Run the automated tests"
	@echo "make verify       Verify archived evidence"
install:
	$(PYTHON) -m pip install -e .
install-api:
	$(PYTHON) -m pip install -e '.[api]'
build:
	$(PYTHON) scripts/build_site.py
serve:
	$(PYTHON) -m pedagogy_tool serve --port $(PORT)
test:
	$(PYTHON) -m unittest discover -s tests -v
verify:
	$(PYTHON) scripts/verify_evidence.py
examples:
	$(PYTHON) -m pedagogy_tool replay --output output/trajectories.json
	$(PYTHON) -m pedagogy_tool export --input output/trajectories.json --format alpaca --output output/train-alpaca.json
	$(PYTHON) -m pedagogy_tool summarize --input output/trajectories.json --output output/summary.json
smoke:
	$(PYTHON) -m pedagogy_tool smoke --output output/synthetic-smoke.json
