#!/usr/bin/env bash
# The agent toolchain of copier-agent-workflow: installs what is missing, wires the git hook,
# writes the skill entries and the agents' MCP files. Upstream-owned (never edited in a
# project): a change goes upstream and arrives with copier update.
#   bash .agents/tools/setup.sh   install what is missing or older than its newest release,
#                                 then wire the hook, write the skill entries and MCP files
# No options (an argument is ignored). Call it from the project's install script or
# devcontainer (postCreate and postStart); a second run only checks and rewrites. Linux/WSL.
# A failed update only warns (the installed copy stays); a tool still not installed at the end, or
# a failing stubs.py or mcp.py, makes the exit code 1, so the caller sees a missing toolchain.
# uv, gh, copier, llmwiki-mcp, claude go to ~/.local/bin (put it first on PATH: the run warns
# when the caller's PATH misses it or another copy shadows a tool); npm globals (Backlog.md,
# codex) to npm's prefix.
AGENTS="claude-code"   # copier answer `agents`
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || exit 1
CALLER_PATH="$PATH"
export PATH="$HOME/.local/bin:$PATH"

# Nothing is pinned: every tool is looked up on every run and moved to its newest release
# (offline: the installed one stays).
RERUN="rerun: bash .agents/tools/setup.sh"
MISSING=()   # tools not installed after this run: exit code 1

failed() {   # failed <name> <command> <why>: warns; a tool not installed at all goes into MISSING
    echo "[$1] WARNING: $3 - $RERUN" >&2
    command -v "$2" >/dev/null 2>&1 || MISSING+=("$1")
}

npm_global() {   # npm -g, with sudo where the global prefix belongs to root (devcontainers)
    local prefix; prefix=$(npm prefix -g 2>/dev/null)
    if [[ -w "$prefix/lib" || -w "$prefix" ]]; then npm install -g "$@"; else sudo npm install -g "$@"; fi
}

latest_github() {   # latest_github <owner/repo>: version of its latest release (no leading v)
    curl -fsSI --max-time 20 "https://github.com/$1/releases/latest" 2>/dev/null \
        | sed -n 's#^location:.*/tag/v\{0,1\}\([0-9][0-9.]*\).*#\1#Ip' | tr -d '\r'
}

current() {   # current <name> <installed> <newest>: true when nothing is to install (says why)
    if [[ -z "$3" ]]; then
        if [[ -n "$2" ]]; then echo "[$1] $2 (newest release unknown, offline?)"
        else echo "[$1] WARNING: newest release unknown and none installed (network?) - $RERUN" >&2; MISSING+=("$1"); fi
        return 0
    fi
    [[ "$2" == "$3" ]] && echo "[$1] $2 (newest)"
}

ensure_uv() {
    local have new
    have=$(uv --version 2>/dev/null | awk '{print $2}')
    new=$(latest_github astral-sh/uv)
    current uv "$have" "$new" && return
    curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null \
        && echo "[uv] Installed $new" || failed uv uv "install failed (network?)"
}

ensure_gh() {    # GitHub CLI: release tarball, bin/gh into ~/.local/bin
    local have new arch tmp
    have=$(gh --version 2>/dev/null | sed -n '1s/^gh version \([0-9.]*\).*/\1/p')
    new=$(latest_github cli/cli)
    current gh "$have" "$new" && return
    arch=$(dpkg --print-architecture 2>/dev/null || { case "$(uname -m)" in aarch64|arm64) echo arm64;; armv*) echo armv6;; *) echo amd64;; esac; })
    tmp=$(mktemp -d)
    if curl -fsSL "https://github.com/cli/cli/releases/download/v$new/gh_${new}_linux_${arch}.tar.gz" | tar -xz -C "$tmp" \
        && mkdir -p "$HOME/.local/bin" \
        && install -m 755 "$tmp/gh_${new}_linux_${arch}/bin/gh" "$HOME/.local/bin/gh"; then
        echo "[gh] Installed $new"
    else
        failed gh gh "install failed (network?)"
    fi
    rm -rf "$tmp"
}

ensure_copier() {
    local have new
    have=$(copier --version 2>/dev/null | sed -n 's/^copier //p')
    new=$(curl -fsSL --max-time 20 https://pypi.org/pypi/copier/json 2>/dev/null \
        | python3 -c 'import json, sys; print(json.load(sys.stdin)["info"]["version"])' 2>/dev/null)
    current copier "$have" "$new" && return
    command -v uv >/dev/null 2>&1 || { failed copier copier "uv not found"; return; }
    uv tool install --force "copier==$new" \
        && echo "[copier] Installed $new" || failed copier copier "install failed"
}

ensure_backlog_md() {
    command -v npm >/dev/null 2>&1 || { failed backlog backlog "Node.js/npm not found"; return; }
    local have new
    # the installed package's version, not `backlog --version`: a binary that does not run
    # here would otherwise be reinstalled on every run; `--version` only for a CLI installed
    # some other way (no global npm package), so that one is not reinstalled either
    have=$(node -p 'require(process.argv[1]).version' "$(npm root -g)/backlog.md/package.json" 2>/dev/null) \
        || have=$(backlog --version 2>/dev/null | tr -d '[:space:]')
    new=$(npm view backlog.md version 2>/dev/null)
    if ! current backlog "$have" "$new"; then
        npm_global "backlog.md@$new" \
            && echo "[backlog] Installed $new" || { failed backlog backlog "npm install failed"; return; }
    fi
    local err
    command -v backlog >/dev/null 2>&1 && ! err=$(backlog --version 2>&1 >/dev/null) \
        && echo "[backlog] WARNING: installed but does not run here (${err%%$'\n'*}); its npm package ships glibc binaries only (musl/Alpine: no build): check.py skips backlog doctor" >&2
    return 0
}

# llmwiki MCP server (`llmwiki-mcp`): not on npm, so cloned at its newest v* tag, built, and
# started through a wrapper in ~/.local/bin.
LLMWIKI_DIR="$HOME/.local/share/llmwiki"
ensure_llmwiki() {
    local url=https://github.com/microsoft/llmwiki have="" tag new="$LLMWIKI_DIR.new"
    [[ -x "$HOME/.local/bin/llmwiki-mcp" && -f "$LLMWIKI_DIR/packages/core/dist/mcp/bin.js" ]] \
        && have=$(git -C "$LLMWIKI_DIR" describe --tags 2>/dev/null)
    tag=$(git ls-remote --tags --refs "$url" 'v*' 2>/dev/null | sed 's#.*refs/tags/##' | sort -V | tail -1)
    current llmwiki "$have" "$tag" && return
    command -v npm >/dev/null 2>&1 || { failed llmwiki llmwiki-mcp "Node.js/npm not found"; return; }
    rm -rf "$new"
    # built beside the old one and swapped in only on success: an offline run keeps a working build
    if git clone -q --depth 1 --branch "$tag" "$url" "$new" \
        && (cd "$new" && npm ci --silent && npm run build --silent --workspace=packages/core); then
        rm -rf "$LLMWIKI_DIR" && mv "$new" "$LLMWIKI_DIR"
        mkdir -p "$HOME/.local/bin"
        printf '#!/bin/sh\nexec node "%s/packages/core/dist/mcp/bin.js" "$@"\n' "$LLMWIKI_DIR" > "$HOME/.local/bin/llmwiki-mcp"
        chmod 755 "$HOME/.local/bin/llmwiki-mcp"
        echo "[llmwiki] Installed $tag"
    else
        rm -rf "$new"
        failed llmwiki llmwiki-mcp "build failed (network?)"
    fi
}

# Agents (copier answer `agents`): CLI installs; an IDE agent (cursor, cline) needs none here.
ensure_agent_claude_code() {   # `claude update` looks up the newest release itself
    if command -v claude >/dev/null 2>&1; then
        local before after
        before=$(claude --version 2>/dev/null | awk '{print $1}')
        claude update >/dev/null 2>&1 </dev/null || { echo "[claude-code] $before (update failed, offline?)"; return; }
        after=$(claude --version 2>/dev/null | awk '{print $1}')
        if [[ "$before" == "$after" ]]; then echo "[claude-code] $after (newest)"; else echo "[claude-code] Installed $after"; fi
        return
    fi
    curl -fsSL https://claude.ai/install.sh | bash \
        && echo "[claude-code] Installed" || failed claude-code claude "install failed"
}
ensure_agent_codex() {
    command -v npm >/dev/null 2>&1 || { failed codex codex "Node.js/npm not found"; return; }
    local have new
    have=$(codex --version 2>/dev/null | awk '{print $NF}')
    new=$(npm view @openai/codex version 2>/dev/null)
    current codex "$have" "$new" && return
    npm_global "@openai/codex@$new" \
        && echo "[codex] Installed $new" || failed codex codex "npm install failed"
}
ensure_agent_cursor() { echo "[cursor] IDE agent, nothing to install"; }
ensure_agent_cline() { echo "[cline] IDE agent (VS Code extension), nothing to install"; }

# core.fileMode=false (Windows checkouts) drops the executable bit on `git add`; git then skips
# .githooks/pre-commit without an error. Sets the bit on disk and stages it in git: only the mode,
# on the blob the index holds (`update-index --chmod` would also stage the file's unstaged edits,
# another session's in a shared worktree). --cacheinfo takes the path from the repository root.
# A file already executable is left alone: a clone written by Git for Windows into a bind mount holds
# root-owned 777 files, where chmod fails ("Operation not permitted") although nothing needs fixing.
ensure_exec_bits() {
    git rev-parse --git-dir >/dev/null 2>&1 || return 0
    local f mode sha path fixed=()
    for f in .githooks/pre-commit .githooks/pre-push .agents/tools/setup.sh .agents/tools/mcp.py .agents/tools/guard.py \
             .agents/tools/devcontainer.py .agents/tools/prepush.sh .agents/tools/init-host.sh \
             .clinerules/hooks/PreToolUse; do
        [[ -f $f ]] || continue
        [[ -x $f ]] || chmod +x "$f" 2>/dev/null || echo "[githooks] cannot set +x on $f (not its owner?)"
        read -r mode sha _ path < <(git ls-files -s --full-name -- "$f")
        if [[ $mode == 100644 ]]; then
            git update-index --cacheinfo "100755,$sha,$path" && fixed+=("$f")
        fi
    done
    if (( ${#fixed[@]} )); then echo "[githooks] executable bit staged for ${fixed[*]} (core.fileMode=false?): commit it"; fi
    return 0
}

ensure_githooks() {   # .githooks/pre-commit and pre-push; a core.hooksPath of the project's own is left alone
    git rev-parse --git-dir >/dev/null 2>&1 && [[ -f .githooks/pre-commit ]] || return 0
    # a copy vendored into a subfolder: core.hooksPath belongs to the outer repository
    if [[ -n "$(git rev-parse --show-prefix)" ]]; then echo "[githooks] nested copy, core.hooksPath left to the outer repo"; return 0; fi
    local have; have=$(git config --get core.hooksPath || true)
    if [[ -z "$have" ]]; then git config core.hooksPath .githooks && echo "[githooks] core.hooksPath = .githooks"
    elif [[ "$have" == .githooks ]]; then echo "[githooks] core.hooksPath = .githooks"
    else echo "[githooks] WARNING: core.hooksPath is '$have', not '.githooks' - pre-commit checks not active" >&2
    fi
}

ensure_uv
ensure_gh
ensure_copier
ensure_backlog_md
ensure_llmwiki
for a in $AGENTS; do
    if declare -F "ensure_agent_${a//-/_}" >/dev/null; then "ensure_agent_${a//-/_}"
    else echo "[agents] WARNING: unknown agent '$a' in the copier answers (agents: claude-code, codex, cursor, cline)" >&2; fi
done
check_path() {   # the caller's shell must run what was installed here, not another copy
    case ":$CALLER_PATH:" in
        *":$HOME/.local/bin:"*) ;;
        *) echo "[path] WARNING: ~/.local/bin is not on PATH: put it first (devcontainer: ENV PATH in the image)" >&2; return ;;
    esac
    local t want got
    for t in uv gh copier backlog llmwiki-mcp claude codex; do
        want=$(command -v "$t") || continue
        got=$(PATH="$CALLER_PATH"; hash -r; command -v "$t") || got="nothing"
        [[ "$got" == "$want" ]] || echo "[path] WARNING: $t runs $got, not $want: remove it or put ~/.local/bin first" >&2
    done
}

ensure_exec_bits
ensure_githooks
check_path
rc=0
if (( ${#MISSING[@]} )); then echo "[setup] ERROR: not installed: ${MISSING[*]} - $RERUN" >&2; rc=1; fi
python3 backlog/tools/stubs.py || rc=1
python3 .agents/tools/mcp.py || rc=1
if [[ " $AGENTS " == *" claude-code "* ]]; then python3 .agents/tools/keepAlive.py --install || rc=1; fi
python3 .agents/tools/guard.py --write || rc=1
if [[ " $AGENTS " == *" cline "* ]]; then python3 .agents/tools/cline.py || rc=1; fi
exit $rc
