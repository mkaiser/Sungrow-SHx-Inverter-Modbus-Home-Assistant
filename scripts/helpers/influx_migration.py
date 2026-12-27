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
* what it prints is **for review**, not for piping into a shell. Rewriting
  someone's time-series database is not a thing to do on the strength of a
  script that has never seen their data;
* the **delete step is commented out**, always. Nobody has ever regretted
  keeping the old series a week longer.

The cheapest fix is the first one: a Grafana regex matching both names costs
nothing and needs no rewrite at all.

    python scripts/helpers/influx_migration.py --device SH10RT
    python scripts/helpers/influx_migration.py --device SH10RT --format flux
    python scripts/helpers/influx_migration.py --device SH10RT --format influxql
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


def flux(rows: list[Pair], bucket: str) -> str:
    """Return Flux that copies each series to the new tag value (InfluxDB 2.x)."""
    lines = [
        "// InfluxDB 2.x. Run one at a time, in the Data Explorer, and check the",
        "// row count before and after. These COPY: the old series is untouched.",
        "// Put the new series' first point in each range()'s stop: past it, the",
        "// copy would overwrite points the new series already holds.",
        "// influx_copy.py finds each cut-off and copies with it.",
        "//",
        f"// Bucket assumed to be {bucket!r}; change it if yours differs.",
        "",
    ]
    lines += [
        f"// {pair.why}\n"
        f'from(bucket: "{bucket}")\n'
        f"  |> range(start: 0)\n"
        f'  |> filter(fn: (r) => r["domain"] == "{pair.domain}" and '
        f'r["entity_id"] == "{pair.old}")\n'
        f'  |> set(key: "entity_id", value: "{pair.new}")\n'
        f'  |> to(bucket: "{bucket}")\n'
        for pair in rows
    ]
    lines.append(
        "// Deleting the old series is deliberately not written out here. Keep it\n"
        "// until you have looked at a dashboard covering the seam, then remove it\n"
        "// by hand with the delete API."
    )
    return "\n".join(lines)


def influxql(rows: list[Pair], database: str) -> str:
    """Return the export/rewrite/import recipe for InfluxDB 1.x.

    InfluxQL cannot change a tag value: tags are part of the series key, so
    `SELECT INTO` carries the old key with it. The only route is out to line
    protocol, rewrite the text, and back in — which is why this prints a recipe
    to read rather than commands to run.
    """
    lines = [
        "# InfluxDB 1.x. A tag is part of the series key, so InfluxQL cannot",
        "# rewrite one -- SELECT INTO carries the old key with it. The route is",
        "# out to line protocol, rewrite the text, and back in.",
        "#",
        "# influx_copy.py does the copy through the HTTP API instead, without",
        "# shell access to the InfluxDB host, and only up to each new series'",
        "# first point; this recipe is for a database too large for it.",
        "#",
        "# 1. Export. Do this on the InfluxDB host, with the service running.",
        "#    The Home Assistant add-on keeps its data under /data/influxdb.",
        f"influx_inspect export -database {database} \\",
        "  -datadir /var/lib/influxdb/data -waldir /var/lib/influxdb/wal \\",
        "  -out /tmp/ha-export.lp -compress=false",
        "",
        "# 2. Rewrite the entity_id tag. Anchored on the tag at both ends, so a",
        "#    value that is a prefix of another entity's cannot be caught by",
        "#    mistake, and on the domain, since two domains can share an id. Line",
        "#    protocol sorts tags by key: domain comes before entity_id, and a",
        "#    space ends the last tag.",
    ]
    lines += [
        f"sed -i 's/\\(,domain={pair.domain}\\(,.*\\)\\{{0,1\\}}\\)"
        f",entity_id={pair.old}\\([, ]\\)/\\1,entity_id={pair.new}\\3/'"
        f" /tmp/ha-export.lp    # {pair.why}"
        for pair in rows
    ]
    lines += [
        "",
        "# 3. Import into a NEW database, then compare before switching Grafana.",
        "influx -import -path=/tmp/ha-export.lp -precision=ns \\",
        f"  -database={database}_migrated",
        "",
        "# 4. Deleting the old database is deliberately left commented out.",
        f"# DROP DATABASE {database}",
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
        choices=("grafana", "flux", "influxql", "table"),
        default="grafana",
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="migrating back: modern ids to legacy ones",
    )
    parser.add_argument("--bucket", default="homeassistant", help="InfluxDB 2.x bucket")
    parser.add_argument(
        "--database", default="homeassistant", help="InfluxDB 1.x database"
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
    elif args.format == "grafana":
        print(grafana(rows))
    elif args.format == "flux":
        print(flux(rows, args.bucket))
    else:
        print(influxql(rows, args.database))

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
