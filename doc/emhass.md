# EMHASS plans the battery and the car

> **Experimental.** The battery part was tried with EMHASS 0.20.0, Home Assistant
> and a simulated inverter: planning, charging from the grid, holding, and every
> failure listed under [What happens when something fails](#what-happens-when-something-fails).
> An assistant new to it set it up from the skill with EMHASS 0.21.0, planning only.
> The tariff and wallbox templates are tested with Home Assistant's template
> engine only. Nobody has yet watched it steer a real house. Let it plan for some
> days before you switch any control on.

[EMHASS](https://emhass.readthedocs.io) works out when your battery should charge,
wait or discharge, from the weather, your usual consumption and your electricity
price. It only plans. Home Assistant applies the plan through this integration, so
EMHASS opens no Modbus connection of its own.

It pays where the price changes over the day. With one fixed price, holding the battery
gains nothing, and the package leaves it in the inverter's own self consumption.

This page is for **one hybrid inverter with a battery**. Let only one program steer
the battery: switch off any other automation, scene or energy manager that does.

## What you need

- This integration, with *EMS mode* and *Battery forced charge/discharge* on the
  inverter's device page.
- EMHASS, as a Home Assistant app or in docker:
  [installation](https://emhass.readthedocs.io/en/latest/installation_methods.html).
- Your inverter's name in entity ids, `sh10rt` in `sensor.sh10rt_battery_level`.
  The files below say `DEVICE` in its place. If you took over the YAML package's ids,
  they have no device in front and some differ: [entity_names.md](entity_names.md).
- **Two days of history** of PV and load in Home Assistant. With less, EMHASS
  refuses to plan and says *not enough to use* in its log.

## 1. Configure EMHASS

Take [emhass/config.json](emhass/config.json), replace `DEVICE`, and enter it on
EMHASS's configuration page. Set these to your house:

| Setting | Yours |
| --- | --- |
| `pv_module_model`, `modules_per_string`, `strings_per_inverter` | watts of one module, how many in a string, how many such strings |
| `surface_tilt`, `surface_azimuth` | the roof: 0 is flat; 90 east, 180 south, 270 west |
| `pv_inverter_model`, `inverter_ac_output_max`, `inverter_ac_input_max` | the inverter's power in W |
| `battery_nominal_energy_capacity` | Wh |
| `battery_charge_power_max`, `battery_discharge_power_max` | W |
| `battery_minimum_state_of_charge`, `battery_maximum_state_of_charge` | 0 to 1, inside *Battery min SoC* and *Battery max SoC* |
| `load_peak_hour_periods`, `load_peak_hours_cost`, `load_offpeak_hours_cost` | when power is dear, and both prices per kWh |
| `photovoltaic_production_sell_price` | what you get per kWh fed in |

Roofs facing several ways: give the five module and roof settings and
`pv_inverter_model` one value per roof, in the same order.

In EMHASS's secrets, or the app's options, set your location, Home Assistant's
address and a long-lived access token.

**The weather** comes from [Open-Meteo](https://open-meteo.com), without an account,
free for private use. EMHASS sends it your location, rounded to about a kilometre.
If Home Assistant already has a forecast from Forecast.Solar or Solcast, hand it on with
[emhass/forecast.yaml](emhass/forecast.yaml), which says how. More sources are in
[EMHASS's forecast page](https://emhass.readthedocs.io/en/latest/forecasts.html).

**With an AI agent:** give it the skill
[sungrow-emhass](../skills/sungrow-emhass/SKILL.md), by its address
`https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-emhass/SKILL.md`.
It reads your entities, asks about your house and shows you every file before anything is installed.

## 2. Add the package to Home Assistant

1. Copy [emhass/package.yaml](emhass/package.yaml) to `packages/emhass.yaml` in Home
   Assistant's configuration folder. Replace `DEVICE` everywhere, and set
   `full_discharge` to your battery's highest discharge power in W.
2. If EMHASS does not run on the same machine, change both `url` lines.
3. In `configuration.yaml`:

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

4. In `secrets.yaml`, with [EMHASS's API token](https://emhass.readthedocs.io/en/latest/api_authentication.html):

   ```yaml
   emhass_bearer: "Bearer <the token>"
   ```

5. Restart Home Assistant.

## 3. Watch, then switch on

Every five minutes Home Assistant now asks for a plan. `sensor.p_batt_forecast` is
the battery's planned power, **positive while discharging**, and its attributes hold
the hours ahead. `sensor.p_pv_forecast` is the expected sun: compare it with your real
production for some days.

When the plans make sense, switch on **EMHASS steers the battery**. *EMHASS battery
action* shows what it does:

| Action | The battery | When |
| --- | --- | --- |
| `self_consumption` | works as always | the plan wants what the inverter does anyway |
| `limit` | discharges no more than planned, 10 W at the least; still charges from the sun | it is worth keeping the energy for later |
| `charge` | charges from the grid | power is cheap now and dear later |
| `discharge` | feeds into the grid | only if you set `set_nodischarge_to_grid` to false |
| `no_plan` | works as always | there is no plan younger than 45 minutes |
| `off` | is yours | the switch is off |

The package sets *EMS mode*, *Battery forced charge/discharge* with its power, and
*Battery max discharging power*. What you set there by hand is overwritten while the
switch is on.

## The tariff

The package brings the price as helpers, to put on a dashboard: **EMHASS price source**
and **EMHASS price bought** and **fed in**, in EUR/kWh. Set them once after the restart:
while *price bought* is 0, nothing is planned.

| Source | Prices EMHASS plans with |
| --- | --- |
| `fixed` | the two helpers; the battery then stays in self consumption whatever the plan says, as nothing is gained by holding it |
| `sensor` | **EMHASS price sensor** and **EMHASS price attribute**: a price integration's list of the coming prices, mapped to half hours; a half hour past its end takes the last price; fewer than 12 half hours, the fixed price. `price_scale` in the script *EMHASS plan*: 1 for EUR/kWh, 0.01 for ct |
| `emhass` | the peak and off-peak periods in EMHASS's configuration (`load_peak_hour_periods`) |

## A car at the wallbox

[emhass/wallbox.yaml](emhass/wallbox.yaml) adds the car at a wallbox the inverter manages as
EMHASS's deferrable load: its own switch, **EMHASS steers the car**, and a helper for the kWh
still to charge, counted down by the wallbox's energy counter. Its head says what to replace.
In EMHASS's configuration: `number_of_deferrable_loads: 1`, its power (the highest the car takes,
and at least 4140 W, 6 A on three phases, as `minimum_power_of_deferrable_loads`),
`treat_deferrable_load_as_semi_cont: [false]`, and
`sensor_power_load_no_var_loads: sensor.emhass_load_no_var_loads`, the house without the car.
EMHASS needs two days of that sensor's history before it plans.

Without a fresh plan, or switched off, the car stops. The wallbox's charge mode is never touched:
set it up once as in [evcc.md](evcc.md#the-wallbox). A wallbox no inverter manages is only read
by this integration, so this file does not steer it.

## What happens when something fails

| Event | Result |
| --- | --- |
| EMHASS is down, or finds no plan | the last plan is followed until it is 45 minutes old, then self consumption |
| The inverter refuses a setting | three tries, a notification, and a new try every minute |
| The inverter refuses the power | it is not switched to forced mode |
| The switch is turned off | back to self consumption, once |
| Home Assistant is shut down or restarted | back to self consumption before it stops |

**A power cut or crash of Home Assistant is not covered.** The inverter then keeps what
it was last told, a forced charge included, until Home Assistant is back.
