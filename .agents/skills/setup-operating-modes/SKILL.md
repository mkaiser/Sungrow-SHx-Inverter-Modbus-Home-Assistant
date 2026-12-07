---
name: setup-operating-modes
description: Guide an owner through installing and verifying the Sungrow Modbus Operating Modes Controller and Export Price Guard blueprints (plus optional dynamic-tariff planner and lock-protected dashboard controls) on their Home Assistant instance. Use when someone asks to configure battery operating modes, grid-charge pacing, main-fuse protection, or negative-price export curtailment on top of the sungrow_modbus integration.
---

# Set up Sungrow operating modes in Home Assistant

Any coding agent can follow this (Claude Code loads it via
`.claude/skills/setup-operating-modes/SKILL.md`; Codex, Copilot, and others
read it directly). Where it says *ask*, use your agent's question tool if it
has one, or ask in chat and wait for the owner's answer.

The owner's Home Assistant drives a live inverter and main breaker. Inspect
read-only first, back up before changing anything, ask before assuming fuse
ratings or tariff fees, and never write credentials, real device serials, or
private LAN addresses into any tracked repository file.

Reference documentation and blueprints live in this repository:

- `doc/operating_modes.md` — prerequisites, dependencies, architecture, helpers, pitfalls, and examples
- `doc/scenes.md` — entity ID table (device-scoped vs migrated YAML IDs)
- `doc/entity_names.md` — full entity reference
- `blueprints/automation/sungrow_modbus/operating_modes.yaml`
- `blueprints/automation/sungrow_modbus/export_price_guard.yaml`

## Prerequisites and dependencies to verify

Neither blueprint depends on Nord Pool or any single electricity market:

- **Required:** Home Assistant `2026.11+` and `sungrow_modbus` entities online
  (hybrid `SH` with battery for `operating_modes.yaml`; `SH` or string `SG`
  with feed-in limitation for `export_price_guard.yaml`). Built-in HA helpers
  only (`input_select`, optional `input_number`, `timer`, `template`, `tod` /
  `schedule`).
- **Optional — price / schedule source** (needed only for `Auto` mode tariff
  switching or `Export Price Guard`):
  - Fixed time-of-use tariff: built-in HA `tod` or `schedule` helper (no
    external integration needed).
  - Dynamic spot tariff: whichever integration matches the owner's country or
    utility (e.g. HA core *Nord Pool* / *Tibber*, or HACS *ENTSO-E*, *EPEX
    Spot*, *Octopus Energy*, *Amber Electric*, *aWATTar*, *Nord Pool*), plus an
    optional slot-picker helper (e.g. *AIO Energy Management*, *Cheapest Energy
    Hours*) or custom template planner.
- **Optional — solar forecast** (*Forecast.Solar*, *Solcast*) only if the owner
  wants seasonal reserve or sunny-morning discharge logic in their planner.

## 1. Discover the live Home Assistant setup (read-only)

Before asking questions that Home Assistant already knows, inspect the owner's
instance (via their configured HA API, SSH, or config directory):

1. **Detect inverter type and naming convention** by checking `/api/states`:
   - **Fresh device-scoped IDs**: `select.<device>_ems_mode`,
     `select.<device>_battery_forced_charge_discharge`,
     `number.<device>_battery_forced_charge_discharge_power`,
     `number.<device>_battery_max_charging_power`,
     `number.<device>_battery_max_discharging_power`,
     `sensor.<device>_battery_level`, `sensor.<device>_battery_charge`,
     `sensor.<device>_load_power`,
     `sensor.<device>_meter_phase_a_active_power` (and `b`/`c`),
     `switch.<device>_feed_in_limit_mode`, `number.<device>_feed_in_limit`.
   - **Migrated YAML package IDs**: `select.ems_mode`,
     `select.battery_forced_charge_discharge`,
     `number.battery_forced_charge_discharge_power`,
     `number.battery_max_charge_power`, `number.battery_max_discharge_power`,
     `sensor.battery_level`, `sensor.battery_charge`, `sensor.load_power`,
     `sensor.meter_phase_a_active_power` (and `b`/`c`),
     `switch.export_power_limit`, `number.export_power_limit`.
   - **Hybrid (`SH`) vs string (`SG`)**: string inverters have no `ems_mode`
     or battery entities — offer only `export_price_guard.yaml` on `SG`.
   - **Phases**: if Phase B and Phase C meter active power sensors exist and
     report numeric values, treat as **3-phase**; otherwise **1-phase** (use
     the single-phase meter active power sensor and leave Phase B/C blank).
2. **Check for competing battery writers** (single-writer rule):
   - Search automations and scripts for calls touching `ems_mode` or
     `battery_forced_charge_discharge` (for example `evcc` battery scripts from
     `doc/evcc.md`, EMHASS, or `battery_energy_trading`).
   - Show any existing writers to the owner and ask whether to disable or
     replace them before installing the Operating Modes Controller.
3. **Detect existing price, schedule, and forecast dependencies** (Nord Pool,
   ENTSO-E, EPEX Spot, Tibber, Amber, Octopus, aWATTar, `tod`/`schedule`,
   *AIO Energy Management*, *Cheapest Energy Hours*, Solcast, Forecast.Solar)
   so you can propose concrete entity IDs instead of asking the owner to type
   them from memory.
   - **If no electricity price integration is installed yet:** tell the owner
     clearly. Explain that `Self-consumption`, `Hold`, `Backup charge (100%)`,
     and `Manual (paused)` work immediately without one, and ask whether they
     want (a) a fixed off-peak HA `tod`/`schedule` window, or (b) to install
     their regional spot-price integration first before wiring `Auto` mode or
     `Export Price Guard`.

## 2. Ask the owner what cannot be read from Modbus

Keep this to two short rounds. Summarize what step 1 found, then ask:

### Round 1 — Electrical limits and modes

| Question | Blueprint input / helper | Notes |
| --- | --- | --- |
| Main fuse rating per phase (A)? | `main_fuse_amps_default` or `input_number.main_fuse_amps` | **Never guess.** Confirm breaker rating and phase count (1P vs 3P). |
| Nominal phase voltage (V)? | `phase_voltage` | Default `230` V (Europe/AU/NZ); `120` or `240` V in split-phase regions. |
| Cap grid charging below inverter maximum (W)? | `max_grid_charge_power_default` or `input_number.battery_grid_charge_max_power` | Blueprint also reads and respects `battery_max_charging_power` without modifying it. |
| Contracted export cap below inverter max (W)? | `normal_export_limit_watts` | `0` = auto-use `feed_in_limit`'s `max` attribute; otherwise enter contracted W. |
| Operating mode labels language? | `input_select.battery_operating_mode` + `mode_*_option` | Default English (`Auto`, `Self-consumption`, `Hold`, `Backup charge (100%)`, `Manual (paused)`), or match their UI language. |
| Include a 2-hour manual-override pause timer? | `timer.battery_manual_override` | Recommended if anyone adjusts raw inverter selects by hand. |

### Round 2 — Tariff and export curtailment

| Question | What it controls | Notes |
| --- | --- | --- |
| Enable Export Price Guard? | `export_price_guard.yaml` | Ask for their **net export price** formula (ex-VAT spot minus seller margin) and minimum export price threshold. Warn against using VAT-included retail prices. |
| Connect a dynamic-tariff planner to `Auto` mode? | `charge_request_entity`, `sell_request_entity`, `hold_request_entity`, `charge_plan_sensor` | Confirm slot length (`15`, `30`, or `60` min), battery round-trip efficiency (e.g. `0.80`), time-of-use network fees/taxes, and whether forced selling is wanted or charge-only. |
| Add dashboard controls? | Lovelace view | Recommend a lock-protected selector on the controls tab plus a read-only status badge on the overview tab. |

## 3. Back up before editing

Before modifying any Home Assistant YAML or Lovelace storage:

1. Create a Home Assistant backup (or save timestamped local copies of every
   file you are about to edit).
2. Confirm you can run a config check (`ha core check` or
   `POST /api/config/core/check_config`).

## 4. Install the blueprints and helpers

1. **Copy the blueprint files** from this repository into Home Assistant:
   - `/config/blueprints/automation/sungrow_modbus/operating_modes.yaml`
     (hybrid `SH` inverters)
   - `/config/blueprints/automation/sungrow_modbus/export_price_guard.yaml`
     (if requested; hybrid `SH` or string `SG`)
2. **Add helpers** (via a YAML package or UI Helpers, following
   `doc/operating_modes.md`):
   - Required: `input_select.battery_operating_mode` with the agreed option
     strings.
   - Optional: `input_number.main_fuse_amps`,
     `input_number.battery_grid_charge_max_power`,
     `input_number.min_export_price`, `timer.battery_manual_override` plus its
     companion manual-override automation.
3. **Create the blueprint automation(s)** pointing at the exact entity IDs
   discovered in step 1 (never mix device-scoped and legacy IDs).
4. **If adding a dynamic-tariff planner**, keep it in its own package that
   publishes only sensors and binary sensors (never writes Modbus registers
   directly) and enforce all four invariants from `doc/operating_modes.md`:
   - Store `plan_date` (`YYYY-MM-DD`) on `sensor.battery_charge_plan` and fall
     back to `slots_tomorrow` when `plan_date != today` to prevent midnight
     flicker.
   - Reserve up to half of the daily charge-slot budget (max 3 hours) for
     profitable slots before `14:00` so cheap late-evening prices never starve
     morning charging.
   - Compute sell plans and export curtailment from **net ex-VAT export price**
     (`spot_ex_vat - margin`), and charge plans from **all-in import price**
     (`spot + margins + network fee + taxes + VAT`).
   - Use `sensor.<device>_battery_charge` (usable kWh between `min_soc` and
     `max_soc`) — not nominal nameplate capacity — in SoC projections, and
     target `100%` usable `battery_level`.
5. **If requested, update Lovelace**:
   - Place `input_select.battery_operating_mode` behind a hold-to-unlock lock
     card on the inverter controls view.
   - Add a read-only status badge/tile on the main overview that navigates to
     the controls view.

## 5. Validate and verify live

Never stop right after saving YAML. Verify on the live system:

1. **Config check**: run `/api/config/core/check_config` and require
   `result: valid` with zero errors before reloading.
2. **Reload cleanly**: reload `input_select`, `input_number`, `timer`,
   `template`, and `automation` (or restart HA if packages were newly added).
3. **Entity health check**: confirm every new helper, template sensor, and
   blueprint automation is `on`/valid — zero `unavailable` or `unknown`
   entities and zero new entries under **Settings → System → Repairs**.
4. **Live smoke test (with the owner watching)**:
   - Check the automation trace of the Operating Modes Controller.
   - Confirm `ems_mode` is `self_consumption` or `forced` (not `external_ems`).
   - Briefly test `Self-consumption` and `Hold` (or `Backup charge (100%)` for
     1–2 minutes if the battery is below 95% and the owner agrees) and confirm
     Modbus readback matches.
   - If testing live grid charging, verify every phase current stays below
     `main_fuse_amps * 0.90` and `battery_charging_power` tracks the expected
     paced/clamped power.
   - Return `input_select.battery_operating_mode` to the owner's preferred mode
     (`Auto` or `Self-consumption`).
5. **Hand over clearly**: list every file created or modified, the backup
   location, the live entity IDs wired, and how to pause automation
   (`Manual (paused)` or the 2-hour manual-override timer).
