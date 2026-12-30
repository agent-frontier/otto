.DEFAULT_GOAL := help

UV ?= uv
CARGO ?= cargo
PYTHON ?= 3.12
SHARDS ?= 3
PYTEST_ARGS ?=
GO ?= go
JANUS ?= v0.16.3
WGM ?= v0.5.1
OTTO_HOME ?= $(HOME)/.otto
RUN = $(UV) run --no-sync --python $(PYTHON)
# Small selections may leave an empty shard, which pytest correctly treats as an error.
TEST_SHARDS = $(if $(strip $(PYTEST_ARGS)),1,$(SHARDS))
SHARD = $(RUN) python .github/scripts/ci.py parallel --shards $(TEST_SHARDS) -- $(RUN) pytest -q

.PHONY: help setup install update janus wgm build run lint runtime-check test browser check brand
.PHONY: desktop-deps desktop-check desktop
.PHONY: site site-check serve
.PHONY: web copilot-web native-setup native-check

help: ## Show build and verification commands
	@awk -F ':.*## ' '/^[a-z][a-z-]*:.*## / {printf "  make %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Sync the locked Python development environment
	$(UV) sync --locked --inexact --extra dev --python $(PYTHON)

install: ## Install otto for your user with Copilot support on Python 3.11+
	$(UV) tool install --python $(PYTHON) --reinstall-package agent-frontier-otto '.[copilot]'

update: ## Fast-forward the current branch and reinstall Otto
	git pull --ff-only
	$(MAKE) install

janus: ## Install janus-datalog's datalog command and the skill that queries past sessions
	GOBIN="$(HOME)/.local/bin" $(GO) install github.com/wbrown/janus-datalog/cmd/datalog@$(JANUS)
	mkdir -p "$(OTTO_HOME)/skills/janus-datalog"
	cp skills/janus-datalog/SKILL.md "$(OTTO_HOME)/skills/janus-datalog/SKILL.md"

wgm: ## Install the wgm skill and its companions (WGM=main for the newest)
	@set -e; script=$$(mktemp); trap 'rm -f "$$script"' EXIT; \
	  curl -fsSL -o "$$script" "https://raw.githubusercontent.com/agent-frontier/wgm/$(WGM)/scripts/install.sh"; \
	  bash -s -- --ref "$(WGM)" --dir "$(OTTO_HOME)/skills" < "$$script"

build: setup ## Build a source archive and wheel in dist/
	$(UV) build --python $(PYTHON)

run: setup ## Start Otto from this checkout
	$(RUN) otto $(ARGS)

web: setup ## Start the local browser workbench and print its private URL
	$(RUN) otto web --no-open

copilot-web: ## Start the workbench with the optional Python Copilot adapter
	$(UV) run --locked --python $(PYTHON) --extra copilot otto web --no-open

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

site: ## Build the public homepage and wiki with mdBook 0.5.4
	$(UV) run --no-project --python $(PYTHON) python scripts/pages.py build

site-check: setup site ## Validate the actual site and wiki in a local browser
	OTTO_SITE_DIR="$(CURDIR)/build/pages/otto" $(RUN) pytest -q --require-browser \
	  tests/test_otto_pages.py tests/test_otto_wiki.py tests/test_otto_docs.py

serve: site ## Preview at http://127.0.0.1:8080/otto/
	$(UV) run --no-project --python $(PYTHON) python -m http.server 8080 --bind 127.0.0.1 --directory build/pages

native-setup: ## Fetch and verify the pinned Copilot runtime on x86-64 Linux or WSL2
	$(CARGO) xtask prepare sdk

native-check: native-setup ## Start, ping and stop the real Rust SDK without a login or model call
	$(CARGO) fmt --all -- --check
	$(CARGO) clippy --locked --workspace --all-targets -- -D warnings
	$(CARGO) test --locked -p otto-sdk --test native_boot

desktop/node_modules/.package-lock.json: desktop/package.json desktop/package-lock.json
	cd desktop && npm ci

desktop-deps: desktop/node_modules/.package-lock.json ## Restore locked desktop dependencies

desktop-check: desktop-deps ## Audit and test packaging and updates
	cd desktop && python3 ../.github/scripts/npm_audit.py
	cd desktop && npm run test:build-deps
	cd desktop && npm run test:updates

desktop: setup desktop-check ## Build local Electron installers without publishing
	cd desktop && npm run dist
