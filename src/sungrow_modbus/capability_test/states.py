"""What register 13000 says: the start and stop words, and what a state means."""

from __future__ import annotations

from ..hybrid_inverter.derived import RUNNING_STATES
from .thresholds import MIN_PV_W, SOC_MARGIN

STOP_WORD = 0xCE
START_WORD = 0xCF
"""Register 13000, holding side. Table 4 of the specification, where the
register is Start/Stop; the input side of the same address is the running
state, which is why the writable field is `control.start_stop` and not
`running_state_raw`."""

#: Words in a running-state label that mean the inverter is not working.
#:
#: Derived from `derived.RUNNING_STATES` rather than typed out, and that is not
#: tidiness. **0x0000 means "Running"** -- the obvious guess, that zero means
#: off, is wrong and would have this procedure refuse to run on a healthy
#: inverter behind a dongle, then mistake a working one for a stopped one
#: during a restart. A list derived from the labels cannot drift from them,
#: and a new code added to the map is classified the moment it is named.
STOPPED_WORDS = ("stop", "standby", "shutdown", "uninitialized")
RUNNING_WORDS = ("running", "off-grid charge")

#: A state that is neither, and the wait has to recognise it.
#:
#: `0x0020 Starting` contains neither "stop" nor "running", so without its own
#: set it falls between both and a wait cannot tell a booting inverter from a
#: silent one. The reference SH10RT sits in it for minutes after a start
#: command; a wait that does not know it re-sends the command into a machine
#: already booting and then reports that it never came back.
STARTING_WORDS = ("starting",)

RUNNING_STATES_STOPPED = frozenset(
    code
    for code, label in RUNNING_STATES.items()
    if any(word in label.lower() for word in STOPPED_WORDS)
)


def is_starting(word: int | None) -> bool:
    """Whether the inverter is on its way up.

    Evidence that a start command was accepted, which is exactly what a wait
    needs in order to keep waiting instead of giving up or shouting.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    return label is not None and any(part in label.lower() for part in STARTING_WORDS)


def is_standby(word: int | None) -> bool:
    """Whether the inverter reports Standby, on either encoding.

    After a start command this is progress, not a lost command: gerd's SH8.0RT
    on P022, started once at night, went Key stop -> Standby within 3 s, sat in
    Standby for 279 s, then Starting, and Running at 369 s -- the same time as a
    run that re-sent the start four times (wiki: register-13000). A lost start
    leaves the stop word standing instead.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    return label is not None and label.lower() == "standby"


def low_soc_standby(
    word: int | None,
    soc: float | None,
    minimum: float | None,
    pv: float | None,
) -> bool:
    """Whether the inverter sleeps in the standby register 13017 is for.

    Standby with the battery within `SOC_MARGIN` of its minimum and less than
    `MIN_PV_W` of PV: the state the forced startup check needs and every other
    check refuses. Preflight's own guards decide the same, with a sentence
    for each refusal; this is the yes-or-no auto repeat asks before a start.
    """
    if not is_standby(word) or soc is None or minimum is None:
        return False
    if float(soc) > float(minimum) + SOC_MARGIN:
        return False
    return pv is None or float(pv) < MIN_PV_W


def is_running(word: int | None) -> bool:
    """Whether this running-state word means the inverter is working.

    Strict on purpose: an unknown code is not running, because a procedure that
    writes to an inverter should not proceed on a state nobody has a name for.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    if label is None:
        return False
    return any(part in label.lower() for part in RUNNING_WORDS)
