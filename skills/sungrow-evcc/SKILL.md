---
name: sungrow-evcc
description: Set up evcc on top of the Sungrow Modbus Home Assistant integration (mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant) - grid, PV and battery meters, the battery modes, a wallbox the inverter manages, the car and the solar forecast, all through evcc's Home Assistant templates, and removing evcc's own Sungrow devices so that one program talks to the inverter. Use when an owner wants evcc with their Sungrow, wants to charge a car from surplus with it, or has evcc and Home Assistant both polling a Sungrow.
---

# evcc for a Sungrow, through Home Assistant

For an assistant helping one person connect [evcc](https://evcc.io) to their Sungrow through the
[Sungrow Modbus](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant) integration.

**Experimental: tell the owner so first.** The meters and the forecast have run in evcc at one house.
Nobody has yet watched evcc drive a Sungrow battery or wallbox this way.

The configuration to adapt is the guide, `doc/evcc.md`; fetch it and do not write your own from memory:
https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/doc/evcc.md

## The one rule

**evcc never talks to a Sungrow device itself.** Not with its Sungrow meter, battery or charger templates, not with
a Modbus or custom (plugin) device, and not through a proxy. Every Sungrow value and every command goes through a
`template: homeassistant` device. An inverter accepts very few connections, and two programs that write to one
device overrule each other. If something cannot be done this way, say so; do not fall back to Modbus.

evcc's devices for other makes (a car, another wallbox, a heat pump) are not touched.

## Ground rules

- **Read first, write only with a yes.** Show each finished block and say what it does before it goes into evcc
  or Home Assistant. Back up `evcc.yaml` before changing it.
- **Credentials stay with the owner**: tokens in an environment variable or typed by the owner into evcc, never
  echoed, never in a command you show. `evcc.yaml` can hold passwords: do not repeat them.
- **The inverter is live.** Do not press a control or run a battery script to try it out without a yes for that
  test.
- **One program steers each device.** If EMHASS, an automation, a scene or another energy manager also writes the
  battery or the wallbox, name it, ask which one keeps it, and turn the other's control of that device off after
  a yes.

## 1. Find what evcc has already

Look in both places, because evcc keeps devices in either:

- `evcc.yaml`: under `meters:` and `chargers:`, any `template: sungrow…`, and any device with `modbus:`,
  `source: modbus`, `source: sunspec`, a serial `device:` or a `host:` that is the inverter, its WiNet-S, its iHomeManager or
  the wallbox. Also `modbusproxy:` with such an address as its `uri`.
- evcc's own **Configuration** page, for devices added there; the owner opens it, or shows it to you.

List every one that reaches a Sungrow device. Each is **replaced**, not kept beside the new one: remove it after a
yes, in the same step that adds its Home Assistant counterpart, and take its name out of `site:` and `loadpoints:`.
Something else may use the `modbusproxy:`; ask before removing it.

## 2. Read the house

With API access, `GET /api/states` (token from an environment variable); without, ask the owner for
*Developer tools > States*. Take each entity id from there. Do not build ids by replacing `<device>` in the guide:
an owner who kept the YAML package's ids has no device part, and some names differ.

**Check that every id exists and has a value.** Home Assistant answers success for a command to an entity that is
missing or unavailable, so a wrong id looks as if it works. A missing control is often a disabled entity: the owner
enables it on the device page.

| For evcc | Entity in the guide |
| --- | --- |
| Grid | *Meter active power* (positive is import), the total imported and exported energy |
| PV | *Total PV input power*, *Total PV generation* |
| Battery | *Battery power* (positive is discharging), *Battery level*, *Battery min SoC*, *Battery max SoC* |
| Wallbox, only where the inverter has *Wallbox charge* | *Wallbox charge*, *Wallbox user-defined current* on the inverter; *Car connected*, *Charging*, power, energy, currents and voltages on the wallbox |

Two inverters as master and slave: the grid meter is the master's; each inverter with PV is a `pv` meter of its own.

## 3. Ask the owner

- Where evcc runs: as a Home Assistant app (`http://supervisor/core`, no login) or elsewhere (the owner authorises
  Home Assistant once in evcc).
- Is the wallbox an EV charger of the inverter in iSolarCloud? See step 5.
- The car: is it in Home Assistant with a state of charge, and how many kWh does its battery hold?
- May evcc steer the battery (hold it while the car charges, charge it from the grid)? Meters alone are a good
  first stage, and the safest.

## 4. The meters, first

The guide's *The meters*, with the real ids and without the three `mode…` lines. In evcc's user interface that is
*Add grid meter* and, twice, *Add solar or battery*, each with *Home Assistant* as the manufacturer; not *Add additional meter*.
No extra hardware is needed. Either the interface or the YAML, not both. Restart evcc and compare the grid, PV,
battery and SoC values with Home Assistant's, the signs too. Go on only when they agree.

## 5. The wallbox

- **The inverter manages it**: the guide's *The wallbox*. Its four settings before the first charge come first, and
  the owner makes them. The status is a template sensor in Home Assistant. In the charging point: three phases,
  at least 6 A, no `phaseswitch`, and no `mode:` in the YAML (it would reset the owner's choice at each restart).
- **No inverter manages it**: the integration only reads a wallbox of its own, so evcc cannot steer it this way. Offer
  the read-only setup in the guide's *A wallbox no inverter manages*. Do not set up evcc's Sungrow charger.
- **An iHomeManager manages it**: the same, read only.

## 6. The car and the forecast

The guide's *The car and the forecast*. Both come from Home Assistant, so that one program asks the maker's cloud and
the forecast service. The forecast is the one chosen in Home Assistant's Energy dashboard; if none is, set that up first.

## 7. The battery, last

Only if the owner wants it, and after the meters have run for a day or more.

1. The three scripts as in the guide's *The battery*. They try each write three times and leave a notification when
   the inverter did not take it. evcc never learns that a script failed: tell the owner that the notification is
   the only sign.
2. The watchdog of *If evcc stops*, **before** the modes go into evcc. A mode stays set when evcc stops, a charge from
   the grid included.
3. Check that all three script ids exist, then add the `mode…` lines.
4. Tell the owner that *hold* applies while anything evcc charges is running, a heat pump included, and
   that *normal* and *hold* replace a discharge limit set by hand.
5. `evcc meter verifybatterymodes` moves the real battery. Only with a yes, in daylight, the battery neither full nor
   empty, and somebody watching.

## 8. Check and hand over

- Nothing in evcc reaches a Sungrow address any more: go through step 1 again.
- evcc's log shows no error for the Home Assistant devices.
- The integration's entities stay available for some minutes.
- First charge: with the owner there. Start, a change of current and the stop should each show in *Wallbox charge*
  and in the wallbox's power.
- Tell the owner how to go back: the saved `evcc.yaml`, and the script *Self-consumption* for the battery.

What did not work helps the project: offer to write it up for an issue. The owner posts it, after reading it.
Naming the project and linking the page when you pass on something from it is asked for in
[attribution.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/attribution.md).
