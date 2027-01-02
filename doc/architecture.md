# How the pieces fit together

For people working on the integration or the library. What matters most is
where the boundaries between the pieces are. Two of the boundaries are load-bearing:

- **The library owns register knowledge and nothing else.** It never imports
  Home Assistant and is testable without it. It opens connections of its own
  only to find and identify devices (`discovery`, `network_names`) and for the
  terminal tools (`raw_client`); an entry's entities poll only through Home
  Assistant's shared connection.
- **Home Assistant's own `modbus` integration owns the connection.** One per
  host and port, shared, serialized — which matters because a Sungrow accepts
  very few Modbus sessions at once.

## At runtime

```mermaid
flowchart TD
    user["user<br/>dashboards, automations, scripts, Developer Tools"]
    core["Home Assistant core<br/>entity registry, recorder and statistics<br/>auth: admin / user / read-only"]

    subgraph integration["custom_components/sungrow_modbus &mdash; the integration, delivered by the Marketplace"]
        direction TB
        flow["config_flow<br/>probe, identify, scan the LAN,<br/>ask about entity ids<br/><br/>config_flow_search, _entry, _probes: its steps<br/>config_flow_schemas: the forms it shows,<br/>separated from the decisions about showing them"]
        diagnosis["diagnosis &mdash; both parts, one progress bar<br/><br/>part A: probe every capability,<br/>publish a document that carries a<br/>stand-in serial and at most a LAN address<br/><br/>part B capability_test (in the library): write each<br/>control, check the raw word against a hand-typed<br/>scale, watch what the inverter does, put it back<br/><br/>repairs: a run that did not finish restoring<br/>becomes a fix flow somebody can click<br/>download: a signed, short-lived link"]
        coord["coordinator<br/>four for the inverter, one per tier:<br/>realtime 5s, fast 10s, medium 60s, slowest 600s<br/><br/>one more per extra device that answered:<br/>the SBR pack on medium, the wallbox on fast<br/>and an EnergyBridge on fast,<br/>with their slow blocks every 30th poll<br/><br/>an SG string inverter: the same four tiers,<br/>its own coordinator class<br/><br/>an iHomeManager entry: one per tier"]
        ent["entity<br/>sensor, binary_sensor, button,<br/>number, switch, select, time<br/>an SG entry: sensor and binary_sensor, number for<br/>its power limit on a watched firmware,<br/>button, select and switch for the diagnosis only<br/><br/>diagnosis_entities: on every entry,<br/>the diagnosis's buttons and progress sensors,<br/>and where the entry has those platforms<br/>its mode select and skip switch"]
        mig["migration<br/>claim the YAML entity_id,<br/>or take a modern id then rename"]
        svc["services<br/>start_inverter, stop_inverter,<br/>run_capability_test: audience set per entry,<br/>admins only by default<br/>run_diagnosis: anyone;<br/>both on any device"]
        diag["diagnostics<br/>the downloadable report"]
        gen["sensor_descriptions.py, history_descriptions.py:<br/>source, edited by hand<br/>derived/number/switch/select/time/button: generated from<br/>the library's derived module and scripts/generate/tables"]
        hand["battery_descriptions.py, wallbox_descriptions.py,<br/>string_inverter_descriptions.py, external_descriptions.py,<br/>ihomemanager_descriptions.py, energybridge_descriptions.py,<br/>site_descriptions.py<br/>source: none of them is in the legacy record"]
        ext["external<br/>add back a generator the Sungrow cannot see,<br/>from entities another integration owns"]
        site["cluster, site<br/>which inverters the owner put behind one grid meter,<br/>and the house added up from their entries"]
        links["links<br/>the wallbox's own address:<br/>Modbus inside TLS, unverified"]
    end

    lib["sungrow_modbus &mdash; the library, installed from PyPI<br/>no Home Assistant imports anywhere<br/><br/>hybrid_inverter/: the SH &mdash; device, registers, components<br/>(block reads, per tier), layout (registers read alone),<br/>capabilities, faults, derived, smoothing, daily_cycle, grid_day, export_scale,<br/>ev_charger (the managed wallbox's controls)<br/>string_inverter/: the SG &mdash; device, registers, document,<br/>firmware, capability_test<br/>battery/: the SBR pack &mdash; device, registers, discovery, power<br/>wallbox/: the charge point &mdash; device, registers, discovery,<br/>document, management, capability_test, managed_test,<br/>ledger, plausibility<br/>energybridge/: the EnergyBridge &mdash; device, registers<br/>ihomemanager/: unit 247 &mdash; device, registers, document,<br/>capability_test<br/>logger/: unit 247, diagnosed only &mdash; registers, document<br/>micro_inverter/: the S450S-S1600S, read only &mdash;<br/>device, registers, document<br/>capability_test/: the engine &mdash; preflight,<br/>readback, effects, restore, ledger, plausibility, coverage,<br/>over its data: probes, thresholds, states, verdicts, choosing, records<br/>cards/: the dashboard's card bundles<br/>top level: device and identity (the seams every device shares),<br/>addresses, model, discovery (identify, LAN sweep, reverse DNS),<br/>sweep (which device at which unit behind one endpoint),<br/>network_names (mDNS, MAC prefix), energy_integral, dump,<br/>recording, shield,<br/>diagnosis_document and its document_* parts, diagnosis, features,<br/>block_test with raw_client"]

    subgraph modbus["homeassistant.components.modbus &mdash; owns the connection"]
        direction TB
        newpath["connection.py<br/>modbus-connection, tmodbus backend<br/><br/>ONE connection per host and port,<br/>shared by every unit on it,<br/>serialized behind a lock,<br/>closed when the last entry unloads"]
        oldpath["modbus.py<br/>pymodbus<br/><br/>the legacy YAML platform's path,<br/>which modbus_sungrow.yaml still uses"]
    end

    device["the inverter's endpoint, port 502<br/>inverter on unit 1, or 2 for a cluster slave<br/>SBR on 200 direct, 2 through a WiNet-S<br/>wallbox on 3 through a WiNet-S,<br/>2 and 4 tried there too, 248 last<br/><br/>a WiNet-S forwards less than a cable"]
    wbdev["the wallbox's own address, port 516<br/>Modbus inside TLS, unit 248<br/>an entry of its own, by the search or its address"]

    user <--> core
    core <--> integration
    integration -- "async_get_unit gives back a ModbusUnit" --> newpath
    integration -- "SungrowInverter takes that unit" --> lib
    lib -- "reads and writes registers through it" --> newpath
    newpath -- "TCP" --> device
    newpath -- "TLS" --> wbdev
    oldpath -- "TCP, a second connection to the same inverter" --> device
```

Two backends ship inside core's one `modbus` integration, and the YAML package
rides the other one. That is not a curiosity: it is why running the YAML
package and the integration at the same time produces `Connection lost`
before a response was received, and why the integration says so in the error
rather than leaving people looking at their network.

## How the modules are cut, and why

The integration is cut along **what a piece decides**, not along size. Three
lines are worth knowing before moving anything across them.

**Decisions and data are separated where the data got big.**
`config_flow_schemas.py` holds the `probatio` schemas, the option lists and
the prose Home Assistant renders above them. The setup flow's steps decide which
of those to show: `config_flow.py` is every way in (the user, what Home
Assistant discovered, *Reconfigure*), `config_flow_search.py` finds the device,
`config_flow_entry.py` makes an entry of it, and `config_flow_probes.py` is what
they ask an address. The options flow is cut the same way:
`options_flow.py` decides what saving the page does, `options_flow_page.py`
builds its sections and the evidence in them, `options_flow_devices.py` is the
page of an entry that is no inverter, and `options_flow_ids.py` the questions
with a page of their own. `flow_entity_ids.py` is the YAML id question both put. The split keeps the flow
readable as flow logic. The same instinct puts the `*_descriptions.py` files beside the
platforms that consume them.

**Anything reachable without Home Assistant lives in the library.** That is why
the capability test's engine is `sungrow_modbus.capability_test` and not here: it has
to run from a terminal against an inverter with no Home Assistant anywhere, and
the Home Assistant half of it is only a snapshot store, a shutdown hook, a
progress callback and the options that say what a run may do.

**One thing is polled by one coordinator, and coordinators that differ only in
a noun share a base.** `SungrowSubDeviceCoordinator` holds what the SBR pack,
the wallbox and the EnergyBridge have in common -- reached through the inverter's connection,
hung off it with `via_device`, identified by *its* serial because none
reports a usable one, and turning a `ModbusError` into an `UpdateFailed` that
names which device failed. An SBR reports no serial at all; a wallbox's own
(input 21201-21206) is shown as its `serial_number` but never used as the
identifier, and published only as a stand-in. The subclasses are left
holding only what genuinely differs: how a model name is found, and how often
each block is worth reading.

**`PARALLEL_UPDATES` is 1 on the write platforms, and 0 everywhere else.**
Everything on one endpoint is serialized behind one connection, so two writes
issued at once queue, and the second one's timeout starts while it is still
waiting. And these registers **interlock**: `battery_min_soc` and
`battery_max_soc` are refused if they cross, so their order matters. `sensor`
and `binary_sensor` are 0 because the coordinator polls. `button` is 1: the
command buttons write, and a diagnosis button only schedules its run, which
the runner refuses a second time, so the limit costs it nothing.

**A capability test and the owner's controls never write at once**
(`write_owner.py`). The serialized connection keeps their requests from
overlapping, but not from interleaving: an owner's write between a run's
snapshot and its restore can be undone by the restore, and read as the run's
effect. So a run holds its entry's controls from before the snapshot until
the restore is checked (`async_test_owns_writes`, on both entries when a
wallbox run writes an inverter's EV charger block), and `_async_write`, the
feed-in limit and the start and stop actions refuse meanwhile, before a byte
is sent. **Home Assistant's stop asks every run to end** through the same
hold, in a shutdown job, while core still keeps the link open: the
inverter's and the documented engine's (SG, iHomeManager) at their next
check, each wallbox run by a cancel of its own task, whose restore is
shielded. What does not go back within core's 20 s for shutdown jobs (a
check's watch under way, a wallbox's charge watched for a minute or two)
stays in the snapshot for the repair. The refusals are asked again right
before each write (`WritingEntity._async_send`, the one place an owner's write is sent and
recorded): the feed-in limit's scale probe and a read before a write are round
trips in which a run can take the hold. A control that writes several
registers stops at the first that fails, undoes and retries nothing, and reads
back at once so what the earlier writes left shows
(`tests/test_half_applied_writes.py`). In a cluster, `_async_write` and the feed-in limit refuse while
another member's run holds its own controls too, with the same message
(`refuse_while_cluster_tested`): a slave's 13050 follows the master's, so an
owner's write on one member changes what the other's run reads. They
refuse rather than go unavailable, because Home Assistant drops
a call to an unavailable entity silently; *Diagnosis: controls held by test*
shows the hold. A write past the integration, from the app or another Modbus
client, cannot be refused: the restore leaves a setting the run never wrote as
it finds it and names it in the report. The other way round, auto repeat waits after an owner's write
(`OWNER_QUIET`, `OWNER_QUIET_EV`, ten minutes each: an hour outlasted a charging session, and a passed check is
not run again), and an owner's write replaces its register's
entry in a leftover snapshot: the inverter's drops the
field, a managed wallbox's takes the owner's word. A write whose answer was
lost (a timeout, a lost connection) counts as the owner's too, because it may
have landed; a refusal (an exception response) does not. The owner still sees
the error.

**And `async_setup_entry` reads as a list of steps.** `__init__.py` is a
hybrid's; what it finds behind one is `entry_subdevices.py` (and later `subdevice_retry.py`), every other kind's
setup `entry_kinds.py`, and what they all take (the link, the identity, the
tiers, the platforms) `entry_setup.py`, where every unit is opened. Connect and identify
(`_async_connect`), then read the firmware (`_async_read_firmware`); build and first-refresh the tier coordinators
(`_async_tier_coordinators`); resolve capabilities from that first poll; probe
for the path (`async_route`, first, because behind a Modbus proxy the question
right after a silent unit is lost), then sweep the units behind it once (`async_find`) and set up each battery stack
(`async_batteries`, up to four, each a device of its own), the wallbox (`async_wallbox`) and the EnergyBridge (`async_energybridge`) it found; register the
inverter's device so a sub-device can hang off it
(`async_register_inverter`); assemble the runtime data and the diagnosis runner;
drop correction entities the options no longer ask for; claim the legacy ids
(`_async_take_over_legacy_ids`); raise a repair if a capability test left
registers changed (`_async_check_capability_test`, and for a wallbox entry
`_async_check_wallbox_capability_test`); and forward the platforms --
all seven for an ordinary entry (`PLATFORMS`); button, select, sensor and
switch for a diagnostics-only one. An SG, wallbox, iHomeManager, Logger,
microinverter or Site entry takes a setup of its own and forwards its own list (`entry_setup.platforms`).
Each step is a named function that can be read on its own, which is the only
way a setup path stays reviewable as it grows.

Every option is read during setup, so the update listener reloads the entry on
any change -- except what setup never reads: the export limit's measured write
scale, which the entity stores in `data` mid-write; and the diagnosis's run
options (`diagnosis_settings.RUN_OPTIONS`), read when a run starts. `entry_setup.build_inputs`
is what tells them apart.

## Several devices, and why the unit ids are not settings

One entry can hold four kinds of device, and **which unit id each answers
on moves with the transport, and behind a dongle with what else it forwards**,
so none of them is asked for. One sweep names every unit by what it answers
(`sungrow_modbus.sweep`):

| Device | Unit | Found by |
| --- | --- | --- |
| Inverter | **1**, or **2** for a cluster slave on its own LAN port | `identify()` sweeping 1 to 5. A dongle presents whatever is behind it as unit 1 regardless, so the address is only the role on a direct path |
| SBR pack | **200** direct (a further one at 201 on), **2** through a WiNet-S (a further one at 3) | `battery.probe_units`, discriminating against a slave inverter — which also sits at 2 and answers a device type code where a pack does not. Each stack is a device of its own, the first as it always was, a further one *Battery 2* with its number in its unique ids (`{serial}_battery_2_…`). A pack names no serial, so a stack is known by its place in the row; in a house that has had several, one past a unit that stayed silent is left out of that setup rather than taken for the one before it (`Found.without_gap`), and asked for again later |
| Wallbox | **3** through a WiNet-S, measured at 4; direct 3, 248 | `wallbox.probe`, reading the model *name* rather than the code or the serial. Left out when a wallbox entry of its own has the same serial (below) |
| EnergyBridge | **3** through a WiNet-S, **4** where two packs come first (#839) | its device code (input 4127); never at 2, where a slave inverter serves the same block; direct at 3 only |

**Behind a module the sweep asks 2 to 4 always**, each for a pack, then a wallbox,
then a bridge, and a unit past 4 only while the one before it answered, up to
10: forwarding has no gap at the houses read, but a wallbox has sat at 4 where
nobody knows unit 3. A pack and a bridge refuse the other kinds' registers, so
asking an answering unit for each kind costs a refusal apiece. Over the cable
the units are fixed by kind, as in the table.

**A probe that got no answer waits for the inverter to answer again** before the
next unit is asked (`sungrow_modbus.prober.Prober`), because a Modbus proxy can hold the
link for about 20 s after a unit nobody answers on (wiki: contention). Behind a
module the pack is asked for at unit 2 first and 200 last, elsewhere at 200 first.
The sweep's findings, unit by unit, are logged at debug level.

**A busy answer decides nothing at setup either** (0x04 or 0x06,
`model.SETTLES_NOTHING`; a WiNet-S shared with other clients sends it to about
half of the reads it answers alone). The prober asks it once more, after the
inverter answers and `prober.RETRY_PAUSE`, whether or not the unit answered
something else before: a pack whose device type code came back busy is
otherwise no pack. A unit still busy is `busy` in `Found.units`: not a unit
that answered, so the sweep behind a module does not walk on past it, and not
a silent one, so it is never kept. The kinds whose probe it left open
(`Found.unsettled`) are looked for again as if the entry had had them. Each
unit costs at most one pause, busy or lost, and a unit that answers costs none.

**A device that setup missed** is looked for again while the entry runs only if
the entry has had it before, because each look costs sessions on an
inverter that grants very few (wiki: contention). Where the device registry has
a pack, wallbox or EnergyBridge this setup did not find, `subdevice_retry.py`
asks for it after 10 minutes, then after twice as long each time up to 6 hours,
over the entry's own link and never while a run holds it. The entry reloads once
the device answers a full read, not only its probe. One its owner deleted or
disabled, or a wallbox read by its own entry, is not looked for. A kind setup's
sweep left unsettled by a busy unit is looked for the same way, had or not.

**One lost read at setup decides nothing for good.** What a sub-device's first
read decides is rechecked after each poll, and the entry reloads when the device
turns out to have more (`SungrowSubDeviceCoordinator._async_recheck`): a pack's
cell block or modules, an EnergyBridge's second channel. Only growth reloads,
once per finding and run of Home Assistant; a module block that timed out is
asked again for `MODULE_RETRIES` polls, and a refusal is an answer. A unit that
did not answer is asked once more, after the inverter answers again and
`prober.RETRY_PAUSE`, before it counts as silent. And the correction entities
are dropped by the owner's options alone (`_corrections_wanted`), never because
the meter's channel 2 did not answer this time.

**A unit that stayed silent is asked once, not at every start** (`silent_units.py`).
Setup keeps them in the entry's data with the address and the path, and the next
one leaves them out: behind a proxy they cost every reader of it 20 s each. Only
silence is kept, and only where the inverter itself still answered; a refusal
costs nothing. Asked again are the units a device may be at that the registry has
and the units that do answer did not hold (`silent_units.missed`), and
all of them at another address, over another path, or after *Look for new devices*
(`button.LookForNewDevicesButton`, refused while a capability test holds the
controls), which forgets them and reloads the entry. That button is how one
fitted later is found. A diagnostics-only entry has no such button, so it always
asks.

Each extra device gets its **own device registry entry**, hung off the
inverter with `via_device`, identified by the *inverter's* serial plus a
suffix: an SBR has no serial anywhere in its registers, and a wallbox's is
shown on its device page but published only as a stand-in.

A wallbox never answers through the inverter's own LAN port, and its own
address speaks Modbus only inside TLS on 516, with no port 502. The config
flow's sweep therefore also looks on 516 and asks what answers there over TLS
at unit 248 (`config_flow_probes.async_probe_wallbox`: a model name, then its own serial). A
wallbox found that way is an **entry of its own** (`CONF_KIND` is
`KIND_WALLBOX`): one coordinator, its readings on the sensor and binary sensor
platforms, no inverter. Its options are only the wallbox capability test's leave
and cap and the diagnosis's testimony. Its device and unique ids are built from the
wallbox's **own** serial. A wallbox on LAN and WLAN announces two addresses, so
an announcement is only remembered: the entry moves to the other address when
its own stops answering (three polls in a row, or a failed setup), and back the
same way (`wallbox_address.py`). One whose address the owner typed (*Add
integration* or *Reconfigure*, `CONF_HOST_TYPED`) never moves.

**This is the preferred way to a wallbox.** An inverter
entry that finds the same wallbox at unit 3 (the same own serial, input
21201-21206) leaves it out, removes the sub-device an earlier setup made
(`entry_subdevices.async_wallbox`) and remembers its serial
(`SungrowRuntimeData.wallbox_elsewhere`); setting up the wallbox entry reloads
such an inverter entry, and removing it hands the wallbox back. Only the
wallbox entry's leave lets a test write (`wallbox_capability_test.consented`),
and never to the wallbox's own registers: an inverter that manages a wallbox
overwrites them. Where an inverter entry left the wallbox to it
(`managing_entry`), the wallbox entry's test writes that inverter entry's EV
charger block instead (`sungrow_modbus.wallbox.managed_test`), holding both
entries' polling off; with no such entry it writes nothing. An inverter entry
on its LAN cable never sees the wallbox on its bus, so **the owner names it**:
the wallbox entry's option `CONF_WALLBOX_MANAGED_BY` holds the managing
inverter entry's serial, and that entry sets `wallbox_elsewhere` at setup as
if it had found the wallbox behind a dongle (`_wallbox_managed_by`); changing
the answer reloads both inverters. Nothing read decides it: the EV charger
block reads its factory state where there is no wallbox at all. What the other
entries read is compared with the owner's answer, and **warns without
refusing**, since a house can have two wallboxes (`wallbox_manager.py`): an
inverter with a port at 33539 and no wallbox linked, or an iHomeManager that
reports a charger, against *No inverter manages this wallbox*; a named inverter
whose port reads Off. That is a repair, a sentence in **Configure** and one
before an extended test. One
read through a dongle is never written: its own registers are the inverter's
to drive. That inverter entry may run the managed test itself, with the
experimental *Wallbox test* among its own allowed tests
(`diagnosis_settings.tests_dongle_wallbox`): it writes the entry's EV charger
block and reads the wallbox, both on the session the entry already has, so a
wallbox with no Modbus at its own address can be tested (#828). No history is carried between the two devices: the
YAML package never had a wallbox. The wallbox entry has a
diagnosis and a capability test of its own: `wallbox_diagnosis.WallboxDiagnosisRunner`
is the inverter's `DiagnosisRunner` with only what assumes an inverter replaced
(the read is `device_diagnosis.wallbox_builder`; `inverter_tests` is False, so
auto repeat waits only for the wallbox's checks), so the wallbox's port,
snapshot, ledger and plausibility are the same code the inverter's runner
uses. An inverter entry has no option for a wallbox's own address: minor
version 3 of the entry removes a `wallbox_host` option, and the sub-device it
made, from an entry that carries one (`entry_migration.py`).

**Every entry can record itself** (`recording.RecordingRunner`, the switch
*Diagnosis: record*): its readings every minute from what the coordinators
last polled, and its raw bands now and then under the polling pause, kept as
changes in `.storage/sungrow_modbus/recording.<entry_id>.jsonl` until the
owner clears them. It writes nothing, so it resumes after a restart, and the
diagnosis document carries it as `recording`; the library's
`sungrow_modbus.recording` does the encoding. A Logger, which has no
coordinator, records the readings decoded from its dump.

**Interactive diagnosis** (`interactive_diagnosis.InteractiveDiagnosisRunner`, the library's
`sungrow_modbus.interactive_diagnosis` and a `interactive_diagnosis.py` beside each device's map)
answer what only a known change can: the owner changes one setting in the app
and types the value it shows, while the entry reads the step's watched fields
every few seconds over its own connection, for up to ten minutes. A watched
field is named by its map's component and field, never by address; a step
reads once per register space it watches, and a refused read leaves out only
its own fields, which the run names (`refused_fields`). Read only,
so no leave, snapshot or restore; refused while a diagnosis runs or a test
holds the writes, and it never pauses polling. Every run is kept per firmware
in `.storage/sungrow_modbus.interactive_diagnosis.<entry_id>` and carried in the
document as `interactive_diagnosis`: the typed value, the readings before and after,
each change, and the step's verdict. The dashboard's steps card follows it
over a websocket subscription (`sungrow_modbus/interactive_diagnosis/subscribe`). The
SG, the iHomeManager and the microinverter have steps so far.

Where no wallbox answered on 516 and no inverter on 502 or 503, the sweep asks
there for an **inverter inside TLS**: a WiNet-S may come with 502 switched off
and serve the inverter on 516 alone, which is Sungrow's default. The entry
records `CONF_TLS`, and its link is built from it (`links.link_params`); for an
inverter TLS follows the port, so a move or *Reconfigure* to 516 or back
carries it. The form's address alone tries 516 the same way, after the
wallbox. The standalone diagnosis reads an inverter there where 502 found none,
and with `--port 516`; in its scripts the port alone decides the link
(`probe_link.link_params`), so the capability test's restore command carries it.

The sweep also asks **unit 247** on every open port 502-505, and over TLS on
516 where no wallbox answered there: an iHomeManager (type code 0x072A) or a
Sungrow Logger (`logger.MODELS`) is offered as an entry of kind `ihomemanager`
or `logger`: the diagnosis's own entities, and the
library's document for it. An iHomeManager's entry also polls the device
(`sungrow_modbus.ihomemanager.SungrowIHomeManager`, one coordinator per tier,
`custom_components/sungrow_modbus/own_device.py`) and shows its readings,
read only (`ihomemanager_descriptions.py` says which, and which not); its
port takes one connection, held while the entry is loaded. A Logger's is
only its diagnosis.

A **microinverter** (S450S, S800S, S1000S, S1600S) answers no type code that
anyone has reported, so where unit 1 refuses 4990 or names no serial there,
the search asks it once more by its own identity: a model text at input 2516
that is one of `micro_inverter.MODELS`, and its serial at 5378, which names
the entry (`discovery.async_identify_micro_on`, `config_flow_probes.async_probe`).
The exact model text keeps a hybrid or an SG from ever being taken for one. Its
entry, of kind `micro_inverter`, polls it by an owner's map
(`micro_inverter.SungrowMicroInverter`, through the same `own_device.py`) and
shows its readings, read only (`micro_inverter_descriptions.py`); the model
decides how many PV inputs there are. Its diagnosis reads it raw
(`dump.MICRO_INVERTER_BANDS`), its serial masked and any other text guarded
as an iHomeManager's is. The unit is offline at night: its readings are
unavailable then, and an entry set up at night waits. An iHomeManager also has a capability test, as an SG does:
a table of writes in the library (`ihomemanager.capability_test`,
`string_inverter.capability_test`) on one shared engine
(`capability_test.documented`), driven from `documented_capability_test.py`. Neither an
iHomeManager nor a Logger documents a serial, so their entry's unique id is
kind, host and port; a microinverter's is its serial. `DeviceDiagnosisRunner` is the runner
these three kinds of entry share; the inverter's `DiagnosisRunner` is not used
for them. Sub-devices are probed
again whenever the entry's endpoint changes, so a move from a dongle to a
cable keeps the pack and loses a dongle-carried wallbox; the move step says
so before it happens, and names the wallbox's own entry as the way to keep
it.

The pack is polled on the inverter's *medium* interval. The wallbox fires on
the *fast* one and reads only its live block, refreshing identity, ratings and
settings every 30th firing (`SLOW_EVERY`).

An **EnergyBridge** answers behind a WiNet-S as the meter block from 4096, at
whichever unit the sweep finds its device code (input 4127) on and no wallbox
answered, and is polled like the wallbox (`SungrowTieredCoordinator`):
switch, voltage, frequency, power and current every firing; identity,
counters and reactive power (diagnostic sensors) every 30th. It is dead while the house islands, so its entities go unavailable, and
after a firing it does not answer it is asked once in six
(`QUIET_FIRINGS`), not every ten seconds on the link the inverter shares. Its
second channel's entities are made only where that channel had counted
something at setup. Found at setup only: a bridge dead when the entry loads
is found at the next reload.

## What one config entry is

**One inverter, reached through one endpoint** — a host and a port — plus
the devices discovered on it. That is exactly the set of devices sharing one
serialized connection, which is the only grouping that makes the contention
manageable, and it is why the config flow probes and identifies devices by
what answers rather than by unit id.

The exception is a **Site**, which has no endpoint: the inverters behind one
grid meter added up from their own entries ([below](#decisions)). A wallbox at
its own address, what answers at unit 247 and a microinverter are entries of
their own kind (`CONF_KIND`, above), one device each.

The unique id is the inverter's serial; the endpoint is the owner's choice.
Reconfigure, or Add integration finding the same serial at another address,
moves the entry there (`async_step_move`) with every entity id and its history
intact, and refuses an endpoint that answers with a different serial. Setup
refuses one too, for an inverter's and a wallbox's entry
(`entry_setup.refuse_another_device`): a house whose DHCP swaps two inverters' addresses
would otherwise have each entry create the other's unique ids. It is
`ConfigEntryNotReady`, naming both devices by stand-in, so nothing is created
and the entry loads once its own device answers there again or the entry has
moved to its new address.

An entry is one of two modes (`CONF_MODE`), and **setup makes only the first
one**. **Devices** is the integration: entities, migration, controls, and the
diagnosis and capability test beside them on the same device page.
**Diagnostics only** connects, identifies and polls, but creates only the
diagnosis's own entities and never asks the entity-id question.

The config flow does not ask which: a devices entry carries the diagnosis
too, so the lighter entry would do nothing the ordinary one cannot, while
costing a contributor their entities and everybody a dialog.
`MODE_DIAGNOSTICS` exists for entries that carry it; they load as described,
and `add_devices` on their options page promotes them, which is where the
entity-id question is put.

## At build time

The inverter's register map and its sensor descriptions are source, edited by
hand and reviewed rather than tested against the YAML package. A mistyped
address or a scale off by ten gives a plausible-looking wrong number, which is
the failure this project can least afford, so a change to either is read
against Sungrow's document or a measurement before it is committed.

```mermaid
flowchart LR
    subgraph tables["scripts/generate/tables: judgement, one fact per table"]
        direction TB
        legacy["legacy_entities.py<br/>record of the YAML package:<br/>entity_id, unique_id, unit, state class"]
        writes["writes.py<br/>what is writable,<br/>and what is held back"]
        naming["naming.py<br/>the naming convention"]
    end

    subgraph source["source, edited by hand"]
        direction TB
        regs["src/sungrow_modbus/hybrid_inverter/registers.py"]
        layout["src/sungrow_modbus/hybrid_inverter/layout.py<br/>where hardware<br/>contradicts the YAML"]
        sensors["sensor_descriptions.py"]
    end

    subgraph generated["generated, committed, --check in CI"]
        direction TB
        descs["derived, number, switch,<br/>select, time and button descriptions"]
        strings["strings.json<br/>translations/en.json, de.json"]
    end

    layout --> regs
    legacy --> descs
    writes --> descs
    naming --> strings
    descs --> strings
    sensors --> strings
```

An arrow into the generated files is `scripts/generate/descriptions.py`, whose
`--check` runs in CI **and** in pytest, so a generated file cannot drift from
what it was derived from. `layout.py` feeds `registers.py` by import: a count
or an isolation measured on hardware is read from there, not retyped. Nothing
checks the hand-written files against the YAML package: `legacy_entities.py`
keeps the legacy ids, units and state classes existing users have, and
`tests/test_legacy_entities.py` holds its invariants, but a field of
`registers.py` or `sensor_descriptions.py` is right because it was reviewed.

The tables are where judgement lives, and each records why rather than just
what: `writes.py` says why a register is exposed or held back, `naming.py`
states the convention a test then enforces, and `layout.py` carries
measurements from real hardware where the YAML turned out to be wrong about a
register's length or a block's readability.

**The battery and wallbox maps have no legacy record.** The SBR's
registers are in an opt-in file a user copy-pastes, and the wallbox's are in
no Sungrow document at all, so `battery/registers.py`, `wallbox/registers.py`
and their description modules are checked like this:

| Hand-written | Checked against |
| --- | --- |
| `battery/registers.py` | the decoded pack readings of the committed diagnoses, replayed into `doc/firmware_support.md` |
| `wallbox/registers.py` | the raw words and the readings in a committed diagnosis: the document decoder must reproduce the readings, and the components must read the same values from the same words |
| `battery_descriptions.py`, `wallbox_descriptions.py` | every `field` resolves to a real field or property; no key collides across devices |

Where nothing generates a file, a test, a measurement or a review says whether
it is right.

## Why the library has no Home Assistant imports

It is a plain Python package on `modbus-connection`, so the register map, the
capability probing, the derived arithmetic and the smoothing all test without
Home Assistant and without an inverter. Core's `sofar` integration is the reference
implementation for this shape.

Inside it, **one subpackage per kind of device** -- `hybrid_inverter/`,
`string_inverter/`, `battery/`, `wallbox/`, `energybridge/`, `ihomemanager/`, `logger/`, `micro_inverter/` -- each holding that device's map (`registers`), the object that
reads it (`device`) and whatever only that device needs: how it is found on a
unit, its capabilities, its derived values. What spans devices sits at the
top: `device` (the seam every device offers, and `MappedDevice`, the base
most are built on), `identity` (the block both inverters answer, and which
map a type code calls for), `addresses`, `model` (the result types of an
update), `discovery` and `network_names` (finding a device, and what it calls
itself on the network), `dump`, the diagnosis (`diagnosis_document`
with its `document_*` parts, `diagnosis`, `features`), the two tests (`block_test`, `capability_test`) with
`raw_client`, the terminal's own connection, and `cards`, the dashboard's
card bundles, shipped in the wheel. A change that concerns one
device belongs in its subpackage; a second device that needs it is the cue to
move it up.

It also means the library is useful on its own: `device-diagnosis/scripts/python/probe.py`
drives it directly to diagnose an installation, with no Home Assistant
anywhere in the process.

The diagnosis is cut the same way. The library holds everything a capability
document is made of -- the probes, the decoded-readings algorithm, each
section's shape and the privacy rules that apply to it (`diagnosis_document.py`
over `document_probes.py`, `document_sections.py`, `document_privacy.py`,
`document_transport.py` and `document_label.py`; `diagnosis.py`), and the feature report every document ends with
(`features.py`, computed from the document itself) -- and prints, prompts and writes nothing. It also holds the **order** a diagnosis
reads in, `diagnosis.async_capability_diagnosis`: each producer hands it a source
that knows how to collect each step -- raw from a terminal, from what the
coordinators already polled in Home Assistant -- and the library takes the
steps in one order and catches a step the link loses, so a dropped dump
costs the dump and not the document. The terminal scripts
add questions, a progress bar, a transcript and the file;
`custom_components/sungrow_modbus/diagnosis_document.py` adds what only Home
Assistant knows: the owner's answers from the entry's options, what its own
coordinators were doing, the progress entity, and the guard on part B. A
change to what a document *says* therefore belongs in `src/`, where both
producers pick it up.

Where time enters a polled value, in `hybrid_inverter/smoothing.py`, in
`daily_cycle.py` beside it (when the inverter's day began), in `grid_day.py` (the day's import and export where 13036 and 13045 fall behind) and in `energy_integral.py` (each tracker's energy, integrated from its power), it takes the
clock as an argument rather than reading one — which is what lets a
sixty-second delay be tested without waiting sixty seconds.

## Goals

| Goal | Concretely |
| --- | --- |
| **Backwards compatibility** | An existing user keeps their `entity_id`s, so history, dashboards, automations and InfluxDB carry on. Offered to anyone with a YAML installation, who chooses it: starting fresh is preselected |
| **Migration forward** | Modern device-scoped ids carry recorder history *and* long-term statistics, with no reset or spike on the Energy dashboard |
| **Migration backwards** | Reversible both ways; an occupied target id is archived, never deleted |
| **Honest backups** | The guide says what a backup covers: SQLite yes; MariaDB, PostgreSQL and InfluxDB no |
| **Dashboards** | The Energy dashboard from known entities; a generated Lovelace dashboard on request |
| **Third-party inverters** | A foreign inverter behind the same meter is added back into the load figure |
| **Auto detection** | The user supplies a host, not a topology. Unknown devices are reported, not dropped |
| **Every Sungrow Modbus device** | Inverter, wallbox, SBR and SBH, iHomeManager, Logger, sharing one serialized connection instead of an external Modbus proxy |
| **All models, one map** | Model and wiring differences are capabilities, not forks |

Not a goal: rewriting anything outside Home Assistant. InfluxDB and Grafana
get advice and a script (`scripts/helpers/influx_migration.py`), and the
owner is told: an id the integration changes -- by the options page's switch,
or by a fresh setup beside recorded YAML history -- is recorded and raised as
a repair, with the old and new ids in the diagnostics download
(`id_changes.py`). History the package itself left under an id without its
number, before the living series or in a gap of it, is listed there too, and
offered for joining inside Home Assistant's own statistics
(`split_history.py`). A rename in a release changes no existing id, so it goes
into the release note instead.

Not a goal either: features built on top of the registers. The integration
exposes what the inverter offers over Modbus -- its readings and its controls,
each as the device defines it -- and leaves sequences of writes, timers and
schedules to the owner's automations. A one-off charge for a while is such a
sequence (External EMS, a charge command, the heartbeat 13080), so it is not
an action of the integration. The integration ships such sequences as
blueprints (`blueprints/`), which are templates: what runs is a script or an
automation the owner made from one, can edit and can delete.

## Rules that do not move

- **The integration never writes a register during setup or reload**, only on
  an explicit user action. A leftover capability-test snapshot becomes a repair,
  not an automatic restore.
- **Devices are identified by what answers**, never by an open port or a unit
  id.
- **Nothing is removed from an existing install silently.** Capabilities grow
  an entry by reloading; they never remove an entity.
- **Never catch `Exception` without a traceback.** `_LOGGER.exception` says
  where it came from; a bare message costs the one piece of evidence a bug
  report carries. The short form is for what a user reads in a dialog, which
  is never the only place the failure is recorded.

## Decisions

- **A busy dongle's "ask me later" does not take an entity away.** A
  component that has answered before keeps its entities on their last value
  through `UNSETTLED_POLLS` polls in a row of 0x04 or 0x06
  (`model.SETTLES_NOTHING`), which a WiNet-S shared with other clients sends
  to reads it answers a moment later; any other failure, or one before the
  component ever answered, takes them away at once (`coordinator.TransitionLog`,
  for every coordinator).
- **A lone session reset does not take an entity away either.** On the hybrid
  inverter, a block that answered before and got no answer is asked once more
  as soon as the inverter answers again, and if it still gets none it is
  ridden out like a busy answer (`coordinator.RIDDEN_OUT`). A pack does the
  same over the inverter's link (`SungrowBatteryCoordinator._async_ask_again`):
  it asks the inverter, and is unavailable with it when that does not answer.
  Only those two: their poll raises when the link stays dead, so a timeout in
  the report is a lone block's; a wallbox's or an EnergyBridge's may be the
  whole device gone.
  A block that never answered is asked once, because behind a proxy each
  unanswered read costs the other clients their link (#813). What must not count a kept value twice -- a moving
  average, a power integral, a delayed binary sensor -- asks whether this poll
  read it (`read_this_poll`), not whether the entity is available.
- **The energy counters are read together, every 60 s** (`InverterEnergyInput`,
  on the medium tier). Grid import and export are the ones an owner wants
  fresh, but consumption is computed from all of 13002-13046: read at
  different ages they would make it fall and rise, and Home Assistant would
  book that. They are one pooled read, so it costs one request a minute.
- **No derived monthly or yearly counters, and no costs** (#837). The
  integration gives each counter the inverter keeps, daily and total, with
  its state class; Home Assistant splits any of them by month or year
  (the utility_meter helper) and prices import and export per tariff (the
  Energy dashboard), so a derived sensor would repeat both and could
  disagree with them.
- **A daily grid register that falls behind is replaced only once seen to.**
  No reading tells a stuck 13036 or 13045 from a day without grid energy, and
  no firmware table can: the cause may be the dongle. `grid_day.GridDay`
  waits for the total to rise 1 kWh while the register, at 0 or anywhere
  else, rises by less than half of that. A register that moves again has not
  made up what it missed, so it is believed again only after a day in which it
  kept up. One that rises while its total stands gets no credit for it, but is
  not replaced for that alone: the total could be the one that does not count.
  The day turns with the inverter's own
  clock, as its other daily counters do.
- **A PV power of 0 W is replaced by the tracker sum while a tracker carries
  current.** SH-RT firmware P023 reads 0 W at 5017 below about 100 W of PV and
  on some polls up to about 200 W. `Derived.pv_power` takes the trackers'
  voltage times current for that 0, while the inverter runs, and the register
  everywhere else: the currents come in 0.1 A steps, too coarse to replace a
  register that answers. Decided by what is read, not by firmware.
- **The inverter's self consumption is unknown while nothing is measured.** In
  standby the inverter reports PV, battery and AC output as about 0 and counts
  its own draw in the house load, so the balance has no answer, and a 0 W reads
  as one. A poll that reads and finds no value lets the 15-minute average run
  out, where a missed poll keeps it. The energy counter leaves standby out.
- **What shows or computes reads `shown`, what judges reads `field`.**
  `SungrowInverter.shown` hands out both stand-ins above (`STOOD_IN_FOR`): to
  the sensors, the Site, the flow card, inverter self consumption and the
  capability test's guards and samples. The diagnosis and the plausibility
  checks read the register as it answered.
- **The domain is `sungrow_modbus`** (`sungrow` is taken by another
  integration). The library is published to PyPI as `sungrow-modbus`, over
  OIDC trusted publishing with no stored token.
- **Entity ids are a choice at setup**: legacy ids for existing users, modern
  device-scoped ones for new users. Modern ids take the prefix from the device
  name: the model from the device type register or, where the search found
  more than one inverter, a name the owner gives in setup (offered: the model
  plus the role, where a direct connection could read it).
  **The options page switches an entry either way** (`migration.async_plan_id_switch`):
  towards modern ids each series moves by rename; towards legacy ids an id
  that still holds the YAML package's history continues it, and the modern
  series stays under its own id. Rows already on a target id are renamed to
  `<id>_archive` first. An id the owner chose is left alone. A YAML orphan's
  restored `unavailable` state does not count as the package running; a live
  entity on the id refuses the move.
- **Two live entries for one inverter are not offered**: both would poll a
  machine that grants very few sessions. Moving the entry keeps its ids; the
  diagnosis's transport testimony is cleared, and sub-devices are found again.
- **The config flow says each inverter's role and how it is known.** A
  device address other than 1 is a measured slave; its partner at address 1
  is the inferred master; through dongles only battery ownership survives,
  so a role built on it is "probably" and says so, and an inverter whose 33500
  reads 0x55 (in no cluster) gets none: a retrofitted one has no battery either.
- **A Site is one grid meter and every generator behind it**, never a free set
  of inverters: the load and the consumption are worked out from one meter.
  The inverter the meter is wired to comes first (the record's `master`, with
  slaves or without); beside it are its slaves, hybrids on their own behind the
  same meter (`independent`: retrofitted, without the cluster cable), which are
  read and summed exactly as slaves are, and inverters of another make.
- **On one Site is not in one cluster.** `cluster.cluster_members` is the
  master and its slaves, and only they hold each other's capability tests off;
  `cluster.members` is everyone the Site reads.
- **Who belongs together is the owner's answer** (`cluster.py`), asked in setup
  and in the options, because no register names the cluster or the meter and a
  dongle hides the slave's address. Only a measured address preselects
  anything. One record, by serial, so an inverter named and not set up yet is
  a member that is not answering, and the next one set up finds the answer
  and is not asked. One Site per answer, and a second one leaves the first
  alone.
- **A Site is a config entry of its own**, beside its inverters' (`KIND_SITE`):
  no inverter owns the house. It holds the record, its *Configure* is the one
  place that changes it, and deleting it ends it. An internal flow makes it out
  of the answer (`cluster.async_store`); the answer "none of them" is
  remembered on the inverters instead (`CONF_CLUSTER_ASKED`). An inverter's
  options page keeps the answer only where it writes its options
  (`options_flow_ids._async_save`): the page can be refused and its follow-up
  pages closed, and a Site made on the way would stand beside options never
  saved. Its device and
  unique ids carry its entry id, not the master's serial, so naming another
  master keeps the sensors. A removed inverter leaves it standing, with a
  repair that names who is missing, and is counted again once it returns; the
  last one takes it along.
- **One hybrid gets a Site only on request** (`CONF_MAKE_SITE`, a tick beside
  the other inverter's sensors): a house with a Sungrow and another make has
  the two corrected sensors without one, and a second device with a second load
  figure is the owner's choice.
- **The corrected sensors become the Site's, and come back**
  (`cluster.async_take_over_corrected`): the registry rows change their entry
  and unique id and keep their entity id, so history and dashboards go on. The
  inverter is unloaded first, since a live entity holds its id against the new
  one. Not where the Site has slaves: the corrected load left those out, so it
  is not the same figure.
- **The meter's channel 2 is one question on the Site**, with an answer an
  inverter's own page has not: *an inverter picked above*, which adds nothing,
  as that inverter is read itself. Which way round the clamp was fitted then
  does not matter. Elsewhere a clamp fitted the wrong way is neither noticed
  nor corrected: a load reads the same.
- **The Site polls nothing** (`site.py`, `site_descriptions.py`). It follows its
  members' entries as they load and unload and writes on the master's polls,
  so the order entries load in does not matter. Each inverter's own load and
  consumption are wrong for the house, so
  neither is summed: the load is the master's plus the others' AC output, the
  consumption one balance over every counter. No partial sum: a member not
  answering makes the value unavailable. No energy sum carries a state
  class: two inverters reset the daily ones at midnight by their own clocks,
  and the lifetime totals step by a whole counter when an inverter joins,
  leaves or is swapped, which Home Assistant's statistics would book as energy
  (a moved `last_reset` books the whole value, measured). The statistics are
  the members' own counters'. The ids are
  `sensor.site_…` in every language.
- **The Site starts every member's diagnosis** (`site_diagnosis.py`): a mode,
  a Start, a Stop and a step on its device, handing the run to each member's
  own runner, which still writes the documents, one per inverter. Read-only
  starts all at once; an extended test runs one after another, master first,
  because one member's forced charge moves what another measures; auto repeat
  is switched on for each, which already take turns (`write_owner`). Every
  member is checked before the first starts (its questions, and the presser's
  `capability_test` permission for a writing mode), so a refusal never leaves
  the cluster half started.
- **An inverter the Site does not read is named on it**, by its sensors:
  another make's, or an SG, whose own sensors are sensors like any other. One record
  per inverter. Only one behind the same grid meter belongs there, and on an
  inverter's own page: one with a grid meter of its own is not supported, since
  it never reaches the house load, and a switch for it asked every owner about
  a wiring almost none has. The Site
  takes over what a member's options said of it (`cluster.async_adopt_external`)
  and gives it back to the master when it is deleted. It has kWh sensors too,
  unlike an inverter's own page: the Site's consumption is a balance in kWh and
  wrong without them.
- **The fault and alarm words are counted, not split** (`hybrid_inverter.faults`,
  from V1.1.11's Appendix 4). One diagnostic sensor per word reports how
  many named flags are set and names them in an `active` attribute; `Fault
  reported` and `Any alarm` are the problem binary sensors to automate
  on. Reserved bits are never reported.
- **The diagnostics download carries the block read test, never runs it.**
  The diagnosis button's last measurement goes in with its time; running one
  costs minutes through a dongle, and a download is waited on.
- **The `_raw` sensors exist in legacy mode only.** Modern mode exposes the
  decoded value (a binary sensor for an `0xAA`/`0x55` mode, a ratio with its
  unit); `Derived._mode_flag` returns None for anything else.
- **The running state is a key on modern ids** (`running`), translated, and the
  YAML package's text (`Running`) on legacy ids, where recorded history and
  automations hold that text (`sensor.SungrowRunningStateSensor`). Every coded
  value of an SG, a wallbox and an iHomeManager is a key always, since the YAML
  package read none of them (`entity.states_of`).
- **The YAML package's unnumbered ids go to one inverter.** With no serial on
  record that says whose they were, a slave is not offered them, nor is an
  inverter beside one that has taken them, and beside a second inverter the
  question says that they belonged to one (`config_flow_entry.async_step_entity_ids`).
- **A parenthetical says what a value is**: `(smoothed)` for the moving
  average, `(delayed)` for the delayed binary sensors.
- **The naming rule is per device**, and one convention is enforced by test
  (`scripts/generate/tables/naming.py`).
- **Start and stop are actions, not buttons**, with an audience set per entry
  (admins only by default); the capability test has an audience of its own, and
  its permissions -- the restart, the export limit, the PV cut, the charge and
  discharge windows, the import limit and the EMS heartbeat -- are each granted until the owner
  switches them off (`const.capability_test_default`); setting the clock (it moves the
  schedules and daily counters, and a lost session leaves it a minute off, since only its offset can be
  given back), the wallbox's,
  an SG's stop and start and an iHomeManager's forced power are off until switched on. The YAML's danger-mode toggle and automations are not
  ported; the dashboard's lock replaces the toggle (below).
- **The dashboard is a strategy the integration serves**
  (`dashboard.py`, `frontend/`): built in the browser from the entities a
  house has, found by platform, translation key and device rather than by
  entity id, so it fits every house's names; no HACS. Its controls sit behind
  a hold-to-unlock card of its own, in the viewer's browser only. Users adapt
  it through its options or Home Assistant's *Take control*; a copy taken over
  is told of a newer layout by a revision it carries. The diagnosis's results
  come over a websocket command, administrators only (`websocket.py`)
  ([dashboard.md](dashboard.md)); a command's refusal carries a key of
  `strings.json`'s exceptions beside its English message, which the cards'
  `errorText` (`frontend/shared.js`) shows in the reader's language, as it
  does a refused action's. What the build settled:
  - **Families.** An inverter is a device with a `sungrow_modbus` entity and
    no `via_device_id`; its family is every device whose `via_device_id`
    leads to it. A wallbox entry of its own is its own family, but beside a
    single inverter it lends its entities to that inverter's Home, Controls
    and Diagnosis (`guests`).
  - **Several devices have two rows of tabs** (`groupedViews`): the Site, each
    inverter and each wallbox entry on top, and each one's views below. Home
    Assistant has one row only, so the second is a view type of the
    integration's own (`tabs.js`) that shows one of several ordinary views.
    Those are subviews, which Home Assistant leaves out of its row, and it
    draws and edits them itself, so a copy taken over stays editable. The view
    chosen stands behind the `#` of the address. One inverter has one row, as
    nothing is to be told apart.
  - **A cluster is one house.** The registry links no slave to its master, so
    the dashboard asks for the owner's answer (`sungrow_modbus/clusters`,
    open to every user, device ids only). The Site's Home and Energy are built
    from the master's family with the Site's sums and diagnosis in it, which
    win over the master's entities of the same key; its Diagnosis lists each
    inverter, a tap opening that inverter's own. Each inverter's tabs are
    built from its own, without what is the house's (`in` in the layout). A server that does not
    know the command shows each inverter alone. `tests/test_dashboard_strategy.py`
    runs the strategy in Node.js on houses made of entities.
  - **`layout.json` is hand-written source**, and its `_comment` is its
    syntax. A card, section or view that resolves nothing is left out; the
    condition is the entity existing, not its state, so an offline device
    reads *unavailable*. `tests/test_dashboard_layout.py` holds every key to
    `translations/en.json` and every text to English and German.
  - **Names are `{type: entity}`**, nothing typed in, so a copy taken over
    keeps speaking the house's language. The frontend takes entity names
    from the server, so they follow Home Assistant's system language;
    headings and the lock follow the viewer.
  - **The lock is a hold alone**, without a confirm: a held press is already
    deliberate, and `confirm()` is unreliable in the companion apps' web
    views. Its cards share a group, so one hold opens a view, in that browser
    tab only. Values stay readable (`inert` under an overlay). A setting
    outside the lock opens no dialog, since the dialog would change it past
    the lock; Stop is never locked; what writes is for administrators, and a
    plain user gets no Controls view. The layout test holds all of that.
  - **Rebuilt on a registry change only** (`registryDependencies =
    ["entities", "devices"]`), not on every state change.
  - **A change to `layout.json`'s views raises `revision`** and adds to
    `changes`, enforced by a digest in the layout test;
    `sungrow-modbus-update-card` tells a copy taken over. A module older than
    the layout says *reload* instead of failing (`module` against `BUILDS`).
  - **The diagnosis's settings are the entry's options**
    (`diagnosis_settings.py`), saved over the websocket by administrators.
    Saving does not reload (`entry_setup.build_inputs` leaves `RUN_OPTIONS` out), since a
    reload would end a collection, and the server refuses a save during a run.
    The same view carries where each device answers (`addresses()`): the
    owner needs it, and it is admin-only. The results card takes the host
    out, because that card is what gets screenshotted and posted.
  - **The Site's flow is drawn here** (`site.js`), since the fetched cards know
    one PV and one battery: a row for each inverter with what is wired to it,
    and the grid, the house and the car behind the line they share.
  - **An energy manager's grid stands in where it holds the meter**: an
    inverter under External EMS reads its grid and load as unavailable
    (`Derived.grid_unmeasured`), and the flows (`flow.js`, `site.js`) then
    take the iHomeManager's, found by `~` so only where there is exactly
    one (`standIn` in `shared.js`), switching back when the inverter's grid
    reads again. Where it stands in, the house is its *Load power*, not a
    balance of this inverter's PV, which would miss the other inverters it
    drives; the Energy view's suggestions take its counters (`managedGrid`
    in `energy-setup.js`). Decided at draw time from the states, since the strategy is
    rebuilt only on a registry change. The iHomeManager has a tab of its own
    and its diagnosis joins the inverter's, as a wallbox entry's does.
  - **The flow cards are fetched, not vendored**: `fetch_cards.py` puts the
    pinned, digest-checked `power-flow-card-plus` and `energy-flow-card-plus`
    into the wheel, renamed and out of the card picker; a source checkout
    without them falls back to tiles.
  - **What the frontend offers** was read in the frontend Home Assistant
    2026.11 pins (`home-assistant-frontend` 20261028.6): a custom strategy is
    `ll-strategy-dashboard-<name>` with `static async generate(config, hass)`
    (`get-strategy.ts`); the add-dashboard dialog lists
    `window.customStrategies` (`lovelace_custom_strategies.ts`);
    `hass.entities` carries `platform`, `translation_key` and `device_id`;
    *Take control* works on a custom strategy as long as it sets no
    `noEditor` (`hui-root.ts`).
- **A wallbox's own registers are read-only.** No manufacturer document
  covers its map, and an inverter that manages a wallbox overwrites them. A
  managed wallbox is controlled through the inverter's EV charger block
  (`hybrid_inverter/ev_charger.py`), behind `EV_CHARGER_CONTROL`: only on
  firmware where those writes were watched.
- **A device's own capability test unlocks a control on that device.**
  `CONFIRMED_ON_FIRMWARE` grants a control on every device of a firmware,
  from a committed diagnosis; `capability_test.unlock` grants it on the one
  inverter whose kept runs watched it work, under the same two conditions
  (`CONTROL_REQUIRES`, `WITHHELD_FROM`, applied by `capabilities.grant`).
  Narrower than the table: a behavioural check only, the newest run that
  settled it decides, a run that left the house changed (outcome 5) or was
  simulated unlocks nothing (the terminal script is told with `--simulated`; the integration stamps a run whose device
  answers the simulator's placeholder serial or is reached on a loopback address, `sungrow_modbus.simulated`, and the
  SG's, iHomeManager's and wallbox's runs are stamped and kept apart the same way), and the kept runs go with a firmware update, a
  new diagnosis schema or *Clear test results*. A changed set reloads the
  entry once no run is going and auto repeat is off, since a reload ends
  both; the offered document is carried across it (`diagnosis.KEPT_STATES`).
  Such a control carries `confirmed_on_this_inverter` with the run's time,
  and the diagnostics list them, so a report shows where it came from. The
  notice after a run and the Diagnosis tab say what makes its document worth
  sending (`DiagnosisRunner.worth_sending`): what it unlocked, a firmware no
  committed diagnosis reports (`hybrid_inverter/seen_firmware.py`, generated),
  a finding. The notice names an unlocked control once, for the run that
  watched it; the tab names it as long as no release confirms it on that
  firmware.
- **Repeating is a switch beside the diagnosis mode, not a mode.** An owner has
  to see whether another run follows without knowing the modes, and to end the
  repeating without breaking off the run in flight. *Diagnosis: mode,
  continuous* is that choice, on by default because a collection over a day and
  a night is what settles the checks; *Diagnosis: mode, what follows* says how
  it stands, since the switch alone cannot: it stays on after a restart, where
  nothing runs. The leave to write is still Start's, never the switch's by
  itself. An entry that had chosen the single run before the switch existed
  comes up with it off (`diagnosis_entities.DiagnosisModeSelect`). In the code
  the repeating is *auto repeat* (`continuous.py`), and it is bounded: a check
  the runs keep leaving out is no try to the ledger, so one Start begins at most
  `MAX_STARTS` runs for it.
- **An inference decides what is shown; the owner decides what is written.**
  Who drives a wallbox cannot be read from any register, only inferred from
  behaviour (`wallbox/management.py`: an inverter managing a charge rewrites
  21203 every few seconds). That inference is published -- the `management`
  attribute of *Diagnosis: test summary* -- and never acted on: writing the
  wallbox's own registers waits for the owner's answer in the entry's
  options, because a wrong *standalone* writes what an inverter overwrites
  within seconds and a setting that sits still is not proof nobody is driving
  it. The same division fits anything later inferred about a device.
- **What an owner can throw away is split by what it costs them to gather.**
  Clearing the capability test's kept runs and clearing what the readings'
  checks have gathered are two buttons, because a run can be asked for again
  this evening and the readings are fed every minute for days. A wrong
  verdict is not what either is for: a check whose rule changes raises its
  revision (`CHECK_REVISIONS` in `capability_test.plausibility` and
  `capability_test.coverage`), which drops that check's evidence at every
  house on update with nothing for anyone to press.
- **A minor release starts every kept result again; a patch does not.** Test
  runs, the readings' checks and the interactive diagnosis's runs are kept
  under the integration's minor release beside the firmware and the schema
  (`kept_firmware.py`), so a document never mixes what two of them measured,
  while a fix shipped as a patch costs nobody days of readings. So a release
  that changes what the diagnosis asks or judges is a minor one (the release
  skill).
- **A write entity's bound comes from the device wherever the device states
  one**, because for everything but the state of charge the bound is the only
  guard there is: the inverter stores a battery power above its own maximum
  and took 33 A on a 32 A wallbox (wiki: which write bounds the inverter
  enforces). So the battery powers take the lower of the inverter's BDC rating
  and the pack's limit (`battery.ceiling`, shared with the capability test);
  on an SH-RT, whose BDC rating reads only its AC rating, the charge and
  discharge limits take the datasheet's battery power instead, and the forced
  power, which the inverter refuses above the rating, does not.
  The feed-in limit takes its own registers' pair, and the managed wallbox's
  current the wallbox's rated current at input 21263 -- read where that entry polls
  it, or from the wallbox's own entry where one has it. A static bound is
  either a measured refusal or a judgement, and the write table
  (`scripts/generate/tables/writes.py`) says which beside it.
- **The opt-in SBR YAML sensors are not adopted and keep no history**:
  partial adoption looks like a migration and is not one.
- **Entity ids are English in every language; names are translated.** Home
  Assistant would build a German system's ids from German names. Instead
  every modern entity offers its English name, from `en.json`, as
  `suggested_object_id` (`entity.EnglishEntityId`), which HA stores as
  `object_id_base`: it still adds the device prefix and follows the owner's
  id settings, and one id means the same entity in every house, in the docs
  and in support. Legacy ids are English anyway. English and German ship;
  `tests/test_entity_id_language.py` holds every id English on a German
  system.
- **A flow text that repeats another is a reference in `strings.json`,
  resolved in `en.json` and `de.json`.** hassfest asks for
  `[%key:component::sungrow_modbus::...%]` wherever a config or options flow
  repeats a label, description, abort or error word for word; Home Assistant
  resolves such references only when it builds core's translations, not in a
  custom integration's files. So `scripts/generate/descriptions.py` writes
  the text itself into both, the German of the text it names, and
  `tests/test_strings_complete.py` fails on a new copy.
- **A dialog's chosen sentence is translated, never a placeholder in a
  translated text.** The frontend translates a step's description, its
  errors and abort reasons into the user's profile language but inserts a
  placeholder as it is, and a flow cannot learn that language (its context
  carries no user), so a sentence chosen in code follows the system
  language. What a dialog states about this instance is therefore a
  translated error (a warning shown before anything is chosen), an abort
  reason, a step, progress action or issue of its own, and placeholders
  carry values. Where states combine too freely for that -- the pick list
  after a search, the options page's evidence sections -- the block is
  built in code as a whole and is its description alone, so it reads in
  the system language throughout; select rows and lists of settings are
  data, like entity names. ICU `select`/`plural` is no way out: hassfest
  rejects it. `tests/test_flow_texts.py` holds a `texts` placeholder to a
  description of its own. A notification is code-built from end to end, in
  the system language, the diagnosis summary included: the library says
  what it holds as keyed lines (`sungrow_modbus.diagnosis.summary_lines`)
  and renders them in English for the terminal; the integration renders the
  same keys as its `summary_<key>` sentences, whose English the same test
  holds to the library's.
- **13074's write scale is measured per device** (`sungrow_modbus.hybrid_inverter.export_scale`)
  and stored with both firmware strings it was measured on (2582 and 13250); a change in either
  measures again, and while either is unread the export limit refuses a write rather than guess.
- **A cluster member is not offered *Grid import limit***, for the moment (T-090 (Import limit support)):
  fwitten's cluster stored 32998 and limited nothing, and lone inverters obey. Only a read 33500 = 0xAA
  withholds the number (`capabilities.WITHHELD_FROM`); the read-only sensor stays, and 0x55, a refusal or a
  missed read changes nothing. A number already created there is left in the registry for its owner to delete.
- **Nor is it offered *Feed-in limit* (13074)**, until a cluster has been watched holding it on PV export
  (T-199 (Export limit at clusters)): under a forced discharge, masters did not hold it. The number names the
  capability that takes it away (`withheld_by`), and its sensor, otherwise for the YAML package's ids only, names
  the same one in `shown_under`. The capability test still measures the limit there, and *Feed-in limit mode*
  (13087) stays a switch, so a limit that is on can be switched off.
- **One capability test at a time in a cluster.** A slave's 13050 follows the master's, so a second run on the
  cluster is refused before it writes, and auto repeat waits (`write_owner.cluster_busy`). Members are known by
  33500 = 0xAA, and which cluster by the owner's answer: where a Site names the inverter, only its own
  cluster's members hold a run off, so two clusters test at once; where none does, every member on the
  instance counts as one cluster. A restore is never refused. A run from a
  terminal, or from another Home Assistant, is not seen.
- **Blueprints are copied only when an administrator asks** (`modes.py`), by the
  dashboard's *Add these for me*: Home Assistant reads them from its configuration folder
  alone, and an installation or an update writes nothing there of its own accord. An
  update refreshes a copy the owner has not changed, told by a stored digest, and never
  brings back a deleted one. The dashboard creates the scripts through the endpoint of
  Home Assistant's own editor and never overwrites one.
- **A blueprint judges a write by whether the integration accepted it**, not by reading it
  back: through a WiNet-S a setting that was taken can read as it was before for minutes,
  so a readback would write again, or undo, what is already set.
- **Delivery is the Marketplace** (HACS as built into Home Assistant
  2026.11, the minimum; `hacs.json` pins it), whose catalog lists this repository
  ([installing.md](installing.md)); the preview channel that delivered it before the merge into `main` is
  retired ([maintainer_setup.md](maintainer_setup.md)).
- **The brand mark is original**, not Sungrow's.
- **Attribution is asked, never required.** The licence stays MIT, untouched,
  with its notice clause as the only binding condition; the ask to name this
  project is written as a request on the five surfaces that are read at five
  different moments ([attribution.md](attribution.md),
  `tests/test_attribution.py`). Dual-licensing the wiki under CC-BY, where
  credit would be a condition, was weighed and rejected: a second licence to
  explain would cost more friction for other MIT projects than a condition
  nobody is going to litigate is worth. The measures that survive an LLM
  lifting a snippet are the provenance line in each map's docstring and the
  three-line header of `modbus_sungrow.yaml`, which is the fifth surface and
  the most-copied file: the package on `archive/2026-legacy` carries it, and so does the
  notice at `main`'s root that answers links to the old location. An instruction file travels with
  neither.
- **The integration sends nothing home.** A reporter of its own, opt-in, for
  which models, firmware and transports are in use was weighed and rejected:
  it needs a server, a privacy notice and a data controller for as long as the
  integration exists, in a project whose first rules are about not publishing
  its users' data. Which devices are in use comes from the diagnoses owners
  choose to post ([compatibility.md](compatibility.md)); how many installations,
  from Home Assistant's own opt-in analytics, which counts a custom integration
  once it is in the HACS default list.

## Register sources

| Device | Map from | Licence |
| --- | --- | --- |
| Inverter | the YAML package's `modbus_sungrow.yaml` (`archive/2026-legacy`) plus Sungrow's *Communication Protocol of Residential and Small Industrial Hybrid Inverter* **V1.1.16**, checked against **V1.1.17** | MIT, this repo |
| SG string inverters | [ha-modbus-manager](https://github.com/TCzerny/ha-modbus-manager)'s `sungrow_sg_dynamic.yaml` (commit `4a1e662`), built from Sungrow's *Communication Protocol of PV Grid-Connected String Inverters* **V1.1.53**, checked against **V1.1.58** and the Chinese **V1.1.85** (2026-03-27), which add type codes, fault codes, and the meter block and export limit for the RS and RT; their appendices give every type code the YAML lacks; `src/sungrow_modbus/string_inverter/registers.py` | MIT (ha-modbus-manager) |
| S450S-S1600S microinverters | Sungrow documents the port, not the registers; the map is an owner's (`src/sungrow_modbus/micro_inverter/registers.py`). An owner of two S1600S published [a list found by scanning](https://github.com/Elric4773/SunGrow-Steuerung/issues/3#issuecomment-6386052363) and later [an overview](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions/773#discussioncomment-20908980) that marks each register confirmed or assumed, described in `.wiki/wiki/entities/device-s1600s.md`; its model text (2516) and serial (5378) recognise a unit; the readings are those it marks confirmed, and the yields per input (6008-6015), which it marks assumed, each held by five diagnoses of two S1600S | the author's leave for both (#773), crediting PVSonnenfreund |
| SBR battery | the YAML package's `additional_sensors/modbus_sungrow_SBR_battery.yaml`, input 10740-10788 | MIT, this repo |
| SBH battery | nothing yet | — |
| iHomeManager | Sungrow's *Communication Protocol of iHomeManager* V1.0.1/V1.0.2, [ha-modbus-manager](https://github.com/TCzerny/ha-modbus-manager)'s 53-register map, and what evcc's users read off theirs (`.wiki/raw/cross-reference-evcc.md`) | MIT (ha-modbus-manager, evcc's templates) |
| Wallbox | Our own AC22E-01 measurement, [wallbox_registers.md](wallbox_registers.md), against [KevinD987/sungrow-ac011e](https://github.com/KevinD987/sungrow-ac011e) and Louisbertelsmann's map | MIT (KevinD987); Louisbertelsmann's used with permission, for meanings only. [evcc's `charger/sungrow.go`](https://github.com/evcc-io/evcc/blob/master/charger/sungrow.go) is **not** MIT ("All rights reserved", unlike the rest of evcc) and derives from Louisbertelsmann's: a cross-check, never a source |
| EnergyBridge (EB80S) | the WiNet-S2's point table for the bridge, as its owner quoted it with readings in #806 (the meter block from 4096 at forwarding unit 3); `src/sungrow_modbus/energybridge/registers.py`, every field confirmed by one EB80S's diagnosis, which also decoded the currents and reactive power the table leaves unscaled (`document_sections.meter_from_dump` reads its whole window) | facts from Sungrow's table, cited |
| Logger1000/3000/4000 | Sungrow's *Logger Communication Protocol* AW0 **1.0.2.9** (marked public), with 1.0.2.5 beside it; `src/sungrow_modbus/logger/registers.py`, never measured. Where each document was found: `.wiki/wiki/queries/where-are-sungrows-documents.md` | Sungrow's document, kept local and cited, never committed |

The inverter map is audited against V1.1.17, whose registers are V1.1.16's
and V1.1.11's unchanged: every addition since V1.1.2 is
read, gated by a capability where the remarks column limits it, and marked
`layer: "specification"` in `scripts/generate/tables/legacy_entities.py`
because it has no legacy id.
`DEVICE_TYPES` matches Appendix 1 (`tests/test_device_types.py`), and
`family_for` classifies by model name, not code range. **SH50-125CX is named
but not supported** (ten MPP trackers against a map that stops at four).
Compare registers on **space and address together**: input and holding are
separate address spaces.
