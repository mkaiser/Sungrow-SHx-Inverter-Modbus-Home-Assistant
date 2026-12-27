---
type: concept
title: 'EMHASS plans, the integration applies'
tags:
  - emhass
  - battery
  - wallbox
  - integration
created: '2026-12-27T22:10:48.916Z'
---
# EMHASS plans, the integration applies

EMHASS only plans; Home Assistant applies its plan through this integration's entities, and EMHASS opens no Modbus session (`doc/emhass.md`, `skills/sungrow-emhass/SKILL.md`, templates in `doc/emhass/`).

## What holds

| Finding | Evidence | Scope |
| --- | --- | --- |
| **EMHASS refuses to plan without history** of its load sensor: "Skipped 1 of 2 days due to missing history data", then "The retrieved history holds a single time step, which is not enough to use". A template sensor created that day (the load without the deferrable loads) blocks every plan until it has history | the maintainer's house, EMHASS 0.21.0, 2026-12-27 (T-093 (EMHASS for Sungrow) status log); the simulator run of T-093 with 0.20.0 | 0.20.0, 0.21.0 |
| The same configuration plans once the load sensor named has history: a one-off run with `sensor_power_load_no_var_loads` overridden at runtime planned in 2.9 s | the maintainer's house, 2026-12-27 | 0.21.0 |
| **The 0.21 add-on reads `/addon_configs/<slug>/config.json`** (its `/config/config.json`); with no `emhass_api_token` it generates one and keeps it in its own `/data`, which other add-ons cannot read: set the token as the add-on option instead | add-on log, 2026-12-27 | add-on v0.21.0 |
| **Hours and energy are asked again on every MPC run**: `operating_hours_of_each_deferrable_load` is what is still needed within the horizon, so the car's energy must be counted down by what was charged, or EMHASS plans it again every five minutes | `doc/emhass/wallbox.yaml` (the wallbox's energy counter) | EMHASS's MPC |
| **With one fixed price EMHASS's battery plan is a tie**: any timing of the battery costs the same, so a plan may keep it at 0 W while the house buys from the grid (602 W, battery idle until the next evening); applied as a discharge limit it would make the house worse than self consumption. The package leaves the battery in self consumption under a fixed price | the fresh-agent run of `skills/sungrow-emhass` against `scripts/dev/simulator_house.py`, 2026-12-28 (T-268 (EMHASS skill)); `tests/test_emhass_package.py` | 0.21.0 |
| A managed wallbox is steered by current and start/stop, never by its charge mode: a mode change can end a session | T-060 (evcc drives Sungrow), `doc/evcc.md` *The wallbox* | managed wallbox |

## Not yet known

No plan has been applied to a real house yet: the battery applier ran only against `scripts/dev/simulator_house.py` (and an assistant new to the skill set it up there, 2026-12-28); the car applier is tested only by rendering its templates (`tests/test_emhass_package.py`).
