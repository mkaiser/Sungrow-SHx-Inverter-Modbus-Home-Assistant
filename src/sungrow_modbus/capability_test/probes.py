"""The registers a run touches, and the ones it deliberately does not.

Each `Probe` carries the scale typed by hand from the specification, never read
from the library's own fields.
"""

from __future__ import annotations

from typing import NamedTuple

from ..const import MODE_ENABLED
from ..hybrid_inverter.capabilities import Capability
from ..hybrid_inverter.derived import EXTERNAL_EMS, VPP
from .states import START_WORD, STOP_WORD


class Probe(NamedTuple):
    """One control, and everything needed to test it without trusting it.

    `spec_units_per_count` is the load-bearing field and the only one that is
    not derived: it is typed by hand from V1.1.11, cited in the comment beside
    each row, and compared against the register map by a test rather than read
    from it. If it were taken from `field.scale` this whole module would be
    checking that a number equals itself.

    The bounds mirror `scripts/generate/tables/writes.py` exactly, which a test asserts.
    That duplication is deliberate: the library cannot import a file from
    `scripts/`, and a table two copies of which are kept equal by a test beats a
    module that only works inside a checkout.
    """

    field: str
    component: str
    spec_register: int
    spec_units_per_count: float
    unit: str
    minimum: float = 0.0
    maximum: float = 0.0
    step: float = 1.0
    minimum_field: str | None = None
    maximum_field: str | None = None
    maximum_from_battery: bool = False
    exact: tuple[int, ...] = ()
    """Legal words for an enumeration. Non-empty means there is no scale
    question here at all: the check is word equality, and a value outside this
    tuple is never written."""
    requires: Capability | None = None
    preferred: float | None = None
    """A probe value chosen by hand where the arithmetic would pick a worse
    one. Still validated against the admissibility rules, never trusted."""
    raw_only: bool = False
    """Written as a raw word to its register, never through the field. For
    registers the library maps read only -- outside Sungrow's document, so
    the integration offers no control for them -- which the run may still
    write with leave, and must always be able to put back."""
    leave: str | None = None
    """The `Options` flag a run needs before this register is snapshotted at
    all. A register nothing will write is not worth a read, and a snapshot
    of it is a restore of something never changed."""


#: The controls this procedure writes, safest first, in the order it writes
#: them. The order matters twice over: the readback phase walks it forwards, and
#: the restore keeps it but for what `restore.restore_order` moves.
PROBES: tuple[Probe, ...] = (
    # Spec reg 13059, U16, 0.0~50.0, **0.1 %** per count.
    #
    # Probe 3 %: raw 30, so a decade error either way lands inside 0..50 and is
    # therefore *measurable* rather than refused. It is also far below any
    # plausible state of charge, which is what keeps it from commanding a grid
    # charge -- see `_safe_soc_probe`.
    Probe(
        field="battery_min_soc",
        component="fast_holding",
        spec_register=13059,
        spec_units_per_count=0.1,
        unit="%",
        minimum=0,
        maximum=50,
        step=1,
        requires=Capability.BATTERY,
        preferred=3,
    ),
    # Spec reg 13058, U16, 50.0~100.0, **0.1 %** per count.
    #
    # No decade window exists: 10x50 is above 100 and 100/10 is below 50, so a
    # scale error here can only ever surface as an exception. The walk says
    # so in a note, because "matched" on this row means less than it does on
    # the others.
    Probe(
        field="battery_max_soc",
        component="fast_holding",
        spec_register=13058,
        spec_units_per_count=0.1,
        unit="%",
        minimum=50,
        maximum=100,
        step=1,
        requires=Capability.BATTERY,
        preferred=95,
    ),
    # Spec reg 13100, U16, 0~100, **1 % per count** -- whole percent, sitting
    # between two 0.1 % gauges. This is the trap the module exists for, and it
    # is the one register whose effect can never be observed at all: it governs
    # what the battery keeps back for a grid outage. Leg B is the only evidence
    # obtainable about it, ever.
    Probe(
        field="battery_reserved_soc_for_backup",
        component="fast_holding",
        spec_register=13100,
        spec_units_per_count=1,
        unit="%",
        minimum=0,
        maximum=100,
        step=1,
        requires=Capability.BATTERY,
        preferred=7,
    ),
    # Spec reg 33047, U16, **0.01 kW = 10 W per count**. The YAML's NOTE above
    # "Battery max charge power" says "scale=100" and its code says
    # `scale: 10`; the code is right and the parenthetical is an arithmetic
    # slip. Confirmed on hardware, which read `[20, 10]` as 200 W and 100 W.
    Probe(
        field="battery_max_charge_power",
        component="battery_power_limits",
        spec_register=33047,
        spec_units_per_count=10,
        unit="W",
        minimum=10,
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 33048, U16, 0.01 kW per count.
    Probe(
        field="battery_max_discharge_power",
        component="battery_power_limits",
        spec_register=33048,
        spec_units_per_count=10,
        unit="W",
        minimum=10,
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 13074, U16, **1 W per count**, bounds read from registers 5622
    # and 5623 because the inverter states them and a table would not.
    #
    # This stays 1 even though most firmware writes the register in tens of
    # watts, and the distinction is the whole point of leg B.
    # `spec_units_per_count` describes what the register **contains**, which
    # is watts: 10000 back against a 10000 W maximum. The decade lives on the
    # write side alone, where a multiplying firmware scales the word before
    # storing it; the run writes at the factor `export_scale` measured, so a
    # right 900 W write leaves the raw word at 900 and this row reads
    # `matched`, and a wrong one leaves 9000 or 90 and reads `SCALED`. Setting
    # this to 10 to "agree with the write scale" would make the run green
    # against a library that had gone wrong -- the exact tautology the column
    # exists to avoid.
    Probe(
        field="export_power_limit",
        component="fast_holding",
        spec_register=13074,
        spec_units_per_count=1,
        unit="W",
        minimum_field="export_power_limit_min",
        maximum_field="export_power_limit_max",
        step=100,
        preferred=600,
    ),
    # Spec reg 13052, U16, **1 W per count**, "0-100% of BDC rated power".
    #
    # The same quantity as 33047/33048 and a decade away from them in units.
    # The note above this field in `scripts/generate/tables/writes.py` names
    # that as exactly what a hand-typed table gets wrong, which is why it gets
    # both a two-point slope and a behavioural check.
    Probe(
        field="battery_forced_charge_discharge_power",
        component="fast_holding",
        spec_register=13052,
        spec_units_per_count=1,
        unit="W",
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 33149 and 33150, 10 W per count, **undocumented in V1.1.11**.
    # The scale is the YAML's, field-proven over years rather than specified,
    # and the reference SH10RT reads 200 W and 100 W. Probed low so that a
    # threshold left high by a failed restore cannot stop a charge starting.
    Probe(
        field="battery_charging_start_power",
        component="battery_start_power",
        spec_register=33149,
        spec_units_per_count=10,
        unit="W",
        minimum=0,
        maximum=1000,
        step=10,
        requires=Capability.BATTERY_START_POWER,
        preferred=60,
    ),
    Probe(
        field="battery_discharging_start_power",
        component="battery_start_power",
        spec_register=33150,
        spec_units_per_count=10,
        unit="W",
        minimum=0,
        maximum=1000,
        step=10,
        requires=Capability.BATTERY_START_POWER,
        preferred=80,
    ),
)

#: The two enumerations the effect phase drives. Not in `PROBES`, because they
#: are not scale questions and must never be written by the readback walk: one
#: of them makes the inverter *do* something, and it is written only inside the
#: forced charge check, only after the power beside it has been verified.
EMS_MODE = Probe(
    field="ems_mode_selection_raw",
    component="fast_holding",
    spec_register=13050,
    spec_units_per_count=1,
    unit="",
    exact=(0, 2, 3, 4),
)
FORCED_CMD = Probe(
    field="battery_forced_charge_discharge_cmd_raw",
    component="fast_holding",
    spec_register=13051,
    spec_units_per_count=1,
    unit="",
    exact=(0xAA, 0xBB, 0xCC),
    requires=Capability.BATTERY,
)
EXPORT_MODE = Probe(
    field="export_power_limit_mode_raw",
    component="fast_holding",
    spec_register=13087,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
#: Register 13088, the feed-in limitation ratio, 0.1 % of 13074's maximum per
#: count. V1.1.17: with 13074 also set, "the value of this tag takes
#: precedence", and on P023 it follows 13074 as a share of that maximum
#: (5623), which on a 5 kW inverter is 6020 W. Written only by the feed-in
#: ratio check (`writepath`), never by the readback walk, whose two points
#: would move the house's cap; with the export limit's leave, because a ratio
#: is an export cap too.
FEED_IN_RATIO = Probe(
    field="feed_in_limitation_ratio",
    component="fast_holding",
    spec_register=13088,
    spec_units_per_count=0.1,
    unit="%",
    raw_only=True,
    leave="enable_export_limit",
)
#: Register 31211, outside the specification (#554, #738): `0xAA` cuts PV,
#: `0x55` lets it run. An enumeration like the three above, written only by the
#: PV cut check and judged by what PV does, never by the readback walk.
PV_CUT = Probe(
    field="pv_generation_cut_raw",
    component="pv_generation_cut",
    spec_register=31211,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.PV_GENERATION_CUT,
)

#: Register 13017, V1.1.7's "Forced Startup Under Low SOC Standby": `0xAA`
#: wakes an inverter waiting in standby with the battery at its minimum and no
#: PV, `0x55` sends it back, and nothing else is taken (bar12, P023). Written
#: only by the forced startup check, a mode of its own because it needs the
#: one state every other check refuses to start in.
FORCED_STARTUP = Probe(
    field="forced_startup_under_low_soc_raw",
    component="fast_holding",
    spec_register=13017,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.FORCED_STARTUP,
    leave="forced_startup",
)
FORCED_STARTUP_ON = 0xAA
FORCED_STARTUP_OFF = 0x55

#: How long a woken inverter may take to report Running. Most take 3.5 to
#: 5.5 min, but mkaiser's SH10RT (P020, 2026-12-18) sat in Standby for 664 s
#: with 0xAA held and ran after 749 s, so well past that: a wait that ends too
#: early reads a slow wake as `NO_EFFECT`, which is never asked again.
FORCED_STARTUP_WAKE = 1200.0
#: How close to the end of that wait the running state must last have been
#: read for "still in standby" to be said of the end: one read early and then
#: a lost link saw the first seconds, not twenty minutes.
FORCED_STARTUP_LAST_READ = 30.0
#: How long it may take to go back to standby once 0x55 is written: ~20 s.
FORCED_STARTUP_SLEEP = 120.0

#: Snapshot words a register refuses to take back, and the word that restores
#: the same behaviour. **The one exception to restoring the snapshot's own
#: word**, and kept to exactly this: every SH-RT holds 13017 at 0 from the
#: factory, the register refuses 0 with exception 0x04, and 0 behaves as off,
#: which is `0x55`. The restore writes `0x55`, checks it by raw read, and says
#: so in its row; a word not listed here is restored as found or not at all.
RESTORE_EQUIVALENT: dict[str, dict[int, int]] = {
    FORCED_STARTUP.field: {0: FORCED_STARTUP_OFF},
}

#: The forced-charging schedule's registers the charge window check writes
#: (V1.1.16 33208-33214): the enable, the days, the first window and its
#: target. Counted in ones, so no scale question; snapshotted only with leave.
CHARGE_ENABLE = Probe(
    field="forced_charging_raw",
    component="forced_charging",
    spec_register=33208,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.FORCED_CHARGING,
    leave="charge_window",
)
CHARGE_WINDOW: tuple[Probe, ...] = (
    CHARGE_ENABLE,
    *(
        Probe(
            field=field,
            component="forced_charging",
            spec_register=register,
            spec_units_per_count=1,
            unit=unit,
            requires=Capability.FORCED_CHARGING,
            leave="charge_window",
        )
        for field, register, unit in (
            ("forced_charging_days_raw", 33209, ""),
            ("forced_charging_start_1_hour", 33210, "h"),
            ("forced_charging_start_1_minute", 33211, "min"),
            ("forced_charging_end_1_hour", 33212, "h"),
            ("forced_charging_end_1_minute", 33213, "min"),
            ("forced_charging_target_soc_1", 33214, "%"),
        )
    ),
)

#: 33209's word for every day, the days the charge window check opens a window
#: on. Every house measured holds it already; one that does is not written it.
CHARGE_EVERY_DAY = 1

#: Both discharge schedules' windows (#785): weekday 33151-33158, weekend
#: 33180-33187, outside Sungrow's document and read only in the library, so
#: written and put back by raw word. The weekend enable (33179) is never
#: written: the check moves every window, whichever day's applies.
DISCHARGE_WINDOW: tuple[Probe, ...] = tuple(
    Probe(
        field=f"{day}_discharge_{part}_{number}_{unit}",
        component=f"discharge_{day}",
        spec_register=base + 4 * (number - 1) + offset,
        spec_units_per_count=1,
        unit="h" if unit == "hour" else "min",
        requires=Capability.DISCHARGE_SCHEDULE,
        raw_only=True,
        leave="discharge_window",
    )
    for day, base in (("weekday", 33151), ("weekend", 33180))
    for number in (1, 2)
    for offset, (part, unit) in enumerate(
        (("start", "hour"), ("start", "minute"), ("end", "hour"), ("end", "minute"))
    )
)

#: Register 32998, the site import power limit (discussion #546), outside
#: Sungrow's document: a cap on grid import, 0.01 kW per count. Written and
#: put back by raw word, and only by the import limit check, under a forced
#: charge it commands itself; the integration's number is gated per watched
#: firmware (`Capability.SITE_IMPORT_LIMIT_CONTROL`).
IMPORT_LIMIT = Probe(
    field="site_import_power_limit",
    component="site_import_limit",
    spec_register=32998,
    spec_units_per_count=0.01,
    unit="kW",
    requires=Capability.BATTERY,
    raw_only=True,
    leave="import_limit",
)

#: Register 13080, the External EMS heartbeat: the seconds left before the
#: inverter leaves External EMS for self-consumption by itself. Written only by
#: the EMS heartbeat check. **Not snapshotted and not restored**, so not among
#: `ENUMERATIONS`: outside External EMS and VPP it holds nothing and reads 0,
#: what writing that 0 does was never measured, and putting the EMS mode back
#: is what clears it.
EMS_HEARTBEAT = Probe(
    field="ems_heartbeat",
    component="fast_holding",
    spec_register=13080,
    spec_units_per_count=1,
    unit="s",
    requires=Capability.BATTERY,
)

#: The registers the write-path checks write (`writepath.py`): each written
#: only with its own word, or, for the second window, while the schedule is
#: off; never through the readback walk.
BACKUP_MODE = Probe(
    field="backup_mode_raw",
    component="fast_holding",
    spec_register=13075,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
LOAD_ENABLE = Probe(
    field="load_adjustment_mode_enable_raw",
    component="fast_holding",
    spec_register=13011,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
LOAD_MODE = Probe(
    field="load_adjustment_mode_selection_raw",
    component="fast_holding",
    spec_register=13002,
    spec_units_per_count=1,
    unit="",
    exact=(0, 1, 2, 3),
)
#: Register 33179, outside Sungrow's document (#785): whether the weekend's
#: discharge windows apply. Read only in the library, so written by raw word,
#: and like the windows beside it only with their leave.
WEEKEND_DISCHARGE = Probe(
    field="weekend_discharge_raw",
    component="discharge_weekend",
    spec_register=33179,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.DISCHARGE_SCHEDULE,
    raw_only=True,
    leave="discharge_window",
)
#: The second forced-charging window, with the charge window's leave: the
#: schedule is not read without it. Its check writes nothing unless the
#: enable reads off, when no window can start a charge.
WINDOW_2_ENABLE = CHARGE_ENABLE
WINDOW_OFF = 0x55
WINDOW_2: tuple[Probe, ...] = (
    Probe(
        field="forced_charging_days_raw",
        component="forced_charging",
        spec_register=33209,
        spec_units_per_count=1,
        unit="",
        exact=(0, 1),
        requires=Capability.FORCED_CHARGING,
        leave="charge_window",
    ),
    *(
        Probe(
            field=field,
            component="forced_charging",
            spec_register=register,
            spec_units_per_count=1,
            unit=unit,
            minimum=0,
            maximum=maximum,
            requires=Capability.FORCED_CHARGING,
            leave="charge_window",
        )
        for field, register, unit, maximum in (
            ("forced_charging_start_2_hour", 33215, "h", 23),
            ("forced_charging_start_2_minute", 33216, "min", 59),
            ("forced_charging_end_2_hour", 33217, "h", 23),
            ("forced_charging_end_2_minute", 33218, "min", 59),
            ("forced_charging_target_soc_2", 33219, "%", 100),
        )
    ),
)
#: The EMS mode's documented options (the integration's select).
EMS_OPTIONS: tuple[int, ...] = EMS_MODE.exact

#: Numbers whose upper bound is not probed. The backup reserve's maximum is
#: 100 %, and a reserve a step above it is safe only under a battery above
#: 100 %, which no house has; 13074's write scale differs by firmware and has
#: its own refusal probe (`export_scale`).
UNBOUNDED = frozenset({"battery_reserved_soc_for_backup", "export_power_limit"})


def bounded_probes() -> tuple[Probe, ...]:
    """Return the numbers whose upper bound the write-path checks probe."""
    return tuple(probe for probe in PROBES if probe.field not in UNBOUNDED)


def bound_check(field: str) -> str:
    """Return the name of the upper-bound check of `field`."""
    return f"upper bound of {field}"


def _once(*probes: Probe) -> tuple[Probe, ...]:
    """Return the probes, each field once: both windows name the days."""
    seen: dict[str, Probe] = {}
    for probe in probes:
        seen.setdefault(probe.field, probe)
    return tuple(seen.values())


#: Every enumeration the run snapshots, restores and never walks. The import
#: limit is not one, but it is snapshotted, restored and never walked the same
#: way.
ENUMERATIONS: tuple[Probe, ...] = _once(
    EMS_MODE,
    FORCED_CMD,
    EXPORT_MODE,
    FEED_IN_RATIO,
    PV_CUT,
    *CHARGE_WINDOW,
    *DISCHARGE_WINDOW,
    IMPORT_LIMIT,
    FORCED_STARTUP,
    BACKUP_MODE,
    LOAD_ENABLE,
    LOAD_MODE,
    WEEKEND_DISCHARGE,
    *WINDOW_2,
)

EMS_FORCED = 2
EMS_EXTERNAL = EXTERNAL_EMS
#: The EMS modes another controller runs the inverter in: External EMS, VPP.
EMS_CONTROLLED = frozenset({EXTERNAL_EMS, VPP})
FORCE_CHARGE = 0xAA
FORCE_DISCHARGE = 0xBB
FORCE_STOP = 0xCC
MODE_ON = MODE_ENABLED
# There is deliberately no MODE_OFF or EMS_SELF_CONSUMPTION constant. Nothing
# here restores a register to a *default*; it restores the value the snapshot
# found, which is not the same thing and is the only version that is safe. A
# named default is an invitation to write the other one.

#: Writable registers this procedure deliberately does not probe, and why.
#:
#: A test requires every name in `scripts/generate/tables/writes.py`'s writable set to
#: be either in `PROBES` or in here, so a control added to the integration cannot
#: quietly escape the procedure -- it fails the suite until somebody decides which of
#: the two it is.
NOT_PROBED: dict[str, str] = {
    # The managed wallbox's block: its own test writes it, judged by the car
    # (`sungrow_modbus.wallbox.managed_test`), from the wallbox's entry.
    "ev_charger_charging_raw": (
        "starts and stops somebody's car; written by the managed wallbox test, "
        "which judges it by what the car draws, never by this walk"
    ),
    "ev_charger_mode_raw": (
        "a mode change can end a charging session; written by the managed "
        "wallbox test, which puts the house back, never by this walk"
    ),
    "ev_charger_user_current": (
        "taken only in user-defined mode, and judged by what the car draws; "
        "written by the managed wallbox test, never by this walk"
    ),
    "ev_charger_grid_purchase_raw": (
        "decides whether a car charges from the grid; no check writes it yet, "
        "and the app's switch was watched moving it both ways"
    ),
    "backup_mode_raw": (
        "a mode flag with no scale to get wrong, and turning it on changes what "
        "happens to the house in an outage; the backup mode write path check "
        "writes it only with its own word"
    ),
    "load_adjustment_mode_enable_raw": (
        "a mode flag with no scale to get wrong, and it switches a real load; "
        "the load control write path check writes it only with its own word"
    ),
    "load_adjustment_mode_selection_raw": (
        "an enumeration with no scale to get wrong, and each option changes what "
        "the load output does; written only with its own word"
    ),
    "export_power_limit_mode_raw": (
        "written only when the run was given leave to enable export limiting, "
        "and then only to put it back"
    ),
    "ems_mode_selection_raw": (
        "written by the forced charge check and, one option at a time put back "
        "at once, by the EMS mode options check; not by the readback walk"
    ),
    "battery_forced_charge_discharge_cmd_raw": (
        "written by the forced charge check, not by the readback walk"
    ),
    "pv_generation_cut_raw": (
        "a mode flag with no scale to get wrong, written only by the PV cut "
        "check, which judges it by what PV does"
    ),
    "forced_startup_under_low_soc_raw": (
        "a switch with no scale to get wrong, written only by the forced startup "
        "check, with leave, which judges it by whether the inverter wakes"
    ),
    "global_mpp_scan_raw": (
        "a command, not a setting: 0xAA starts one scan and the inverter "
        "writes 0x55 back itself, so a readback proves nothing; written only by "
        "the global MPP scan check, which judges it by the trackers' voltage"
    ),
    "ems_heartbeat": (
        "a countdown in whole seconds, so a readback never matches the word "
        "written and there is no scale to get wrong; written only by the EMS "
        "heartbeat check, with leave, which judges it by when the charge ends"
    ),
    # Register 32998: a readback cannot show its scale wrong, because a cap
    # written as 10x is still accepted up to 5000 -- only what import does can.
    "site_import_power_limit": (
        "written only by the site import limit check, with leave, by raw word, "
        "under a forced charge it commands itself and judges by grid import"
    ),
    # The forced-charging schedule (V1.1.16 33208-33219). Every register in it
    # counts in ones, hours, minutes or whole percent, so there is no scale
    # for a readback to catch; and a window written into it can start the
    # battery charging from the grid at the time it names.
    **dict.fromkeys(
        (
            "forced_charging_raw",
            "forced_charging_days_raw",
            "forced_charging_target_soc_1",
            "forced_charging_target_soc_2",
            *(
                f"forced_charging_{part}_{window}_{unit}"
                for window in (1, 2)
                for part in ("start", "end")
                for unit in ("hour", "minute")
            ),
        ),
        "part of the forced-charging schedule: counted in ones with no scale to "
        "get wrong; written only with the charge window's leave, by its check "
        "or, while the schedule is off, the window 2 encoding check, because a "
        "window written into it can charge from the grid",
    ),
    # The discharge schedule (33151-33158 weekday, 33179-33187 weekend, in no
    # Sungrow document). Hours, minutes and one mode flag: counted in ones,
    # with no scale a readback could catch. A window written into it decides
    # when the battery is allowed to discharge, so the house pays for a wrong
    # one at the next peak.
    **dict.fromkeys(
        (
            "weekend_discharge_raw",
            *(
                f"{days}_discharge_{part}_{window}_{unit}"
                for days in ("weekday", "weekend")
                for window in (1, 2)
                for part in ("start", "end")
                for unit in ("hour", "minute")
            ),
        ),
        "part of the discharge schedule: counted in ones with no scale to get "
        "wrong; written only by the discharge window check, which moves every "
        "window away from now and judges by the battery stopping, because a "
        "window written into it decides when the battery may discharge",
    ),
}


#: The start/stop register, wearing a `Probe` so the same write helper covers it.
#: Not in `PROBES`, and outside the polled tiers: it is hand-written in
#: `components.InverterControl` because nothing reads it, and it is the one
#: register in the map that turns the inverter off.
START_WORD_PROBE = Probe(
    field="start_stop",
    component="control",
    spec_register=13000,
    spec_units_per_count=1,
    unit="",
    exact=(STOP_WORD, START_WORD),
)

#: Register 30230, outside Sungrow's document (#819): 0xAA starts one global
#: MPP scan and the inverter writes 0x55 back itself, so there is nothing to
#: put back and a readback proves nothing. Written only by the "global MPP
#: scan" check, which judges it by the trackers' voltage
#: (`effects_scan.ScanSteps`).
GLOBAL_MPP_SCAN = Probe(
    field="global_mpp_scan_raw",
    component="global_mpp_scan",
    spec_register=30230,
    spec_units_per_count=1,
    unit="",
    exact=(0xAA,),
    requires=Capability.GLOBAL_MPP_SCAN,
)
GLOBAL_MPP_SCAN_START = 0xAA

#: What a run writes with no word in its snapshot, and why that is safe: the
#: start goes out until the inverter is seen running (`Snapshot.stopped_at`),
#: leaving External EMS clears the heartbeat (`EMS_HEARTBEAT`), and the
#: inverter ends a global MPP scan by itself (`GLOBAL_MPP_SCAN`). Any other
#: control without one is never written (`base._withheld`).
NEVER_SNAPSHOTTED = frozenset(
    {START_WORD_PROBE.field, EMS_HEARTBEAT.field, GLOBAL_MPP_SCAN.field}
)
