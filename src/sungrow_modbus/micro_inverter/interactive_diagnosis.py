"""The microinverter's interactive diagnosis steps (`..interactive_diagnosis`).

**Its power limit.** Sungrow publishes no map for the S-series; an owner's
overview names input 5506 the power limitation's state (0 off, 2 on) and 5509
its value in W, and the two units read so far held 0 and 800 there
(`.wiki/wiki/entities/device-s1600s.md`). The owner sets a limit in the app
and types it in W; 5509 against that value says whether it holds the limit
and in what unit, and 5506's change what its codes mean. Nothing may write
the limit before this has answered (`.wiki/wiki/concepts/firmware-gating.md`).

The settings a write would go to are holding 31204 (the switch) and 31206 (the
limit, 0.1 W by one value), by the same overview; the step watches them too,
so one run says whether they follow the app and in what unit 31206 counts.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..interactive_diagnosis import Ask, Step, Values, Watch, changed, label
from .registers import MicroInverterPowerLimit, MicroInverterPowerLimitSetting

#: The units 5509 and 31206 could be counted in, by how many counts make a W.
UNITS: dict[str, float] = {"W": 1.0, "0.1 W": 10.0, "10 W": 0.1}

#: How far a quotient may be from a unit's and still be that unit: the app
#: rounds what it shows, and 5509 counts whole.
UNIT_TOLERANCE = 0.02


def _unit(raw: Any, limit_w: float) -> tuple[float | None, str | None]:
    """Return how many counts make a W, and the unit that is, if one is."""
    counts_per_w = None if raw is None or limit_w == 0 else raw / limit_w
    if counts_per_w is None:
        return None, None
    unit = next(
        (
            name
            for name, factor in UNITS.items()
            if abs(counts_per_w - factor) <= UNIT_TOLERANCE * factor
        ),
        None,
    )
    return round(counts_per_w, 3), unit


def judge_power_limit(
    before: Values, after: Values, typed: Mapping[str, float]
) -> dict[str, Any]:
    """Return what 5509 and 31206 count in, against the limit typed."""
    limit_w = typed["limit_w"]
    counts_per_w, unit = _unit(after.get("power_limit_raw"), limit_w)
    setting_counts_per_w, setting_unit = _unit(
        after.get("power_limit_setting_raw"), limit_w
    )
    return {
        "limit_changed": changed(before, after, "power_limit_raw"),
        "status_changed": changed(before, after, "power_limit_status_raw"),
        "counts_per_w": counts_per_w,
        "limit_unit": unit,
        "setting_changed": changed(before, after, "power_limit_setting_raw"),
        "switch_changed": changed(before, after, "power_limitation_raw"),
        "setting_counts_per_w": setting_counts_per_w,
        "setting_unit": setting_unit,
    }


POWER_LIMIT = Step(
    id="micro_inverter_power_limit",
    kind="micro_inverter",
    title=label("Power limit in the app", "Leistungsbegrenzung in der App"),
    instruction=label(
        "Press Start, then set a power limit for this microinverter in iSolarCloud, "
        "and type it below in W exactly as the app shows it. It can take a few "
        "minutes to arrive; press Done once the values below have moved. Set the "
        "limit back afterwards.",
        "Drücke Start, stell dann in iSolarCloud eine Leistungsbegrenzung für diesen "
        "Mikrowechselrichter ein und gib sie unten in W so ein, wie die App sie "
        "zeigt. Es kann einige Minuten dauern, bis sie ankommt; drücke Fertig, "
        "sobald sich die Werte unten bewegt haben. Stell die Begrenzung danach "
        "zurück.",
    ),
    watches=(
        Watch(
            MicroInverterPowerLimit,
            "power_limit_status_raw",
            label("Power limitation, status", "Leistungsbegrenzung, Status"),
        ),
        Watch(
            MicroInverterPowerLimit,
            "power_limit_raw",
            label("Power limit, raw", "Leistungsbegrenzung, roh"),
        ),
        Watch(
            MicroInverterPowerLimitSetting,
            "power_limitation_raw",
            label("Power limitation switch, setting", "Leistungsbegrenzung, Schalter"),
        ),
        Watch(
            MicroInverterPowerLimitSetting,
            "power_limit_setting_raw",
            label("Power limit, setting, raw", "Leistungsbegrenzung, Einstellung, roh"),
        ),
    ),
    verdicts={
        "limit_changed": label("The limit changed", "Die Grenze hat sich geändert"),
        "status_changed": label("The status changed", "Der Status hat sich geändert"),
        "counts_per_w": label("Counts per W", "Zählwerte je W"),
        "limit_unit": label("The limit's unit", "Einheit der Grenze"),
        "setting_changed": label(
            "The limit setting changed", "Die eingestellte Grenze hat sich geändert"
        ),
        "switch_changed": label(
            "The limitation switch changed", "Der Begrenzungsschalter hat sich geändert"
        ),
        "setting_counts_per_w": label(
            "Setting: counts per W", "Einstellung: Zählwerte je W"
        ),
        "setting_unit": label("The setting's unit", "Einheit der Einstellung"),
    },
    asks=(
        Ask(
            key="limit_w",
            label=label(
                "Power limit as the app shows it", "Leistungsbegrenzung laut App"
            ),
            unit="W",
            minimum=0.0,
            maximum=2000.0,
        ),
    ),
    judge=judge_power_limit,
)

STEPS: tuple[Step, ...] = (POWER_LIMIT,)
