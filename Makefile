PYTHON ?= python3
ROOT := $(abspath .)
HELPER := $(ROOT)/scripts/resume_batch_helpers.py
CONFIG := $(ROOT)/config/resume_batch_config.json

.PHONY: help doctor validate test ci

help:
	@echo "Available targets:"
	@echo "  make doctor    - run local workspace readiness checks"
	@echo "  make validate  - validate pinned config and local source files"
	@echo "  make test      - run unit tests"
	@echo "  make ci        - run the local CI-equivalent checks"

doctor:
	$(PYTHON) "$(HELPER)" doctor --config "$(CONFIG)"

validate:
	$(PYTHON) "$(HELPER)" validate-config --path "$(CONFIG)"

test:
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py' -v

ci: validate test
