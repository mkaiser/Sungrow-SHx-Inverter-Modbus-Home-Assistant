"""The SG string inverter's interactive diagnosis steps (`..interactive_diagnosis`).

**Its export limit** (devices-wanted item 15). Holding 5011 holds the export
limit's value, in 0.01 kW by V1.1.85, with no unit by V1.1.58, and the one
SG10RT read with a limit set answered 866 beside 69.9 %, which fits neither.
The owner sets a limit in the app and types it in kW; 5011 against that
value is its unit (`.wiki/wiki/entities/device-sg-rt.md`).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..interactive_diagnosis import Ask, Step, Values, Watch, changed, label
from .registers import SgExportLimit

#: The units 5011 could be counted in, by how many counts make a kW.
UNITS: dict[str, float] = {"W": 1000.0, "0.01 kW": 100.0, "0.1 kW": 10.0, "kW": 1.0}

#: How far a quotient may be from a unit's and still be that unit: the app
#: rounds what it shows, and 5011 counts whole.
UNIT_TOLERANCE = 0.02


def judge_export_limit(
    before: Values, after: Values, typed: Mapping[str, float]
) -> dict[str, Any]:
    """Return what 5011 counts in, from its value after the change and the one typed."""
    raw = after.get("export_limit_raw")
    limit_kw = typed["limit_kw"]
    counts_per_kw = None if raw is None or limit_kw == 0 else raw / limit_kw
    unit = None
    if counts_per_kw is not None:
        unit = next(
            (
                name
                for name, factor in UNITS.items()
                if abs(counts_per_kw - factor) <= UNIT_TOLERANCE * factor
            ),
            None,
        )
    return {
        "limit_changed": changed(before, after, "export_limit_raw"),
        "ratio_changed": changed(before, after, "export_limit_ratio"),
        "switch_changed": changed(before, after, "export_limitation_raw"),
        "counts_per_kw": None if counts_per_kw is None else round(counts_per_kw, 3),
        "limit_unit": unit,
    }


EXPORT_LIMIT = Step(
    id="string_inverter_export_limit",
    kind="string_inverter",
    title=label("Export limit in the app", "Einspeisegrenze in der App"),
    instruction=label(
        "Press Start, then set an export (feed-in) limit in iSolarCloud or on the "
        "inverter's web page, and type it below in kW exactly as the app shows it. "
        "It can take a few minutes to arrive; press Done once the values below have "
        "moved.",
        "Drücke Start, stell dann in iSolarCloud oder auf der Webseite des "
        "Wechselrichters eine Einspeisegrenze ein und gib sie unten in kW so ein, "
        "wie die App sie zeigt. Es kann einige Minuten dauern, bis sie ankommt; "
        "drücke Fertig, sobald sich die Werte unten bewegt haben.",
    ),
    watches=(
        Watch(
            SgExportLimit,
            "export_limitation_raw",
            label(
                "Export limitation (85 off, 170 on)",
                "Einspeisebegrenzung (85 aus, 170 an)",
            ),
        ),
        Watch(
            SgExportLimit,
            "export_limit_raw",
            label("Export limit, raw", "Einspeisegrenze, roh"),
        ),
        Watch(
            SgExportLimit,
            "export_limit_ratio",
            label("Export ratio", "Einspeiseanteil"),
        ),
    ),
    verdicts={
        "limit_changed": label("The limit changed", "Die Grenze hat sich geändert"),
        "ratio_changed": label("The ratio changed", "Der Anteil hat sich geändert"),
        "switch_changed": label(
            "The limitation switch changed", "Der Begrenzungsschalter hat sich geändert"
        ),
        "counts_per_kw": label("Counts per kW", "Zählwerte je kW"),
        "limit_unit": label("The limit's unit", "Einheit der Grenze"),
    },
    asks=(
        Ask(
            key="limit_kw",
            label=label("Export limit as the app shows it", "Einspeisegrenze laut App"),
            unit="kW",
            minimum=0.0,
            maximum=1000.0,
        ),
    ),
    judge=judge_export_limit,
    wanted="15",
)

STEPS: tuple[Step, ...] = (EXPORT_LIMIT,)
