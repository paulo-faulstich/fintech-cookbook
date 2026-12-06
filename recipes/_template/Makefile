# Each recipe runs from its own folder: `make demo`, `make test`.
ROOT := $(abspath ../..)
PY := PYTHONPATH=$(ROOT)/lib:. python3

.PHONY: demo test
demo:
	$(PY) recipe.py

test:
	$(PY) -m unittest discover -s tests -v
