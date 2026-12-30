"""Which feature sets a diagnosis found, and how far it tested each.

A feature set is what an owner thinks in -- *forced charging*, *the feed-in
limit* -- rather than a register: the controls that make it up, the
capability that gates them, and the parts of the capability test that judge
them. `feature_report` reads a finished diagnosis document and gives each set
one state, from the strongest evidence the document holds:

* **confirmed** -- a write was read back as written over a cable, or the
  inverter did as it was told while a behavioural check watched;
* **wrong scale** -- a write landed off by a decade, or acted on a value that
  was, or ran the wrong way: a finding, not a failure of the run;
* **write refused** -- the device answered a write with an exception; through
  a dongle, one that settles nothing (`model.SETTLES_NOTHING`: a busy WiNet-S
  answers 0x04 to writes it forwards in other minutes) is *inconclusive*;
* **inconclusive** -- tested, and nothing settled it either way;
* **switched off** -- its only check is a step the owner had not allowed for
  the run (`ALLOWED_BY`, the block's `not_allowed`);
* **readable** -- its registers answered, and nothing wrote to them;
* **not available** -- the integration does not grant its capability here;
* **not read** -- nothing in the document speaks for it.

The rules are the ones the rest of the evidence follows. A readback through a
WiNet-S is no evidence, because a dongle answers a written register stale; a
value that did not read is not a refusal; a simulator's or a dry run's block
settles nothing. The report is computed from the document alone, so any reader
can recompute it, and it is recomputed whenever a block is attached.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .addresses import field_address
from .capability_test import probes, verdicts
from .capability_test.coverage import CLOCK_FIELDS, effect_check
from .diagnosis_document import capability_test_block
from .hybrid_inverter.capabilities import Capability
from .model import SETTLES_NOTHING

CONFIRMED = "confirmed"
WRONG_SCALE = "wrong scale"
REFUSED = "write refused"
INCONCLUSIVE = "inconclusive"
SWITCHED_OFF = "switched off"
READABLE = "readable"
NOT_AVAILABLE = "not available"
NOT_READ = "not read"

#: Every state, in the order a summary lists them. Which state a set settles
#: on is `_strongest`'s: there a finding outranks a confirmation.
STATES: tuple[str, ...] = (
    CONFIRMED,
    WRONG_SCALE,
    REFUSED,
    INCONCLUSIVE,
    SWITCHED_OFF,
    READABLE,
    NOT_AVAILABLE,
    NOT_READ,
)

#: Readback verdicts that are a finding about the scale.
_SCALE_FINDINGS = frozenset({verdicts.SCALED, verdicts.SLOPE_WRONG, verdicts.OFF_BY})
#: Effect verdicts that are a finding about the scale or the direction.
_EFFECT_FINDINGS = frozenset({verdicts.EFFECT_SCALED, verdicts.SIGN_INVERTED})
#: Verdicts that say a test ran and settled nothing.
_UNSETTLED = frozenset(
    {
        verdicts.UNCHANGED,
        verdicts.CLAMPED,
        verdicts.DROPPED,
        verdicts.NO_EFFECT,
        verdicts.INCONCLUSIVE,
    }
)


#: Checks that write several options and are refused where the inverter lacks
#: one of them, which does not refuse the feature: its other checks decide.
_PARTIAL = frozenset({"EMS mode options"})


@dataclass(frozen=True)
class FeatureSet:
    """One thing an owner can do with the inverter, as the diagnosis sees it."""

    key: str
    name: str
    #: The fields its entities read and write.
    fields: tuple[str, ...]
    #: The capability that gates it, None where nothing does.
    requires: Capability | None = None
    #: Behavioural checks (`EffectResult.check`) that judge it.
    checks: tuple[str, ...] = ()
    #: Whether the restart (start/stop) judges it.
    restart: bool = False


_FORCED_CHARGING_FIELDS = tuple(
    f"forced_charging_{part}_{window}_{unit}"
    for window in (1, 2)
    for part in ("start", "end")
    for unit in ("hour", "minute")
)

#: The feature sets whose only test is a step the owner has to allow, by that
#: step's `Options` field. A run without that leave leaves the set *switched
#: off*, not merely readable: the step was not done, rather than done with
#: nothing to write. Export limiting is not here: without its leave the step
#: still runs where limitation is already on.
ALLOWED_BY: dict[str, str] = {
    "pv_cut": "cut_pv",
    "forced_charging_schedule": "charge_window",
    "discharge_schedule": "discharge_window",
    "site_import_limit": "import_limit",
    "ems_heartbeat": "ems_heartbeat",
    "clock": "clock",
}

FEATURE_SETS: tuple[FeatureSet, ...] = (
    FeatureSet(
        "forced_charge_discharge",
        "Forced charge and discharge",
        (
            "ems_mode_selection_raw",
            "battery_forced_charge_discharge_cmd_raw",
            "battery_forced_charge_discharge_power",
        ),
        Capability.BATTERY,
        (
            "forced charge",
            "forced discharge",
            "EMS mode options",
            probes.bound_check("battery_forced_charge_discharge_power"),
        ),
    ),
    FeatureSet(
        "battery_soc_limits",
        "Battery state-of-charge limits",
        ("battery_min_soc", "battery_max_soc", "battery_reserved_soc_for_backup"),
        Capability.BATTERY,
        (
            "charge ceiling",
            probes.bound_check("battery_min_soc"),
            probes.bound_check("battery_max_soc"),
        ),
    ),
    FeatureSet(
        "battery_power_limits",
        "Battery power limits",
        ("battery_max_charge_power", "battery_max_discharge_power"),
        Capability.BATTERY,
        (
            probes.bound_check("battery_max_charge_power"),
            probes.bound_check("battery_max_discharge_power"),
        ),
    ),
    FeatureSet(
        "battery_start_power",
        "Battery start thresholds",
        ("battery_charging_start_power", "battery_discharging_start_power"),
        Capability.BATTERY_START_POWER,
        (
            "charging start threshold",
            "discharging start threshold",
            probes.bound_check("battery_charging_start_power"),
            probes.bound_check("battery_discharging_start_power"),
        ),
    ),
    FeatureSet(
        "export_limit",
        "Feed-in limit",
        ("export_power_limit_mode_raw", "export_power_limit"),
        None,
        ("export power limit", "export power limit under a discharge"),
    ),
    # Not a control yet: whether 13088 stores a ratio as handed and 13074
    # follows it, for the wanted list (wiki: register-13074).
    FeatureSet(
        "feed_in_ratio",
        "Feed-in ratio",
        ("feed_in_limitation_ratio",),
        None,
        ("feed-in ratio write",),
    ),
    FeatureSet(
        "pv_cut",
        "Cut PV generation",
        ("pv_generation_cut_raw",),
        Capability.PV_GENERATION_CUT,
        ("PV generation cut",),
    ),
    FeatureSet(
        "global_mpp_scan",
        "Global MPP scan",
        ("global_mpp_scan_raw",),
        Capability.GLOBAL_MPP_SCAN,
        ("global MPP scan",),
    ),
    FeatureSet(
        "forced_charging_schedule",
        "Forced-charging schedule",
        (
            "forced_charging_raw",
            "forced_charging_days_raw",
            "forced_charging_target_soc_1",
            "forced_charging_target_soc_2",
            *_FORCED_CHARGING_FIELDS,
        ),
        Capability.FORCED_CHARGING,
        ("forced-charging window", "forced-charging window 2 encoding"),
    ),
    FeatureSet(
        "discharge_schedule",
        "Discharge schedules",
        (
            *(probe.field for probe in probes.DISCHARGE_WINDOW),
            probes.WEEKEND_DISCHARGE.field,
        ),
        Capability.DISCHARGE_SCHEDULE,
        ("discharge windows away from now", "weekend discharge enable write path"),
    ),
    FeatureSet(
        "site_import_limit",
        "Site import limit",
        (probes.IMPORT_LIMIT.field,),
        Capability.BATTERY,
        ("site import limit",),
    ),
    FeatureSet(
        "ems_heartbeat",
        "External EMS heartbeat",
        (probes.EMS_HEARTBEAT.field,),
        Capability.BATTERY,
        ("EMS heartbeat",),
    ),
    FeatureSet(
        "clock",
        "Inverter clock",
        CLOCK_FIELDS,
        Capability.CLOCK,
        ("inverter clock",),
    ),
    FeatureSet(
        "forced_startup",
        "Low-SoC standby",
        (probes.FORCED_STARTUP.field,),
        Capability.FORCED_STARTUP,
        ("forced startup under low SoC",),
    ),
    FeatureSet(
        "backup_mode",
        "Backup mode",
        ("backup_mode_raw",),
        None,
        ("backup mode write path",),
    ),
    FeatureSet(
        "load_adjustment",
        "Load control",
        ("load_adjustment_mode_enable_raw", "load_adjustment_mode_selection_raw"),
        None,
        ("load control write path",),
    ),
    FeatureSet(
        "start_stop",
        "Stop and start",
        (probes.START_WORD_PROBE.field,),
        restart=True,
    ),
)


def _block(document: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return the capability test block, under either schema's key, or {}."""
    return capability_test_block(document) or {}


def _evidence(block: Mapping[str, Any]) -> bool:
    """Whether a block's results speak for the device at all."""
    conditions = block.get("conditions") or {}
    return (
        bool(block)
        and not conditions.get("simulated")
        and not conditions.get("dry_run")
    )


def _dumped(dump: Mapping[str, Any], field: str) -> bool:
    """Whether the raw dump holds an answer for every word of a field.

    All ones is the inverter's word for a register it does not have: an SH-T
    answers 0xFFFF for the battery start power.
    """
    try:
        where = field_address(field)
    except KeyError:
        return False
    band = dump.get(where.space) or {}
    keys = [str(where.address + offset) for offset in range(where.length)]
    words = [band.get(key) for key in keys]
    return None not in words and any(word != 0xFFFF for word in words)


def _readable(document: Mapping[str, Any], fields: Sequence[str]) -> bool:
    """Whether any of the fields answered, decoded or in the raw dump.

    An answer, not a capability: a dongle answers 0 where the inverter has
    nothing, which is why a read alone never says more than *readable*.
    """
    values = (document.get("readings") or {}).get("values") or {}
    dump = document.get("register_dump") or {}
    return any(
        values.get(field) is not None or _dumped(dump, field) for field in fields
    )


#: How a refused write names its exception in a row's detail, for those that
#: settle nothing through a dongle.
_UNSETTLING = tuple(f"{error.__name__}:" for error in SETTLES_NOTHING)


def _settles_nothing(detail: object) -> bool:
    """Whether a refusal's detail names an exception that settles nothing."""
    return isinstance(detail, str) and detail.startswith(_UNSETTLING)


def _states(feature: FeatureSet, block: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Return (state, why) for every capability test result about one set."""
    direct = bool((block.get("conditions") or {}).get("direct_connection"))
    found: list[tuple[str, str]] = []
    for row in block.get("readback") or []:
        field = row.get("field")
        verdict = row.get("verdict")
        if field not in feature.fields or verdict in (None, verdicts.SKIPPED):
            continue
        if (
            verdict == verdicts.REFUSED
            and not direct
            and _settles_nothing(row.get("detail"))
        ):
            # Mike Grant's WiNet-S2 refused six writes with 0x04 that the same
            # registers took in other runs, and took their restores minutes
            # later (#786): through a dongle, 0x04 may be the dongle.
            found.append((INCONCLUSIVE, f"{field}: {verdict} through a dongle"))
        elif verdict == verdicts.REFUSED:
            found.append((REFUSED, f"{field}: {verdict}"))
        elif not direct:
            # A WiNet-S answers a written register stale: no readback through
            # one confirms or refutes anything.
            found.append((INCONCLUSIVE, f"{field}: read back through a dongle"))
        elif verdict == verdicts.MATCH:
            found.append((CONFIRMED, f"{field}: read back as written"))
        elif verdict in _SCALE_FINDINGS:
            found.append((WRONG_SCALE, f"{field}: {verdict}"))
        else:
            found.append((INCONCLUSIVE, f"{field}: {verdict}"))
    for effect in block.get("effects") or []:
        check = effect_check(effect)
        verdict = effect.get("verdict")
        if check not in feature.checks:
            continue
        if verdict == verdicts.CONFIRMED:
            found.append((CONFIRMED, f"{check}: {verdict}"))
        elif verdict in _EFFECT_FINDINGS:
            found.append((WRONG_SCALE, f"{check}: {verdict}"))
        elif verdict == verdicts.REFUSED and direct and check not in _PARTIAL:
            found.append((REFUSED, f"{check}: {verdict}"))
        elif verdict == verdicts.REFUSED:
            # Through a dongle the refusal may be the dongle's own.
            found.append((INCONCLUSIVE, f"{check}: {verdict}"))
        elif verdict in _UNSETTLED:
            found.append((INCONCLUSIVE, f"{check}: {verdict}"))
    restart = block.get("restart") or {}
    if feature.restart and restart.get("verdict") not in (None, verdicts.SKIPPED):
        verdict = restart["verdict"]
        state = CONFIRMED if verdict == verdicts.CONFIRMED else INCONCLUSIVE
        found.append((state, f"restart: {verdict}"))
    return found


def _strongest(found: list[tuple[str, str]]) -> tuple[str, list[str]]:
    """Return the state the evidence settles on, and the lines behind it.

    A finding outranks a confirmation: one write off by a decade is worth
    reporting even where another write of the same set matched.
    """
    order = (WRONG_SCALE, REFUSED, CONFIRMED, INCONCLUSIVE)
    for state in order:
        why = [line for s, line in found if s == state]
        if why:
            return state, why
    return NOT_READ, []


def feature_report(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return one row per feature set: its key, name, state and why."""
    block = _block(document)
    evidence = _evidence(block)
    conditions = block.get("conditions") or {}
    granted = conditions.get("capabilities") if evidence else None
    # A fact about the run rather than the device, so a simulator's says it too.
    off = set(conditions.get("not_allowed") or ())
    rows: list[dict[str, Any]] = []
    for feature in FEATURE_SETS:
        found = _states(feature, block) if evidence else []
        state, why = _strongest(found)
        if state == NOT_READ:
            if (
                feature.requires is not None
                and isinstance(granted, list)
                and feature.requires.value not in granted
            ):
                state = NOT_AVAILABLE
                why = [f"the integration does not grant {feature.requires.value} here"]
            elif ALLOWED_BY.get(feature.key) in off:
                state = SWITCHED_OFF
                why = ["its check was not allowed in this run"]
            elif _readable(document, feature.fields):
                state = READABLE
                why = ["its registers answered; nothing wrote to them"]
        rows.append(
            {"feature": feature.key, "name": feature.name, "state": state, "why": why}
        )
    return rows


def format_report(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """Return the report as aligned lines for a terminal or a notification."""
    width = max((len(str(row["name"])) for row in rows), default=0)
    return [f"{str(row['name']).ljust(width)}  {row['state']}" for row in rows]
