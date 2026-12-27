---
id: T-093
title: EMHASS for Sungrow
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-28T08:49:56Z'
field_updated_at:
  status: '2026-12-19T18:52:01.441Z'
  assignee: '2026-12-19T18:52:01.441Z'
  labels: '2026-12-19T17:09:55.226Z'
  content: '2026-12-28T08:49:56.990Z'
labels:
  - integration
  - agent-live
milestone: m-4
dependencies: []
priority: medium
ordinal: 9000
workflow_history:
  - at: '2026-12-19T17:20:49Z'
    from: Ready
    status: WIP
  - at: '2026-12-19T18:52:01Z'
    from: WIP
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Build a working EMHASS prototype on a Sungrow, then a guide and a web-callable skill that let users configure EMHASS for theirs quickly.

EMHASS plans the battery and a heat pump from the weather, the PV forecast, the load and the
electricity price. It works on its own with Home Assistant and this integration.

Done when:
- the prototype has planned and driven a Sungrow battery and a heat pump in a real house;
- `doc/emhass.md` takes an owner from the installed integration to a running plan;
- the skill, given to an AI agent by its URL, produces that owner's configuration.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**EMHASS with a Sungrow: battery, heat pump, forecast**

Read 2026-12-19 from EMHASS's documentation and source (v0.20.0, MIT). Battery and PV first; the heat pump follows (maintainer).

## How it fits

EMHASS is a planner: it optimises over forecasts and publishes the plan as Home Assistant
sensors. It never writes to a device and opens no Modbus session; automations apply the plan
through this integration's entities. Run it as rolling MPC (`naive-mpc-optim`, then
`publish-data`): act on the first step, plan again from measured values.

| EMHASS wants | From a Sungrow |
| --- | --- |
| `soc_init`, a fraction 0 to 1 | `battery_level` / 100; skip the run when it is unavailable |
| `sensor_power_photovoltaics`, W | `total_dc_power`: with `inverter_is_hybrid` true EMHASS counts PV on the DC side |
| `sensor_power_load_no_var_loads`, W | `load_power` minus the heat pump's own power (template sensor), or the heat pump is counted twice |
| capacity, power and SoC limits | the owner's battery, and the limits the integration reads |

| EMHASS plans | Applied with |
| --- | --- |
| `sensor.p_batt_forecast`, W, positive = discharge (the sign of `battery_power`) | `ems_mode`, `battery_forced_charge_discharge`, `battery_forced_charge_discharge_power` |
| `sensor.p_deferrable0`, `sensor.temp_predicted0` | the heat pump, below |

The battery is forced only to charge from or discharge to the grid. Holding it is self consumption with a
low discharge limit, and the rest is plain self consumption: a forced power follows the plan, not
the house, so every load error would go to or come from the grid.

## Weather and PV forecast

Start with **Open-Meteo** (EMHASS's default) plus EMHASS's own correction, and measure it against
Solcast before recommending either to users.

| Source | Gives | Limits |
| --- | --- | --- |
| Open-Meteo, `weather_forecast_method: open-meteo` | 15-min irradiance, temperature, cloud, wind; EMHASS computes PV from the modules' tilt and azimuth. No key | free for non-commercial use, under 10 000 calls a day |
| Solcast, `solcast` | PV power in 30-min steps with P10/P50/P90; `weather_forecast_pv_quantile_bias` plans cautiously with P10 | home account: 10 calls a day, 2 arrays, one call per array. Outdoor temperature must come from elsewhere (`outdoor_temperature_forecast`) |
| forecast.solar, `solar.forecast` | PV power | not looked into yet |
| Any other, as a list (`pv_power_forecast`) | whatever Home Assistant already has | the owner's template |

- In Central Europe Open-Meteo's default model choice (`best_match`, which EMHASS uses) includes
  DWD's ICON-D2: 2.1 km, 15 min, 48 h ahead, a new run every 3 h (the RUC variant hourly, 27 h).
  Beyond 48 h it is a coarser model.
- `set_use_adjusted_pv` trains on forecast against measured PV and learns shading and dirt. An
  export limit makes measured PV too low and teaches it wrong: with `compute_curtailment` EMHASS
  leaves out steps it planned to curtail itself, not those the inverter's own limit cut.
- The same Open-Meteo call supplies the outdoor temperature the heat pump model needs.
- EMHASS's `forecast-calibration` compares its load forecasts (`naive`, `typical`,
  `mlforecaster`) on the house's history.
- No independent comparison of the services for a German roof was found; hence step 2.

Sources: emhass.readthedocs.io/en/latest/forecasts.html, open-meteo.com/en/docs/dwd-api,
open-meteo.com/en/terms, docs.solcast.com.au/docs/section/rooftop-sites-hobbyist.

## Heat pump

EMHASS models the house and the hot water tank as heat stores (`heat_topology`): it heats on
sun or cheap power and pauses in expensive hours, within a temperature band.
- The house needs a loss coefficient (kW/K) and a heat capacity (kWh/K), both estimated from a
  cold day and a cool-down, plus the measured room temperature on every run.
- The tank needs volume, losses, usual draw and measured temperature; a legionella cycle can be planned.
- Output by what the heat pump accepts: a power, a room or tank setpoint, or on/off (a
  comfort/eco switch, SG Ready). On/off loads are semi-continuous, with minimum on and off times.
- The heat pump's own protections stay in charge; automations only ask.

Sources: emhass.readthedocs.io/en/latest/cookbook/heatpump_preheat_house.html,
/cookbook/dhw_heat_pump_with_booster.html.

## Rules for the automations

- One program at a time writes the battery and the heat pump.
- Check each write by reading it back, and retry.
- Apply a plan only when `optim_status` is good and the plan is fresh. Otherwise, and after a
  Home Assistant restart, return to self consumption and the heat pump's own schedule.

## Steps

1. Done: the prototype against `scripts/dev/simulator_house.py`: `doc/emhass/config.json` and
   `doc/emhass/package.yaml`.
2. Forecast comparison, read-only, at a real house: log Open-Meteo plain, Open-Meteo corrected
   and Solcast against measured PV for at least 4 weeks; compare daily kWh and hourly error.
   The house's data stays out of the repository.
3. Heat pump: learn from the maintainer which model, how Home Assistant controls it, and which
   power, room and tank sensors exist. Model it and let EMHASS plan without acting for a week.
4. Live, with the maintainer's go: the heat pump first, then the battery.
5. `doc/emhass.md`: written for battery and PV; add the heat pump, and drop *Experimental* after step 4.
6. The skill: one self-contained `SKILL.md` at a public URL. It asks for modules, battery, tariff
   and heat pump, finds the owner's entity ids, and writes the EMHASS configuration and the
   automations. It shows them before anything is installed and never asks for passwords or
   tokens in the chat. Decide its folder and URL (candidate: the raw GitHub file).
7. Try guide and skill from a clean Home Assistant, with an agent that knows nothing of this repository.

## Open, for the maintainer

- The heat pump's model and its controls in Home Assistant (step 3).
- The tariff: fixed, or dynamic and from whom. With a fixed one the gain is own use of PV only.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-25: split from T-060 (evcc drives Sungrow). Not started.
- 2026-12-19: scope set by the maintainer: independent of evcc, no car needed, heat pump included; the result is a
  prototype, a guide and a web-callable skill. Forecast sources and the heat pump model researched, plan rewritten.
  Next: step 1, the simulator prototype.

- 2026-12-19, 18:16 CET: plan rewritten and task renamed; backlog check passes. Nothing built, nothing running. Waiting on the
  maintainer: a go for step 1 (simulator prototype), the heat pump's model and controls, the tariff. Before anything live at the
  maintainer's: evcc's heat pump switching and battery scripts there must be off. Uncommitted: this file (renamed), the retitled
  references in T-060 (evcc drives Sungrow) and T-132 (Backlog audit), SUMMARY.md. Owed: doc/emhass.md and the skill (steps 5, 6).

- 2026-12-19, 18:40 CET: step 1 done, battery and PV only (maintainer: heat pump later). EMHASS 0.20.0 from PyPI, a Home Assistant
  of its own and the house simulator ran the loop. Passed: grid charge, hold, self consumption, switch off, stale plan, all writes
  refused, only the power refused, Home Assistant stopped mid-charge, EMHASS down, a plan from Open-Meteo. Not tried: a real inverter,
  the app or docker image of EMHASS, hourly prices from a supplier's integration, discharge to the grid, a crash of Home Assistant.
  Found: EMHASS refuses to plan without history; the PyPI package lacks the data of the load forecast typical, so naive is
  configured; the integration's highest battery power follows the BMS current, so the script caps to it.
  Test instance stopped, kept in tmp/emhass-ha and /tmp/emhass. Next: gate and commit, then the skill (step 6) or a real house, planning only.

- 2026-12-19, 19:05 CET: gate: 12660 passed; 8 cases of one test failed only because the old name of this file was still tracked,
  and pass with the rename in the index. Test instance stopped, kept in tmp/emhass-ha and /tmp/emhass. Next: step 6, the skill.

- 2026-12-19, 19:50 CET: session closed. Step 1 is committed (930489d), not pushed; nothing runs, nothing is uncommitted.
  The test instance is deleted; its scripts are in tmp/emhass-tests (gitignored, written for /tmp/emhass, an EMHASS 0.20.0 venv there
  and a Home Assistant in tmp/emhass-ha on :8127). Next: step 6, the skill, on the maintainer's go. Waiting on the maintainer: the
  tariff (fixed or hourly), the heat pump's model and its controls in Home Assistant.

- 2026-12-20, CET: step 6 drafted at the maintainer's word: doc/emhass/skills/emhass-battery and emhass-forecast, linked from
  doc/emhass.md, and doc/emhass/forecast.yaml (Forecast.Solar and Solcast as Home Assistant has them, tests/test_emhass_forecast.py).
  Checked against EMHASS 0.20.0's source. Not tried: the skills with an owner or an agent, the templates against a running EMHASS
  or either service, a real inverter. The public address works once this is pushed. Waiting on the maintainer: a read of both
  skills, the tariff (fixed or hourly), the heat pump's model and its controls.

2026-12-20 07:52 CET: session closed; both skills are committed and go out with the push of 0.1.78. Still waiting on the maintainer: a read of both skills, the tariff, the heat pump.

2026-12-27 23:10 CET: live at the maintainer's house, plan only (maintainer's go for today): EMHASS add-on v0.21.0 installed, config with 3 deferrable loads (heating, hot water, wallbox), tariff helpers and dashboard; work and status in the house config's own backlog (its task 'EMHASS plans the house'), committed there. EMHASS replaces evcc's control of battery, heat pump and WARP2, one device at a time on the maintainer's go (decided 2026-12-27). Found: 0.21 add-on reads /addon_configs/<slug>/config.json and generates its API token (set your own via the add-on option emhass_api_token); a new load template sensor means no plan until it has history; hot water and car energy are asked again on every MPC run (count down before an applier acts). Next: from 2026-12-29 check plans are published; heat pump applier. Nothing from that house goes into this repo.

2026-12-27 23:38 CET (save): heat pump step started at the maintainer's house: heating is EMHASS's thermal model, heating_rate 0.072 K/h at 900 W and cooling_constant 0.002 /h, fitted from 120 days of statistics (house config d7c7301, its task 'EMHASS plans the house'); comfort 20.5-23.5 °C, end target 21.5 °C; hot water 40/50 °C as heat pump setpoints. Plans publish, plan only. Next: from 2026-12-29 compare plans with what happened, then the heat pump applier on the maintainer's go. Nothing uncommitted here from this task.

2026-12-28 09:49 CET: session closed. T-268 (EMHASS skill) done and squashed into one commit, 49367c9 (not pushed). The simulator run found that a fixed price lets EMHASS plan the battery idle, and the package then held it while buying from the grid; the template now keeps self consumption under a fixed price. The maintainer's house runs a fixed price and its package came from the earlier template: copy that guard into it, and settle its battery reading 0 % (Force H1 floor), before the battery go. Next: from 2026-12-29 compare the house's plans with what happened (its task 'EMHASS plans the house'); then heat pump, wallbox, battery, each on its own go. Nothing uncommitted from this task.
<!-- SECTION:NOTES:END -->
