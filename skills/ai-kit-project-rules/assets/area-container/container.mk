.PHONY: setup-docker check-container container-build container-up container-health container-logs container-stop container-clean
setup-docker: check-container

check-container:
	python3 scripts/check-container.py check

container-build container-up container-health container-logs container-stop container-clean:
	python3 scripts/check-container.py $(patsubst container-%,%,$@)
