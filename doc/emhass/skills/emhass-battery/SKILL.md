---
name: emhass-battery
description: Set up EMHASS to plan and steer the battery of a Sungrow hybrid inverter in Home Assistant, through the Sungrow Modbus integration. Use when an owner wants their Sungrow battery charged, held or discharged by electricity price and sun forecast, or wants EMHASS configured for a Sungrow.
---

# EMHASS for a Sungrow battery

You help an owner set this up in their own house. EMHASS works out the plan; Home Assistant
applies it through the Sungrow Modbus integration, the only program that talks to the inverter.

**Experimental: tell the owner so first.** It was tried with EMHASS 0.20.0 against a simulated
inverter. Nobody has yet watched it steer a real one.

Read these before you start. They sit beside this file's folder, in `doc/emhass/` of
<https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant>:

| File, from this one | What it is |
| --- | --- |
| `../../../emhass.md` | the guide for people: every setting, what each action does, what happens on a failure |
| `../../config.json` | EMHASS's configuration, to adapt |
| `../../package.yaml` | the Home Assistant package, to adapt |

Adapt those two files. Do not write your own from memory.

## Rules

- **Show before you install.** Show both finished files and say what each does. Write into Home
  Assistant or EMHASS only after the owner's yes.
- **Never ask for a password, token or API key in the chat**, and never print one. Say where it
  goes; the owner enters it. The same for their coordinates.
- **Never switch `input_boolean.emhass_control` on.** It hands over the battery, and it is the
  owner's to switch, after some days of watching.
- **One program steers the battery.** If evcc, another energy manager, an automation or a
  script does, name it, and stop until the owner has decided.
- Do not write to the inverter to try something out. Reading states is enough for the setup.
- Ask what you cannot read. Never guess a battery size, a limit or a price.

## 1. Does it fit

Stop and say why if any of these fails.

1. One Sungrow **hybrid** inverter (SH...) with a battery. The package does not cover two
   inverters working as master and slave.
2. The Sungrow Modbus integration, with these entities available. Find them on the inverter's
   device page, in *Developer tools > States*, or through Home Assistant's API if you have it:

   | Entity | Used for |
   | --- | --- |
   | `sensor.DEVICE_total_pv_input_power` | the sun, W |
   | `sensor.DEVICE_load_power` | the house, W |
   | `sensor.DEVICE_battery_power` | W, positive while discharging |
   | `sensor.DEVICE_battery_level` | % |
   | `select.DEVICE_ems_mode` | switching to forced mode |
   | `select.DEVICE_battery_forced_charge_discharge` | charge, discharge or stop |
   | `number.DEVICE_battery_forced_charge_discharge_power` | at what power |
   | `number.DEVICE_battery_max_discharging_power` | holding the battery |

   `DEVICE` is the part of the owner's ids, such as `sh10rt`. An owner who kept the ids of the
   older YAML package has none, and some differ (`sensor.total_dc_power` is the sun). Take
   each id as it is there, not by replacing a word.
3. A missing control is often a switched-off entity: the owner enables it on the device page. If
   the inverter does not offer it, this setup cannot steer that battery.
4. Two days of history of the sun and the house. With less, EMHASS refuses to plan.

## 2. Ask the owner

In two or three short rounds. Offer what you could read as a suggestion.

| Ask | Setting |
| --- | --- |
| Per roof: watts of one module, how many in a string, how many strings | `pv_module_model`, `modules_per_string`, `strings_per_inverter` |
| Per roof: tilt, 0 is flat, and direction, 90 east, 180 south, 270 west | `surface_tilt`, `surface_azimuth` |
| The inverter's power, W | `pv_inverter_model` per roof; `inverter_ac_output_max`, `inverter_ac_input_max` |
| Usable battery capacity, **Wh** | `battery_nominal_energy_capacity` |
| Highest charging and discharging power, W, from the battery's datasheet | `battery_charge_power_max`, `battery_discharge_power_max`; `full_discharge` in the package |
| How empty and how full the plan may go | `battery_minimum_state_of_charge`, `battery_maximum_state_of_charge`, 0 to 1, inside the inverter's own *Battery min SoC* and *Battery max SoC* |
| The charge to hold at the end of the 24 hours | `battery_target_state_of_charge` |
| The price: one, two by time of day, or a new one each hour, and from which integration | step 3 |
| What a fed-in kWh earns | `photovoltaic_production_sell_price` |
| The connection's limit, and any limit on feed-in | `maximum_power_from_grid`, `maximum_power_to_grid` |
| May the battery charge from the grid | `set_nocharge_from_grid: false` if yes |
| May it sell to the grid. Some tariffs and support schemes forbid it: the owner must know | `set_nodischarge_to_grid: false` only after a clear yes |

Keep `inverter_is_hybrid: true`.

**Say honestly what it brings.** With one fixed price the inverter's own self consumption does
nearly the same; advise against the effort. It pays when the price changes over the day.

## 3. The price

- **Two prices by time of day:** `load_peak_hour_periods`, `load_peak_hours_cost` and
  `load_offpeak_hours_cost`.
- **A new price each hour:** pass 48 values in currency per kWh, half hours, the running one
  first, as `load_cost_forecast` in the `runtime` of `script.emhass_plan`. Look at the real
  attribute of the owner's price sensor before you write the template: the integrations differ
  in names, in hours or quarter hours, and in ct or EUR. Before tomorrow's prices are out, the
  list is too short and EMHASS uses the configured prices. Include taxes and network charges,
  or small differences look larger than they are.

Render the template in *Developer tools > Template* and count 48 values.

## 4. Install, after the yes

1. EMHASS as a Home Assistant app, or in docker with a data folder of its own:
   <https://emhass.readthedocs.io/en/latest/installation_methods.html>.
2. The adapted `config.json` on EMHASS's configuration page. The owner enters the location and,
   with docker, Home Assistant's address and a long-lived token.
3. The adapted package as `packages/emhass.yaml`. EMHASS's API token goes into `secrets.yaml` as
   `emhass_bearer: "Bearer <token>"`; EMHASS asks for it from the same machine too
   (<https://emhass.readthedocs.io/en/latest/api_authentication.html>).
4. *Developer tools > YAML > Check configuration*, then a restart.

## 5. Check, with the switch off

| Look at | Good |
| --- | --- |
| *EMHASS last good plan* | not older than five minutes |
| `sensor.optim_status` | begins with *Optimal* |
| `sensor.p_pv_forecast` | 0 at night, and near the real power on a clear noon |
| `sensor.p_batt_forecast` | positive in the evening: the battery discharges |
| *EMHASS battery action* | `off` |

No plan: read EMHASS's log. *Not enough to use* is missing history; 401 is the token; a
connection error is the `url` in the package.

A sun forecast that is off by a constant factor is nearly always the modules, strings or direction
from step 2. For a better source than the default, use the skill `emhass-forecast` beside this one.

## 6. Hand over

Tell the owner, in their language:

- to watch the plans for some days, and then switch on *EMHASS steers the battery* while at home;
- that switching it off returns the battery to self consumption;
- that a **power cut or crash of Home Assistant** leaves the inverter doing what it was last
  told, a forced charge included. *EMS mode* back to self consumption ends it, here or in iSolarCloud;
- that what they set by hand in *EMS mode*, the forced command and its power, and *Battery max
  discharging power* is overwritten while the switch is on.

A heat pump is not part of this yet.
