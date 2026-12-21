---
type: source
title: mkaiser-blueprint-modes-2026-12-21.md
source_path: raw/mkaiser-blueprint-modes-2026-12-21.md
ingested: '2026-12-21'
created: '2026-12-21'
tags: [blueprints, scenes, mkaiser, sh10rt, sapphire-h-b001-v000-p020, forced-mode, export-limit]
---

# The blueprint modes on hardware, mkaiser's SH10RT, 2026-12-21

`.wiki/raw/mkaiser-blueprint-modes-2026-12-21.md`: the scripts the dashboard's *Add these for me* makes, run at
[mkaiser](../entities/installation-mkaiser.md)'s [SH10RT](../entities/device-sh-rt.md) on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md) over its own LAN port.

| Mode | What it did |
| --- | --- |
| Charge battery, 4500 W for 18 min | battery -4500 W within 15 s, steady; back in self-consumption by itself within 15 s of the end |
| Hold battery | discharge limit 10 W, battery 159 to 0 W in 10 s |
| Self-consumption | discharge limit back to the number's maximum, battery 0 to 194 W in 10 s |
| Bypass | battery 199 to 0 W in 15 s |
| Discharge battery, 2000 W for 3 min | battery 2001 W, export 1766 W in 10 s; ended by itself |
| No feed-in, during that discharge | export 1801 to 0 W in 15 s; the inverter held the battery to the house's 141-168 W, still in forced mode |
| Maximum feed-in | limit 10000 W, export back to 1804 W over 30 s |

No write was lost and nothing retried, where [the scenes](mkaiser-scenes-2026-11-19-summary.md) needed a second press three times in
seven at the same inverter, so the retry itself is still unproven on hardware. **The export limit wins over a forced
discharge** on this lone inverter ([register 13074](../entities/register-13074.md)).

Not run: *Grid import limit*, *Negative export price*, a WiNet-S, and a restart of Home Assistant during a timed mode.
