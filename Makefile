.PHONY: test
test:
	PYTHONPATH=lib python3 -m unittest discover -s lib/tests -t lib -v
