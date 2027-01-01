# The Sungrow dashboard

> For the YAML package's dashboards, see [its guide](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/dashboard.md).

The integration brings a dashboard of its own: home, energy, history, battery, inverter,
wallbox, energy manager, controls and diagnosis. It is built in your browser from what your house has,
so it fits whatever your devices are called and whatever they are:

- **Your names are fine.** It finds each entity by what the integration knows
  about it, not by its entity ID, so IDs with a room in front, IDs kept from
  the YAML package and IDs ending in `_2` all work.
- **It shows what you have.** No battery, no Battery view; no wallbox, no
  Wallbox view; MPPTs and phases as your inverter has them. A device that is
  offline still shows, as *unavailable*.
- **Nothing to install.** It comes with the integration, not from HACS, and it
  updates with it.

It is the energy side of your house in one place. Home Assistant's own
[Energy dashboard](energy_dashboard.md) is separate and still worth setting up.

## Add it

**Settings → Dashboards → Add dashboard**, then **Sungrow Modbus** under
*Community dashboards*, and give it a name
([step by step, up to the first diagnosis](dashboard_diagnosis.md)).

![The Add dashboard dialog, with Sungrow Modbus under Community dashboards](images/HA-dashboard-add.png)

![Home: the power flow, the battery and today's energy](images/HA-dashboard-home.png)

## The views

| View | Shows |
| --- | --- |
| **Home** | The power flow, the battery, today's energy flow, the car, and the last 24 hours. Badges at the top: the inverter's state, whether a car is plugged in, and an alarm, a fault or a running test while there is one |
| **Energy** | Home Assistant's own energy flow, where your [Energy dashboard](energy_dashboard.md) is set up; until then, which of your sensors it takes, and **Add these for me**; energy per day over 30 days; totals since installation |
| **History** | The inverter's own record: this month and year, each month of this year and every year it holds, of PV generation, direct consumption and export from PV. Only where the inverter is reached over its own LAN port; a WiNet-S does not forward these registers, and the view is then not there |
| **Battery** | Level, charge and discharge, temperature, health, cells and modules, and 48 hours of history |
| **Inverter** | State, alarms and faults, the MPPTs, the grid phases, backup output, the device and its firmware |
| **Wallbox** | Whether a car is plugged in, status, power, this session, phases and settings; for administrators and behind the lock, start and stop charging, its mode and current, where the inverter manages the wallbox; and 24 hours beside PV, export and house load |
| **Microinverter** | A microinverter's power, yield and state, each PV input, the grid and the power limit. One for each microinverter entry; empty at night, when the device is offline |
| **Energy manager** | An iHomeManager's grid, house, inverters and battery, its import and export counters, and the grid's phases. Only where it has an entry of its own |
| **Controls** | One button per battery and feed-in mode, once you add them, and the settings the integration can write, by device. Administrators only, and locked, see below |
| **Diagnosis** | Start and stop a test, and read its results. Administrators only, see below |

A tap on a tile or a heading with an arrow opens the view with the details.

The 30-day bars come from Home Assistant's long-term statistics, which start
an hour after the integration is added; until then they say *No statistics
found*.

### A Site

Once the integration [knows which inverters belong together](master_slave.md), the
tabs have two rows: on top the *Site*, which is the whole house, and each
inverter; below, what there is of the one you chose.

![Two rows of tabs, Site, master and slave on top, and Home of the Site with one power flow of every inverter](images/HA-dashboard-home-cluster.png)

| On top | Below |
| --- | --- |
| **Site** | **Home**, **Energy** and **Diagnosis** of the whole house, from the *Site* sensors, with the grid of the house's one meter; PV is split by inverter in the charts, and a badge shows each inverter's state. Its Diagnosis [starts every inverter's at once](dashboard_diagnosis.md#a-master-and-its-slaves) |
| **Each inverter**, the master first | **Inverter**, **Energy**, **History**, **Battery**, **Wallbox**, **Controls** and **Diagnosis**, as far as it has them. Its Energy has its own power over 24 hours and its own energy over 30 days; what is the house's is on the Site. Unlocking one inverter's controls leaves the other's locked |
| **A wallbox** with an entry of its own | **Wallbox** and **Diagnosis**: its own readings, and its own test and download. The Site's *Start all* does not start it. Its charging power is the car in the Site's flow |
| **A microinverter** | **Microinverter** and **Diagnosis**. Its power is not in the Site's flow by itself: name its *Active power* as a further generation source in the inverter's options |
| **An iHomeManager** with an entry of its own | **Energy manager** and **Diagnosis**. Where it holds the meter, its grid and house are the Site's (see [The power flow](#the-power-flow)) |

![The Site's power flow: PV and battery of each inverter, an inverter of another make, the grid and the house](images/HA-dashboard-site.png)

The Site's flow has a row for every inverter, with its PV on the left and its
battery above it, and the grid, the house and the car on the other side of the
line they all feed. A master's and a slave's box is headed *Master* or *Slave*,
with the model below it, and shows the inverter's own name when you point at
it; a hybrid on its own is headed with its name. An inverter of another make,
and what the meter's channel 2 measures, has one sensor, its power, which stands for its PV too. A box
is grey while its inverter does not answer; a tap opens its device page, or
the sensor behind a number. Under **Today** the same drawing shows the day's
energy. Which inverters are in it is what you say under **Configure** of the
*Site*, where
[one of another make](master_slave.md#another-make-or-an-sg) is added too.

If two inverters look like such a pair and you were never asked, Home says so
and leads to the question.

### Inverters that stand alone

Each inverter has a tab on top and all its views below. A wallbox added as an
entry of its own joins the inverter's Home, Controls and Diagnosis where there
is one inverter; with more than one it has a tab of its own on top, since
nothing says which inverter it belongs to.

## The power flow

Home of one inverter shows the power between PV, house, grid, battery and car as moving dots,
with your sensors filled in. The house is what the other circles leave over, so it
includes what the inverter loses in converting and reads a little above *Load power*. The drawing is
[Power Flow Card Plus](https://github.com/flixlix/power-flow-card-plus) by
flixlix (MIT licence), which comes with the integration: there is nothing to
install, and a copy of yours from HACS is left alone. If it cannot be loaded,
the same numbers are tiles.

Under **Today** the same circles show the day's energy, from
[Energy Flow Card Plus](https://github.com/flixlix/energy-flow-card-plus), with the car where there is a wallbox, also
flixlix's and also shipped with the integration. It draws from Home Assistant's
long-term statistics of the day's sensors, so on a new installation it reads
zero until the first hour has been recorded; it needs no Energy dashboard. If it
cannot be loaded, the day's numbers are tiles.

**Under an iHomeManager** the meter is the energy manager's, and an inverter it
drives reads its grid and house as unavailable. Where the iHomeManager has an
entry of its own, the flow then takes the grid and the house from it: the power
from its *Grid power* and *Load power*, the day's from its import and export
counters. It switches back by itself once the inverter's grid reads again.
The Energy view's suggestions for the Energy dashboard take the iHomeManager's
grid counters and grid power too. Its *Since installation* tiles keep the
inverter's grid totals, which hold still; the iHomeManager's own are on its
tab.
With one inverter, the iHomeManager's views are tabs beside the inverter's,
and its diagnosis is part of the inverter's Diagnosis view.

To have the tiles anyway, set `power_flow: tiles` in the options below. The card is
also in the card picker, as *Sungrow power flow*, for your own dashboards.

## The controls are locked

Everything on **Controls** writes to your inverter at once and stays as set.
So the view is for administrators only, and it is locked until you **hold it
for 1.5 seconds**: you can read every value, but a tap changes nothing. The whole
view then unlocks for 60 seconds and locks again by itself, or at once with
**Lock**.

![The Controls view, locked](images/HA-dashboard-controls.png)

The unlock is per browser tab: unlocking on your phone does not unlock the
wall tablet. It is a guard against a misclick, not an access control; who may
change anything at all is still each account's administrator setting, and
start, stop and the capability test stay under **Configure → Permissions**
([integration_options.md](integration_options.md)).

## Modes

The first section of **Controls** has buttons for what you do often: charge the
battery for an hour, hold it, feed nothing in. Unlock the view and press **Add these
for me**. A tap on a button then runs the mode, and holding it opens its settings.
Below its name is when it last ran. What each mode does: [scenes.md](scenes.md).

![The modes: self-consumption, hold, charge and discharge battery, no feed-in and maximum feed-in](images/HA-dashboard-modes.png)

The section needs Home Assistant's scripts, which every installation with
`default_config` has.

## Diagnosis

How to run one, step by step with screenshots: [dashboard_diagnosis.md](dashboard_diagnosis.md).

**Run, Now** shows how many checks are answered over all runs (*Overall*) and,
while a run is going, how far it is (*This run*) and what it measures. *Next
attempt* is continuous mode's: a time while it waits after a run, *as soon as
conditions fit* while it waits for the house (sun, a load, a battery level; it
looks every minute), or that none comes.

**Start** runs what *Mode* says. *Read-only* changes nothing; the extended
tests write settings, read them back and put everything back. Before an
extended test, three questions under *About your installation* (marked \*) must
be answered: Start lists the missing ones and leads to them. *Read-only* lists
them too and can be started anyway.

**Clear** has two buttons, each asking once and saying when it is done:

| Button | Forgets | To get it back |
| --- | --- | --- |
| *Clear test results* | The kept test runs, with what they wrote and measured | Run the tests again, about a day and a night |
| *Clear collected readings* | What the plausibility checks collected, minute by minute | Days of ordinary operation |

Neither changes anything on the device, and neither touches your history.

**Start** and **Clear** are behind the lock and still under **Configure →
Permissions**; **Stop** never is.

**Results** is a checklist of every check in plain words, with a mark for how
it came out, in groups: *Control response* (the device does what it is told),
*Settings write & read* (a setting is stored as written), *Plausibility* (the
readings agree with each other) and *Wallbox*. A check is passed, failed, not clear yet, waiting (and for what), or not
enforced by, or not available on, your device. A
turning mark is the check being measured. Tap a check for what was asked for and measured. *Runs* shows each
run and whether every setting was put back; open one for what it did and why it
left a check out. *Log* is what the test did step by step over the last 24
hours, and follows a run while it happens; waiting is one line an hour with a
dot for every five minutes. **Download the last diagnosis** gives the document
of the last run, until Home Assistant restarts, to send in
[a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml).
What the tests do is in
[capability_tests.md](capability_tests.md).

**Settings** holds what a run goes by, the same options as under **Configure**.
*Allowed tests* is behind the lock; *About your installation*, which the
maintainers need to judge the results correctly (your name, how
the inverter is connected, a Modbus proxy, whether the end of its address may
be published) is not. Each is saved when you leave the field, without
interrupting a collection, and is fixed while a test runs.

The *Info* buttons lead to the integration's page, labelled with the installed version, to the
device's, and to the documentation of [flixlix's cards](https://cards.flixlix.com), which draw the power flow.

## Options

**Edit dashboard** (the pencil) opens the dashboard's options as YAML. All of
them are optional:

```yaml
type: custom:sungrow-modbus
controls: hold            # hold (default), admin, or hidden
hold_seconds: 1.5         # how long to hold to unlock
unlock_seconds: 60        # how long it stays unlocked
power_flow: auto          # auto (default), or tiles
views: [home, energy, history, battery, inverter, wallbox, manager, micro, controls, diagnosis]   # which views, in which order
device_id: 0123456789abcdef0123456789abcdef               # only this inverter (or its wallbox)
```

| `controls` | The Controls view |
| --- | --- |
| `hold` | Administrators only, locked until held |
| `admin` | Administrators only, not locked |
| `hidden` | Not shown |

A device's ID is the last part of its device page's address
(**Settings → Devices & services → Devices**, then the device).

**Names.** Tiles and headings follow your profile's language; English and
German are there. The lists show the entities' own names, in Home Assistant's
system language (**Settings → System → General**), without the device's name
in front.

## Make it your own

To change cards, move them or add your own, take control: **Edit dashboard**,
the menu at the top right, **Take control**. Home Assistant then writes the
dashboard out as an ordinary one, with your house's real entity IDs, and you
edit it like any other.

A dashboard you have taken control of is yours: it no longer follows the
integration, so a battery or wallbox added later does not appear on it by
itself.

## When there is a newer version

The dashboard follows the integration's updates by itself. A browser tab left
open over an update says so; reload the page. One that shows *Error loading the
dashboard strategy* right after an update holds the old dashboard: reload it
without its cache (Ctrl+Shift+R, in the app *Reset frontend cache*).

One you took control of stays as it is. When the integration brings a newer
layout, administrators see a notice on it that says what is new:

- **Add it beside this one** makes a second dashboard and leaves yours alone.
- **Hold 3 s to replace this one** downloads yours as a file, then makes it the
  integration's again. Your own changes are then gone from it. A dashboard
  kept in YAML cannot be replaced this way.
- **Dismiss** hides the notice until the next newer layout.

A dashboard taken over from 0.1.0a50 or earlier gets no notice; add the Sungrow
dashboard again beside it.

## The lock on your own cards

The lock is a card of its own, so any dashboard can use it while the
integration is installed. Wrap a card in it:

```yaml
type: custom:sungrow-modbus-lock-card
hold_seconds: 1.5
unlock_seconds: 60
group: inverter           # cards with the same group unlock together
card:
  type: entities
  entities:
    - number.sh10rt_battery_max_soc
    - select.sh10rt_ems_mode
```

## Coming from the YAML package

The YAML package's *danger mode* switch did what the lock does now: it hid
the controls until switched on. The integration does not bring the switch
([integration_migration.md](integration_migration.md)); add the Sungrow
dashboard, or wrap your own controls in the lock card, instead.
