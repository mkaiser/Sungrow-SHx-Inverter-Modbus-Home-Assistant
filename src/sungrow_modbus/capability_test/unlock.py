"""What a capability test watched work on the device that ran it.

`capabilities.CONFIRMED_ON_FIRMWARE` grants a control on every device of a
firmware, from a watched write in a committed diagnosis. This grants it on
the one device whose own kept runs watched it, until those runs say
otherwise. It is held to the same standard as the table, and narrower:

- only a behavioural check, which watched the house respond (the battery
  stop, the import held under a cap, the PV cut and back); a readback proves
  that a word landed, not that the inverter obeyed it;
- only the newest run that settled the check, measured with the logic this
  library runs, and only where that run put everything back (an outcome 5
  unlocks nothing);
- never from a simulated or dry run, which is no evidence about a device.

A firmware update, a new diagnosis schema or *Diagnosis: tests, clear history* drops the
kept runs (`custom_components/sungrow_modbus/kept_firmware.py`), and with
them what they unlocked. `resolve` still applies `CONTROL_REQUIRES` and
`WITHHELD_FROM` to every control granted here.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..hybrid_inverter.capabilities import Capability
from .coverage import CHECK_REVISIONS, effect_check
from .ledger import ESTABLISHED, FINDING, RANK
from .verdicts import CONFIRMED

#: The behavioural check that watches each control work. The wallbox's two
#: controls are not here: the inverter's test has no check that watches them.
CONFIRMS: dict[str, Capability] = {
    "PV generation cut": Capability.PV_GENERATION_CUT_CONTROL,
    "global MPP scan": Capability.GLOBAL_MPP_SCAN_CONTROL,
    "site import limit": Capability.SITE_IMPORT_LIMIT_CONTROL,
    "EMS heartbeat": Capability.EMS_HEARTBEAT_CONTROL,
    "inverter clock": Capability.CLOCK_CONTROL,
    "forced startup under low SoC": Capability.FORCED_STARTUP_CONTROL,
    "forced-charging window": Capability.FORCED_CHARGING_CONTROL,
    "discharge windows away from now": Capability.DISCHARGE_SCHEDULE_CONTROL,
}

#: What the test can unlock, for the dashboard's count.
UNLOCKABLE: frozenset[Capability] = frozenset(CONFIRMS.values())

#: The outcome of a run that left something changed.
LEFT_CHANGED = 5


def _settled(run: Mapping[str, Any], check: str) -> Mapping[str, Any] | None:
    """Return the row by which a run settled `check`, or None.

    Settled means answered either way, with the logic this library runs.
    """
    revisions = run.get("revisions") or {}
    if int(revisions.get(check, 1)) != CHECK_REVISIONS.get(check, 1):
        return None
    rows: list[Mapping[str, Any]] = list(run.get("effects") or [])
    for row in rows:
        if effect_check(row) == check and RANK.get(str(row.get("verdict")), 1) >= (
            ESTABLISHED
        ):
            return row
    return None


def watched(folded: Mapping[str, Any] | None) -> dict[Capability, str | None]:
    """Return each control the kept runs watched work, with when.

    `folded` is the ledger's block (`ledger.fold`). The value is the time of
    the run that watched it, as kept.
    """
    if not folded:
        return {}
    conditions = folded.get("conditions") or {}
    if conditions.get("simulated") or conditions.get("dry_run"):
        return {}
    runs = list(folded.get("runs") or [])
    found: dict[Capability, str | None] = {}
    for check, control in CONFIRMS.items():
        for run in reversed(runs):
            row = _settled(run, check)
            if row is None:
                continue
            if row.get("verdict") == CONFIRMED and (
                int(run.get("outcome", 1)) != LEFT_CHANGED
            ):
                found[control] = run.get("read_at")
            break
    return found


def confirmed_here(folded: Mapping[str, Any] | None) -> frozenset[Capability]:
    """Return the controls the kept runs watched work; see `watched`."""
    return frozenset(watched(folded))


def findings(folded: Mapping[str, Any] | None) -> int:
    """Count the newest run's findings, and the checks two runs disagree on.

    A finding is a value off by a decade, a slope or sign wrong: what a
    specification got wrong, and the most useful thing a document carries.
    """
    if not folded:
        return 0
    runs = list(folded.get("runs") or [])
    newest = runs[-1] if runs else {}
    rows = [*(newest.get("readback") or []), *(newest.get("effects") or [])]
    found = sum(1 for row in rows if RANK.get(str(row.get("verdict")), 1) == FINDING)
    return found + len(folded.get("contradictions") or [])
