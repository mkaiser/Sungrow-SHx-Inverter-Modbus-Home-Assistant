# Using the integration

What people use it for, what it can be asked to do from an automation or
script, what it cannot do on your hardware, and what to try when something
does not work.
[integration_options.md](integration_options.md) lists the settings.

## What people use it for

- **Replacing the YAML package** without losing years of history: the
  entities can take over the package's entity ids, statistics and
  dashboards included ([integration_migration.md](integration_migration.md)).
- **Watching the house**: generation, consumption, import and export, the
  battery's charge and the wallbox's sessions, for the Energy dashboard and
  for automations.
- **Steering the battery and the export**: the charge limits, the export
  power limit and, where the firmware is known to take it, the
  forced-charging schedule are entities an automation can set, for example to charge from the grid at a cheap tariff or to cap
  export where the grid operator requires it. How to charge the battery for a while:
  [below](#charging-the-battery-for-a-while).
- **Stopping at a negative export price**, holding the battery, or feeding nothing
  into the grid: the modes and blueprints in [scenes.md](scenes.md).
- **Telling the project what your installation can do**: the diagnosis reads
  it and writes a document, so support for your model is measured rather
  than guessed.

## Actions

Under **Developer tools → Actions**, or in an automation. Each takes the
Sungrow device to act on (`device_id`). Start and stop take an inverter only;
the two diagnosis actions take any device, as its own **Diagnosis: start**
does.

| Action | What it does |
| --- | --- |
| `sungrow_modbus.start_inverter` | Boots an inverter that has been shut down |
| `sungrow_modbus.stop_inverter` | Shuts it down: no generation, no charging, no discharging, until started again |
| `sungrow_modbus.run_diagnosis` | Reads the installation and produces the diagnosis document; writes nothing. Same as **Diagnosis: start** in mode *Read-only*. On a Site it reads every inverter at once |
| `sungrow_modbus.run_capability_test` | Writes each control, checks it and puts it back. **Changes settings while it runs**; same as **Diagnosis: start** in mode *Extended test* with *Diagnosis: mode, continuous* off. Read [what it does](../device-diagnosis/README.md#two-modes-read-only-or-with-capability-tests) first. With *Forced startup only* (`forced_startup: true`) it tests only forced startup, on an inverter in low-SoC standby, and is refused in any other state. On any other device it runs that device's own test: an SG string inverter's, a wallbox's, an iHomeManager's, and on a Site every inverter's, one after another, as its *Start all* does. A Logger has none. *Forced startup only* runs on a hybrid inverter alone |

Start and stop are actions rather than buttons on purpose: a button has no
confirmation dialog. Who may call them, and who may run the capability test, is
under **Configure → Permissions**; both default to administrators.

An action that cannot be carried out says why: the device is not loaded, a
diagnosis is already running, the inverter did not take the write, or a
capability test holds the controls. Start, stop and *Forced startup only* are refused on an SG string
inverter: they write to registers only a hybrid has. The capability test also waits until three
of the diagnosis's questions under **Configure** are answered (see
[the options](integration_options.md#contribute-a-capability-diagnosis)), and
while another inverter of the same master/slave cluster is being tested.

To stop the inverter, or its feed-in, while your export price is negative, use the
blueprint *Sungrow: negative export price* ([scenes.md](scenes.md#more-blueprints)).

## Charging the battery for a while

A one-off charge -- say 1000 W for 15 minutes, or from the grid between 02:00
and 04:00 -- has a start and an end. There are three ways.

**At a power you choose, on any hybrid inverter: the *Charge battery* mode.** Add it
on the dashboard's **Controls**, and hold its button to set the power and the
duration ([scenes.md](scenes.md)). For a fixed time, start its script from an
automation. **Home Assistant ends this charge, not the inverter**: after a restart
during the charge, press *Self-consumption*.

**With External EMS, where the inverter ends the charge itself.** Choosing
*External EMS* starts the inverter's heartbeat (register 13080) at 20 s, and
when it runs out the inverter goes back to self-consumption and ends the
charge by itself, whether Home Assistant runs or not. On firmware where
writing it was watched ([which](firmware_support.md#settings)) *External EMS
heartbeat* is a number you can set, from 1 to 1000 s: set the power and
*Forced charge*, then *EMS mode* to *External EMS*, then at once the
heartbeat, and write the heartbeat again before it runs out for as long as
the charge should go on:

```yaml
action: number.set_value
target:
  entity_id: number.sh10rt_external_ems_heartbeat   # your own id
data:
  value: 600
```

It counts down, so the number falls between writes. In any other mode than
*External EMS* and *VPP* the inverter drops the value, so the integration
refuses it there. On other firmware it is a read-only sensor: do not use
*External EMS* for a charge there, because it ends after 20 s.

**In the inverter's own window, on an SH-RT.** On firmware where it was
watched ([which](firmware_support.md#settings)) the integration has the inverter's forced-charging
schedule: *Forced charging start 1* and *end 1*, *Forced charging target SoC
1*, *Forced charging days* and the *Forced charging schedule* switch. Here the
inverter starts and ends the charge itself, whether Home Assistant runs or
not, and charges up to the target state of charge. The window has no power
of its own, and it repeats on its days until the switch goes off: for a
one-off charge, turn the switch off in an automation after the window's end.
The SH-T and SH-RS refuse these writes, so the entities are not there.

## Keeping the inverter's clock right

The inverter's schedules and daily counters run on its own clock, which can be
minutes off. *Clock offset to Home Assistant* shows how many seconds it is
ahead of Home Assistant's clock (below 0: behind). *Clock*, the time
it last showed, is disabled until you enable it on the device page; so are both
if version 1.0.12 created them. An offset of 3600 or -3600 is a missed change to
or from daylight-saving time. Both are read with the slowest group, every 10
minutes by default. An SG has them too.

**Sungrow documents no time server setting over Modbus**, so the integration
cannot switch the inverter to NTP. A WiNet-S may offer it in its own web page. What works over
Modbus is setting the clock: the button *Set clock to Home Assistant
time* writes Home Assistant's local time, which on most systems comes from a
time server. It is there on firmware where a test watched the clock being set, so far
`SAPPHIRE-H_B001.V000.P020`. On any other hybrid your own test unlocks it:
switch on *Experimental: set the inverter's clock a minute ahead and back*
(the dashboard's Diagnosis tab, *Allowed tests*, or the
[options](integration_options.md#what-the-capability-test-may-do)) and run an
extended test. An automation then keeps the two together:

```yaml
triggers:
  - trigger: time
    at: "12:00:00"   # well away from midnight, where the day's counters reset
conditions:
  - condition: template   # more than a minute off; your own ids
    value_template: >
      {{ states('sensor.sh10rt_clock_offset_to_home_assistant') | float(0) | abs > 60 }}
actions:
  - action: button.press
    target:
      entity_id: button.sh10rt_set_clock_to_home_assistant_time
```

If the offset comes back within minutes, something else sets the clock too:
the WiNet-S or iSolarCloud. Correct the time or its time zone there instead.

## Known limitations

- **The inverter's own use in standby is not measured.** *Inverter self
  consumption (estimated)* is PV power plus battery discharge minus AC output,
  averaged over 15 minutes. In standby, typically at night with an empty
  battery, the inverter reports all three as 0 and counts what it draws from
  the grid as house load. The sensor is *unknown* then, and *Inverter self
  consumption energy (estimated)* stands still, so that total leaves standby
  out. Only a meter on the inverter's own AC line shows it.
- **Few connections.** A Sungrow accepts very few Modbus sessions at once and
  needs about 90 seconds of quiet to recover from too many. The integration
  shares one connection between everything it reads and writes; a second
  client is what breaks it. The one WiNet-S measured served three at once,
  ports 502 and 516 together, so TLS gives no further ones.
- **Through a WiNet-S dongle**, some registers are not forwarded:
  - the daily, monthly and yearly history registers (6100 and up), which
    Sungrow documents as cable-only, so the energy sensors of each month and year, and *this
    month* / *this year*, exist only over the inverter's own LAN port;
  - the inverter's sub-controller and battery firmware versions;
  - an SBR battery's cell and module details.

  A dongle also answers *0* for hardware the inverter does not have, and
  reads back a written setting from a stale cache, so the capability test
  through a dongle can only judge what the inverter visibly does.
- **Sungrow's microinverters (S450S, S800S, S1000S, S1600S) are read only**,
  by an owner's register list, and only the S1600S has been measured. If you
  have another model, please send its diagnosis. To correct your inverter's
  house load by it, name its *Active power* under *Power sensors for the other
  generation* in the inverter's options; at night it is unavailable, and so
  are the corrected sensors. Its
  Modbus port 502 is off by default
  (owners switch it on in the iSolarCloud app, under *Local access*),
  and it is offline at night. If you read it another way, through
  Home Assistant's own Modbus integration for example, its power can be counted
  in the house load: [another make, or an SG](master_slave.md#another-make-or-an-sg).
- **WiFi or Ethernet** on a dongle cannot be told apart over Modbus; the
  diagnosis asks you.
- **A *Battery min SoC* above the battery's charge buys electricity.** The
  inverter then charges the battery from the grid at its full charge limit
  (*Battery max charging power*) until it reaches the new minimum, and reports
  *Stop* while it does: measured on an SH10RT (P020), 4.5 kW from the grid with
  the minimum raised from 25 % to 50 % at 28 %. Raise it in small steps, or
  lower *Battery max charging power* first. Lowering it again stops the charge
  within a minute, but an inverter already in low-SoC standby stays there until
  PV returns; turning *Low-SoC standby* off wakes it.
- **Under an external energy manager** (EMS mode *External EMS*, for example
  an iHomeManager) the meter is on the manager's side and the inverter reads
  0 for the load and the grid. While the load, the meter and the export all
  read 0, *Load power*, the meter's sensors, *Import/Export power* and the
  daily import and export, and the consumption worked out from them, show
  unavailable rather than 0 W. The energy
  manager's own entry measures them, and the dashboard's power flow takes
  them from there ([the power flow](dashboard.md#the-power-flow)).
- **Under an iHomeManager, set the feed-in limit on the iHomeManager**, in the
  iSolarCloud app, not with the inverter's *Feed-in limit mode*: one owner saw
  the manager switch the inverter's own limitation back off within minutes.
  The iHomeManager's entry shows its *Feed-in limitation* and *Feed-in
  limitation ratio* as readings.
- **On some inverters the daily import and export registers stay at 0** while
  the totals count (seen on an SH6.0RS and an SH15T, both through a WiNet-S).
  *Daily imported energy* and *Daily exported energy* then come from the
  totals: once a total has risen 1 kWh in a day with its daily register at 0,
  the day is counted from the inverter's midnight. On the first day it starts
  where Home Assistant first read the total. The totals were right all along.
- **With an EnergyBridge, leave *Load control* and *Load control mode*
  alone.** The bridge uses the inverter's relay output (DO) to switch its own
  breaker, and Sungrow's installation guide says the output's original
  function, switching a load, is then off. What the two controls do there has
  not been tested.
- **On a three-wire grid (3P3L, no neutral)** the inverter reports the
  voltages *between* phases (A-B, B-C, C-A, about 400 V) where a four-wire
  one reports each phase against neutral (about 230 V). The integration
  reads which one it is from the inverter and, on 3P3L, creates no *Phase A/B/C
  voltage* or *Phase A/B/C power*, rather than show line voltages under a
  phase name and powers about 1.7 times too high. The phase currents are
  created as usual. No 3P3L inverter has been diagnosed yet.
- **Not supported yet:** the Sungrow Logger (its entry runs only the
  diagnosis), and controls for a wallbox's own settings; only its capability
  test writes to them. [An SG string inverter](#an-sg-string-inverter) has one
  control, the power limit, on one model so far.
- **A wallbox the inverter manages** (set up as its EV charger in
  iSolarCloud) is controlled through the inverter: its entry offers *Wallbox
  charge*, *Wallbox charge mode*, *Wallbox user-defined current* (taken only
  in user-defined mode) and *Wallbox grid purchase* (the app's *Netzbezug*),
  on inverter firmware where these writes were watched
  ([which](firmware_support.md#settings)). The phases are the inverter's to choose: it
  switches to one phase by itself in PV surplus with grid purchase off, and
  nothing sets them by hand.
- **User-defined mode has a daily window**, set in the app with the mode:
  the inverter switches charging on at its start and ends the session at its
  end, every day, whatever *Wallbox charge* last said. *Wallbox charge mode*
  shows it (*window start*, *window end*); a whole day reads 00:00 to 24:00.
  *Wallbox window start* and *Wallbox window end* set it, taken only in
  user-defined mode, in the app's steps (10 minutes, an hour or more, 00:00
  as the end for midnight), on inverter firmware where that write was read
  back ([which](firmware_support.md#settings)).
- **Plugging in can start a charge whatever *Wallbox charge* says**: with the
  app's *Plug&Play* on (*Start charging on plug-in*), the inverter switches
  charging on by itself a few seconds after the car is plugged in, in the mode
  last set. For an automation to decide when the car charges, switch Plug&Play
  off in the app; *Wallbox charge* then starts the plugged-in car in about 10 s.
- **Surplus charging**: mode *PV surplus* with grid purchase off charges on one
  phase from about 1.3 kW of surplus, the inverter switching it on and off by
  itself; with grid purchase on it charges on three phases at no less than 4 kW,
  from the battery or the grid where the sun falls short. Measured at one house,
  where at up to 1.6 kW of surplus no one-phase charge lasted 30 seconds and the
  battery took the rest.
- **An inverter's entry carries its readings, its controls and the
  diagnosis**: the diagnosis and the capability test are in the dashboard's
  [Diagnosis view](dashboard.md#diagnosis) and on the same device page, under *Diagnostic*, with *Diagnosis: mode* choosing what
  *Diagnosis: start* runs.
  A wallbox at its own address and an iHomeManager, each an entry of its own
  found by the network search or added by its address, show their readings, read only; the wallbox's
  include the app's *Start charging on plug-in* (Plug&Play), offline charging
  current and power limit.
- **A wallbox test that cannot put everything back** raises a Repairs issue
  naming each setting, its value and where the app sets it. Its fix writes
  them back and checks the wallbox; a disabled wallbox answers no write, so
  the issue may ask you to switch *Ladegerät aktivieren* on in the app first.
- **An iHomeManager's entry keeps a connection to its port open** while
  loaded. How many connections an iHomeManager accepts at once has not been
  measured, so another client on the same port (evcc, a second Home
  Assistant) may be refused.
- **A wallbox with an entry of its own, beside an iHomeManager**: Home
  Assistant then keeps a connection to the wallbox open too. In one house
  the iHomeManager no longer regulated the charging power properly until the
  wallbox's entry was disabled; how many clients a wallbox serves has not been
  measured. If charging does not behave, disable the wallbox's entry: the
  iHomeManager's own entry shows the charger's status and power. After a lost
  connection the entry waits longer before each new try, up to five minutes,
  and its entities are unavailable meanwhile.

[compatibility.md](compatibility.md) lists every diagnosed model and firmware.

## An SG string inverter

An SG (SG5.0RS and the rest of Sungrow's PV-only inverters) is set up like a
hybrid and gets a map of its own: what it makes, its trackers and phases, its
totals, its work state, `Fault reported`, and the power limitation as set.

- **Power limit** (`number`, % of the rated power) limits what the inverter
  makes. It exists only where a limit was watched working: so far the SG15RT on
  `LCD_BERYL-S_V11_V01_A` / `MDSP_BERYL-S_V11_V01_A`. Setting it also switches
  the limitation on; **110 % limits nothing**, and is how you lift a limit. 0 %
  stops generation. On every other SG the same value is a sensor; an extended
  test run on yours is what could add it
  ([what the test may do](integration_options.md#an-sg-string-inverters-entry)).

- **Energy dashboard**: under *Solar production*, add **Total PV generation**.
  Not *Daily PV generation*: the dashboard wants a total that only climbs
  ([the guide](energy_dashboard.md)).
- **The meter block** (*Meter active power*, *Load power*, the import and
  export totals) reads only if a meter is wired to the SG itself. A meter
  that something else reads leaves these at 0.
- **Only the trackers and phases your model has** get entities: an SG
  answers 0 for the ones it lacks, so the model's tracker count and its
  phase count decide, not the reading.

## Troubleshooting

**"Could not reach" when adding it, or entities going unavailable.**
Something else is polling the inverter: the YAML package, a second Home
Assistant, EVCC, a logger. Stop it, wait two minutes, and reload the
integration. The log names the register group that stopped answering, and
says so again when it answers.

**"The device takes the connection and then closes it" when typing the
address.** The address is right: something listens there and hangs up. Setup
has already asked three times, with pauses. Look for another program that reads
the inverter, as above. If there is none, take the inverter's network cable out
for two minutes and try again.

**An ERROR from `tmodbus`: "Async TCP connection lost due to error: [Errno 104]
Connection reset by peer"**, every few minutes. Some inverters end a Modbus
session by themselves, even with nothing else polling. The integration
connects again on its next read, keeps the last values, and loses nothing; the
line comes from the Modbus library underneath, which logs every reset as an
error. To hide it, add this to `configuration.yaml` (it also hides that
library's warning about discarded bytes):

```yaml
logger:
  logs:
    tmodbus.transport.async_tcp: critical
```

**The inverter's own LAN port never answers** (SH-RT). Sungrow's manual says
the port is off by default from version 95.05 on; an update on site does not
change it. The manual names no setting for it: ask your installer or Sungrow
to enable it, or connect through a WiNet-S/S2.

**A discharge command does nothing at a nearly empty battery.** 3 % below
*Battery min SoC* the inverter starts an emergency charge, and by Sungrow's
manuals it obeys no discharge command until that ends.

**Some entities unavailable, the rest fine.** Each register group is judged
on its own: a dongle that refuses one group takes only that group's
entities with it. If they never come back, it is likely one of the
[limitations](#known-limitations) above.

**Repairs: "… does not answer some of its registers".** The inverter never
answered those blocks, three polls running, while it answered everything
else. That is how some firmware says a block is not there (13200 and
13250-13280 on several SH-RT versions), and behind a Modbus proxy each such
read also costs the other clients their connection. So the integration stops
asking them until the next restart or reload; their entities stay
unavailable, the rest works. Your firmware has not been measured yet: a
[diagnosis](dashboard_diagnosis.md) of the inverter (read-only is enough),
sent in a diagnosis issue, lets the next release know it.

**"The YAML package is still running"** when taking over its entity ids.
Remove `modbus_sungrow.yaml` from your configuration, restart, and try again;
its entities hold the ids while it runs.
[integration_migration.md](integration_migration.md) has the whole move.

**A battery or wallbox fitted later** is not found by itself: the
integration looks for them once, when you add the inverter, because every look
costs one of the inverter's few Modbus connections and can take minutes behind
a Modbus proxy. Press **Look for new devices** on the inverter's device page,
and it looks again. Reloading the entry or restarting Home Assistant is not
enough. After a change of the inverter's address it looks by itself.

**A battery or wallbox that is gone** stays as a device, because one that
misses a single start-up usually answers at the next. Delete it from its
device page once you know it is gone; the integration refuses while it still
answers.

**Wrong address after a router change.** **Reconfigure** on the entry.

**Anything else:** open an
[issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues)
with **Download diagnostics** from the device page attached (serial and
address removed). Model, firmware and connection are read from that file; where
the integration will not set up, attach
[the standalone diagnosis](../device-diagnosis/README.md#contributing-your-device-diagnosis)'s
file instead.
