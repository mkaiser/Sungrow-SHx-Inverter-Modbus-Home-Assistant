"""Which fields the procedure writes, and how it judges each write.

A field the readback walk writes (`PROBES`) is judged by its raw word against
the specification's scale. A field a behavioural check writes is judged by
what the inverter does. This module names the second set, check by check, from
the same `Probe` tables the checks write through, so a page that says what the
procedure covers cannot drift from what it does.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .probes import (
    BACKUP_MODE,
    CHARGE_WINDOW,
    DISCHARGE_WINDOW,
    EMS_HEARTBEAT,
    EMS_MODE,
    EXPORT_MODE,
    FEED_IN_RATIO,
    FORCED_CMD,
    FORCED_STARTUP,
    GLOBAL_MPP_SCAN,
    IMPORT_LIMIT,
    LOAD_ENABLE,
    LOAD_MODE,
    PROBES,
    PV_CUT,
    WEEKEND_DISCHARGE,
    WINDOW_2,
    bound_check,
    bounded_probes,
)

#: The clock's six words, written together (`effects_clock`).
CLOCK_FIELDS = tuple(
    f"system_clock_{part}"
    for part in ("year", "month", "day", "hour", "minute", "second")
)

#: The forced charge and discharge write the EMS mode, the command and the
#: forced power; every battery check below runs through them.
_FORCED = (
    EMS_MODE.field,
    FORCED_CMD.field,
    "battery_forced_charge_discharge_power",
)

#: The export limit watched on PV export, and on an export a battery discharge
#: makes: two checks, because an inverter can hold one and not the other (at
#: cluster masters, wiki: register-13074).
EXPORT_PV = "export power limit"
EXPORT_DISCHARGE = "export power limit under a discharge"

#: How a skip note of each opens, for `ledger.NOTE_PREFIXES`; a reason that
#: holds for both opens "no export limit check".
NO_PV_CHECK = "no export limit check on PV"
NO_DISCHARGE_CHECK = "no export limit check under a discharge"

#: What a run from before the second check was split off put in the detail of
#: an export it had made by discharging.
MADE_BY_DISCHARGING = "export was made by discharging"


def effect_check(row: Mapping[str, Any]) -> str:
    """Return the check an effect row answers, under the name it has now.

    A row from before the export limit had two checks says in its detail that
    its export came from the battery, and is evidence for that one alone.
    """
    name = str(row.get("check"))
    if name == EXPORT_PV and MADE_BY_DISCHARGING in str(row.get("detail")):
        return EXPORT_DISCHARGE
    return name


#: Behavioural check name (`EffectResult.check`) to the fields it writes.
EFFECT_FIELDS: dict[str, tuple[str, ...]] = {
    "forced charge": _FORCED,
    "forced discharge": _FORCED,
    "charge ceiling": (*_FORCED, "battery_max_soc"),
    EXPORT_PV: (EXPORT_MODE.field, "export_power_limit"),
    EXPORT_DISCHARGE: (*_FORCED, EXPORT_MODE.field, "export_power_limit"),
    "PV generation cut": (PV_CUT.field,),
    "global MPP scan": (GLOBAL_MPP_SCAN.field,),
    "forced-charging window": tuple(probe.field for probe in CHARGE_WINDOW),
    "discharge windows away from now": tuple(probe.field for probe in DISCHARGE_WINDOW),
    "site import limit": (*_FORCED, IMPORT_LIMIT.field),
    "EMS heartbeat": (*_FORCED, EMS_HEARTBEAT.field),
    "inverter clock": CLOCK_FIELDS,
    "forced startup under low SoC": (FORCED_STARTUP.field,),
    "charging start threshold": ("battery_charging_start_power",),
    "discharging start threshold": ("battery_discharging_start_power",),
    # The write-path checks (`writepath.py`): judged by the register's
    # answer, not by what the inverter does.
    "backup mode write path": (BACKUP_MODE.field,),
    "load control write path": (LOAD_ENABLE.field, LOAD_MODE.field),
    "weekend discharge enable write path": (WEEKEND_DISCHARGE.field,),
    "forced-charging window 2 encoding": tuple(probe.field for probe in WINDOW_2),
    "EMS mode options": (EMS_MODE.field,),
    "feed-in ratio write": (
        EXPORT_MODE.field,
        FEED_IN_RATIO.field,
        "export_power_limit",
    ),
    **{bound_check(probe.field): (probe.field,) for probe in bounded_probes()},
}

#: The checks judged by a register's answer rather than by power: a write
#: taken, refused, or read back. Every one needs nothing but a run.
WRITE_PATH_CHECKS: frozenset[str] = frozenset(
    {
        "backup mode write path",
        "load control write path",
        "weekend discharge enable write path",
        "forced-charging window 2 encoding",
        "EMS mode options",
        "feed-in ratio write",
        *(bound_check(probe.field) for probe in bounded_probes()),
    }
)

#: The name a revision covers the whole readback walk by.
READBACK = "readback"

#: The name the restart's revision goes by (`ledger.RESTART`).
RESTART = "restart"

#: Which revision of its logic each check runs. **Raise a check's number with
#: any change that could change its verdict**: a kept run from an older
#: revision no longer counts as established for that check, so after an
#: update the integration measures that check again, and only that one. A run
#: from before this table counts as revision 1 throughout
#: (`ledger.run_revision`). `tests/test_capability_ledger.py` holds the keys
#: to `EFFECT_FIELDS`.
CHECK_REVISIONS: dict[str, int] = {
    # Every check judged by power or by a state went up one together, and the
    # numbers below carry it without each saying so: a read that was lost left
    # the poll before in its place, and that counted as a sample. So a window
    # read through contention repeated the one before it (`NO_EFFECT`), a
    # charge stayed "held" on a stale value (the heartbeat's `CONFIRMED`), a
    # wake last read in its first seconds was "still in standby" at its end,
    # and a scan was "not seen" by readings that all came after it. A lost
    # read is no sample now (`base._now`), and too few are `INCONCLUSIVE`.
    # 2: a write refused through a dongle, or a link not
    # known to be a cable, read as `REFUSED`, established; a busy WiNet-S
    # refuses writes it would take. Now `INCONCLUSIVE` (`DONGLE_REFUSAL`).
    READBACK: 2,
    RESTART: 1,
    # 2: a battery already charging (or discharging) at or
    # above the command, and holding there, read as `NO_EFFECT` -- established,
    # so never asked again. It is now not measured.
    # 3: a battery slow to turn from discharging to charging
    # read as `NO_EFFECT`. It now has `FORCED_START_WAIT`, and the command's
    # words are read back first.
    # 4: on an inverter back in Starting minutes after a
    # firmware update it read as `NO_EFFECT`. Now `INCONCLUSIVE`.
    # 5: a battery that stayed where it was, a tenth of the
    # command or its size the other way, read as a decade or a sign finding.
    # 7: a battery already within the tolerance of the command, staying
    # there, read as `CONFIRMED`. It is now not measured.
    # 8: one that landed on the command, clear of both its neighbours, read as
    # drift where the house before and after differed. Now `CONFIRMED`.
    "forced charge": 8,
    # 3: at the backup reserve with backup mode on the battery
    # gives nothing, which read as `NO_EFFECT`, established. Now not tried.
    # 4 and 5, as the forced charge's 3 and 4.
    # 6, as the forced charge's 5; 8 and 9, as its 7 and 8.
    "forced discharge": 9,
    # 2, with the discharge windows and the discharging start threshold
    # below: a stop verdict compared the
    # absolute power, so a battery charging while a discharge was to stop (or
    # discharging while a charge was) read as power the inverter failed to
    # stop. `NO_EFFECT` counts as established, so the wrong answer would
    # never be asked again. The PV cut shares the branch, but PV power is
    # never negative, and keeps its evidence.
    # 3: `NO_EFFECT` on an inverter that was not running, on every check a
    # bracket judges: the forced charge's 4, for the others. Now
    # `INCONCLUSIVE` (the running state is read at the end of each bracket).
    # 5: a charge that came back a minute after the ceiling did read as drift.
    # The window after now waits for it (`CEILING_RECOVERY`).
    "charge ceiling": 5,
    # 2: a run that skipped the readback of 13074 left the
    # write scale unasked with feed-in limitation off, so the check divided by
    # ten on a firmware that stores the word as handed, and judged a cap a
    # tenth of the one it meant (125 W for 1250 W, measured).
    # 3, as the charge ceiling's 3.
    # 5: the decade window (`BracketSteps.DECADE_TOLERANCE`, which a cap
    # shares through `_decade`) narrowed from 0.35 to 0.25, so a cap measured
    # at 6.5-7.5 % or 12.5-13.5 % of itself (or 650-750 %, 1250-1350 %) read
    # as `EFFECT_SCALED`, a finding that outranks every later match. Now
    # "changed, but not to the value commanded".
    EXPORT_PV: 5,
    # Split off `EXPORT_PV`, with its number (`ledger.run_revision`).
    EXPORT_DISCHARGE: 5,
    # Each one up, as the charge ceiling's 3. The site import limit also
    # judged a cap under a forced charge that had not taken. The charge
    # window's 2: a battery already charging, with no room left to start
    # anything, read as `NO_EFFECT`. It is now not measured.
    "PV generation cut": 3,
    "forced-charging window": 4,
    "discharge windows away from now": 4,
    # 4, as the export power limit's 5. A control its own run unlocked
    # (`unlock.py`) stays read-only until a run at 4 confirms it again.
    "site import limit": 4,
    "EMS heartbeat": 2,
    # 2: a 0xAA write that was lost, or a wake watched
    # through lost reads, read `NO_EFFECT` -- established, so never asked
    # again. Now `INCONCLUSIVE`.
    # 3: the wake was watched for 600 s, and an inverter that
    # took 664 s to leave standby read `NO_EFFECT`. Now 1200 s.
    "forced startup under low SoC": 4,
    # Each one up, as the charge ceiling's 3.
    "charging start threshold": 3,
    "discharging start threshold": 4,
    # 2, as `READBACK`: a refusal through a dongle read as
    # the register refusing writes, or as an EMS option the firmware lacks.
    **dict.fromkeys(WRITE_PATH_CHECKS, 2),
    # 2: a readback lost after the write read as a mismatch
    # (`NO_EFFECT`, established). Now `INCONCLUSIVE`.
    "forced-charging window 2 encoding": 2,
    # 2: the upper-bound check used to call any readback
    # word below the one written a clamp, without asking whether the stored
    # value was inside the bound. A register that rounds to its own step
    # stores less than it was given and still lands above the maximum, so a
    # bound the device does **not** enforce was recorded as enforced -- and
    # `CLAMPED` counts as established, so it would never be asked again.
    # Measured at a real house: 7374 W written, 7370 stored, bound 7274.
    # 3: a readback lost after the write read as a bound not
    # enforced (`NO_EFFECT`, established). Now `INCONCLUSIVE`.
    # 4: a value refused through a dongle read as the bound
    # enforced (`CONFIRMED`). Now `INCONCLUSIVE` (`DONGLE_REFUSAL`).
    **dict.fromkeys((bound_check(probe.field) for probe in bounded_probes()), 4),
    # 2: 100 % is 13074's maximum, not the rating, and the
    # ratio may read back a step lower, so a write that worked read as
    # `NO_EFFECT`; so did a readback that was lost or a dongle's cache. The
    # last two are `INCONCLUSIVE` now.
    "feed-in ratio write": 2,
    "global MPP scan": 2,
    "inverter clock": 1,
}

#: Every field the readback walk writes and checks by raw word.
WRITTEN: frozenset[str] = frozenset(probe.field for probe in PROBES)

#: Every field a behavioural check writes.
WATCHED: frozenset[str] = frozenset(
    field for fields in EFFECT_FIELDS.values() for field in fields
)
