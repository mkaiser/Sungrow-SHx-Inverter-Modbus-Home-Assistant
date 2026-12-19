#!/usr/bin/env bash
# The working method's pre-push check: runs `precommit.sh --all` on the tip of each pushed ref,
# in a temporary worktree at that commit, so a commit that went around the pre-commit hook (an
# editor's commit button with --no-verify, a host without python3) does not leave the machine
# unchecked. Only the tip is checked: the state the remote gets. Upstream-owned.
#   .githooks/pre-push calls it with git's arguments; git feeds "<local ref> <local sha>
#   <remote ref> <remote sha>" lines on stdin.
# Without a working python3 (a Windows host) it skips with a warning, as precommit.sh does: push
# from the container, or let CI run the gate. Exit 1 when a check fails.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
unset GIT_DIR GIT_WORK_TREE   # git exports them to hooks in a linked worktree
if ! python3 -c '' >/dev/null 2>&1; then
    echo "prepush: no working python3 here - the method's checks are skipped for this push;" \
         "push from the container" >&2
    exit 0
fi
rc=0
seen=" "
while read -r lref lsha _rref _rsha; do
    [[ -n ${lsha:-} && ! $lsha =~ ^0+$ ]] || continue   # a deleted ref
    [[ $seen != *" $lsha "* ]] || continue               # the same commit under a second ref (a tag on the tip)
    seen+="$lsha "
    # A tip the remote already has (an old tag in `git push --tags`, a branch started from a pushed
    # commit) brings no new commit: nothing to check, and a failure there could be fixed by no new commit.
    if [[ -z $(git rev-list -n1 "$lsha" --not --remotes="${1:-}" 2>/dev/null || echo unknown) ]]; then
        echo "prepush: $lref (${lsha:0:7}) is on ${1:-the remote} already - nothing new to check"
        continue
    fi
    if ! git cat-file -e "$lsha:.agents/tools/precommit.sh" 2>/dev/null; then
        echo "prepush: $lref holds no .agents/tools/precommit.sh - nothing to check"
        continue
    fi
    t=$(mktemp -d)
    echo "prepush: checking $lref (${lsha:0:7}) in a temporary worktree - $(date +%T)"
    git worktree add -q --detach "$t" "$lsha" </dev/null
    # Submodules at the pushed pointers: a layer vendored as a submodule (skill_dirs, guard modules)
    # is part of what the checks read; an empty folder fails its skill stubs as stale.
    if ! git -C "$t" submodule update --init --quiet </dev/null; then
        echo "prepush: $lref (${lsha:0:7}): its submodules could not be checked out (pointer not pushed?)" >&2
        rc=1
    elif ! (cd "$t" && bash .agents/tools/precommit.sh --all) </dev/null; then
        echo "prepush: $lref (${lsha:0:7}) fails the method's checks - fix it in a new commit;" \
             "never push around the hook" >&2
        rc=1
    fi
    git worktree remove --force "$t" </dev/null
done
exit $rc
