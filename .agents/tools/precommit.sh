#!/usr/bin/env bash
# The working method's pre-commit checks: renders backlog/SUMMARY.md from the staged tasks and
# checks what the commit carries. Upstream-owned; new checks arrive with copier update.
#   bash .agents/tools/precommit.sh         from .githooks/pre-commit, or from a project's own hook
#   bash .agents/tools/precommit.sh --all   the same checks over the worktree, for the project's
#                                           gate (make check): renders backlog/SUMMARY.md from the
#                                           worktree (stages nothing), then check.py, which also
#                                           runs mcp.py --check, devcontainer.py --check and each
#                                           nested copy's check.py
# Subversion (backlog/tools/vcs.py tells; no index, no hook): run it by hand before `svn commit`
# (AGENTS.workflow.md, Subversion). Without --all it first refuses a working copy that is behind the
# repository (`svn status -u`: run `svn update`), then checks the working copy as --all does, plus
# the wiki warnings for the local changes; --all only warns when behind or the server is unreachable.
# Runs in its own copy's root (.agents/tools/../..), then the precommit.sh of each nested
# copy (`nested_copies` in backlog/config.yml). Exit 1 when a check fails, 2 on a wrong argument.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
case "${1:-}" in
    "") all=false ;;
    --all) all=true ;;
    *) echo "usage: bash .agents/tools/precommit.sh [--all]" >&2; exit 2 ;;
esac
# git exports GIT_DIR to hooks in a linked worktree; with it set, git takes the current folder for
# the toplevel, so a nested copy's `git show :path` read the root's files. GIT_INDEX_FILE stays.
unset GIT_DIR GIT_WORK_TREE
# core.hooksPath lives in the repo's git config, which a devcontainer shares with the host: a commit made
# on a Windows host (VS Code outside the container, TortoiseGit) runs this hook too, where python3 is
# often missing or only the Store alias. Skip with a warning there; the next commit from the container
# checks again (and renders backlog/SUMMARY.md).
if ! python3 -c '' >/dev/null 2>&1; then
    if $all; then echo "precommit --all: no working python3 here" >&2; exit 1; fi
    echo "precommit: no working python3 here - the method's checks are skipped for this commit;" \
         "commit from the container, or run: bash .agents/tools/precommit.sh" >&2
    exit 0
fi
vcs=$(python3 backlog/tools/vcs.py kind)
if [[ $vcs == svn ]]; then
    if $all; then python3 backlog/tools/vcs.py uptodate --warn; else python3 backlog/tools/vcs.py uptodate; fi
fi
if $all || [[ $vcs == svn ]]; then
    # The worktree's SUMMARY.md is for reading; a git commit renders its own from the index
    # (svn: this render is the one committed, with the task files).
    python3 backlog/tools/summary.py >/dev/null
    python3 backlog/tools/backlog_files.py nested | while IFS= read -r d; do
        [[ -n $d ]] || continue
        python3 "$d/backlog/tools/summary.py" >/dev/null
    done
    python3 backlog/tools/check.py
    if ! $all; then   # svn, before a commit: the wiki warnings for the local changes
        python3 .wiki/tools/check.py --staged
        python3 backlog/tools/backlog_files.py nested | while IFS= read -r d; do
            [[ -n $d ]] || continue
            python3 "$d/.wiki/tools/check.py" --staged
        done
    fi
    exit
fi
# SUMMARY.md first: it writes the staged render into the index, which check.py then reads.
python3 backlog/tools/summary.py --staged
# The rest read only, so they run side by side: a hook's time is the slowest check, not the sum
# (each second of it is a window for another session's commit, commit.py header). Each output
# is held and printed in this order; every check runs even after one fails.
jobdir=$(mktemp -d "${TMPDIR:-/tmp}/precommit-method.XXXXXX")
trap 'rm -rf "$jobdir"' EXIT
checks=(
    # a commit from a stale temp index undoes others' commits (stale_index.py header)
    "python3 .agents/tools/stale_index.py"
    "python3 backlog/tools/check.py --staged"
    "python3 .wiki/tools/check.py --staged"
    "python3 .agents/tools/mcp.py --check"
    "python3 .agents/tools/devcontainer.py --check"
    "python3 .agents/tools/guard.py --check"
    "python3 .agents/tools/guard.py --selftest"
)
for i in "${!checks[@]}"; do
    { ${checks[$i]} >"$jobdir/$i.out" 2>&1 && echo 0 || echo 1; } >"$jobdir/$i.rc" &
done
wait
failed=0
for i in "${!checks[@]}"; do
    rc=$(cat "$jobdir/$i.rc")
    # the selftest's report only when it failed
    [[ ${checks[$i]} == *--selftest && $rc == 0 ]] || cat "$jobdir/$i.out" >&2
    if [[ $rc != 0 ]]; then echo "precommit: ${checks[$i]} FAILED" >&2; failed=1; fi
done
[[ $failed == 0 ]] || exit 1
# nested copies of the method (backlog/config.yml nested_copies): their own checks
python3 backlog/tools/backlog_files.py nested | while IFS= read -r d; do
    [[ -n $d ]] || continue
    bash "$d/.agents/tools/precommit.sh" || exit 1
done
