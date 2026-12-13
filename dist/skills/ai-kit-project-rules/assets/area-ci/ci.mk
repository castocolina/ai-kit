.PHONY: validate test arch-test check-ci
validate:
	python3 scripts/check-ci.py

test: arch-test

arch-test:
	python3 scripts/check-arch.py

check-ci:
	python3 scripts/check-ci.py
