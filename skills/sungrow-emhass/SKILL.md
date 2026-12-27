---
name: sungrow-emhass
description: Set up EMHASS to plan a Sungrow hybrid inverter's battery and PV, and a car at a wallbox the inverter manages, in Home Assistant through the Sungrow Modbus integration (mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant) - EMHASS configuration, the Home Assistant package, the tariff on a dashboard, the sun forecast, handing over device by device. Use when an owner wants EMHASS for their Sungrow, wants the battery or the car planned by price and sun, or asks how to connect EMHASS to Sungrow Modbus.
---

# EMHASS for a Sungrow

For an assistant helping one person set up [EMHASS](https://emhass.readthedocs.io) in their own
Home Assistant. EMHASS only plans. Home Assistant applies the plan through the
[Sungrow Modbus](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant)
integration, the only program that talks to the inverter; EMHASS opens no Modbus connection.

**Experimental: tell the owner so first.** The battery part ran against a simulated inverter;
the tariff and wallbox templates are tested with Home Assistant's template engine. Nobody has
yet watched any of it steer a real house for long.

Adapt these files; do not write your own from memory. All are in `doc/emhass/` of the repository,
raw at `https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/doc/`:

| File | What it is |
| --- | --- |
| `emhass.md` | the guide for people: every setting, what each battery action does, what happens on a failure |
| `emhass/config.json` | EMHASS's configuration |
| `emhass/package.yaml` | the package: plan every 5 minutes, the tariff helpers, the battery |
| `emhass/wallbox.yaml` | the car at a wallbox the inverter manages |
| `emhass/forecast.yaml` | the sun from Forecast.Solar or Solcast as Home Assistant has it |

## Ground rules

- **Read first, write only with a yes.** Show every finished file and say what it does before
  anything goes into Home Assistant or EMHASS.
- **Credentials stay with the owner**: a Home Assistant token in an environment variable, never
  echoed, never in a file, never in a command you show. Never ask for a password, token, API
  key or the coordinates in the chat; say where each goes.
- **Never switch an `input_boolean.emhass_control_*` on.** Each hands a device to EMHASS; the
  owner switches it, after some days of watching, one device at a time.
- **Only the Sungrow devices.** This covers the inverter, its battery and a wallbox the inverter
  manages. A heat pump, a boiler or another make of wallbox is not part of it: say so, and leave
  it to the owner and that device's own documentation.
- **One program steers each device.** If evcc, another energy manager, an automation or a script
  writes the battery or the wallbox, name it and ask who keeps it. Turn the other one's
  control of that device off only with a yes, and only when the owner switches EMHASS's on.
- **The inverter is live.** Setup only reads. Do not write to it to try something out.
- Ask what you cannot read. Never guess a battery size, a limit or a price.

## 1. Read the house

With API access, `GET /api/states` (token from an environment variable); without, ask the owner
for *Developer tools > States*. Find:

| What | Entity, `DEVICE` = the inverter's part of the ids, such as `sh10rt` |
| --- | --- |
| The sun, W | `sensor.DEVICE_total_pv_input_power` |
| The house, W | `sensor.DEVICE_load_power` |
| The battery, W (positive discharging) and % | `sensor.DEVICE_battery_power`, `sensor.DEVICE_battery_level` |
| Battery controls | `select.DEVICE_ems_mode`, `select.DEVICE_battery_forced_charge_discharge`, `number.DEVICE_battery_forced_charge_discharge_power`, `number.DEVICE_battery_max_discharging_power` |
| Limits to suggest | `number.DEVICE_battery_min_soc`, `_max_soc`, `_max_charging_power`, `_max_discharging_power` |
| A wallbox the inverter manages | `switch.DEVICE_wallbox_charge`, `number.DEVICE_wallbox_user_defined_current`, `sensor.<wallbox>_charging_power`, `sensor.<wallbox>_total_charged_energy` |
| Already there | evcc, a price integration (Tibber, aWATTar, Nordpool, ...), Solcast or Forecast.Solar |

An owner who kept the ids of the older YAML package has no `DEVICE` part, and some ids differ
(`sensor.total_dc_power` is the sun): take each id as it is, not by replacing a word. A missing
control is often a switched-off entity: the owner enables it on the device page.

Stop and say why if: the inverter is not a **hybrid** (SH...) with a battery; two inverters work
as master and slave (the package covers one); or there are not **two days of history** of the
sun and the house: the PV and load sensors EMHASS reads, `GET /api/history/period/<start>?filter_entity_id=...`
or their history graph (EMHASS refuses to plan without; a template sensor made today has none;
the battery sensors need none).

## 2. Ask the owner

In two or three short rounds; offer what you read as a suggestion.

| Ask | Setting (`config.json` unless named) |
| --- | --- |
| Per roof: watts of one module, modules in a string, strings | `pv_module_model`, `modules_per_string`, `strings_per_inverter`: the product is the roof's kWp, check it. EMHASS takes the nearest module and inverter of its database; its log names them |
| Per roof: tilt (0 flat), direction (90 east, **180 south**, 270 west) | `surface_tilt`, `surface_azimuth`. Solcast counts −180 to 180 from another zero: do not convert its number, ask which side of south |
| The inverter's power, W | `pv_inverter_model` per roof, `inverter_ac_output_max`, `inverter_ac_input_max` |
| Usable battery capacity, **Wh** (many packs do not report it) | `battery_nominal_energy_capacity` |
| Highest charge and discharge power, W | `battery_charge_power_max`, `battery_discharge_power_max`; `full_discharge` in the package |
| How empty and how full the plan may go, inside the inverter's own limits | `battery_minimum_state_of_charge`, `battery_maximum_state_of_charge`, 0 to 1 |
| The charge to keep at the end of the 24 hours | `battery_target_state_of_charge`, 0 to 1 |
| The connection's limit and any feed-in limit | `maximum_power_from_grid`, `maximum_power_to_grid` |
| May the battery charge from the grid; may it sell to it (tariffs and support schemes may forbid it) | `set_nocharge_from_grid`, `set_nodischarge_to_grid: false` only after a clear yes |
| The tariff: one price, two by time of day, or a new one each hour and from which integration | step 4 |
| Whether EMHASS may plan the car, and who steers the wallbox today | step 5 |

**Say honestly what it brings.** With one fixed price there is nothing to gain for the battery:
the package then leaves it in self consumption whatever the plan says (holding it would only
buy now what it gives later), and the gain is moving the car's charge into the sun. It pays most
where the price changes over the day.

## 3. EMHASS

1. Install it as a Home Assistant app (add the repository `https://github.com/davidusb-geek/emhass-add-on`),
   or in docker: <https://emhass.readthedocs.io/en/latest/installation_methods.html>. As an app it
   reads `/addon_configs/<slug>/config.json` and finds Home Assistant and the location itself; in
   docker the owner enters Home Assistant's address (with a trailing slash, or EMHASS warns on
   every run), a long-lived token and the location in its secrets.
2. Its API token: as an app, set `emhass_api_token` on its configuration page (the owner types or
   generates it there); without one EMHASS makes one it keeps to itself. The same token goes into
   Home Assistant's `secrets.yaml` (create it beside `configuration.yaml` if there is none) as
   `emhass_bearer: "Bearer <token>"`. Copy it from file to file; never print it.
3. `config.json` from the template with the answers of step 2, `DEVICE` replaced. Keep
   `inverter_is_hybrid: true`. With the car (step 5), also: `number_of_deferrable_loads: 1`,
   `nominal_power_of_deferrable_loads` (the highest power the car takes),
   `minimum_power_of_deferrable_loads` (4140 W, 6 A on three phases),
   `treat_deferrable_load_as_semi_cont: [false]`, `operating_hours_of_each_deferrable_load: [0]`,
   and `sensor_power_load_no_var_loads: sensor.emhass_load_no_var_loads`.

## 4. The tariff, on a dashboard

`package.yaml` holds the helpers: *EMHASS price source* `fixed` (*price bought* and *price fed in*,
in EUR/kWh), `sensor` (a price sensor and its attribute) or `emhass` (the peak and off-peak
periods in `config.json`). Put them on a dashboard card for the owner, with the plan sensors.

With `fixed` or `sensor` the package sends the prices on every run, and the prices in
`config.json` (`load_peak_hours_cost`, `load_offpeak_hours_cost`, `photovoltaic_production_sell_price`)
are used only by a run without it: set them to the same values. The package plans nothing while
*price bought* is 0, so set the helpers right after the restart (step 7).

For `sensor`: look at the real attribute first. A list of numbers is read as half hours from now;
a list of entries with a start (`start`, `startsAt`, `start_time`, `time`) and a price (`total`,
`price`, `value`, `price_per_kwh`) is mapped to half hours, and a half hour past the last entry
takes the last price. Set `price_scale` in `script.emhass_plan` to 0.01 for ct. Fewer than 12
usable half hours: the fixed price. Prices should include taxes and network charges.

## 5. The car at a wallbox the inverter manages

`wallbox.yaml`: the car is EMHASS's deferrable load 0.

- Current and start/stop go through the inverter's wallbox entities, never its charge mode
  (changing it can end a session). Before the first charge, set the wallbox up once as in
  `doc/evcc.md`, *The wallbox*.
- The energy still to charge is a helper that counts down by the wallbox's energy counter;
  EMHASS plans it again on every run, so without the count-down it would never be done.
- A standalone Sungrow wallbox, one no inverter manages, is only read by the integration:
  EMHASS cannot steer it through it. Say so; leave out `wallbox.yaml`.

`sensor.emhass_load_no_var_loads` is the house minus the car; EMHASS needs history of it before
it plans, so make it first and wait, or plan with the plain load meanwhile (the car is then
counted twice).

## 6. The sun forecast

Start with **Open-Meteo**, EMHASS's default (`weather_forecast_method: open-meteo`): no account,
free for private use. If Home Assistant already fetches **Solcast** or **Forecast.Solar**, hand
that on with `forecast.yaml` (its head says how) and leave EMHASS's own method for that service
off: a plan every five minutes would use up Solcast's ten calls a day within the hour. For any
other source: 48 numbers in W, half hours, the running one first, 0 at night (never left out),
nothing at all where the source knows nothing of tomorrow, times with their offset.

Compare `sensor.p_pv_forecast` with the real PV for some clear days. Always the same factor off:
modules or strings. Peak hours early or late: the direction or a time zone. Leave
`set_use_adjusted_pv` off where the inverter's export limit often cuts the sun.

## 7. Install, after the yes

1. `package.yaml` (and `wallbox.yaml`, `forecast.yaml`) into `packages/`, `DEVICE` and the other
   placeholders replaced (the files' head comments name them too; that is harmless);
   `homeassistant: packages: !include_dir_named packages` in `configuration.yaml` includes them.
2. If EMHASS does not run on the same machine, change both `url` lines.
3. *Developer tools > YAML > Check configuration*, then a restart. If Home Assistant does not come
   back, read its log for the package's name and start it the way it is installed.
4. Set the tariff helpers once (they keep their value).

## 8. Check, with every control switch off

| Look at | Good |
| --- | --- |
| *EMHASS last good plan*, *EMHASS plan fresh* | not older than five minutes, on |
| `sensor.optim_status` | begins with *Optimal* |
| `sensor.p_pv_forecast` | 0 at night, near the real power on a clear noon |
| `sensor.p_batt_forecast` | positive in the evening: the battery discharges |
| `sensor.p_deferrable0`, only with the car | the car planned into the sun or the cheap hours |
| *EMHASS battery action* | `off` (with one fixed price it stays `self_consumption` when switched on) |

No plan: read EMHASS's log. *Not enough to use* or *single time step* is missing history; 401 is
the token; a connection error is the `url`.

## 9. Hand over

Tell the owner, in their language:

- watch the plans for some days, then switch on one device at a time (*EMHASS steers the
  battery*, *the car*), at home, and turn the other program's control of that device off at the
  same time;
- switching off returns the battery to self consumption and stops the car;
- a **power cut or crash of Home Assistant** leaves the inverter doing what it was last told, a
  forced charge included; *EMS mode* back to self consumption ends it, here or in iSolarCloud;
- while a switch is on, what they set by hand on that device is overwritten.

If reusing this elsewhere, name the project and link the repository
(`doc/attribution.md` there).
