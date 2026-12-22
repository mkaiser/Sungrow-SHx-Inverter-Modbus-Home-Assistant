---
type: source
title: mkaiser-blueprint-import-limit-export-price-2026-12-22.md
source_path: raw/mkaiser-blueprint-import-limit-export-price-2026-12-22.md
ingested: '2026-12-22'
created: '2026-12-22'
tags: [blueprints, mkaiser, sh10rt, sapphire-h-b001-v000-p020, import-limit, export-limit, start-stop]
---

# The import limit and export price blueprints on hardware, mkaiser's SH10RT, 2026-12-22

`.wiki/raw/mkaiser-blueprint-import-limit-export-price-2026-12-22.md`: the two blueprints
[the modes run](mkaiser-blueprint-modes-2026-12-21-summary.md) left out, at [mkaiser](../entities/installation-mkaiser.md)'s
[SH10RT](../entities/device-sh-rt.md) on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md) over its own LAN port,
with a helper standing in for the price, threshold 0.

| What | What it did |
| --- | --- |
| *Grid import limit*, 1000 W, under a 4500 W forced charge | limit set within 5 s; import mostly 850-1250 W for 3.5 min, the charge cut to about 2 kW, two polls up to 1806 W while PV changed ([register 32998](../entities/register-32998.md)) |
| *Negative export price*, no feed-in, price below 0 during a 2000 W discharge | switch on, limit 0 W within 5 s; export 3876 W to 0-23 W within 15 s; the battery went to 0 W and PV down to the house's load |
| the same, price back above 0 | limit back to 10000 W within 5 s, export back to about 3 kW within 15 s; the switch stays on |
| *Negative export price*, stop, price below 0 | PV to 0 W in 5 s, running state **Key stop**, not Stop ([register 13000](../entities/register-13000.md)) |
| the same, price back above 0 | Standby, Starting, Running 3 min 18 s after the start command |
| a start of Home Assistant in Key stop with the price above 0 | with the guard fixed (below), started on the start trigger; Running about 3 min 50 s later |

No write was lost and nothing retried or notified; every control went back to where it was.

**The start guard missed Key stop.** At a start of Home Assistant the blueprint skipped the action when the running
state was not `stop` and the price was above the threshold, so an inverter left in Key stop stayed stopped until the
price next crossed. The guard now takes `stop` and `key_stop` (`custom_components/sungrow_modbus/blueprints/automation/negative_export_price.yaml`,
`tests/test_blueprints.py`).

**At a start with the price above the threshold, *no feed-in* switched feed-in limitation on** at its maximum where
the owner had it off: no change in power, a changed setting. The blueprint now leaves a switched-off limitation alone
while the normal limit is at or above the inverter's maximum, and still writes a lower one (`tests/test_blueprints.py`).

Not run: any of them through a WiNet-S.
