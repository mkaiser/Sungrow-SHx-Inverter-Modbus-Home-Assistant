# Scenes for the integration

The YAML package carried seven scenes — *Zero Export Power*, *Battery Forced
Charge* and the rest — and they went when the package file went. This page
has them again, written for the integration, plus the two automations two of
them need.

Copy what you want. Nothing here is installed for you: a scene that changes
how your battery behaves should be something you chose, not something an
update added.

## Why the old ones cannot simply be pasted back

They look like they should work. The entity IDs are the same, because the
integration takes over the IDs the package used. But the *values* changed.

The package's dropdowns held their text: `Forced discharge`,
`Self-consumption mode (default)`. The integration's hold a short code —
`discharge`, `self_consumption` — and show you the text, translated into your
language. A scene that asks for text no dropdown offers is skipped, with a
line in the log and nothing on screen.

**And only that entity is skipped.** The rest of the scene still runs. So a
pasted *Self-Consumption Mode (no battery discharge)* would set the discharge
power to 10 W and leave the mode alone, and a pasted *Battery Forced Charge*
would do nothing at all while looking like it worked. That is why these are
rewritten rather than patched.

## Check your entity IDs first

The IDs below are the ones the YAML package used, which is what you have if
you migrated and kept them.

If you installed fresh, or chose the newer IDs during setup, yours are
different — and **not simply the same name with your device in front of it**.
Four of them are named differently as well, because the newer IDs follow the
entity's name rather than the YAML package's variable:

| The ID below | Yours, if you have the newer IDs |
| --- | --- |
| `select.ems_mode` | `select.<device>_ems_mode` |
| `select.battery_forced_charge_discharge` | `select.<device>_battery_forced_charge_discharge` |
| `number.battery_forced_charge_discharge_power` | `number.<device>_battery_forced_charge_discharge_power` |
| `number.battery_max_charge_power` | `number.<device>_battery_max_chargi**ng**_power` |
| `number.battery_max_discharge_power` | `number.<device>_battery_max_dischargi**ng**_power` |
| `number.export_power_limit` | `number.<device>_feed_in_limit` |
| `switch.export_power_limit` | `switch.<device>_feed_in_limit_mode` |

`<device>` is your inverter's name, slugified — `sh10rt` for a device called
"SH10RT". The surest way is **Developer tools → States**: type part of the
name and use what you see.

**Getting one wrong is silent.** Home Assistant applies the rest of a scene
around an entity it cannot find, so a scene with a stale ID looks like it
worked and does less than you asked.

## The scenes

Put these in `scenes.yaml`, or under `scene:` in `configuration.yaml`, and
reload scenes (**Developer tools → YAML → Scenes**).

```yaml
- name: Self-Consumption Mode (max battery discharge)
  entities:
    select.ems_mode: self_consumption
    select.battery_forced_charge_discharge: stop
    # Your battery's maximum, in watts. Developer tools → States shows the
    # highest it accepts, as the number's "max" attribute. Or leave this
    # line out and use the *Max battery discharge* automation below, which
    # reads it from the inverter. With neither, this scene sets the mode and
    # leaves the limit where it was.
    number.battery_max_discharge_power: "5000"

- name: Self-Consumption Mode (no battery discharge)
  entities:
    select.ems_mode: self_consumption
    select.battery_forced_charge_discharge: stop
    # 10 W is the lowest the inverter accepts, and is as close to "stop
    # discharging" as this setting goes.
    number.battery_max_discharge_power: "10"

- name: Zero Export Power
  entities:
    switch.export_power_limit: "on"
    number.export_power_limit: "0"

- name: Max Export Power
  entities:
    switch.export_power_limit: "on"
    # Needs the *Max export power* automation below, which sets the limit
    # itself: a scene cannot ask the inverter what its maximum is. Without
    # it this scene turns the limit **on** and leaves whatever number was
    # already there -- including the 0 that Zero Export Power left.

- name: Battery Bypass Mode
  entities:
    select.ems_mode: forced
    select.battery_forced_charge_discharge: stop

- name: Battery Forced Discharge
  entities:
    select.ems_mode: forced
    select.battery_forced_charge_discharge: discharge
    # How hard to discharge, in watts. Without this the inverter reports
    # forced mode and moves nothing, because the power is a separate setting
    # and it is 0 from the factory. Set it to what you want; your battery's
    # ceiling is the number's "max" attribute.
    number.battery_forced_charge_discharge_power: "2000"

- name: Battery Forced Charge
  entities:
    select.ems_mode: forced
    select.battery_forced_charge_discharge: charge
    # As above: without a power the scene looks like it worked and charges
    # nothing.
    number.battery_forced_charge_discharge_power: "2000"
```

**Forced mode does not end by itself.** The battery stays charging or
discharging at that power until something sets it back -- use
*Self-Consumption Mode* when you are done.

**If a scene seems to do nothing, press it again and look at the log.** A
scene writes its registers one after another, and a Sungrow accepts very few
Modbus connections at once: where something else is polling the inverter --
another Home Assistant, the YAML package, an energy manager -- a write can
lose the connection, and **when one write fails the rest of the scene is
abandoned**. Home Assistant logs it as `Could not write ...: Connection lost
before response was received`, and a second press usually lands. Three of
seven presses needed a second one on an inverter carrying two Home
Assistants; on a quiet link this does not happen.

## The two automations

A scene stores fixed values, so it cannot ask the inverter what its own
maximum is. These two do that when the matching scene is activated. They are
the same trick the YAML package used, without its secrets file: the limit
comes from the entity itself.

```yaml
- alias: Max export power scene sets the inverter's own limit
  id: sungrow_max_export_scene
  triggers:
    - trigger: state
      entity_id: scene.max_export_power
  actions:
    - action: number.set_value
      target:
        entity_id: number.export_power_limit
      data:
        value: "{{ state_attr('number.export_power_limit', 'max') | float }}"
  mode: single

- alias: Max battery discharge scene sets the battery's own limit
  id: sungrow_max_battery_discharge_scene
  triggers:
    - trigger: state
      entity_id: scene.self_consumption_mode_max_battery_discharge
  actions:
    - action: number.set_value
      target:
        entity_id: number.battery_max_discharge_power
      data:
        value: >
          {{ state_attr('number.battery_max_discharge_power', 'max') | float }}
  mode: single
```

If you used the second automation, drop the
`number.battery_max_discharge_power` line from the first scene — otherwise
the scene sets one value and the automation immediately sets another.

**Why read the maximum instead of writing a number into the scene.** The
battery's ceiling is not a constant: it is what the pack's BMS will take at
that moment, so it moves with the battery's state. On an SH10RT with a
third-party battery the same maximum read **7148 W with the pack empty,
7420 W at about 25 %, and 7318 W a minute later**. A figure typed into a
scene is right on the day you measure it and slowly wrong afterwards; the
automation is right every time it runs. The same applies to the export
limit, which is why both automations exist.

Both have now run on hardware, and both do what they say.

## What the scenes do to your inverter

Worth knowing before you press one.

- **Self-consumption** is the inverter's normal mode: it uses your own
  production first and the battery to cover what is left.
- **Forced mode** hands the battery over to you: it charges, discharges or
  stops because you said so, not because of what the house is using. The
  battery stays that way until something changes it back.
- **The two export scenes do not work on inverters in a master/slave
  cluster.** *Feed-in limit* is a reading there, not a control, because tests
  at clusters did not show the limit being held.
- **Zero export** stops the inverter feeding the grid. If your contract or
  your grid operator requires a specific limit, set that number instead of
  0 — this scene is not a substitute for a configured feed-in limit.
- **Battery bypass** leaves the battery idle while the inverter carries on
  with PV and the grid.

## If you kept the old scenes

Delete them once these work, or you will have two scenes with the same name
and no way to tell which one a dashboard button is pressing. Reinstalling the
YAML package brings the originals back, so there is nothing to preserve.
