.DEFAULT_GOAL := help

UV ?= uv
PYTHON ?= 3.12
SHARDS ?= 3
PYTEST_ARGS ?=
RUN = $(UV) run --no-sync --python $(PYTHON)
# Small selections may leave an empty shard, which pytest correctly treats as an error.
TEST_SHARDS = $(if $(strip $(PYTEST_ARGS)),1,$(SHARDS))
SHARD = $(RUN) python .github/scripts/ci.py parallel --shards $(TEST_SHARDS) -- $(RUN) pytest -q

.PHONY: help setup build run lint runtime-check test browser check brand desktop-deps desktop-check desktop

help: ## Show build and verification commands
	@awk -F ':.*## ' '/^[a-z][a-z-]*:.*## / {printf "  make %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Sync the locked Python development environment
	$(UV) sync --locked --inexact --extra dev --python $(PYTHON)

build: setup ## Build a source archive and wheel in dist/
	$(UV) build --python $(PYTHON)

run: setup ## Start Otto from this checkout
	$(RUN) otto $(ARGS)

lint: setup ## Check Python and JavaScript sources
	$(RUN) pyflakes src tests .github/scripts
	@set -e; for file in desktop/*.js desktop/scripts/*.js src/otto/web/*.js; do node --check "$$file"; done

runtime-check: ## Confirm the runtime imports on stock Python 3.9
	$(UV) run --no-project --python 3.9 python -I -c \
	  "import sys; sys.path.insert(0, 'src/otto/runtime'); import agent, providers, auth, shellenv, wsclient, calltrace"

test: setup ## Run the sharded offline core suite
	$(SHARD) --suite=core $(PYTEST_ARGS)

browser: setup ## Run browser tests with real Chrome or Chromium
	$(SHARD) --suite=browser --require-browser $(PYTEST_ARGS)

check: lint runtime-check test ## Run the local core checks

brand: ## Regenerate the bus artwork from the master SVG
	$(UV) run --no-project --python $(PYTHON) python scripts/brand.py
	$(UV) run --no-project --python $(PYTHON) desktop/scripts/render-icons.py

desktop/node_modules/.package-lock.json: desktop/package.json desktop/package-lock.json
	cd desktop && npm ci

desktop-deps: desktop/node_modules/.package-lock.json ## Restore locked desktop dependencies

desktop-check: desktop-deps ## Audit and test packaging and updates
	cd desktop && python3 ../.github/scripts/npm_audit.py
	cd desktop && npm run test:build-deps
	cd desktop && npm run test:updates

desktop: setup desktop-check ## Build local Electron installers without publishing
	cd desktop && npm run dist
