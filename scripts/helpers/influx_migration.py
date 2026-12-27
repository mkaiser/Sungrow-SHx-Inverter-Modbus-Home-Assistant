#!/usr/bin/env python3
"""Artefacts for InfluxDB and Grafana users whose entity ids are changing.

Home Assistant's recorder follows a renamed entity. **Nothing outside it
does.** The InfluxDB integration tags every point with `entity_id` set to the
*object id*, writes forward only, and never rewrites history — so an id change
starts a new series and every Grafana panel goes on rendering data that stops.
The same is true of Prometheus, MQTT statestream and Node-RED.

So this exists, and its limits are the point:

* it **never connects to anything**. It reads the entity descriptions in
  this repository and prints text;
* what it prints is **for review**: the Grafana regexes that match a series
  under either name, or the plain table of old and new ids;
* it prints **no rewrite recipe**. Copying the history is `influx_copy.py`'s,
  which looks at the database first and copies only up to each new series'
  first point.

The cheapest fix is the first one: a Grafana regex matching both names costs
nothing and needs no rewrite at all.

    python scripts/helpers/influx_migration.py --device SH10RT
    python scripts/helpers/influx_migration.py --device SH10RT --format table
    python scripts/helpers/influx_migration.py --device SH10RT --reverse
    python scripts/helpers/influx_migration.py --pairs <diagnostics download>.json

`--pairs` reads the ids that really changed from an entry's diagnostics
download (`id_changes`, written by the integration's `id_changes.py`) instead
of deriving them from a device name, so a `_2` slot or an id somebody renamed
comes out right.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generate" / "tables"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from influx_copy import Pair, pairs_from_download

REPO = Path(__file__).resolve().parents[2]


def pairs(device: str, area: str = "") -> list[Pair]:
    """Return the change of every entity the YAML package had.

    From the migration's own list, so an entity it claims cannot be missing.
    Home Assistant builds a new entity's id from its area, its device and its
    own name, in that order (`entity_registry._async_get_full_entity_name`),
    so a device in an area gets the area in front: "Garage", "SH10RT" give
    `garage_sh10rt_...`. A diagnostics download (`--pairs`) holds the ids as
    they really came out, and is the better source.
    """
    from naming import modern_name

    from custom_components.sungrow_modbus.migration import DESCRIPTIONS
    from homeassistant.util import slugify

    prefix = f"{area} {device}" if area else device

    return sorted(
        (
            Pair(
                description.key,
                domain,
                slugify(description.legacy_name),
                slugify(
                    f"{prefix} {modern_name(description.key, description.legacy_name)}"
                ),
            )
            for domain, description in DESCRIPTIONS
            if description.legacy_name
            and not getattr(description, "legacy_only", False)
        ),
        key=lambda pair: (pair.old, pair.domain),
    )


def replaced() -> list[tuple[str, str]]:
    """Return the legacy ids with no new id of their own, and what replaces each.

    `naming.LEGACY_ONLY`: the new ids have no such entity, so there is no
    series to copy to. The replacement is another entity, named as
    `domain.translation_key`, and its series is not the old one under a new
    name.
    """
    from naming import LEGACY_ONLY

    from custom_components.sungrow_modbus.migration import DESCRIPTIONS
    from homeassistant.util import slugify

    return sorted(
        (
            f"{domain}.{slugify(description.legacy_name)}",
            LEGACY_ONLY.get(f"{domain}.{description.key}", ""),
        )
        for domain, description in DESCRIPTIONS
        if description.legacy_name and getattr(description, "legacy_only", False)
    )


def grafana(rows: list[Pair]) -> str:
    """Return regexes that match a series under either name.

    This is the whole fix for most people. A Grafana panel filtering
    `entity_id = 'total_dc_power'` keeps working across the change if it
    filters `entity_id =~ /^(total_dc_power|sh10rt_total_pv_input_power)$/` instead,
    and nothing in the database has to move.
    """
    lines = [
        "# Grafana: replace the entity_id filter in each panel.",
        "#",
        "#   before:  \"entity_id\" = 'total_dc_power'",
        '#   after:   "entity_id" =~ /^(total_dc_power|sh10rt_total_pv_input_power)$/',
        "#",
        "# No data moves, both halves of the series render, and it keeps working",
        "# whichever way you migrate later.",
        "",
    ]
    lines += [
        f"/^({pair.old}|{pair.new})$/    # {pair.domain}, {pair.why}" for pair in rows
    ]
    return "\n".join(lines)


def reversed_pairs(rows: list[Pair]) -> list[Pair]:
    """Return the changes the other way round, modern ids to legacy ones."""
    return [pair._replace(old=pair.new, new=pair.old) for pair in rows]


def main() -> int:
    """Print the artefacts. Nothing is connected to and nothing is executed."""
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--pairs",
        type=Path,
        help="an entry's diagnostics download, whose id_changes are the ids "
        "that changed; a move back is in there like any other",
    )
    source.add_argument(
        "--device",
        help="the device name Home Assistant shows, e.g. SH10RT -- modern object "
        "ids are slugified from it",
    )
    parser.add_argument(
        "--area",
        default="",
        help="with --device: the device's area, which Home Assistant puts in "
        "front of the device name in a new id (Garage -> garage_sh10rt_...)",
    )
    parser.add_argument(
        "--format",
        choices=("grafana", "table"),
        default="grafana",
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="migrating back: modern ids to legacy ones",
    )
    args = parser.parse_args()

    if args.pairs and args.reverse:
        parser.error("--reverse is for --device: a download holds what happened")

    if args.area and not args.device:
        parser.error("--area goes with --device")

    rows = (
        pairs_from_download(args.pairs) if args.pairs else pairs(args.device, args.area)
    )
    if args.reverse:
        rows = reversed_pairs(rows)
    if not rows:
        print("No ids changed.", file=sys.stderr)
        return 0
    if args.format == "table":
        olds = [f"{pair.domain}.{pair.old}" for pair in rows]
        width = max(map(len, olds))
        for old, pair in zip(olds, rows, strict=True):
            print(f"{old:<{width}}  ->  {pair.domain}.{pair.new}")
    else:
        print(grafana(rows))

    print(f"\n# {len(rows)} entities.", file=sys.stderr)
    if args.device:
        for old, new in replaced():
            print(
                f"# No pair for {old}: the new ids have no such entity"
                + (f"; {new} replaces it." if new else "."),
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
