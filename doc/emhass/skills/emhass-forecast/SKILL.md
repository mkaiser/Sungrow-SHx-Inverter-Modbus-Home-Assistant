---
name: emhass-forecast
description: Choose and connect the weather or solar forecast EMHASS plans with - Open-Meteo, Solcast, Forecast.Solar, or a forecast Home Assistant already has - and check it against real production. Use when EMHASS runs or is being set up on a Sungrow and the sun forecast is missing, wrong, or should come from another service.
---

# The sun forecast for EMHASS

A battery plan is only as good as its sun forecast. You help an owner choose a source, connect it,
and find out whether it is right for their roof.

**Experimental: tell the owner so.** The templates are tested with Home Assistant's template
engine; nobody has yet compared the sources over weeks on a Sungrow. Which is best for a roof is
measured there, not known here.

EMHASS itself is set up with the skill `emhass-battery` beside this one. Facts about EMHASS are
for version 0.20.0; its own page is <https://emhass.readthedocs.io/en/latest/forecasts.html>.

## Rules

- Never ask for an API key or coordinates in the chat, and never print them. Say where they go.
- Show every change before you make it, and wait for the yes.
- Ask whether the use is private: the free plans below are for that.
- Change one thing at a time, and keep the old setting to go back to.

## 1. Choose

**Start with Open-Meteo.** It is EMHASS's default, needs no account, and brings the outdoor
temperature as well. Change only for a reason in this table.

| Source | Take it when | Costs |
| --- | --- | --- |
| **Open-Meteo**, `weather_forecast_method: open-meteo` | always first. EMHASS works out the power from the modules, tilt and direction | free for private use below 10 000 calls a day |
| **Solcast, through Home Assistant** | the owner has the Solcast integration, or wants a plan that allows for a poor day (P10) | a free home account: 2 roofs, 10 calls a day for new ones, one call per roof |
| **Forecast.Solar, through Home Assistant** | the owner already uses it for the Energy dashboard | free: 1 roof, today and tomorrow, by the hour, 12 calls an hour |
| Another list in Home Assistant | it already exists and is good | a template |

**Let one program call a service.** If Home Assistant already fetches Solcast or Forecast.Solar,
hand its forecast on (step 3) and leave EMHASS's own `solcast` or `solar.forecast` method off: a
plan every five minutes would use up Solcast's ten calls within the hour.

## 2. Open-Meteo

1. `weather_forecast_method: open-meteo`, and the location in EMHASS's secrets or the app's options.
2. Per roof, one value each in the same order: `pv_module_model` (W of one module),
   `modules_per_string`, `strings_per_inverter`, `surface_tilt` (0 flat), `surface_azimuth` (90
   east, **180 south**, 270 west), `pv_inverter_model` (W).
3. Multiply module watts by modules by strings, and ask whether the sum is the kWp of their roof.
   This finds most mistakes.

## 3. A forecast Home Assistant already has

`../../forecast.yaml` beside this file's folder (`doc/emhass/` of
<https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant>) holds a script for each.
Adapt it, do not rewrite it: it guards against the two faults below.

| Source | Before | Script |
| --- | --- | --- |
| Forecast.Solar | the id of its entry: choose the entry in *Developer tools > Actions > Forecast.Solar: Get forecast*, then switch to YAML | `script.emhass_plan_forecast_solar` |
| Solcast (`solcast_solar`, from HACS) | half-hourly detail attributes are on in its options, and `detailedForecast` is there on both sensors the script names | `script.emhass_plan_solcast`; `caution` 0 to 1 blends in the poor day |

1. Copy it to `packages/emhass_forecast.yaml` and delete the script that is not used.
2. In the automation *EMHASS plan every 5 minutes*, call that script in place of `script.emhass_plan`.
3. With hourly prices as well, join both in one `runtime`: the list from here and `load_cost_forecast`.

For any other source, write a template with the same result: **48 numbers in W**, average power
of each half hour, the running half hour first.

- **Name the night's zeros.** Given times with values, EMHASS holds the last one until the next:
  a forecast that ends at sunset becomes sun all night.
- **No forecast is not a forecast of zero.** Where the source has nothing for tomorrow, pass
  nothing. EMHASS then uses its configured method, so leave Open-Meteo configured as in step 2.
- **kW or W, energy or power.** Solcast's list is in kW. Forecast.Solar's `wh_period` is energy,
  which over an hour is the same number as the average power.
- **UTC.** EMHASS reads times without an offset as UTC, which is one or two hours off in Germany.

Render the template in *Developer tools > Template* first: 48 values, 0 at night, the highest near
noon and below the roof's kWp.

## 4. Is it right for this roof

Compare `sensor.p_pv_forecast` with `sensor.DEVICE_total_pv_input_power` in one history graph.
Look at some clear days before you judge; one cloudy day says nothing.

| You see | Likely |
| --- | --- |
| always the same factor too high or low | modules or strings (Open-Meteo), kWp at the service |
| the peak some hours early or late | the direction, or a time zone |
| right at noon, too high in the morning or evening | shade from trees or houses |
| flat on top, lower than forecast | an export limit, or a full battery with nowhere to send the sun |
| a step of exactly an hour | summer time, or times without an offset |

**Shade and dirt:** `set_use_adjusted_pv: true` has EMHASS learn from forecast against real
production, once `historic_days_to_retrieve` days of both are recorded. **Leave it off where the
inverter's own export limit often cuts the sun**: EMHASS cannot see that cut, and learns that the
roof is worse than it is.

**Two sources against each other:** keep one configured, and record the other as a sensor for about
four weeks. Compare the error of the daily kWh, and of the hours from noon to evening, which
decide how full the battery gets. Keep the simpler one unless the other is clearly better.

## 5. Hand over

Tell the owner which source is in use, what it costs in calls, where its key is stored, and what
happens when it fails: EMHASS plans with Open-Meteo, and without any plan for 45 minutes the battery
returns to self consumption.
