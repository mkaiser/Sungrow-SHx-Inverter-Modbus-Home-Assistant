# Operating modes and export curtailment

The integration exposes your inverter's low-level Modbus controls — *EMS mode*,
*Battery forced charge/discharge*, *Forced power*, and *Feed-in limit* — and
stops there on purpose. How and when a house charges from the grid, holds its
battery, or stops exporting at negative prices depends on your tariff, fuse
size, and backup needs, so nothing is installed automatically.

This page pairs two tariff-agnostic Home Assistant blueprints with a clean
pattern for connecting any dynamic-tariff planner on top:

- **[Operating Modes Controller](../blueprints/automation/sungrow_modbus/operating_modes.yaml)**
  (hybrid `SH` inverters): one controller that owns the inverter's battery mode,
  switches between five high-level modes, paces grid charging across the current
  charging block, and protects your main fuse per phase.
- **[Export Price Guard](../blueprints/automation/sungrow_modbus/export_price_guard.yaml)**
  (hybrid `SH` and string `SG` inverters): curtails grid export whenever your
  net export price drops to or below a threshold, and restores your normal limit
  when prices recover.

## One writer for the battery

Give the battery **one** owner. If you use the Operating Modes Controller
blueprint, do not also run [evcc's battery scripts](evcc.md), EMHASS battery
writers, or other automations that write `ems_mode` or
`battery_forced_charge_discharge`. Two writers fight over the same registers and
leave the inverter in whichever state wrote last.

The Operating Modes Controller writes only while the inverter is in
`self_consumption` or `forced` mode, so an external EMS or VPP (`external_ems`)
is never overruled.

## Check your entity IDs

Both blueprints use Home Assistant entity selectors, so they work identically
with fresh device-scoped entity IDs and with migrated YAML package IDs
([entity_names.md](entity_names.md) lists both). The seven controls involved
are:

| Fresh device-scoped ID | Migrated YAML package ID |
| --- | --- |
| `select.<device>_ems_mode` | `select.ems_mode` |
| `select.<device>_battery_forced_charge_discharge` | `select.battery_forced_charge_discharge` |
| `number.<device>_battery_forced_charge_discharge_power` | `number.battery_forced_charge_discharge_power` |
| `number.<device>_battery_max_charging_power` | `number.battery_max_charge_power` |
| `number.<device>_battery_max_discharging_power` | `number.battery_max_discharge_power` |
| `switch.<device>_feed_in_limit_mode` | `switch.export_power_limit` |
| `number.<device>_feed_in_limit` | `number.export_power_limit` |

`<device>` is your inverter's slugified name (for example `sh10rt`).

## The five operating modes

Create one `input_select` helper — the blueprint reads its state to decide what
the inverter should do:

| Operating mode | Inverter writes | What it does |
| --- | --- | --- |
| **Auto** | Follows optional `charge`, `sell`, and `hold` request binary sensors (`charge` wins over `sell`, which wins over `hold`, else `self_consumption`) | Normal automated operation driven by your tariff or schedule planner. |
| **Self-consumption** | `ems_mode: self_consumption`, `forced: stop` | Standard solar self-consumption; ignores all tariff slots. |
| **Hold** | `ems_mode: forced`, `forced: stop` | Battery bypass mode: preserves battery SoC without modifying `battery_max_discharging_power`. |
| **Backup charge (100%)** | `ems_mode: forced`, `forced: charge` at max safe fuse-limited power | Charges from the grid to 100% usable SoC (for example before a storm or grid outage), tapering gently above 99.5%. |
| **Manual (paused)** | *None* | Stands down completely so you can operate the inverter's raw controls by hand. |

> **Hold and PV charging:** `Hold` uses Sungrow's Battery Bypass mode
> (`ems_mode: forced`, `forced: stop`) so it never overwrites your configured
> `battery_max_discharging_power` ceiling. If you specifically want solar PV to
> keep charging the battery while blocking discharge (for example during an EV
> charge), see the 10 W self-consumption pattern in [scenes.md](scenes.md) and
> [evcc.md](evcc.md).

You can localize the option labels in your `input_select` (for example into
German or Estonian) and enter your exact option text in the blueprint's *Option
text* inputs.

## 1. Create the helpers

Only the `input_select` is required. The `input_number` helpers and override
`timer` are optional — if omitted, the blueprint uses its built-in numeric
defaults.

```yaml
input_select:
  battery_operating_mode:
    name: Battery operating mode
    icon: mdi:battery-sync-outline
    options:
      - "Auto"
      - "Self-consumption"
      - "Hold"
      - "Backup charge (100%)"
      - "Manual (paused)"

# Optional: expose fuse limit and max grid charge power on your dashboard
input_number:
  main_fuse_amps:
    name: Main fuse per phase
    min: 6
    max: 63
    step: 1
    mode: box
    unit_of_measurement: A
    initial: 16

  battery_grid_charge_max_power:
    name: Max grid charge power
    min: 1500
    max: 10000
    step: 100
    mode: box
    unit_of_measurement: W
    initial: 10000

# Optional: pause the controller for 2 hours after a manual change on the inverter
timer:
  battery_manual_override:
    name: Battery manual override
    duration: "02:00:00"
    restore: true
```

If you add `timer.battery_manual_override`, pair it with this small companion
automation so hand-editing the inverter's raw controls pauses the controller
automatically:

```yaml
automation:
  - id: sungrow_manual_override
    alias: Sungrow — Pause operating mode on manual change
    mode: restart
    triggers:
      - trigger: event
        event_type: call_service
        event_data:
          domain: select
          service: select_option
    conditions:
      - condition: template
        value_template: >-
          {% set eid = trigger.event.data.service_data.entity_id | default('') %}
          {% set targets = [eid] if eid is string else (eid if eid is iterable else []) %}
          {{ trigger.event.context.user_id is not none
             and ('select.<device>_ems_mode' in targets
                  or 'select.<device>_battery_forced_charge_discharge' in targets) }}
    actions:
      - action: timer.start
        target:
          entity_id: timer.battery_manual_override
```

## 2. Import and configure the Operating Modes blueprint

Copy
[`blueprints/automation/sungrow_modbus/operating_modes.yaml`](../blueprints/automation/sungrow_modbus/operating_modes.yaml)
into your Home Assistant `/config/blueprints/automation/sungrow_modbus/`
directory (or import it by URL under **Settings → Automations & scenes →
Blueprints → Import blueprint**), then create one automation from it.

### How adaptive charge pacing works

When you point the optional **Charge plan sensor** input at a sensor whose
`slots` attribute lists today's scheduled `HH:MM` charge slots:

- **Block-aware slot counting:** Starting from the current slot, the controller
  counts remaining slots only within the **current charging block**, stopping
  as soon as it hits a gap of at least `block_gap_minutes` (default `180` min).
  That prevents cheap late-evening slots from inflating the remaining-hours
  denominator and under-charging the battery during the morning window.
- **Usable SoC math:** In `sungrow_modbus`, `sensor.<device>_battery_level` is
  already scaled `0–100%` across `min_soc..max_soc`, matching
  `sensor.<device>_battery_charge` (usable kWh in that exact window). Target SoC
  therefore defaults to `100%` (not `battery_max_soc`).
- **Per-phase main-fuse protection:**
  - On **3-phase** houses (Phase A, B, and C meter power sensors wired), the
    controller subtracts the inverter's own symmetric AC draw from each phase to
    find the busiest house phase, then caps total 3-phase charging to
    `3 * (fuse_amps * phase_voltage * safety_factor - busiest_phase_house_w)`
    rounded **down** to 100 W.
  - On **1-phase** houses (leave Phase B and C empty), it caps charging to
    `fuse_amps * phase_voltage * safety_factor - house_load_w`.
  - If a heavy appliance saturates a phase so remaining headroom drops below
    `fuse_pause_power` (default `500 W`), grid charging pauses cleanly to
    `self_consumption` until the next minute tick when headroom returns.
- **Ceiling respect:** Charge and forced-sell powers are always clamped to
  `number.<device>_battery_forced_charge_discharge_power`'s `max` attribute and
  (when wired) the inverter's own `battery_max_charging_power` and
  `battery_max_discharging_power`, without overwriting those settings.

## 3. Import the Export Price Guard blueprint

Copy
[`blueprints/automation/sungrow_modbus/export_price_guard.yaml`](../blueprints/automation/sungrow_modbus/export_price_guard.yaml)
into `/config/blueprints/automation/sungrow_modbus/` and create an automation
pointing at:

- Your **net export price sensor**
- `switch.<device>_feed_in_limit_mode` (or `switch.export_power_limit`)
- `number.<device>_feed_in_limit` (or `number.export_power_limit`)
- Optionally `select.<device>_ems_mode` on hybrid inverters (leave empty on `SG`
  string inverters)

> **Use net export price, not VAT-included retail spot.** In most European spot
> markets (Nord Pool, EPEX, Tibber, Amber), residential feed-in settles at the
> ex-VAT spot price minus your seller's export margin. Comparing against a
> VAT-included import price sensor causes the inverter to keep exporting during
> negative or loss-making net export intervals.

By default (`disable_limit_switch_when_profitable: false`), the blueprint keeps
`feed_in_limit_mode` on and switches the watt limit between `0 W` and your
normal export limit (or the entity's `max` attribute when set to `0`). This is
safe for sites with a grid-contracted export cap below the inverter's rating.

## 4. Connecting a dynamic-tariff planner (optional)

Keeping the **planner** (which knows your country's spot API, VAT, network
tariffs, and solar forecast) separate from the **controller blueprint** (which
talks to Sungrow Modbus safely) lets you swap tariffs without touching inverter
control logic.

Your planner only needs to publish:

1. `binary_sensor.battery_charge_request` — `on` during scheduled grid-charge
   slots
2. *(Optional)* `binary_sensor.battery_sell_request` — `on` during profitable
   forced-discharge slots
3. *(Optional)* `binary_sensor.battery_hold_request` — `on` when battery
   discharge should pause (for example while an EV charges from cheap grid power)
4. *(Optional)* `sensor.battery_charge_plan` with attributes:
   - `plan_date`: `"YYYY-MM-DD"` (local date the plan was computed for)
   - `slots`: sorted list of `"HH:MM"` start times for today
   - `slots_tomorrow`: sorted list of `"HH:MM"` start times for tomorrow

### Four pitfalls to avoid in any tariff planner

1. **Midnight rollover flicker:** Price integrations often roll `today` over a
   few seconds after `00:00:00`. Store `plan_date` on your plan sensor and fall
   back to `slots_tomorrow` whenever `plan_date != now().strftime('%Y-%m-%d')`.
2. **Evening slots starving morning charging:** If late-evening spot prices are
   slightly cheaper than overnight prices, a naive "pick the cheapest *N* slots
   of the day" planner puts the whole budget into `22:00–23:45` and leaves the
   battery empty through the morning peak. Reserve up to half of your daily slot
   budget for profitable slots before `14:00`.
3. **VAT skew on export and sell thresholds:** Compute sell plans and
   zero-export curtailment from net export price (`spot_ex_vat - margin`), while
   computing grid-charge plans from all-in import price (`spot + margins +
   time-of-use network fee + taxes + VAT`).
4. **Usable vs nominal capacity in SoC projections:** When estimating whether
   the battery will last until the next cheap charge window, divide expected net
   load by usable `sensor.<device>_battery_charge` (kWh between `min_soc` and
   `max_soc`), not total nameplate capacity.

Minimal contract example for `binary_sensor.battery_charge_request`:

```yaml
template:
  - binary_sensor:
      - name: Battery charge request
        unique_id: battery_charge_request
        state: >-
          {% set n = now() %}
          {% set q = '%02d:%02d' % (n.hour, (n.minute // 15) * 15) %}
          {% set plan_date = state_attr('sensor.battery_charge_plan', 'plan_date') %}
          {% if plan_date is none or plan_date == n.strftime('%Y-%m-%d') %}
            {% set slots = state_attr('sensor.battery_charge_plan', 'slots') or [] %}
          {% else %}
            {% set slots = state_attr('sensor.battery_charge_plan', 'slots_tomorrow') or [] %}
          {% endif %}
          {{ q in slots }}
```

## 5. Dashboard tips

The integration's own dashboard ([dashboard.md](dashboard.md)) puts raw inverter
controls behind a hold-to-unlock lock so a stray tap on a phone cannot start a
forced discharge. Do the same for `input_select.battery_operating_mode`:

- Put the editable mode selector on your controls tab (behind a lock card if you
  use one).
- Show a read-only tile or badge on your overview page that navigates to the
  controls tab instead of toggling directly.

## Agent-assisted setup

If you use a coding agent with Home Assistant access, this repository includes a
guided setup skill at `.agents/skills/setup-operating-modes/SKILL.md` (with a
Claude Code stub at `.claude/skills/setup-operating-modes/SKILL.md`) that
inspects your live `sungrow_modbus` entities, asks about your fuse rating,
phases, and tariff, installs the helpers and blueprints, and verifies the live
automation trace.
