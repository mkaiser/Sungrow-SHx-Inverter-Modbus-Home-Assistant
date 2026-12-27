# Shortcuts for the scripts in scripts/. The scripts remain the source of
# truth -- everything here shells out to them, nothing reimplements them.
#
#   make            the help screen
#   make check      everything CI gates on, before you push
#   make dev        Home Assistant on :8123
#   make dev-real   another on :8125, for real hardware
#   make sim        the simulator on :5020
#   make forget     forget the stored inverter, so setup re-detects it
#
# Pass extra flags through ARGS, e.g. `make test ARGS="-k migration"`.

PY      ?= python3
ARGS    ?=
HOST    ?=
VERSION ?=
FILE    ?=

# The generators CI checks, under scripts/. `descriptions.py` with no target
# runs all nine of its own, `strings`, `german` and `shipped` last. Adding a generator means adding it
# here and in .github/workflows/validate.yml -- the two lists must agree.
GENERATORS := generate/descriptions.py generate/generate_compatibility.py \
              generate/generate_firmware_support.py \
              generate/generate_devices_wanted.py \
              generate/generate_contributors.py \
              generate/generate_seen_firmware.py \
              generate/generate_simulator_registers.py

GEN_CHECKS := $(GENERATORS:%=gen-check/%) names-check

# `quick`'s checks, one job a CPU: every check runs even after one fails (-k),
# and each prints its output in one piece. They only read, so they may.
SIDE_BY_SIDE = $(MAKE) --no-print-directory -k -j$(shell nproc) --output-sync=target

.DEFAULT_GOAL := help

##@ Develop

dev: ## Boot Home Assistant on :8123 against config/ (ARGS=--forget to drop the config entry)
	scripts/dev/develop.sh $(ARGS)
.PHONY: dev

develop: dev
.PHONY: develop

dev-real: ## Boot another HA on :8125 against config-real/, for real hardware
	SUNGROW_DEV_CONFIG=config-real SUNGROW_DEV_PORT=8125 scripts/dev/develop.sh $(ARGS)
.PHONY: dev-real

sim: ## Regenerate the register seed and serve it on :5020
	scripts/dev/simulate.sh $(ARGS)
.PHONY: sim

simulate: sim
.PHONY: simulate

hacs: ## Boot a second HA on :8124 that installs this integration through HACS
	scripts/dev/hacs_testbed.sh $(ARGS)
.PHONY: hacs

hassfest: ## Run hassfest on the integration (2026.11 venv, the reference clone from make refs)
	scripts/dev/hassfest.sh
.PHONY: hassfest

marketplace: ## Boot HA 2026.11 on :8126 that installs this integration through its Marketplace
	scripts/dev/hacs_testbed.sh --marketplace $(ARGS)
.PHONY: marketplace

forget: ## Forget the stored inverter, so the next boot re-detects it
	scripts/dev/develop.sh --forget
.PHONY: forget

dev-bg: ## Same as `dev`, in the background, logging to /tmp/ha.log
	nohup scripts/dev/develop.sh $(ARGS) > /tmp/ha.log 2>&1 &
	@echo "Home Assistant starting on :8123 -- tail -f /tmp/ha.log"
.PHONY: dev-bg

sim-bg: ## Same as `sim`, in the background, logging to /tmp/sim.log
	nohup scripts/dev/simulate.sh $(ARGS) > /tmp/sim.log 2>&1 &
	@echo "Simulator starting on :5020 -- tail -f /tmp/sim.log"
.PHONY: sim-bg

sim-ihm-bg: ## A hand-written iHomeManager (unit 247) on :5021, in the background
	nohup $(PY) scripts/dev/simulator.py --port 5021 --unit-id 247 \
		--seed scripts/dev/simulator_ihomemanager.json > /tmp/sim-ihm.log 2>&1 &
	@echo "iHomeManager simulator starting on :5021 -- tail -f /tmp/sim-ihm.log"
.PHONY: sim-ihm-bg

sim-logger-bg: ## A hand-written Logger1000 (unit 247) on :5022, in the background
	nohup $(PY) scripts/dev/simulator.py --port 5022 --unit-id 247 \
		--seed scripts/dev/simulator_logger.json > /tmp/sim-logger.log 2>&1 &
	@echo "Logger simulator starting on :5022 -- tail -f /tmp/sim-logger.log"
.PHONY: sim-logger-bg

sim-sg-bg: ## An SG5.0RS (unit 1) from a real diagnosis on :5023, in the background
	nohup $(PY) scripts/dev/simulator.py --port 5023 --unit-id 1 \
		--seed scripts/dev/simulator_sg.json > /tmp/sim-sg.log 2>&1 &
	@echo "SG simulator starting on :5023 -- tail -f /tmp/sim-sg.log"
.PHONY: sim-sg-bg

# The [b] is not a typo: it stops the pattern matching this recipe's own
# shell, whose command line contains the pattern itself.
stop: ## Stop a backgrounded Home Assistant and simulator
	-pkill -f '[b]in/hass'
	-pkill -f '[s]cripts/dev/simulator.py'
.PHONY: stop

setup: ## Install Home Assistant, the library (editable) and the tooling
	scripts/dev/setup.sh
.PHONY: setup

refs: ## Clone HA core and the Modbus libraries into .reference/
	scripts/dev/fetch_references.sh
.PHONY: refs

##@ Check

check: quick backlog-check test ## Everything CI gates on, fast
.PHONY: check

ci: check build ## check, plus the package -- the full CI job
.PHONY: ci

quick: ## `check` without the test suite, side by side, in seconds; the pre-commit hook
	@$(SIDE_BY_SIDE) version-check line-endings $(GEN_CHECKS) lint-check lint-format typecheck
.PHONY: quick

backlog-check: ## Validate backlog/ (tasks, references, SUMMARY.md, skill stubs, MCP files)
	@# The method's checks over the worktree (renders SUMMARY.md, then check.py).
	@# Without the Backlog.md CLI (CI) it checks the index, which a fresh checkout
	@# makes HEAD, as committed: all but `backlog doctor` and the render.
	@if command -v backlog >/dev/null; then bash .agents/tools/precommit.sh --all; \
	else $(PY) backlog/tools/check.py --staged; fi
.PHONY: backlog-check

line-endings: ## Fail on files checked out with CRLF where the repository has LF
	@$(PY) scripts/dev/check_line_endings.py
.PHONY: line-endings

hooks: ## Run `make quick` before every commit, through a git pre-commit hook
	git config core.hooksPath .githooks
.PHONY: hooks

test: ## Run the test suite, in parallel; with ARGS, those tests in one process
	$(PY) scripts/dev/run_tests.py -q $(if $(ARGS),$(ARGS),-n logical --dist worksteal)
.PHONY: test

lint: lint-check lint-format ## ruff check and ruff format --check
.PHONY: lint

lint-check:
	ruff check .
.PHONY: lint-check

lint-format:
	ruff format --check .
.PHONY: lint-format

fmt: ## Reformat and autofix in place
	ruff format .
	ruff check --fix .
.PHONY: fmt

typecheck: ## mypy --strict over the library and the integration. Part of `check` and of CI
	mypy
.PHONY: typecheck

gen: ## Rewrite every generated file
	@for g in $(GENERATORS); do \
	    echo "  $$g"; \
	    $(PY) scripts/$$g || exit 1; \
	done
	@# The three documents `gen-check` compares (`review_names.py`).
	@$(PY) scripts/helpers/review_names.py --markdown > doc/entity_names.md
	@$(PY) scripts/helpers/review_names.py --texts > doc/text_translation_review.md
	@$(PY) scripts/helpers/review_names.py --ids > doc/entity_ids.md
.PHONY: gen

gen-check: ## Verify every generated file is current
	@$(SIDE_BY_SIDE) $(GEN_CHECKS)
.PHONY: gen-check

$(GENERATORS:%=gen-check/%): gen-check/%:
	@$(PY) scripts/$* --check
.PHONY: $(GENERATORS:%=gen-check/%)

# Not a generator, so it is not in GENERATORS -- but it writes a
# committed document, and only this compares that document to the code.
names-check:
	@$(PY) scripts/helpers/review_names.py --check
.PHONY: names-check

version-check: ## Verify pyproject.toml and manifest.json agree
	$(PY) scripts/release/sync_version.py --check
.PHONY: version-check

##@ Scan

scan: ## Diagnose an installation and write a document; asks before the capability test (HOST=a.b.c.d optional)
	$(PY) device-diagnosis/scripts/python/sungrow_diagnosis.py $(HOST) $(ARGS)
.PHONY: scan

probe: ## Probe for devices, e.g. make probe ARGS="sweep 192.168.178.0/24"
	$(PY) device-diagnosis/scripts/python/probe.py $(ARGS)
.PHONY: probe

blocks: ## The block read test -- which read inside a component fails, and why
	$(PY) device-diagnosis/scripts/python/blocks.py $(ARGS)
.PHONY: blocks

scan-sim: ## Run the whole diagnosis against the simulator -- needs `make sim-bg`
	$(PY) device-diagnosis/scripts/python/sungrow_diagnosis.py 127.0.0.1 --port 5020 --simulated $(ARGS)
.PHONY: scan-sim

scan-sim-ihm: ## The diagnosis against the iHomeManager simulator -- needs `make sim-ihm-bg`
	$(PY) device-diagnosis/scripts/python/sungrow_diagnosis.py 127.0.0.1 --port 5021 \
		--address hidden --reporter simulator --comment '' --timeout 2 $(ARGS)
.PHONY: scan-sim-ihm

scan-sim-logger: ## The diagnosis against the Logger simulator -- needs `make sim-logger-bg`
	$(PY) device-diagnosis/scripts/python/sungrow_diagnosis.py 127.0.0.1 --port 5022 \
		--address hidden --reporter simulator --comment '' --timeout 2 $(ARGS)
.PHONY: scan-sim-logger

scan-sim-sg: ## The diagnosis against the SG simulator -- needs `make sim-sg-bg`
	$(PY) device-diagnosis/scripts/python/sungrow_diagnosis.py 127.0.0.1 --port 5023 \
		--address hidden --reporter simulator --comment '' --timeout 2 $(ARGS)
.PHONY: scan-sim-sg

# The launcher a contributor runs, on a library that is not released yet.
# uv builds the environment from the script's header, as for anybody, and
# SUNGROW_MODBUS_LIBRARY lays this tree's library -- or a wheel of it -- over
# the pinned one. `scan` above skips both the launcher and the header.
scan-local: ## The launcher, as a contributor runs it, on this tree's library (HOST=a.b.c.d)
	SUNGROW_MODBUS_LIBRARY=$(CURDIR) device-diagnosis/scripts/diagnosis.sh $(HOST) $(ARGS)
.PHONY: scan-local

scan-wheel: wheel ## The same on a freshly built wheel -- what a release would publish
	SUNGROW_MODBUS_LIBRARY=$(LIBRARY_WHEEL) device-diagnosis/scripts/diagnosis.sh $(HOST) $(ARGS)
.PHONY: scan-wheel

##@ Capability test (writes to the inverter)

controltest-dry: ## Show what the capability test would write, and write nothing (HOST=a.b.c.d)
	$(PY) device-diagnosis/scripts/python/sungrow_capability_test.py $(HOST) --dry-run $(ARGS)
.PHONY: controltest-dry

controltest: ## Write each control, read it back, and put it back (HOST=a.b.c.d)
	$(PY) device-diagnosis/scripts/python/sungrow_capability_test.py $(HOST) $(ARGS)
.PHONY: controltest

controltest-sim: ## Run it against the simulator -- needs `make sim-bg`
	$(PY) device-diagnosis/scripts/python/sungrow_capability_test.py 127.0.0.1 --port 5020 --simulated --no-restart
.PHONY: controltest-sim

controltest-local: ## The launcher on this tree's library; add ARGS=--dry-run first (HOST=a.b.c.d)
	SUNGROW_MODBUS_LIBRARY=$(CURDIR) device-diagnosis/scripts/diagnosis.sh tests $(HOST) $(ARGS)
.PHONY: controltest-local

controltest-restore: ## Put a saved snapshot back (HOST=a.b.c.d FILE=device-diagnosis/<stamp>-snapshot.json)
	$(PY) device-diagnosis/scripts/python/sungrow_capability_test.py $(HOST) --restore $(FILE)
.PHONY: controltest-restore

##@ Release

# The wheel and sdist this version builds into dist/. Named by the version, so
# a file left behind by an older version is never picked up instead.
LIBRARY_VERSION = $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
LIBRARY_WHEEL = $(CURDIR)/dist/sungrow_modbus-$(LIBRARY_VERSION)-py3-none-any.whl
LIBRARY_SDIST = $(CURDIR)/dist/sungrow_modbus-$(LIBRARY_VERSION).tar.gz

wheel: ## Build only the library's wheel into dist/, for SUNGROW_MODBUS_LIBRARY
	rm -f $(LIBRARY_WHEEL)
	$(PY) -m build --wheel
	@echo "SUNGROW_MODBUS_LIBRARY=$(LIBRARY_WHEEL)"
.PHONY: wheel

# Named, not globbed: `python -m build` leaves older versions' files in dist/.
build: ## Build the sdist and wheel, and check them
	$(PY) scripts/release/fetch_cards.py
	$(PY) -m build
	twine check --strict $(LIBRARY_WHEEL) $(LIBRARY_SDIST)
	$(PY) scripts/release/check_pinned_library.py --wheel $(LIBRARY_WHEEL)
	$(PY) scripts/release/fetch_cards.py --check $(LIBRARY_WHEEL) $(LIBRARY_SDIST)
.PHONY: build

pin-check: ## Does the *published* library the manifest pins serve this integration?
	$(PY) scripts/release/check_pinned_library.py
.PHONY: pin-check

version: ## Set the version everywhere (VERSION=X.Y.Z)
	@test -n "$(VERSION)" || { echo "usage: make version VERSION=X.Y.Z"; exit 2; }
	@# --set also re-installs the editable library: Home Assistant compares the
	@# manifest pin against what is *installed*, not against pyproject.toml.
	$(PY) scripts/release/sync_version.py --set $(VERSION)
.PHONY: version

##@ Other

help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage: make <target> [VAR=value]\n"} \
	     /^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5); next} \
	     /^[a-zA-Z0-9_-]+:.*##/ {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' \
	     $(MAKEFILE_LIST)
	@echo
.PHONY: help
