#!/usr/bin/env bash
# Create or update `.venv-marketplace/`, a Home Assistant of the reference
# clone's month, and print nothing but progress.
#
# hassfest is built against the core it ships with: it imports symbols an
# older Home Assistant does not have, so its venv has to follow the clone
# (`make refs`), not a version kept by hand. The Marketplace testbed uses the
# same venv: the Marketplace is in every Home Assistant from the
# integration's minimum on.
#
# Sourced by `hassfest.sh` and `marketplace_testbed.sh`; sets VENV.
#
# The version is read from the clone's `homeassistant/const.py`, and the venv
# is rebuilt when it holds another month's.

VENV="${PWD}/.venv-marketplace"
_core="${PWD}/.reference/core"

if [[ ! -f "${_core}/homeassistant/const.py" ]]; then
    echo "no reference clone of core; run make refs first" >&2
    exit 2
fi
_month="$(python3 - "${_core}/homeassistant/const.py" <<'PYTHON'
import re, sys

text = open(sys.argv[1], encoding="utf-8").read()
major = re.search(r"^MAJOR_VERSION: Final = (\d+)", text, re.M).group(1)
minor = re.search(r"^MINOR_VERSION: Final = (\d+)", text, re.M).group(1)
print(f"{major}.{minor}")
PYTHON
)"
_have=""
if [[ -x "${VENV}/bin/python" ]]; then
    _have="$("${VENV}/bin/python" -c "
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
print(f'{MAJOR_VERSION}.{MINOR_VERSION}')
" 2>/dev/null || true)"
fi
# Right after a beta is cut, dev is a month past even the pre-releases: the
# newest on PyPI is then the nearest there is, and the venv is kept at it
# rather than rebuilt on every run. Asked once; without an answer (offline)
# the clone's month stands, and a venv that has it works on.
_index="$(python3 -m pip index versions --pre homeassistant 2>/dev/null || true)"
_newest="$(sed -n '1s/.*(\(.*\)).*/\1/p' <<<"${_index}")"
_spec="homeassistant==${_month}.*"
if [[ -n "${_newest}" ]] && ! grep -q "[ ,]${_month//./\\.}\.[0-9]" <<<"${_index}"; then
    echo "no Home Assistant ${_month} on PyPI; using the newest, ${_newest}"
    _month="${_newest%.*}"
    _spec="homeassistant==${_newest}"
fi
if [[ "${_have}" != "${_month}" ]]; then
    echo "building ${VENV} with Home Assistant ${_month} -- a few minutes"
    rm -rf "${PWD}/.venv-marketplace"
    python3 -m venv "${VENV}"
    "${VENV}/bin/pip" install --quiet --upgrade pip
    # A month not released yet (the clone is on dev) has only pre-releases.
    "${VENV}/bin/pip" install --quiet "${_spec}" \
        || "${VENV}/bin/pip" install --quiet --pre "${_spec}"
fi
unset _core _month _have _index _newest _spec
