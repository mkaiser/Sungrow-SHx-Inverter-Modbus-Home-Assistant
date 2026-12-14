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
  export where the grid operator requires it.
- **Stopping at a negative price**: the actions below.
- **Telling the project what your installation can do**: the diagnosis reads
  it and writes a document, so support for your model is measured rather
  than guessed.

## Actions

Under **Developer tools → Actions**, or in an automation. Each takes the
Sungrow device to act on (`device_id`). Start, stop and the battery charge take an inverter only;
the two diagnosis actions take any device, as its own **Diagnosis: start**
does.

| Action | What it does |
| --- | --- |
| `sungrow_modbus.start_inverter` | Boots an inverter that has been shut down |
| `sungrow_modbus.stop_inverter` | Shuts it down: no generation, no charging, no discharging, until started again |
| `sungrow_modbus.charge_battery` | Charges the battery at a power (W) for a while (up to 16 min 40 s), then **the inverter itself** returns to self-consumption, whether Home Assistant is running or not. Only from self-consumption, and only on firmware a charge was watched on (SH-RT `P020` so far). *External EMS heartbeat* shows the seconds left; to charge longer, call it again before that runs out |
| `sungrow_modbus.end_battery_charge` | Ends that charge now. It ends only a charge this Home Assistant started, never an energy manager's |
| `sungrow_modbus.run_diagnosis` | Reads the installation and produces the diagnosis document; writes nothing. Same as **Diagnosis: start** in mode *Read-only*. On a Site it reads every inverter at once |
| `sungrow_modbus.run_capability_test` | Writes each control, checks it and puts it back. **Changes settings while it runs**; same as **Diagnosis: start** in mode *Extended test (single run)*. Read [what it does](../device-diagnosis/README.md#two-modes-read-only-or-with-capability-tests) first. With *Forced startup only* (`forced_startup: true`) it tests only forced startup, on an inverter in low-SoC standby, and is refused in any other state. On any other device it runs that device's own test: an SG string inverter's, a wallbox's, an iHomeManager's, and on a Site every inverter's, one after another, as its *Start all* does. A Logger has none. *Forced startup only* runs on a hybrid inverter alone |

Start and stop are actions rather than buttons on purpose: a button has no
confirmation dialog. The battery charge is open to any user who may control
the inverter's entities. Who may call start and stop, and who may run the capability test, is
under **Configure → Permissions**; both default to administrators.

An action that cannot be carried out says why: the device is not loaded, a
diagnosis is already running, the inverter did not take the write, or a
capability test holds the controls. The writing actions are refused on an SG string
inverter, whose own test is **Diagnosis: start** in an extended mode. The capability test also waits until three
of the diagnosis's questions under **Configure** are answered (see
[the options](integration_options.md#contribute-a-capability-diagnosis)), and
while another inverter of the same master/slave cluster is being tested.

An automation that stops the inverter when the price of export goes negative,
and starts it again when it recovers:

```yaml
automation:
  - alias: Stop the inverter at a negative export price
    triggers:
      - trigger: numeric_state
        entity_id: sensor.export_price
        below: 0
    actions:
      - action: sungrow_modbus.stop_inverter
        data:
          device_id: YOUR_INVERTER_DEVICE_ID
  - alias: Start it again
    triggers:
      - trigger: numeric_state
        entity_id: sensor.export_price
        above: 0
    actions:
      - action: sungrow_modbus.start_inverter
        data:
          device_id: YOUR_INVERTER_DEVICE_ID
```

`sensor.export_price` stands for whatever price sensor you have.

## Known limitations

- **Few connections.** A Sungrow accepts very few Modbus sessions at once and
  needs about 90 seconds of quiet to recover from too many. The integration
  shares one connection between everything it reads and writes; a second
  client is what breaks it.
- **Through a WiNet-S dongle**, some registers are not forwarded:
  - the daily, monthly and yearly history registers (6100 and up), which
    Sungrow documents as cable-only, so the energy sensors of each month and year, and *this
    month* / *this year*, exist only over the inverter's own LAN port;
  - the inverter's sub-controller and battery firmware versions;
  - an SBR battery's cell and module details.

  A dongle also answers *0* for hardware the inverter does not have, and
  reads back a written setting from a stale cache, so the capability test
  through a dongle can only judge what the inverter visibly does.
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
- **On a three-wire grid (3P3L, no neutral)** the inverter reports the
  voltages *between* phases (A-B, B-C, C-A, about 400 V) where a four-wire
  one reports each phase against neutral (about 230 V). The integration
  reads which one it is from the inverter and, on 3P3L, creates no *Phase A/B/C
  voltage* or *Phase A/B/C power*, rather than show line voltages under a
  phase name and powers about 1.7 times too high. The phase currents are
  created as usual. No 3P3L inverter has been diagnosed yet.
- **Not supported yet:** the Sungrow Logger (its entry runs only the
  diagnosis), and controls for a wallbox's own settings or an SG string
  inverter; only their capability tests write to them.
- **A wallbox the inverter manages** (set up as its EV charger in
  iSolarCloud) is controlled through the inverter: its entry offers *Wallbox
  charge*, *Wallbox charge mode*, *Wallbox user-defined current* (taken only
  in user-defined mode) and *Wallbox grid purchase* (the app's *Netzbezug*),
  on inverter firmware where these writes were watched, so far
  `SAPPHIRE-H_B001.V000.P022`. The phases are the inverter's to choose: it
  switches to one phase by itself in PV surplus with grid purchase off, and
  nothing sets them by hand.
- **User-defined mode has a daily window**, set in the app with the mode:
  the inverter switches charging on at its start and ends the session at its
  end, every day, whatever *Wallbox charge* last said. *Wallbox charge mode*
  shows it (*window start*, *window end*); a whole day reads 00:00 to 24:00.
  *Wallbox window start* and *Wallbox window end* set it, taken only in
  user-defined mode, in the app's steps (10 minutes, an hour or more, 00:00
  as the end for midnight), on inverter firmware where Home Assistant's own
  write was read back; none yet.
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

[compatibility.md](compatibility.md) lists every diagnosed model and firmware.

## An SG string inverter

An SG (SG5.0RS and the rest of Sungrow's PV-only inverters) is set up like a
hybrid and gets a map of its own, **read only**: what it makes, its trackers
and phases, its totals, its work state, `Fault reported`, and the power
limitation as set. Only its own capability test writes to it
([what it may do](integration_options.md#an-sg-string-inverters-entry)).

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

**Some entities unavailable, the rest fine.** Each register group is judged
on its own: a dongle that refuses one group takes only that group's
entities with it. If they never come back, it is likely one of the
[limitations](#known-limitations) above.

**"The YAML package is still running"** when taking over its entity ids.
Remove `modbus_sungrow.yaml` from your configuration, restart, and try again;
its entities hold the ids while it runs.
[integration_migration.md](integration_migration.md) has the whole move.

**A battery or wallbox fitted later** is not found by itself: the
integration looks for them when the entry starts, never in the background,
because every look costs one of the inverter's few Modbus connections. Press
**Look for new devices** on the inverter's device page (or reload the entry),
and it looks again.

**A battery or wallbox that is gone** stays as a device, because one that
misses a single start-up usually answers at the next. Delete it from its
device page once you know it is gone; the integration refuses while it still
answers.

**Wrong address after a router change.** **Reconfigure** on the entry.

**Anything else:** open an
[issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues)
with **Download diagnostics** from the device page attached (serial and
address removed) and the version the Marketplace shows.
