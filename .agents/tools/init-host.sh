#!/bin/sh
# Runs on the Linux/macOS HOST before the container is created (devcontainer initializeCommand, working
# directory = project root): creates every bind-mount source below the user's home that
# .devcontainer/devcontainer.json names, because a missing source stops the container start.
# Windows: init-host.ps1 (why two scripts: see there).
set -eu
home="${HOME:-}${USERPROFILE:-}"   # same concatenation as the mounts
prefix='source=[$]{localEnv:HOME}[$]{localEnv:USERPROFILE}'
grep -v '^[[:space:]]*//' .devcontainer/devcontainer.json \
    | grep -o "$prefix/[^,\"]*" \
    | sed "s|^$prefix||" \
    | while IFS= read -r d; do
        [ -d "$home$d" ] && continue
        mkdir -p "$home$d"
        echo "init-host: created $home$d"
    done
# a ${localEnv:...} source in another form gets no folder here, and a missing one stops the start
grep -v '^[[:space:]]*//' .devcontainer/devcontainer.json \
    | grep -o 'source=[$]{localEnv:[^,"]*' \
    | grep -v "^$prefix/" \
    | while IFS= read -r s; do
        echo "init-host: WARNING: $s is not created (only source=\${localEnv:HOME}\${localEnv:USERPROFILE}/... is)" >&2
    done
