#!/usr/bin/env bash
# Refuse a commit address that is not GitHub's noreply one, so a private address never
# reaches the public history (a work address once did, and its removal took a force-push).
#   --staged            pre-commit: the author and committer identities git is about to use
#   --push <remote>     pre-push: every commit the remote has not got yet and every annotated
#                       tag's tagger, from git's
#                       "<local ref> <local sha> <remote ref> <remote sha>" lines on stdin
# Commits already on the remote (contributors' merged work) are not checked: only what is new.
# Exit 1 on an address that is not allowed.
set -euo pipefail

allowed() {
    [[ $1 == *@users.noreply.github.com || $1 == noreply@github.com || $1 == actions@github.com ]]
}

fix="set it with: git config --global user.email <id>+<login>@users.noreply.github.com"

case "${1:-}" in
--staged)
    rc=0
    for who in AUTHOR COMMITTER; do
        email=$(git var "GIT_${who}_IDENT" | sed -E 's/^.*<([^>]*)>.*$/\1/')
        if ! allowed "$email"; then
            echo "check_commit_email: the ${who,,} address is <$email>, not GitHub's noreply one; $fix" >&2
            rc=1
        fi
    done
    exit $rc
    ;;
--push)
    remote=${2:-}
    rc=0
    while read -r _lref lsha _rref _rsha; do
        [[ -n ${lsha:-} && ! $lsha =~ ^0+$ ]] || continue   # a deleted ref
        while read -r sha ae ce; do
            for email in "$ae" $([[ $ce == "$ae" ]] || echo "$ce"); do
                if ! allowed "$email"; then
                    echo "check_commit_email: ${sha:0:7} carries <$email>, not GitHub's noreply" \
                         "address; rewrite it before pushing (git rebase -x 'git commit --amend" \
                         "--no-edit --reset-author'), and $fix" >&2
                    rc=1
                fi
            done
        done < <(git log --format='%H %ae %ce' "$lsha" --not --remotes="$remote")
        # An annotated tag's tagger address is published with the tag, and is in
        # no commit.
        if [[ $(git cat-file -t "$lsha") == tag ]]; then
            email=$(git cat-file tag "$lsha" | sed -nE '1,/^$/s/^tagger .*<([^>]*)>.*$/\1/p')
            if [[ -n $email ]] && ! allowed "$email"; then
                echo "check_commit_email: the tag ${_lref#refs/tags/} carries <$email> as its" \
                     "tagger, not GitHub's noreply address; tag again, and $fix" >&2
                rc=1
            fi
        fi
    done
    exit $rc
    ;;
*)
    echo "usage: $0 --staged | --push <remote> (lines on stdin)" >&2
    exit 2
    ;;
esac
