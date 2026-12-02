#!/usr/bin/env bash
# The working method's pre-commit checks: renders backlog/SUMMARY.md from the staged tasks and
# checks what the commit carries. Upstream-owned; new checks arrive with copier update.
#   bash .agents/tools/precommit.sh   from .githooks/pre-commit, or from a project's own hook
# No options. Runs in its own copy's root (.agents/tools/../..), then the precommit.sh of each nested
# copy (`nested_copies` in backlog/config.yml). Exit 1 when a check fails.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# git exports GIT_DIR to hooks in a linked worktree; with it set, git takes the current folder for
# the toplevel, so a nested copy's `git show :path` read the root's files. GIT_INDEX_FILE stays.
unset GIT_DIR GIT_WORK_TREE
# core.hooksPath lives in the repo's git config, which a devcontainer shares with the host: a commit made
# on a Windows host (VS Code outside the container, TortoiseGit) runs this hook too, where python3 is
# often missing or only the Store alias. Skip with a warning there; the next commit from the container
# checks again (and renders backlog/SUMMARY.md).
if ! python3 -c '' >/dev/null 2>&1; then
    echo "precommit: no working python3 here - the method's checks are skipped for this commit;" \
         "commit from the container, or run: bash .agents/tools/precommit.sh" >&2
    exit 0
fi
python3 backlog/tools/summary.py --staged
python3 backlog/tools/check.py --staged
python3 .wiki/tools/check.py --staged
python3 .agents/tools/mcp.py --check
# nested copies of the method (backlog/config.yml nested_copies): their own checks
python3 backlog/tools/backlog_files.py nested | while IFS= read -r d; do
    [[ -n $d ]] || continue
    bash "$d/.agents/tools/precommit.sh" || exit 1
done
