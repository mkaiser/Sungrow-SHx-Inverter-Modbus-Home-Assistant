# Battery and feed-in modes

One press to charge the battery for an hour, hold it, or stop feeding into the
grid. There is no YAML to copy: the integration brings these modes as
[blueprints](https://www.home-assistant.io/docs/blueprint/), and its dashboard
adds them for you. They replace the scenes of the YAML package.

> **Tried on one inverter**: every mode below did what it says on an SH10RT over its
> own LAN port. Through a WiNet-S, on other models, and *Grid import limit* and
> *Negative export price* have only run on the simulator. Watch the first press of
> each.

## Add them

1. Open **Controls** on the [Sungrow dashboard](dashboard.md), as an
   administrator.
2. Hold the lock for 1.5 seconds.
3. Under **Modes**, press **Add these for me**.

Only the modes your inverter can do are offered. Each becomes a script with your
inverter filled in, and a button on the dashboard:

| Button | What it does | In place of the YAML package's scene |
| --- | --- | --- |
| **Self-consumption** | The normal mode: your own production first, the battery for the rest. Ends a charge, a discharge or a hold | *Self-Consumption Mode (max battery discharge)* |
| **Hold battery** | The battery does not discharge (10 W, the lowest the inverter takes). The sun still charges it | *Self-Consumption Mode (no battery discharge)* |
| **Charge battery** | Charges at 2000 W for one hour, from the grid if need be, then *Self-consumption* | *Battery Forced Charge* |
| **Discharge battery** | Discharges at 2000 W for one hour, into the grid if need be, then *Self-consumption* | *Battery Forced Discharge* |
| **No feed-in** | Limits the feed-in to 0 W | *Zero Export Power* |
| **Maximum feed-in** | Sets the limit to the inverter's own maximum | *Max Export Power* |
| none, see [below](#more-blueprints) | The battery neither charges nor discharges | *Battery Bypass Mode* |

**To change the power, the duration or the name, hold the button.** The script's
settings open as a form. A duration of 0 means no end.

The scripts are yours. Use them in automations, on other dashboards or by voice,
or delete them; **Add missing** brings a deleted one back. An update of the
integration does not touch them.

## Good to know

- **Home Assistant ends a timed charge or discharge, not the inverter.** If Home
  Assistant restarts before the end, the battery stays in that mode: press
  **Self-consumption**. If you change the mode yourself before the end, it stays as you
  set it.
- **A write that gets lost is written again**, three times in all. If the inverter
  still does not take it, a notification says so, and a charge, a discharge or a
  hold that was only half set goes back to *Self-consumption*.
- ***No feed-in* does not replace a limit from your contract or grid operator**, and
  *Maximum feed-in* goes past it. If you have one, make a script from *Feed-in limit*
  with that number ([below](#more-blueprints)) and use it in place of *Maximum
  feed-in*.
- **Is your limit 0 W, and you want a small one instead?** Check *Feed-in limit*
  afterwards. If it shows a tenth of what you set, press *Maximum feed-in* once, then
  set your limit again. Some firmware takes this number in other units, and the
  integration can only tell with a limit above a tenth of the maximum.
- **Inverters in a master/slave cluster have no feed-in modes.** The limit is a
  reading there, because tests at clusters did not show it being held.
- **There is no "do not import".** The house draws from the grid what the sun and the
  battery do not cover. What some inverters can limit is what the *battery* charges
  from the grid: that is *Grid import limit* below.

## More blueprints

**Add these for me** also puts these under **Settings → Automations & scenes →
Blueprints**. They need a number or a sensor from you, so you create the script or
the automation there:

| Blueprint | Makes | For |
| --- | --- | --- |
| **Sungrow: battery mode** | a script | The four battery modes above with your own power and duration, and *Bypass* |
| **Sungrow: feed-in limit** | a script | A feed-in limit in watts |
| **Sungrow: grid import limit** | a script | How much is drawn from the grid to charge the battery. Only where your inverter has *Grid import limit* |
| **Sungrow: negative export price** | an automation | Feeding nothing in, or stopping the inverter, while your export price is below a threshold |

For a charge at a cheap tariff, make an automation that starts your *Charge battery*
script at the time you want.

## Without the Sungrow dashboard

The same blueprints can be imported by link. You then choose the inverter yourself:

- [Battery mode](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmkaiser%2FSungrow-SHx-Inverter-Modbus-Home-Assistant%2Fblob%2Fproper-ha-integration%2Fcustom_components%2Fsungrow_modbus%2Fblueprints%2Fscript%2Fbattery_mode.yaml)
- [Feed-in limit](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmkaiser%2FSungrow-SHx-Inverter-Modbus-Home-Assistant%2Fblob%2Fproper-ha-integration%2Fcustom_components%2Fsungrow_modbus%2Fblueprints%2Fscript%2Ffeed_in_limit.yaml)
- [Grid import limit](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmkaiser%2FSungrow-SHx-Inverter-Modbus-Home-Assistant%2Fblob%2Fproper-ha-integration%2Fcustom_components%2Fsungrow_modbus%2Fblueprints%2Fscript%2Fgrid_import_limit.yaml)
- [Negative export price](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmkaiser%2FSungrow-SHx-Inverter-Modbus-Home-Assistant%2Fblob%2Fproper-ha-integration%2Fcustom_components%2Fsungrow_modbus%2Fblueprints%2Fautomation%2Fnegative_export_price.yaml)

They find the inverter's controls by themselves, with the integration's own ids or
the YAML package's. If you gave a control an id of your own, choose it under
*Advanced* in the form.

## If you kept the old scenes

Delete them. They look as if they should still work, because the ids can be the
same, but the values changed: the package's dropdowns held their text
(`Forced discharge`), the integration's hold a short code (`discharge`). Home
Assistant skips an entity whose value it does not know and applies the rest of the
scene. So an old *Self-Consumption Mode (no battery discharge)* sets the discharge
power to 10 W and leaves the mode alone, and an old *Battery Forced Charge* does
nothing at all while it looks as if it had worked.

In an automation or a scene of your own, use the codes: *EMS mode* takes
`self_consumption`, `forced`, `external_ems` and `vpp`, and *Battery forced
charge/discharge* takes `stop`, `charge` and `discharge`. **Developer tools →
States** lists every one under `options`.
