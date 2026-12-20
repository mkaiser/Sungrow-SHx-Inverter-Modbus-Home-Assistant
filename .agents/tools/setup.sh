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
# poppler-utils (apt, sudo) and PyMuPDF (pip --user) for reading PDFs.
# uv, gh, copier, llmwiki-mcp, claude, opencode go to ~/.local/bin (put it first on PATH: the run
# warns when the caller's PATH misses it or another copy shadows a tool); npm globals (Backlog.md,
# codex, kilo) to npm's prefix.
AGENTS="claude-code opencode kilo"   # copier answer `agents`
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
    # sudo -n: where sudo wants a password, fail with the reason instead of waiting on a prompt no one sees
    if [[ -w "$prefix/lib" || -w "$prefix" ]]; then npm install -g "$@"; else sudo -n npm install -g "$@"; fi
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
    [[ "$2" == "$3" ]] && { echo "[$1] $2 (newest)"; return 0; }
    # installed newer than the release looked up (a pre-release, a mirror that lags): keep it, never downgrade
    # or reinstall on every run; the same release with a suffix on one side (an rc) is not newer
    local have=${2%%-*} new=${3%%-*}
    if [[ -n "$2" && "$have" != "$new" && "$(printf '%s\n%s\n' "${have#v}" "${new#v}" | sort -V | tail -1)" == "${have#v}" ]]; then
        echo "[$1] $2 (newer than the release $3)"; return 0
    fi
    return 1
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
    case "$arch" in armhf) arch=armv6;; i386) arch=386;; esac   # gh's asset names, not Debian's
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
    # release tags only: sort -V ranks v1.2.0-rc.1 above v1.2.0
    tag=$(git ls-remote --tags --refs "$url" 'v*' 2>/dev/null | sed 's#.*refs/tags/##' | grep -E '^v[0-9]+(\.[0-9]+)*$' | sort -V | tail -1)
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
ensure_agent_opencode() {   # release tarball, the binary into ~/.local/bin
    local have new arch tmp
    have=$(opencode --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -1)
    new=$(latest_github anomalyco/opencode)
    current opencode "$have" "$new" && return
    case "$(uname -m)" in aarch64|arm64) arch=arm64;; *) arch=x64; grep -qw avx2 /proc/cpuinfo 2>/dev/null || arch=x64-baseline;; esac
    ldd --version 2>&1 | grep -qi musl && arch="$arch-musl"
    tmp=$(mktemp -d)
    if curl -fsSL "https://github.com/anomalyco/opencode/releases/download/v$new/opencode-linux-$arch.tar.gz" | tar -xz -C "$tmp" \
        && mkdir -p "$HOME/.local/bin" && install -m 755 "$tmp/opencode" "$HOME/.local/bin/opencode"; then
        echo "[opencode] Installed $new"
    else
        failed opencode opencode "install failed (network?)"
    fi
    rm -rf "$tmp"
}
ensure_agent_kilo() {   # the Kilo CLI; the VS Code extension (kilocode.kilo-code) bundles its own
    command -v npm >/dev/null 2>&1 || { failed kilo kilo "Node.js/npm not found"; return; }
    local have new
    have=$(kilo --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -1)
    new=$(npm view @kilocode/cli version 2>/dev/null)
    current kilo "$have" "$new" && return
    npm_global "@kilocode/cli@$new" \
        && echo "[kilo] Installed $new" || failed kilo kilo "npm install failed"
}

# PDF tools, for agents reading datasheets and manuals: poppler-utils (pdftotext, pdfinfo,
# pdftoppm) from the distribution through apt, only when pdftotext is missing (no apt-get on every
# start); PyMuPDF (`import pymupdf`) with pip into the user site, moved to its newest release on
# every run. PyMuPDF is AGPL-3.0: fine as an agent's tool, a project importing it in its own code
# takes on the licence. An externally managed system Python (PEP 668: Debian, Ubuntu) refuses even
# `pip install --user`; there pip gets --break-system-packages, which only lets it write the user
# site: PyMuPDF's wheel has no dependencies, so it shadows no distribution package. pip failing
# anyway (offline): an installed copy stays, only a missing one counts as MISSING.
ensure_pdf_tools() {
    if command -v pdftotext >/dev/null 2>&1; then echo "[poppler] installed"
    elif ! command -v apt-get >/dev/null 2>&1; then failed poppler pdftotext "no apt-get: install poppler-utils yourself"
    elif ! sudo -n true 2>/dev/null; then failed poppler pdftotext "no passwordless sudo: install poppler-utils yourself"
    else
        # sudo -n: where sudo wants a password, fail with the reason instead of waiting on a prompt no one sees
        sudo -n apt-get update -qq && sudo -n env DEBIAN_FRONTEND=noninteractive \
            apt-get install -y -qq --no-install-recommends poppler-utils >/dev/null \
            && echo "[poppler] Installed" || failed poppler pdftotext "apt-get install failed (network?)"
    fi
    local have pep668=()
    if python3 -c 'import os, sys, sysconfig; sys.exit(not os.path.isfile(os.path.join(sysconfig.get_path("stdlib"), "EXTERNALLY-MANAGED")))' 2>/dev/null; then
        pep668=(--break-system-packages)
    fi
    if python3 -m pip install --user "${pep668[@]}" --upgrade --no-cache-dir -q --disable-pip-version-check pymupdf; then
        echo "[pymupdf] $(python3 -c 'import pymupdf; print(pymupdf.VersionBind)')"
    elif have=$(python3 -c 'import pymupdf; print(pymupdf.VersionBind)' 2>/dev/null); then
        echo "[pymupdf] WARNING: update failed (network?), $have stays - $RERUN" >&2
    else
        echo "[pymupdf] WARNING: pip install failed (network? no pip?) - $RERUN" >&2; MISSING+=(pymupdf)
    fi
}

# Subversion: a file added from Windows lacks svn:executable, and a Linux checkout then cannot run it
# (setup.sh itself is started with `bash`). Sets the property on the versioned files that need it
# (backlog_files.py EXECUTABLE); it travels with the next `svn commit` of those files.
ensure_exec_props() {
    command -v svn >/dev/null 2>&1 || { echo "[svn] WARNING: no svn client on PATH: install Subversion (the checks before a commit need it)" >&2; return 0; }
    local f fixed=()
    while IFS= read -r f; do
        [[ -n $f ]] || continue
        svn propset -q svn:executable '*' "$f" && fixed+=("$f")
    done < <(python3 -c 'import sys; sys.path.insert(0, "backlog/tools"); import backlog_files as bf; print("\n".join(bf.unexecutable()))')
    if (( ${#fixed[@]} )); then echo "[svn] svn:executable set on ${fixed[*]}: commit it"; fi
    return 0
}

# core.fileMode=false (Windows checkouts) drops the executable bit on `git add`; git then skips
# .githooks/pre-commit without an error. Sets the bit on disk and stages it in git: only the mode,
# on the blob the index holds (`update-index --chmod` would also stage the file's unstaged edits,
# another session's in a shared worktree). --cacheinfo takes the path from the repository root.
# A file already executable is left alone: a clone written by Git for Windows into a bind mount holds
# root-owned 777 files, where chmod fails ("Operation not permitted") although nothing needs fixing.
ensure_exec_bits() {
    if [[ $(python3 backlog/tools/vcs.py kind 2>/dev/null) == svn ]]; then ensure_exec_props; return 0; fi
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

ensure_git_gc() {   # objects packed early: a loose one is a file read each time (stale_index.py, check.py)
    git rev-parse --git-dir >/dev/null 2>&1 || return 0
    [[ -z "$(git rev-parse --show-prefix)" ]] || return 0   # a nested copy: the outer repo's call
    # git's default (6700 loose objects before an automatic gc) left thousands of commits, trees
    # and task blobs loose; on a slow file system (a Windows drive over 9p, a network share) each
    # read opens a file: the pre-commit checks took 15 s instead of 1.5 s. A project's own value
    # stays.
    if [[ -z "$(git config --get gc.auto || true)" ]]; then git config gc.auto 500 && echo "[git] gc.auto = 500"; fi
}

# Docker creates a bind-mount target's missing parents root-owned; under $HOME that stops whatever
# writes there (every install into ~/.local below, VS Code's server below ~/.vscode-server, an
# agent's ~/.config). Runs before the installs: hands each such parent back to the user with
# sudo -n chown (that directory only, never a mount or what is in it), and only where sudo cannot,
# says which one the image (a project's own Dockerfile) has to create as the user.
fix_mount_parents() {
    local m d
    [[ -r /proc/self/mountinfo ]] || return 0
    while read -r m; do
        d=$(dirname "$m")
        while [[ "$d" == "$HOME"/* ]]; do
            if [[ ! -O "$d" ]] && ! awk -v d="$d" '$5 == d {f=1} END {exit !f}' /proc/self/mountinfo; then
                if sudo -n chown "$(id -u):$(id -g)" "$d" 2>/dev/null; then
                    echo "[mounts] $d was root's (Docker created it for the mount $m): now $(id -un)'s"
                else
                    echo "[mounts] WARNING: $d is not $(id -un)'s (Docker created it for the mount $m) and sudo -n cannot change that: mkdir -p it as the user in the image (Dockerfile), then rebuild" >&2
                fi
            fi
            d=$(dirname "$d")
        done
    done < <(awk -v h="$HOME/" 'index($5, h) == 1 {print $5}' /proc/self/mountinfo | sort -u)
}

# A bind mount from a Windows folder shows the clone as root's, and git refuses a repository another
# user owns: the steps below would skip the git hooks without a word, as postAttachCommand trusts
# the folder only later. Containers only; the system config, not ~/.gitconfig: VS Code copies the
# host's in on attach only where none exists.
in_container() { [[ -e /.dockerenv || -e /run/.containerenv || -n "${REMOTE_CONTAINERS:-}" ]]; }
ensure_git_trust() {
    local err repo
    err=$(LC_ALL=C git rev-parse --git-dir 2>&1 >/dev/null) && return 0
    repo=$(sed -n "s/.*dubious ownership in repository at '\(.*\)'.*/\1/p" <<<"$err" | head -n 1)
    [[ -n "$repo" ]] || return 0
    if in_container && sudo -n git config --system --add safe.directory "$repo" 2>/dev/null; then
        echo "[git] $repo belongs to another user (a bind mount): trusted in git's system config"
    else
        echo "[git] WARNING: git refuses $repo (another user's), so the git hooks are not active: git config --global --add safe.directory '$repo' if you trust it - $RERUN" >&2
    fi
}

# The host folders mounted below $HOME (the agents' homes, a project's own) lie outside the
# workspace, so the editor's file tree does not show them: one symlink each in .host-mounts/, named
# by the path below $HOME. Read from the mounts, never a list kept here. Containers and git only;
# the folder ignores itself, as what is behind the links holds logins. Only links are ever removed.
ensure_host_links() {   # ensure_host_links [mountinfo]
    local info=${1:-/proc/self/mountinfo} dir=.host-mounts raw m name n=0
    in_container && [[ -r $info ]] || return 0
    git rev-parse --git-dir >/dev/null 2>&1 && [[ -z "$(git rev-parse --show-prefix)" ]] || return 0
    if [[ -L $dir || ( -e $dir && ! -d $dir ) ]]; then
        echo "[mounts] WARNING: $dir is not a folder: the host's mounts are not linked" >&2; return 0
    fi
    [[ ! -d $dir ]] || find "$dir" -maxdepth 1 -type l -delete
    while read -r raw; do
        m=$(printf '%b' "$raw")   # mountinfo writes a space as \040
        [[ "$PWD/" != "$m"/* && "$m" != "$PWD"/* ]] || continue   # the workspace, or a mount in it
        name=${m#"$HOME"/}; name=${name#.}
        mkdir -p "$dir" && echo '*' > "$dir/.gitignore"
        if ln -sT "$m" "$dir/${name//\//-}"; then n=$((n + 1)); fi
    done < <(awk -v h="${HOME// /\\\\040}/" 'index($5, h) == 1 {print $5}' "$info" | sort -u)
    if (( n )); then echo "[mounts] $dir/: $n host folders linked"; fi
    return 0
}

fix_mount_parents
ensure_git_trust
ensure_host_links
ensure_uv
ensure_gh
ensure_copier
ensure_backlog_md
ensure_llmwiki
ensure_pdf_tools
for a in $AGENTS; do
    if declare -F "ensure_agent_${a//-/_}" >/dev/null; then "ensure_agent_${a//-/_}"
    else echo "[agents] WARNING: unknown agent '$a' in the copier answers (agents: claude-code, codex, cursor, cline, opencode, kilo)" >&2; fi
done
check_path() {   # the caller's shell must run what was installed here, not another copy
    case ":$CALLER_PATH:" in
        *":$HOME/.local/bin:"*) ;;
        *) echo "[path] WARNING: ~/.local/bin is not on PATH: put it first (devcontainer: ENV PATH in the image)" >&2; return ;;
    esac
    local t want got
    for t in uv gh copier backlog llmwiki-mcp claude codex opencode kilo; do
        want=$(command -v "$t") || continue
        got=$(PATH="$CALLER_PATH"; hash -r; command -v "$t") || got="nothing"
        [[ "$got" == "$want" ]] || echo "[path] WARNING: $t runs $got, not $want: remove it or put ~/.local/bin first" >&2
    done
}

ensure_exec_bits
ensure_githooks
ensure_git_gc
check_path
rc=0
if (( ${#MISSING[@]} )); then echo "[setup] ERROR: not installed: ${MISSING[*]} - $RERUN" >&2; rc=1; fi
python3 backlog/tools/stubs.py || rc=1
python3 .agents/tools/mcp.py || rc=1
if [[ " $AGENTS " == *" claude-code "* ]]; then python3 .agents/tools/keepAlive.py --install || rc=1; fi
python3 .agents/tools/guard.py --write || rc=1
if [[ " $AGENTS " == *" cline "* ]]; then python3 .agents/tools/cline.py || rc=1; fi
exit $rc
