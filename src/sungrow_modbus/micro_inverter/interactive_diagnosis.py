"""The microinverter's interactive diagnosis steps (`..interactive_diagnosis`).

**Its power limit.** Sungrow publishes no map for the S-series; an owner's
overview names input 5506 the power limitation's state (0 off, 2 on) and 5509
its value in W, and the two units read so far held 0 and 800 there
(`.wiki/wiki/entities/device-s1600s.md`). The owner sets a limit in the app
and types it in W; 5509 against that value says whether it holds the limit
and in what unit, and 5506's change what its codes mean. Nothing may write
the limit before this has answered (`.wiki/wiki/concepts/firmware-gating.md`).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..interactive_diagnosis import Ask, Step, Values, Watch, changed, label
from .registers import MicroInverterPowerLimit

#: The units 5509 could be counted in, by how many counts make a W.
UNITS: dict[str, float] = {"W": 1.0, "0.1 W": 10.0, "10 W": 0.1}

#: How far a quotient may be from a unit's and still be that unit: the app
#: rounds what it shows, and 5509 counts whole.
UNIT_TOLERANCE = 0.02


def judge_power_limit(
    before: Values, after: Values, typed: Mapping[str, float]
) -> dict[str, Any]:
    """Return what 5509 counts in, from its value after the change and the one typed."""
    raw = after.get("power_limit_raw")
    limit_w = typed["limit_w"]
    counts_per_w = None if raw is None or limit_w == 0 else raw / limit_w
    unit = None
    if counts_per_w is not None:
        unit = next(
            (
                name
                for name, factor in UNITS.items()
                if abs(counts_per_w - factor) <= UNIT_TOLERANCE * factor
            ),
            None,
        )
    return {
        "limit_changed": changed(before, after, "power_limit_raw"),
        "status_changed": changed(before, after, "power_limit_status_raw"),
        "counts_per_w": None if counts_per_w is None else round(counts_per_w, 3),
        "limit_unit": unit,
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
    ),
    verdicts={
        "limit_changed": label("The limit changed", "Die Grenze hat sich geändert"),
        "status_changed": label("The status changed", "Der Status hat sich geändert"),
        "counts_per_w": label("Counts per W", "Zählwerte je W"),
        "limit_unit": label("The limit's unit", "Einheit der Grenze"),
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
