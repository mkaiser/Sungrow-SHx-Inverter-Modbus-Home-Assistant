#!/usr/bin/env bash
# The working method's pre-commit checks: renders backlog/SUMMARY.md from the staged tasks and
# checks what the commit carries. Upstream-owned; new checks arrive with copier update.
#   bash .agents/tools/precommit.sh   from .githooks/pre-commit, or from a project's own hook
# No options. Runs in its own copy's root (.agents/tools/../..), then the precommit.sh of each nested
# copy (`nested_copies` in backlog/config.yml). Exit 1 when a check fails.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
python3 backlog/tools/summary.py --staged
python3 backlog/tools/check.py --staged
python3 .wiki/tools/check.py --staged
python3 .agents/tools/mcp.py --check
# nested copies of the method (backlog/config.yml nested_copies): their own checks
python3 backlog/tools/backlog_files.py nested | while IFS= read -r d; do
    [[ -n $d ]] || continue
    bash "$d/.agents/tools/precommit.sh" || exit 1
done
