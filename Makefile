GOINFRE := /goinfre/$(USER)
TEST := $(GOINFRE)/agent_smith/test

export	UV_PROJECT_ENVIRONMENT ?= $(GOINFRE)/Agent_Smith
export	UV_CACHE_DIR ?= $(GOINFRE)/uv_cache
export	UV_PYTHON_INSTALL_DIR ?= $(GOINFRE)/uv_python
export	UV_LINK_MODE = copy
export	Test := /$(GOINFRE)/agent_smith/test


install:
	uv sync


sandbox:
	uv run sandbox


lint:
	uv run flake8 src
	uv run mypy --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs src


clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .mypy_cache
	rm -rf .ruff_cache


.PHONY: install sandbox lint clean
