# Setting up Home Assistant's Energy dashboard

> For the YAML package, see [its dashboard guide](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/dashboard.md).

Home Assistant's Energy dashboard (**Settings → Dashboards → Energy**, then
the pencil at the top right) asks you to pick sensors. The integration
creates more than fifty energy sensors, and several have names that look right
and are not, so this lists the ones to pick. Pick by **name**: an entity's id
starts with your device's name, which you chose.

**The easy way**: the [Sungrow dashboard](dashboard.md)'s **Energy** view lists
your own sensors, by name and entity id, for each field below. While the Energy
dashboard is empty and you have one inverter, an administrator can press **Add
these for me** there: it asks, then enters them (no prices, no battery
capacity), and never changes a dashboard that is already set up.

Nothing can fill it in during setup: the sources are your own settings.

Names are the English ones; on a German system they are German
([entity_names.md](entity_names.md) has both). Entity ids stay English.

## A hybrid inverter (SH…RT, SH…RS, SH…T)

`<device>` is your device's name as Home Assistant writes it in ids, such as
`sh10rt`. With the YAML package's ids taken over it is `sensor.` and the last
part alone, and the battery's two are `sensor.total_battery_charge` and
`sensor.total_battery_discharge`.

| In the dashboard | Pick | Entity id | Not |
| --- | --- | --- | --- |
| **Grid → Grid consumption** | *Total imported energy* | `sensor.<device>_total_imported_energy` | *Daily imported energy* |
| **Grid → Return to grid** | *Total exported energy* | `sensor.<device>_total_exported_energy` | *Total exported energy from PV*, which leaves out what the battery exported |
| **Solar panels → Solar production energy** | *Total PV generation* | `sensor.<device>_total_pv_generation` | *Total PV generation & battery discharge*, which counts the battery's output again |
| **Home battery storage → Energy charged into the battery** | *Total battery charge energy* | `sensor.<device>_total_battery_charge_energy` | *Total battery charge energy from PV*, which leaves out grid charging |
| **Home battery storage → Energy discharged from the battery** | *Total battery discharge energy* | `sensor.<device>_total_battery_discharge_energy` | |

The optional power sensors, which only draw the *Now* tab:

| In the dashboard | Pick |
| --- | --- |
| **Grid power** | *Meter active power* |
| **Solar production power** | *Total PV input power* |
| **Battery power** | *Battery power*, positive while discharging as the dashboard expects |

The battery's state of charge and capacity, which weight the charge level
the dashboard shows:

| In the dashboard | Pick |
| --- | --- |
| **State of charge** | *Battery level* |
| **Battery capacity** | from Home Assistant 2026.12 on: **Use a sensor**, then *Battery capacity high precision* (`sensor.<device>_battery_capacity_high_precision`); before that, type the number it shows |

The sensor list there offers every sensor in kWh, the *Daily …* counters
among them, so pick by name. The capacity is what the inverter reports for its
pack, which need not be the usable capacity the dashboard asks for, so **Add
these for me** leaves this field to you. Type a number instead where that
sensor shows *Unknown*
(the inverter reports no capacity for some third-party packs, such as a
Pylontech Force H1) or where you set a *Battery capacity override* in the
[integration's options](integration_options.md): the override feeds the
integration's own battery charge sensors, not this sensor.

Leave out the *Daily …* and *… this month / this year* sensors (they reset on
their own, and the dashboard keeps its own history; from Home Assistant 2026.12
on, the Energy settings page lists them among the meters not yet added: dismiss
those there), the *(smoothed)* ones
(made for a card) and the *MPPTn energy* sensors (an estimate from voltage
times current, 1-2 % under the inverter's own count on the cable, useful for
comparing strings, not for the totals).

## A string inverter (SG)

An SG has no battery and, unless a meter is fitted, nothing to say about the
grid. **Solar production energy** takes *Total PV generation*; with a meter,
**Grid consumption** takes *Total imported energy* and **Return to grid**
*Total exported energy*.

## Under an iHomeManager

An inverter driven by an iHomeManager has no meter of its own: the energy
manager measures the grid, and the inverter's *Meter active power* reads
unavailable. Take the grid from the iHomeManager's own entry: **Grid
consumption** its *Imported energy*, **Return to grid** its *Exported energy*,
**Grid power** its *Grid power*. The dashboard's Energy view suggests these
where the iHomeManager has an entry of its own. The inverter's *Total imported
energy* and *Total exported energy* stay, but hold still.

## The battery

A battery pack's own sensors (SBR or SBH) sit on its own device: its cells
and modules are diagnostics, and its *Total pack charge energy* and *Total
pack discharge energy* count at the pack. The dashboard's battery is the
inverter's: the two *Total battery …* sensors above.

## A wallbox

Under **Individual devices**, add the wallbox's *Total charged energy* (the
lifetime counter, in Wh), so the dashboard can show what the car used. The
wallbox's own sensors only read it; a wallbox an inverter manages is set
through the inverter's controls
([integration_help.md](integration_help.md#known-limitations)).

## Several inverters

Add **each** inverter as its own **Solar panels** source; the dashboard adds
them up, and one inverter being unreachable then leaves a gap in its own source
only. The grid's two sensors come from the inverter the meter is wired to (in a
master/slave pair the **master**), and the battery's from the inverter that has
it.

### A Site

**Do not take an inverter's *Load power* or *consumed energy* for the house.**
The inverter with the grid meter works them out from its own output and that
meter, so they leave out what the others make: at noon its load reads too low,
or negative, and its *Total consumed energy* can stay at 0. An inverter without
a meter knows no house load at all.

[Tell the integration which inverters belong together](master_slave.md), in
setup or under **Configure**, and it adds them up on a **Site** beside them: a
master and its slaves, a hybrid [added later](master_slave.md#example-a-second-hybrid-added-later),
or one of another make.

| On the *Site* | What it is |
| --- | --- |
| *PV power*, *AC output power*, *Battery power* | every inverter's, added up |
| *Load power* | the one of the inverter with the meter, plus what the others put out |
| *Daily PV generation*, *Total PV generation* | every inverter's, added up |
| *Daily consumed energy*, *Total consumed energy* | one balance over every inverter's PV and battery and the grid meter |
| *Self-consumption of today* | the share of today's PV that stayed in the house |
| *Inverters counted* | how many are answering |

The grid is not there: it is *Import power* and *Export power* of the inverter
with the meter.
While one inverter does not answer, the sums are unavailable rather than too
low; *Inverters counted* names it.

In the Energy dashboard, keep one source per inverter rather than *Total PV
generation* of the *Site*. Use the *Site* sensors for cards, the *Now* tab and
automations.
The *Site*'s *Total PV generation* and *Total consumed energy* keep no
long-term statistics: when an inverter joins or leaves, the sum jumps by its
whole lifetime, which Home Assistant would book as one hour's energy. If a
Site total was in your Energy dashboard, Home Assistant shows a repair saying
it no longer has a state class: put each inverter's *Total PV generation* there
instead, then confirm the repair; deleting the old statistics or keeping them
is up to you. Each inverter's own statistics are not touched.

### Inverters that do not work together

Two inverters each with a meter of their own are two houses to the integration,
and it does not add them up. For one total on a card, make a **Sum** helper
(**Settings → Devices & services → Helpers → Create helper → Combine the state
of several sensors → Sum**) over each one's *Total PV input power*. Never sum a
*Battery level*, a setting or a state. Two
inverters behind **one** meter are another case, whatever their make:
[a Site adds them up](master_slave.md).

## What is not yet checked

- Whether *Total imported energy* and *Total exported energy* need a meter
  fitted: what a house without one reads is not measured.
- Whether the *Total …* energies, which keep the YAML package's state class
  so that history carries over, behave across an inverter reset or a firmware
  upgrade.

Tell us what you see at your house in
[the diagnosis thread](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786).
