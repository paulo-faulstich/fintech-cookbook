# Each recipe runs from its own folder: `make demo`, `make test`.
ROOT := $(shell git rev-parse --show-toplevel)
PY := PYTHONPATH=$(ROOT)/lib:. python3

.PHONY: demo test
demo:
	$(PY) recipe.py

test:
	$(PY) -m unittest discover -s tests -v
