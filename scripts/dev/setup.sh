#!/usr/bin/env bash
# Install everything needed to develop the integration.
set -e

cd "$(dirname "$0")/../.."

# First, before anything reads a file: a clone made by Git for Windows and
# opened here can carry CRLF line endings, which break scripts and tests.
python3 scripts/dev/check_line_endings.py --fix

# Two passes: the first lets pip upgrade itself before the bulk install.
python3 -m pip install --upgrade pip
python3 -m pip install --requirement requirements_dev.txt

# A headless browser for the docs' screenshots (doc/development.md,
# "Screenshots for the docs"). Playwright gets a venv of its own, so its
# dependencies never meet Home Assistant's pins, and Chromium's headless shell
# its system libraries from apt (`--with-deps` runs apt through sudo).
SCREENSHOT_VENV="$HOME/.local/share/sungrow-screenshots"
python3 -m venv "$SCREENSHOT_VENV"
"$SCREENSHOT_VENV/bin/pip" install --quiet --upgrade pip playwright
"$SCREENSHOT_VENV/bin/playwright" install --with-deps chromium-headless-shell

# wg and wg-quick, for a WireGuard tunnel to another owner's inverter from
# inside the container (runArgs in devcontainer.json grants NET_ADMIN).
# poppler-utils (pdftotext, pdftoppm), to read manufacturers' manuals and
# datasheets: Claude Code's PDF reading renders pages with pdftoppm.
#
# The last three are Home Assistant's, not this integration's, and they are
# here to keep a boot log readable. `config/configuration.yaml` leaves
# `default_config:` out, but onboarding creates entries of its own -- Google
# Translate text-to-speech among them -- which pull in `ffmpeg` and `camera`
# anyway, and each then logs a traceback about a missing system library on
# every boot. Twenty lines of noise that mean nothing is how a real error
# gets missed.
#
#   ffmpeg         the tts entry onboarding creates
#   libturbojpeg0  camera's snapshot path, which tts drags in
#   libpcap0.8     scapy, under Home Assistant's `dhcp` -- which this
#                  integration *does* use (`dhcp` in `manifest.json`), so
#                  without it the DHCP discovery of an inverter cannot be
#                  tried in this container at all
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    wireguard-tools poppler-utils ffmpeg libturbojpeg0 libpcap0.8

# The agent tooling of the working method (AGENTS.md, copier-agent-workflow);
# Node.js itself comes from the devcontainer's node feature.
#
#   backlog.md  the Backlog.md CLI and board, for backlog/
#   copier      `copier update` of the method (skill method-update)
#   llmwiki     the wiki's MCP server `llmwiki-mcp` (.mcp.json), built from
#               source because it is not on npm. Not pinned: the newest
#               release, always; T-062 (llmwiki upstream check) adapts the
#               wiki when one changes its format.
BACKLOG_MD_VERSION=1.55.3
COPIER_VERSION=9.19.1
npm install --global "backlog.md@$BACKLOG_MD_VERSION"
pipx install --force "copier==$COPIER_VERSION"
LLMWIKI_TAG=$(git ls-remote --tags --refs https://github.com/microsoft/llmwiki.git \
    | sed 's#.*refs/tags/##' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -1)
LLMWIKI_DIR="$HOME/.local/share/llmwiki"
rm -rf "$LLMWIKI_DIR"
git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$LLMWIKI_TAG" \
    https://github.com/microsoft/llmwiki.git "$LLMWIKI_DIR"
(cd "$LLMWIKI_DIR" && npm ci && npm run build --workspace=packages/core)
mkdir -p "$HOME/.local/bin"
chmod +x "$LLMWIKI_DIR/packages/core/dist/mcp/bin.js"
ln -sf "$LLMWIKI_DIR/packages/core/dist/mcp/bin.js" "$HOME/.local/bin/llmwiki-mcp"
