"""Which fields the procedure writes, and how it judges each write.

A field the readback walk writes (`PROBES`) is judged by its raw word against
the specification's scale. A field a behavioural check writes is judged by
what the inverter does. This module names the second set, check by check, from
the same `Probe` tables the checks write through, so a page that says what the
procedure covers cannot drift from what it does.
"""

from __future__ import annotations

from .procedure import (
    BACKUP_MODE,
    CHARGE_WINDOW,
    DISCHARGE_WINDOW,
    EMS_HEARTBEAT,
    EMS_MODE,
    EXPORT_MODE,
    FORCED_CMD,
    FORCED_STARTUP,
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

#: The forced charge and discharge write the EMS mode, the command and the
#: forced power; every battery check below runs through them.
_FORCED = (
    EMS_MODE.field,
    FORCED_CMD.field,
    "battery_forced_charge_discharge_power",
)

#: Behavioural check name (`EffectResult.check`) to the fields it writes.
EFFECT_FIELDS: dict[str, tuple[str, ...]] = {
    "forced charge": _FORCED,
    "forced discharge": _FORCED,
    "charge ceiling": (*_FORCED, "battery_max_soc"),
    "export power limit": (EXPORT_MODE.field, "export_power_limit"),
    "PV generation cut": (PV_CUT.field,),
    "forced-charging window": tuple(probe.field for probe in CHARGE_WINDOW),
    "discharge windows away from now": tuple(probe.field for probe in DISCHARGE_WINDOW),
    "site import limit": (*_FORCED, IMPORT_LIMIT.field),
    "EMS heartbeat": (*_FORCED, EMS_HEARTBEAT.field),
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
    # 2 since 2026-12-13: a write refused through a dongle, or a link not
    # known to be a cable, read as `REFUSED`, established; a busy WiNet-S
    # refuses writes it would take. Now `INCONCLUSIVE` (`DONGLE_REFUSAL`).
    READBACK: 2,
    RESTART: 1,
    # 2 since 2026-11-29: a battery already charging (or discharging) at or
    # above the command, and holding there, read as `NO_EFFECT` -- established,
    # so never asked again. It is now not measured.
    "forced charge": 2,
    # 3 since 2026-12-10: at the backup reserve with backup mode on the battery
    # gives nothing, which read as `NO_EFFECT`, established. Now not tried.
    "forced discharge": 3,
    # 2 since 2026-11-21, with the two below: a stop verdict compared the
    # absolute power, so a battery charging while a discharge was to stop (or
    # discharging while a charge was) read as power the inverter failed to
    # stop. `NO_EFFECT` counts as established, so the wrong answer would
    # never be asked again. The PV cut shares the branch, but PV power is
    # never negative, and keeps its evidence.
    "charge ceiling": 2,
    # 2 since 2026-11-24: a run that skipped the readback of 13074 left the
    # write scale unasked with feed-in limitation off, so the check divided by
    # ten on a firmware that stores the word as handed, and judged a cap a
    # tenth of the one it meant (125 W for 1250 W, measured).
    "export power limit": 2,
    "PV generation cut": 1,
    "forced-charging window": 2,
    "discharge windows away from now": 2,
    "site import limit": 1,
    "EMS heartbeat": 1,
    # 2 since 2026-12-01: a 0xAA write that was lost, or a wake watched
    # through lost reads, read `NO_EFFECT` -- established, so never asked
    # again. Now `INCONCLUSIVE`.
    # 3 since 2026-12-19: the wake was watched for 600 s, and an inverter that
    # took 664 s to leave standby read `NO_EFFECT`. Now 1200 s.
    "forced startup under low SoC": 3,
    "charging start threshold": 1,
    "discharging start threshold": 2,
    # 2 since 2026-12-13, as `READBACK`: a refusal through a dongle read as
    # the register refusing writes, or as an EMS option the firmware lacks.
    **dict.fromkeys(WRITE_PATH_CHECKS, 2),
    # 2 since 2026-12-01: a readback lost after the write read as a mismatch
    # (`NO_EFFECT`, established). Now `INCONCLUSIVE`.
    "forced-charging window 2 encoding": 2,
    # 2 since 2026-11-17: the upper-bound check used to call any readback
    # word below the one written a clamp, without asking whether the stored
    # value was inside the bound. A register that rounds to its own step
    # stores less than it was given and still lands above the maximum, so a
    # bound the device does **not** enforce was recorded as enforced -- and
    # `CLAMPED` counts as established, so it would never be asked again.
    # Measured at a real house: 7374 W written, 7370 stored, bound 7274.
    # 3 since 2026-12-01: a readback lost after the write read as a bound not
    # enforced (`NO_EFFECT`, established). Now `INCONCLUSIVE`.
    # 4 since 2026-12-13: a value refused through a dongle read as the bound
    # enforced (`CONFIRMED`). Now `INCONCLUSIVE` (`DONGLE_REFUSAL`).
    **dict.fromkeys((bound_check(probe.field) for probe in bounded_probes()), 4),
}

#: Every field the readback walk writes and checks by raw word.
WRITTEN: frozenset[str] = frozenset(probe.field for probe in PROBES)

#: Every field a behavioural check writes.
WATCHED: frozenset[str] = frozenset(
    field for fields in EFFECT_FIELDS.values() for field in fields
)
