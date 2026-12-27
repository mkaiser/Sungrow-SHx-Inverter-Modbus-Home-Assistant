#!/usr/bin/env bash
# Boot a second Home Assistant that installs this integration the way a user
# does: through the Marketplace, from this repository.
#
# ## Why this is not the dev instance
#
# `scripts/dev/develop.sh` makes `config/custom_components` a **symlink** to the
# repository, so the instance runs the working tree. That is what you want
# while writing code and exactly wrong for testing an install:
#
# - The Marketplace downloads into `<config>/custom_components/<domain>`.
#   Through that symlink it would write *into the repository*, over tracked
#   files.
# - The downloaded copy ships the same domain, `sungrow_modbus`. Two copies at
#   one path is the conflict `doc/installing.md` warns users about,
#   not an upgrade.
#
# So this is a separate config directory (`config-marketplace/`), on a
# separate port (:8126), holding a separate Home Assistant from a venv of its
# own (`.venv-marketplace/`, the reference clone's month: `ha_venv.sh`), so a
# testbed's installs never reach the dev environment. Nothing here symlinks
# anything: whatever runs in it arrived the way a stranger's copy arrives.
#
#     scripts/dev/marketplace_testbed.sh                # set up if needed, then boot
#     scripts/dev/marketplace_testbed.sh --setup-only   # prepare it, do not boot
#     scripts/dev/marketplace_testbed.sh --reset        # delete the testbed and start over
#     PORT=8130 scripts/dev/marketplace_testbed.sh      # somewhere else
#
# The Marketplace is HACS built into Home Assistant, from 2026.11, the
# integration's minimum: Settings -> Marketplace. The HACS installer stops
# there.
#
# The parts that cannot be scripted are printed before it boots: connecting
# GitHub through a device code, and adding the repository from a link.
set -euo pipefail

cd "$(dirname "$0")/../.."

NAME="config-marketplace"
PORT="${PORT:-8126}"
CONFIG="${PWD}/${NAME}"
REPOSITORY="https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant"
# REMOVE-WHEN(T-052 (Preview users handover)): the handover check installs the preview first.
PREVIEW="${REPOSITORY}-preview"

# Is an instance already serving this directory?
#
# Home Assistant 2026.9 takes an advisory `flock` on `<config>/.ha_run.lock`
# and writes its pid there, and it deliberately does not unlink the file on
# exit -- so the file's presence means nothing and the pid in it means
# everything. Checked here rather than left to Home Assistant, for two
# reasons: its own refusal arrives after this script has printed a banner
# promising an instance it is not going to start, and everything below this
# point *writes* to the directory. `scripts/dev/ha_http_port.py` in particular
# edits a store that a running instance holds in memory and rewrites on
# change, which would lose one of the two writes.
running_pid() {
    local lock="${CONFIG}/.ha_run.lock"
    [[ -f "${lock}" ]] || return 1
    python3 - "${lock}" <<'PYTHON'
import json, os, sys

try:
    pid = json.load(open(sys.argv[1]))["pid"]
except (OSError, ValueError, KeyError):
    raise SystemExit(1)
try:
    os.kill(pid, 0)          # signal 0 asks "is it there", and sends nothing
except ProcessLookupError:
    raise SystemExit(1)      # a stale file, which Home Assistant copes with
except PermissionError:
    pass                     # somebody else's process, so it is running
print(pid)
PYTHON
}

boot=true
for argument in "$@"; do
    case "${argument}" in
        --setup-only) boot=false ;;
        --reset)
            if pid="$(running_pid)"; then
                echo "${NAME} is being served right now by pid ${pid}." >&2
                echo "Stop it first (kill ${pid}), then reset." >&2
                exit 2
            fi
            # Deliberately not `rm -rf $CONFIG` from a variable that could be
            # empty: an unset CONFIG would make that `rm -rf /`. The path is
            # spelled out, and checked first.
            if [[ -d "${PWD}/config-marketplace" ]]; then
                rm -rf "${PWD}/config-marketplace"
                echo "deleted ${NAME}/ -- the next run starts from nothing"
            else
                echo "${NAME}/ does not exist; nothing to reset"
            fi
            exit 0
            ;;
        *)
            echo "unknown option: ${argument}" >&2
            echo "usage: $0 [--setup-only] [--reset]" >&2
            exit 2
            ;;
    esac
done

if pid="$(running_pid)"; then
    cat <<ALREADY
A Home Assistant is already serving ${NAME}/, as pid ${pid}.

  Open it:   http://localhost:${PORT}   (log in as dev / dev)
  Stop it:   kill ${pid}
  Or stop both instances and the simulator:   make stop

Nothing was changed. Home Assistant would have refused to start a second
one anyway -- this says so before setting anything up, because the steps
below write to that directory while it is in use.
ALREADY
    exit 0
fi

# shellcheck source=scripts/dev/ha_venv.sh
source "${PWD}/scripts/dev/ha_venv.sh"
HASS="${VENV}/bin/hass"

mkdir -p "${CONFIG}"

if [[ ! -f "${CONFIG}/.HA_VERSION" ]]; then
    "${HASS}" --config "${CONFIG}" --script ensure_config
fi

# No `default_config:`, and the reason is worth keeping.
#
# That bundle depends on `go2rtc`, whose binary ships only inside Home
# Assistant's container images -- a pip install cannot find it, so `go2rtc`
# fails to initialise and takes `default_config` down with it. Three ERROR
# lines on every boot, for a WebRTC camera proxy this instance will never
# use.
#
# Nothing here needs the bundle. `homeassistant/bootstrap.py`'s
# DEFAULT_INTEGRATIONS already sets up frontend, analytics, person, backup
# and the helpers unless recovery mode is on, and Home Assistant sets a
# config entry's dependencies up when it loads. So the list below is only
# what somebody looking at this instance would otherwise miss.
if [[ ! -f "${CONFIG}/configuration.yaml" ]] || ! grep -q "marketplace_testbed v4" "${CONFIG}/configuration.yaml"; then
    cat > "${CONFIG}/configuration.yaml" <<YAML
# Written by scripts/dev/marketplace_testbed.sh -- an instance for testing
# the Marketplace install of this integration. Delete the directory to start
# over.
# marketplace_testbed v4
#
# No \`http:\` block, deliberately. Home Assistant 2026.9 keeps the HTTP
# config in .storage/http and ignores this file once it has migrated it --
# raising a repair issue to say so. A port set here becomes a *pending*
# config that reverts itself after five minutes, onto :8123 and into the dev
# instance's port.
# scripts/dev/ha_http_port.py writes the port where it is actually read.
#
# No \`default_config:\` either: it depends on go2rtc, whose binary exists
# only in Home Assistant's container images, and its failure takes the whole
# bundle with it. What this instance needs, Home Assistant loads on its own.

# A recorder, so an entity has a graph behind it.
history:

logger:
  default: info
  logs:
    custom_components.sungrow_modbus: debug
    sungrow_modbus: debug
YAML
    echo "wrote ${CONFIG}/configuration.yaml"
fi

# The port, written where 2026.9 reads it. Not in configuration.yaml: see
# scripts/dev/ha_http_port.py, which has the whole mechanism. Harmless before the
# first boot, when the store does not exist yet -- it says so and moves on.
python3 "${PWD}/scripts/dev/ha_http_port.py" "${CONFIG}" "${PORT}"

# Nothing is symlinked here. Said out loud because every other script in this
# repository does the opposite, and because a symlink at this path would let
# the Marketplace write into tracked files.
if [[ -L "${CONFIG}/custom_components" ]]; then
    echo "error: ${CONFIG}/custom_components is a symlink." >&2
    echo "This testbed must hold real directories, or the Marketplace writes into the repository." >&2
    exit 1
fi

installed="not installed yet"
if [[ -f "${CONFIG}/custom_components/sungrow_modbus/manifest.json" ]]; then
    installed="$(python3 -c "
import json, pathlib, sys
print(json.loads(pathlib.Path(sys.argv[1]).read_text())['version'])
" "${CONFIG}/custom_components/sungrow_modbus/manifest.json")"
fi

cat <<NEXT

========================================================================
Home Assistant $("${HASS}" --version) with the built-in Marketplace
${NAME}/                                  http://localhost:${PORT}
========================================================================

  This integration here:  ${installed}

  Onboarding is done for you, in the background: log in as dev / dev.

  What this script cannot do for you

  1  Settings -> Marketplace. Connect GitHub (a device code at
     https://github.com/login/device): adding a custom repository and
     keeping it up to date need it, browsing does not.

  2  Add from link:
     ${REPOSITORY}
     Then open it and Download, and restart.

  3  Settings -> Devices & services -> Add integration ->
     Sungrow Modbus.

  The handover check (T-052 (Preview users handover)): add
     ${PREVIEW}
  instead, set up an entry, then follow doc/installing.md's five steps
  ("Coming from the preview channel") and compare the entity ids and
  their history before and after.

========================================================================

NEXT
if [[ "${boot}" == false ]]; then
    echo "--setup-only: not booting. \`make marketplace\` when you want it."
    exit 0
fi

# Onboarding, in the background, while Home Assistant starts in front of it.
#
# A fresh instance opens on `onboarding.html` and asks for an account before
# it shows anything, which is friction with no payoff here: the account is
# local to a gitignored directory, it guards fabricated data, and it is the
# same dev / dev the other instance uses. So this asks the API instead.
#
# It has to be concurrent, because the endpoint only exists once the instance
# is serving -- and it is idempotent, so a second boot prints one line and
# stops. Its output interleaves with the log, which is why it says what it
# did rather than being silent.
(
    python3 "${PWD}/scripts/dev/ha_onboard.py" --url "http://127.0.0.1:${PORT}" \
        --username dev --password dev || true
) &

# Without `--debug`, for the reason spelled out in scripts/dev/develop.sh: it is
# a loop mode rather than a logging flag, and an asyncio debug loop makes this
# integration's network search report an empty network. This testbed exists to
# see what a user gets, and a user does not run with it.
#
# `SETUP_PORT` covers the first boot, which `ha_http_port.py` cannot: there is
# no `.storage/http` to pin yet, and Home Assistant would create one on :8123,
# into the dev instance's port. It is `http`'s own default for an instance with
# no stored port (`default_server_port` in `homeassistant/components/http/
# config.py`), so on every later boot the pinned store decides and this is
# ignored.
#
# A loop rather than `exec`, because *Restart* in the UI is Home Assistant
# exiting with 100 (`RESTART_EXIT_CODE`) and leaving the start to whatever
# launched it -- the Supervisor, or here this script. Any other exit, a stop or
# Ctrl-C included, ends the testbed.
while true; do
    status=0
    SETUP_PORT="${PORT}" "${HASS}" --config "${CONFIG}" || status=$?
    if [[ "${status}" -ne 100 ]]; then
        exit "${status}"
    fi
    echo "Home Assistant asked for a restart (exit 100); starting it again"
    # The store exists by now, and nothing holds it between the two runs.
    python3 "${PWD}/scripts/dev/ha_http_port.py" "${CONFIG}" "${PORT}"
done
