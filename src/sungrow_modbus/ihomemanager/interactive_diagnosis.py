"""The iHomeManager's interactive diagnosis steps (`..interactive_diagnosis`).

**Its feed-in limit** (#815). iSolarCloud sets it as a share of the PV
array; 8031 holds that share, and 8029, which V1.0.2 does not list, read 7.3
kW beside 60 % on a house with 12.22 kWp, 60 % of which is 7.33 kW. Whether
8029 follows the share, and whether 8028 reports the app's switch at all
(it read off where the app showed the limit on), is what a change made in
the app tells: `.wiki/wiki/entities/device-ihomemanager.md`.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..interactive_diagnosis import Ask, Step, Values, Watch, changed, label
from .registers import IHomeManagerSettings

#: 8029 counts in 0.1 kW, so a value it rounded is within this of the product.
LIMIT_TOLERANCE_KW = 0.1


def _matches(values: Values, pv_kwp: float) -> bool | None:
    limit = values.get("feed_in_limit")
    ratio = values.get("feed_in_limitation_ratio")
    if limit is None or ratio is None:
        return None
    return bool(abs(limit - ratio / 100 * pv_kwp) <= LIMIT_TOLERANCE_KW)


def judge_feed_in_limit(
    before: Values, after: Values, typed: Mapping[str, float]
) -> dict[str, Any]:
    """Whether 8029 follows 8031 times the array, and whether 8028 moved.

    `limit_follows_ratio` is None unless the ratio changed: one reading that
    matches the product can be chance, a change both follow is not.
    """
    pv_kwp = typed["pv_kwp"]
    ratio_changed = changed(before, after, "feed_in_limitation_ratio")
    matched = (_matches(before, pv_kwp), _matches(after, pv_kwp))
    follows: bool | None = None
    if ratio_changed and None not in matched:
        follows = all(matched)
    ratio = after.get("feed_in_limitation_ratio")
    return {
        "ratio_changed": ratio_changed,
        "limit_changed": changed(before, after, "feed_in_limit"),
        "switch_changed": changed(before, after, "feed_in_limitation_raw"),
        "expected_limit_kw": None if ratio is None else round(ratio / 100 * pv_kwp, 2),
        "limit_matches_before": matched[0],
        "limit_matches_after": matched[1],
        "limit_follows_ratio": follows,
    }


FEED_IN_LIMIT = Step(
    id="ihomemanager_feed_in_limit",
    kind="ihomemanager",
    title=label("Feed-in limit in iSolarCloud", "Einspeisegrenze in iSolarCloud"),
    instruction=label(
        "Type your PV array's size, press Start, then change the feed-in limit in "
        "iSolarCloud (for example from 60 % to 70 %). It can take a few minutes to "
        "arrive; press Done once the values below have moved, and put the limit back "
        "afterwards if you like.",
        "Gib die Größe deiner PV-Anlage ein, drücke Start und ändere dann die "
        "Einspeisegrenze in iSolarCloud (zum Beispiel von 60 % auf 70 %). Es kann "
        "einige Minuten dauern, bis sie ankommt; drücke Fertig, sobald sich die "
        "Werte unten bewegt haben, und stell die Grenze danach gern zurück.",
    ),
    watches=(
        Watch(
            IHomeManagerSettings,
            "feed_in_limitation_raw",
            label(
                "Feed-in limitation (85 off, 170 on)",
                "Einspeisebegrenzung (85 aus, 170 an)",
            ),
        ),
        Watch(
            IHomeManagerSettings,
            "feed_in_limit",
            label("Feed-in limit", "Einspeisegrenze"),
        ),
        Watch(
            IHomeManagerSettings,
            "feed_in_limitation_ratio",
            label("Feed-in ratio", "Einspeiseanteil"),
        ),
    ),
    verdicts={
        "ratio_changed": label("The ratio changed", "Der Anteil hat sich geändert"),
        "limit_changed": label(
            "The limit in kW changed", "Die Grenze in kW hat sich geändert"
        ),
        "switch_changed": label(
            "The limitation switch changed", "Der Begrenzungsschalter hat sich geändert"
        ),
        "expected_limit_kw": label("Ratio times array (kW)", "Anteil mal Anlage (kW)"),
        "limit_matches_before": label(
            "Limit is ratio times array, before", "Grenze ist Anteil mal Anlage, vorher"
        ),
        "limit_matches_after": label(
            "Limit is ratio times array, after", "Grenze ist Anteil mal Anlage, nachher"
        ),
        "limit_follows_ratio": label(
            "The limit follows the ratio", "Die Grenze folgt dem Anteil"
        ),
    },
    asks=(
        Ask(
            key="pv_kwp",
            label=label("PV array size", "Größe der PV-Anlage"),
            unit="kWp",
            minimum=0.1,
            maximum=1000.0,
        ),
    ),
    judge=judge_feed_in_limit,
)

STEPS: tuple[Step, ...] = (FEED_IN_LIMIT,)
