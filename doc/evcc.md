# evcc on top of the integration

> **Experimental.** The battery modes have been run on an SH10RT, and their
> settings are the ones evcc's own Sungrow template uses. Nobody has yet watched evcc drive a Sungrow through this
> integration. Start with the meters, then the wallbox, then the battery.

[evcc](https://evcc.io) charges a car from solar surplus, to a target state of
charge, by a plan. This page connects it to your Sungrow **through Home
Assistant**, so evcc opens no Modbus connection of its own: an inverter accepts
very few, and two programs writing to one inverter overrule each other. Do not
add evcc's own *Sungrow* templates or a Modbus device for a Sungrow, and remove
the ones evcc already has.

An AI assistant can do this with you: ask it to follow
[the evcc skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-evcc/SKILL.md).

evcc is open source. Its Home Assistant charger needs no sponsor token.

## Connect evcc to Home Assistant

You need no extra meter in the house: evcc calls every source of a reading a
meter, and here the source is Home Assistant.

In evcc's **Configuration**, two buttons matter for the inverter. What evcc asks
for at its first start, grid, solar and battery, are these same three.

| Button | Add | Entities |
| --- | --- | --- |
| **Add grid meter** | once | the grid lines below |
| **Add solar or battery** | once for the solar, once for the battery | the pv and the battery lines below |

*Add additional meter* is for single consumers, not for these. In each, choose
**Home Assistant** under *Generic integrations* as the manufacturer, never *Sungrow*. Pick your
instance, or enter its address. Authorise it: Home Assistant opens for you to log
in, and evcc keeps the token. If evcc runs as a Home Assistant app, pick
`http://supervisor/core`; it is already authorised. Then fill in the fields of the
YAML below, or use the YAML itself, not both.

evcc also asks for a charging point. That is your wallbox: one the inverter manages
goes in [as below](#the-wallbox), any other make with evcc's own template for it.

`<device>` is your inverter's name as Home Assistant writes it in ids, such as
`sh10rt`, and `<wallbox>` the wallbox's. Check each id in **Developer tools →
States**: Home Assistant answers a command to an id that does not exist, or to an
unavailable entity, as if it had worked.

With the YAML package's ids taken over, they have no device in front and some
differ ([entity_names.md](entity_names.md) has both): *Total PV input power* is
`sensor.total_dc_power`, and *Battery max discharging power* is
`number.battery_max_discharge_power`.

## The meters

```yaml
meters:
  - name: grid
    type: template
    template: homeassistant
    usage: grid
    uri: http://homeassistant.local:8123
    power: sensor.<device>_meter_active_power          # + is import
    energy: sensor.<device>_total_imported_energy
    returnEnergy: sensor.<device>_total_exported_energy
  - name: pv
    type: template
    template: homeassistant
    usage: pv
    uri: http://homeassistant.local:8123
    power: sensor.<device>_total_pv_input_power
    energy: sensor.<device>_total_pv_generation
  - name: battery
    type: template
    template: homeassistant
    usage: battery
    uri: http://homeassistant.local:8123
    power: sensor.<device>_battery_power                # + is discharging
    soc: sensor.<device>_battery_level
    minSocEntity: number.<device>_battery_min_soc
    maxSocEntity: number.<device>_battery_max_soc
    # add these three once the scripts exist, see "The battery" below
    # modeNormal: script.<device>_self_consumption
    # modeHold: script.<device>_hold_battery
    # modeCharge: script.evcc_battery_charge

site:
  title: Home
  meters:
    grid: grid
    pv: [pv]
    battery: [battery]
```

Leave evcc's `interval` at 30 s or more.

## The wallbox

This is for a wallbox the **inverter manages**, whose inverter has *Wallbox
charge*, *Wallbox charge mode* and *Wallbox user-defined current*. A standalone
wallbox is read-only here: see [A wallbox no inverter manages](#a-wallbox-no-inverter-manages).

Before the first charge, once:

1. **Wallbox charge mode: user defined** (`select.<device>_wallbox_charge_mode`). The
   inverter takes a current only in this mode. Choosing it can start a charge.
2. **Start charging on plug-in: off**, in Sungrow's app. With it on, every plug-in starts
   a charge whatever evcc decided.
3. **The window: a whole day.** In user-defined mode the inverter switches charging on
   at the window's start and ends the session at its end, every day, behind evcc's
   back. Set it to cover the whole day, in the app or, where your inverter has them,
   with *Wallbox window start* and *Wallbox window end* (00:00 as the end is 24:00);
   *Wallbox charge mode* shows it as `window_start` 00:00 and `window_end` 24:00 when
   it does.
4. Leave the mode alone after that. Changing it can end a session, and evcc never does.

Make a status evcc understands. The wallbox's own status can read *idle* with a car
plugged in, so this uses the plug instead:

```yaml
template:
  - sensor:
      - name: evcc wallbox status
        unique_id: evcc_wallbox_status
        availability: "{{ has_value('binary_sensor.<wallbox>_car_connected') }}"
        state: >-
          {% if is_state('binary_sensor.<wallbox>_charging', 'on') %}C
          {% elif is_state('binary_sensor.<wallbox>_car_connected', 'on') %}B
          {% else %}A{% endif %}
```

```yaml
chargers:
  - name: wallbox
    type: template
    template: homeassistant
    uri: http://homeassistant.local:8123
    status: sensor.evcc_wallbox_status
    enabled: switch.<device>_wallbox_charge
    enable: switch.<device>_wallbox_charge
    setMaxCurrent: number.<device>_wallbox_user_defined_current   # 6 A and up
    timeout: 30s
    power: sensor.<wallbox>_charging_power
    energy: sensor.<wallbox>_total_charged_energy
    currentL1: sensor.<wallbox>_phase_a_charging_current
    currentL2: sensor.<wallbox>_phase_b_charging_current
    currentL3: sensor.<wallbox>_phase_c_charging_current
    voltageL1: sensor.<wallbox>_phase_a_voltage
    voltageL2: sensor.<wallbox>_phase_b_voltage
    voltageL3: sensor.<wallbox>_phase_c_voltage

loadpoints:
  - title: Wallbox
    charger: wallbox
    vehicle: car
```

In the charging point's settings, choose three phases, and 6 A as the minimum: 4.14 kW
is the least a charge takes. Do not add `phaseswitch`; the inverter chooses the phases.

In the current evcc, the mode that charges from surplus is called `smart`.

### A wallbox no inverter manages

A wallbox that is not set up as an inverter's EV charger in iSolarCloud has an entry of its own here, and that
entry **only reads**. So evcc can show what it charges and cannot start, stop or limit it. The same goes for a
wallbox an iHomeManager manages.

Do not use evcc's own Sungrow charger beside this integration: both would open connections to the wallbox, and
both would write it during a capability test.

To see its power in evcc, add it as a consumer:

```yaml
meters:
  - name: wallbox_power
    type: template
    template: homeassistant
    usage: charge
    uri: http://homeassistant.local:8123
    power: sensor.<wallbox>_charging_power
    energy: sensor.<wallbox>_total_charged_energy

site:
  meters:
    consumer: [wallbox_power]    # beside grid, pv and battery
```

## The car and the forecast

Let Home Assistant hold the car's account and the solar forecast. One program
asking the maker's cloud or a forecast service is enough, and more meets its limits.

```yaml
vehicles:
  - name: car
    type: template
    template: homeassistant
    uri: http://homeassistant.local:8123
    soc: sensor.<car>_state_of_charge
    capacity: 60            # kWh
    autodetectdisabled: true

tariffs:
  solar:
    - type: template
      template: homeassistant
      uri: http://homeassistant.local:8123
```

The forecast is the one chosen in Home Assistant's
[Energy dashboard](energy_dashboard.md). Without a state of charge, evcc plans the
current session in kWh.

## The battery

evcc can keep the battery from discharging into the car (*hold*) and charge it
from the grid (*charge*). Each mode is a Home Assistant script:

1. On the Sungrow dashboard, open **Controls** and add the modes
   ([scenes.md](scenes.md)). *Self-consumption* and *Hold battery* are evcc's normal
   and hold.
2. For evcc's charge, make one more: **Settings → Automations & scenes → Blueprints →
   Sungrow: battery mode → Create script**. Choose your inverter, *Charge*, the
   power, and leave the duration at 0, because evcc ends the charge. Save it as
   `evcc battery charge`. The dashboard's own *Charge battery* does not fit: it ends
   after an hour, and evcc would not start it again.
3. Check the three ids under **Developer tools → States** and enter them in evcc.

evcc starts a script and does not learn how it ended, and it does not repeat a mode it
believes is set. So the scripts try each write three times and leave a notification when
the inverter did not take it. *Normal* and *hold* replace a discharge limit you set by
hand.

In *hold*, the battery can still charge from the sun. *Charge* takes from the grid at
the power you chose. evcc overwrites what you, a scene or another automation set, so use one of
them to steer the battery. A [capability test](capability_tests.md) running at the time refuses these writes;
the notification says so.

`evcc meter verifybatterymodes` steps through the modes and watches the battery. Run
it with somebody watching, in daylight and with the battery neither full nor empty.

### If evcc stops

**A battery mode stays set when evcc stops.** This returns it to normal after five
minutes without an answer from evcc, and after a Home Assistant restart if evcc has
not come back. It does not notice an evcc that answers but is stuck.

```yaml
binary_sensor:
  - platform: rest
    name: evcc alive
    unique_id: evcc_alive
    resource: http://<evcc>:7070/api/state
    value_template: "{{ 'loadpoints' in value }}"
    scan_interval: 30

automation:
  - id: evcc_gone_battery_normal
    alias: Battery back to normal when evcc is gone
    triggers:
      - trigger: state
        entity_id: binary_sensor.evcc_alive
        to: ["off", "unavailable", "unknown"]
        for: "00:05:00"
      - trigger: homeassistant
        event: start
        id: started
    actions:
      - if:
          - condition: trigger
            id: started
        then:
          - delay: "00:05:00"
          - condition: not
            conditions:
              - condition: state
                entity_id: binary_sensor.evcc_alive
                state: "on"
      - action: script.<device>_self_consumption
```

It is for a house where evcc alone steers the battery: it also ends a forced charge you
set by hand while evcc is off. The wallbox is left as it was.

## If something does not work

- **A mode was not set**: read the notification, then the log. A dongle in a busy house
  can drop writes or read back an old value.
- **evcc reports a timeout for a command that worked**: raise `timeout`.
- **A value is missing in evcc**: the entity is `unavailable` or `unknown` in Home
  Assistant, or the id is wrong.
