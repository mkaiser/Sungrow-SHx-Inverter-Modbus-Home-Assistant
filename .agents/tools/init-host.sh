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
        [ -e "$home$d" ] && continue   # a folder, or a file a file mount names: never mkdir over it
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
# Cline's shared API provider (agent cline: the mount ~/.cline/devcontainer/shared): a placeholder providers.json when there is
# none, filled in by the user on the host (or written by Cline's UI); readable by the user only. baseUrl must stay
# a valid URL (Cline rejects the file otherwise). .agents/tools/cline.py reports it while the placeholders are in.
if grep -v '^[[:space:]]*//' .devcontainer/devcontainer.json | grep -q "$prefix/\.cline/devcontainer/shared,"; then
    f="$home/.cline/devcontainer/shared/providers.json"
    if [ ! -e "$f" ]; then
        now=$(date -u +%Y-%m-%dT%H:%M:%S.000Z)
        (umask 077; printf '%s\n' "{\"version\": 1, \"lastUsedProvider\": \"litellm\", \"providers\": {\"litellm\": {\"settings\": {\"provider\": \"litellm\", \"baseUrl\": \"https://llm.example.invalid\", \"apiKey\": \"PUT-API-KEY-HERE\", \"model\": \"PUT-MODEL-ID-HERE\"}, \"updatedAt\": \"$now\", \"tokenSource\": \"manual\"}}}" > "$f")
        echo "init-host: created $f - fill in baseUrl, apiKey and model (or set the provider in Cline once)"
    fi
fi
