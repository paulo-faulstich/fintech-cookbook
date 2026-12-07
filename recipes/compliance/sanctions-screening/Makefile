# Run from this folder. `make demo` needs no network; `make update-lists` downloads the real lists.
ROOT := $(shell git rev-parse --show-toplevel)
PY := PYTHONPATH=$(ROOT)/lib:. python3

.PHONY: demo test update-lists screen eval
demo:
	$(PY) recipe.py

test:
	$(PY) -m unittest discover -s tests -v

update-lists:
	$(PY) monitor.py

screen:
	$(PY) screen.py $(FILE)

eval:
	$(PY) evals/evaluate.py
