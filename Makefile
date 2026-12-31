.PHONY: test lint check

test:
	./tests/run

lint:
	./bin/wlint tests/fixtures

check: test
