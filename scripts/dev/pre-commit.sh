#!/usr/bin/env bash
# Git pre-commit hook: everything `make check` runs except the test suite,
# in about fifteen seconds, on what is staged where it can. The tests take ten minutes and run in CI.
# Installed by `make hooks`; skip once with `git commit --no-verify`.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
# The backlog and the wiki (copier-agent-workflow, AGENTS.md): render
# SUMMARY.md from the staged tasks into the commit, validate what is staged,
# and warn about wiki pages a staged change leaves behind.
python3 backlog/tools/summary.py --staged
python3 backlog/tools/check.py --staged
python3 .wiki/tools/check.py --staged
exec make --no-print-directory quick
