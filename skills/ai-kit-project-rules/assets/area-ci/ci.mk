.PHONY: validate test test-ci arch-test check-ci
validate:
	python3 scripts/check-ci.py

test-ci: validate
	python3 .aikit/testing/check-tests --ci

test: arch-test

arch-test:
	python3 scripts/check-arch.py

check-ci:
	python3 scripts/check-ci.py
