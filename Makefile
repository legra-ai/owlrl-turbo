PYTHON ?= 3.13

# Differential targets compare with the real owlrl and rdflib: turn the turbo import
# aliases off (ADR 0014). Alias tests turn them on explicitly.
export RDFLIB_TURBO_ALIAS := 0
export OWLRL_TURBO_ALIAS := 0
export PYSHACL_TURBO_ALIAS := 0

.PHONY: dev check test build

dev:
	uv sync --locked --extra test --python $(PYTHON)

check: test
	uv run --locked --extra test ruff check src tests scripts
	uv run --locked --extra test ruff format --check src tests scripts
	uv run --locked --extra test mypy

test:
	uv run --locked --extra test pytest tests -q --cov=owlrl_turbo --cov=owlrl_turbo_alias --cov-branch --cov-fail-under=100

build:
	uv build

.PHONY: benchmark-companions
.PHONY: test-rust-coverage
test-rust-coverage:
	$(MAKE) -C ../rdflib-turbo test-rust-coverage

benchmark-companions:
	$(MAKE) -C ../pyshacl-turbo benchmark-companions

.PHONY: goldens divergence-readme
goldens:
	uv run --project tools/owlrl-goldens --locked python scripts/regenerate_owlrl_goldens.py

divergence-readme:
	uv run --locked --extra test python tests/owlrl_reference.py
