---
type: entity
title: Sungrow AC wallbox
tags: [wallbox, ac22e-01, ac011e-01, sub-device, tls]
created: '2026-10-29'
---

# Sungrow AC wallbox

AC011E-01 and AC22E-01. In the integration it is a **device of its own**,
with 35 fields in five components (`src/sungrow_modbus/wallbox/`). Its
entities are **read only**. The capability test writes to it only with the
owner's leave **and only when it is declared standalone**: a wallbox a hybrid
inverter manages is controlled through the inverter, not through its own
registers ([below](#under-an-inverters-energy-management)).

## Under an inverter's energy management

A wallbox on a hybrid inverter's bus (its EV charger settings in iSolarCloud) is driven by the
inverter. Measured at [gerd](installation-gerd.md) on 2026-11-14
([the session](../sources/gerd-wallbox-inverter-control-2026-11-14-summary.md)):

- **The inverter writes the wallbox's output current (holding 21203)** every few seconds; a write
  to it from outside is overwritten within seconds and the car does not follow it. After a start
  it ramps from 6 A by about 1.4 A every 5 s, and **the car follows it**, which settles 21203 at
  0.1 A per count.
- **The control is the inverter's holding block at unit 1**: 33540 charging on (0xAA) / off
  (0x55), 33541 the mode (160 fast, 161 PV surplus, 162 scheduled, 163 user defined), 33545 the user-defined
  current at 0.1 A per count, writable only in user-defined mode, 6 A to (at least) the rating.
  Switching the mode can end a session; charging on starts it again. Over the cable and through
  the WiNet-S alike. The library's map is `src/sungrow_modbus/hybrid_inverter/ev_charger.py`; the
  inverter's entry offers these four words as controls only on firmware where the writes were
  watched (`CONFIRMED_ON_FIRMWARE` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`): P022 at gerd's and P023 at
  [Josch](installation-josch.md)'s ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)); run
  from Home Assistant at gerd's, each took its write
  ([the controls](../sources/gerd-wallbox-ha-controls-2026-11-14-summary.md)). Since the inverter
  takes a current above the rating, that entry offers the user current only up to the wallbox's
  own rated current (input 21263), wherever one is read -- behind the dongle here, or in the
  wallbox's own entry -- and 32 A, the largest Sungrow wallbox's rating, where nothing reports
  one.
- **What the night of 2026-11-16/17 added** ([the night](../sources/gerd-wallbox-night-2026-11-16-summary.md)):
  in user-defined mode 21203 settles at the user current, in 0.1 A, and the car draws about 0.7 A
  less, **but it follows a change 4-5 minutes late** while the car follows within seconds
  ([the afternoon](../sources/gerd-wallbox-2026-11-17-afternoon-summary.md)); in fast mode it is the inverter's *offer* (24-28 A) above the 16 A a phase the car takes, so it is
  not the car's current there. **A change of mode to or from user defined while charging ended the session
  within 6 s** that night, and charging on restarts it; the afternoon after, with the battery off its minimum
  and a little PV, the same changes in both directions did not end it
  ([the afternoon](../sources/gerd-wallbox-2026-11-17-afternoon-summary.md)), so a writer must expect either (about 6 s, full power in about 40 s); a user-defined mode
  entered with charging off turns charging on by itself and starts at 6 A. Writing charging on while on,
  or the mode it already has, changes nothing. The inverter does not end a fast charge at the home battery's
  minimum (a charge ran for hours at 0.2-0.5 %), and a car can suspend a charge for hours with the inverter's
  word on (`suspended by the vehicle`), and finish the charge later by itself
  ([the morning](../sources/gerd-car-morning-2026-11-17-summary.md)); what ends a session without a write is open
  ([why a managed wallbox stops charging](../queries/why-does-a-managed-wallbox-stop-charging.md)).
- **The afternoon of 2026-11-17** ([the afternoon](../sources/gerd-wallbox-2026-11-17-afternoon-summary.md)):
  the four controls from Home Assistant with a car charging each did what they say; the managed test passed
  again from the terminal and its restore (settle, then watch the car) held. With nothing written, the car
  was cut to 6-8 A and ramped back four times right after house load spikes, within one session. The managed
  test cannot run from Home Assistant where the inverter entry is on the LAN cable: the link between the
  wallbox entry and its inverter entry is made only through the dongle probe.
- **The afternoon of 2026-11-20** ([the afternoon](../sources/gerd-wallbox-2026-11-20-summary.md)):
  **162 is *scheduled charging*** (*Terminiertes Laden*): 33542 is its target in 0.1 kWh and 33543/33544
  its departure, a u32 low word first holding the local time as if it were UTC; it charges at the minimum
  or at full power, not at a computed rate, keeps its choice through a mid-session change, and ends the
  session at its target. A car stopped for 15 minutes starts again on charging on over Modbus, no replug.
  **A charging off reads back on for about 10 s** before it reads off, and a stop reaches the car 10-18 s
  before the inverter's word reads off. With one client per path a mode change ended no session.
  The integration holds its own off for 20 s, then reads the word again, and a mode change in that time writes no charging
  on (`held_off` in `custom_components/sungrow_modbus/coordinator.py`); mode, current and window read the block right
  before they write, since the app may have changed it after the last poll (`_async_read_before_write` in `entity.py`).
  **33546-33549 are the user-defined mode's daily window** (start and end, local time as if UTC; midnight to
  midnight is a whole day): its end ends the session and moves the window to the next day, its start did not
  hold back a charge the save switched on ([the evening](../sources/gerd-wallbox-2026-11-20-user-window-summary.md)).
  Through the WiNet-S the block read 360 times in an hour at 10 s with none lost.
  **The window's start switches charging on by itself** as its end switches it off, a daily schedule; and each
  mode's words take a write only in that mode -- the window only in 163 and only as one four-word write
  ([18:20](../sources/gerd-wallbox-2026-11-20-test4-summary.md)). The integration writes it from two time
  entities in that one write, only in 163 and only what the app's dial sets (`ev_charger.window_words`), behind
  `EV_CHARGER_WINDOW_CONTROL`, granted on `SAPPHIRE-H_B001.V000.P022`: at gerd's on 2026-12-13, no car, that
  write read back word for word. **In 163 the inverter moves a window whose end has passed on by itself within
  seconds**; in fast mode it stays as written; the four words are one window, whatever the mode
  ([the evening](../sources/gerd-wallbox-window-2026-12-13-summary.md)).
- **24 November 2026** ([the source](../sources/gerd-wallbox-2026-11-24-summary.md)): the managed test passed from Home Assistant. **Plug&Play
  (21298) decides what a plug-in does**: on, the inverter switches its charging word on by itself and the car charges
  within 10 s, whatever the word was; off, the wallbox stays in *standby* until charging is switched on. Switching it
  on with a car in starts a charge. An unplug switches the word off. User defined to fast ends a session from the app,
  not from Home Assistant, whose select writes charging on after the mode.
- **What couples it is [register 33539](register-33539.md)**, the inverter's *Charger access port* (161 RS485-1,
  162 RS485-2, 85 Off), set in the installer's iSolarCloud or [over Modbus](../sources/gerd-wallbox-detach-2026-12-21-summary.md). At gerd's the wallbox has no RS485 link at all,
  only LAN: on RS485-1 the WiNet-S reaches it (unit 3) and the inverter manages it; on Off or RS485-2 neither
  ([2026-11-29](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)). Uncoupled, a plug-in charges at the
  offline current and the house battery discharges into the car; writes to 21203 over TLS didn't move the car
  ([what a wallbox does without its inverter](../queries/what-does-a-wallbox-do-without-its-inverter.md)).
- Nothing on the wallbox alone tells a managed wallbox from a standalone one (input 21314 read 1
  idle and 3 charging on earlier readings, and 3 idle on 2026-11-29, coupled and uncoupled alike), so the capability test needs the owner to
  say so (`Options.standalone`), and refuses a setting that moves with nothing written. In Home
  Assistant that is a wallbox entry's own option, *No inverter manages this wallbox*, off
  until it is switched on. **Behaviour is what can be inferred**, and it is shown rather than
  acted on: 21203 moving during a charge with nothing written says managed, holding still through
  an hour of one suggests standalone (a managed one holds still too in user-defined mode, so an inverter entry that
  manages it says managed outright), and an idle wallbox says nothing
  (`src/sungrow_modbus/wallbox/management.py`, the `management` attribute of *Diagnosis: test
  summary*). An inverter's 33539 or an iHomeManager's 8552 and 8049, read by another entry, warn the owner whose answer
  they contradict (`custom_components/sungrow_modbus/wallbox_manager.py`). Beside an iHomeManager, the powers settle
  it: its charger power (8594) within 10 % (at least 300 W) of the wallbox's own (21308) for three polls of a charge
  over 1 kW says managed, and under 100 W for three while the wallbox delivers says its charger is another one. Not yet
  seen on hardware: no reading has both during a charge (T-238 (Wallbox under iHomeManager)).
- **On the inverter, 33541 doesn't tell it; 33539 does.** Holding 33541 reads **161**, a named
  mode (*PV surplus*), with the user current at 16.0 A and energy purchase on, at
  [mkaiser](installation-mkaiser.md)'s, [swo14](installation-swo14.md)'s and
  [peter-sm](installation-peter-sm.md)'s -- three houses with no wallbox at all. So that is the
  block's factory state, not a report of a wallbox, and `Capability.EV_CHARGER`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), which grants itself on a named code,
  is granted where there is nothing to charge. The one reading that differs is the house with
  the [AC011E-01](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet-summary.md):
  163 (*user defined*) at 10.0 A. **What does tell**: [33539](register-33539.md) other than 85 (161 at gerd's, 85 on every other
  SH-RT and SH-RS that dumps it), a wallbox answering at unit 3 through the WiNet-S (only while 33539 is 161 at gerd's),
  the app showing EV charger settings under the inverter, and 21203 moving with nothing writing
  it. So the four controls ask for a coupled wallbox as well as the capability
  (`SungrowRuntimeData.has_wallbox`, `custom_components/sungrow_modbus/coordinator.py`): 33539
  reading a port (`Capability.EV_CHARGER_PORT`), or a wallbox answering at unit 3 behind the
  WiNet-S, or one left to its own entry. Without one they are not created, whatever 33541 reads.
  The same signs make the diagnosis say *managed* ahead of the 21203 inference, and 33539 reading
  Off stops the managed test before it writes.

- **The control pilot (input 21312) tells whether a car is plugged in; the status does not.** Read at
  [gerd](installation-gerd.md): 11.9 V after an unplug, with the status back at idle
  ([2026-11-20](../sources/gerd-wallbox-2026-11-20-test4-summary.md)), 8.97 V with the car in and stopped, and 5.94 V charging
  ([2026-11-03](../sources/gerd-wallbox-charging-session-2026-11-03-summary.md)). The binary sensor *Car connected* is made from
  it (`WallboxLive.vehicle_connected`): a pilot outside the three bands is unknown, never "no car". What the pilot
  reads while the wallbox is disabled (status 8) has not been measured.
- **An iHomeManager switches it too**: on PV surplus, to one phase between 1.38 and 4.14 kW and back above, with a
  moment at 0 W ([the iHomeManager manual](../sources/ihomemanager-user-manual-ver14-summary.md)); behind a [Logger](device-logger.md) the AC22E-01 needs EMS
  mode switched on first ([the Logger manual](../sources/logger1000-user-manual-ver129-summary.md)).
- **What stops an AC22E-01**, by its manual ([guides](../sources/wallbox-logger-and-integrator-guides-summary.md)): 276 V (back under 264 V), 184 V (back over 195 V), 63 and
  47 Hz, 35 A; above 40 C it derates. Its modes work directly on an SH-RT only; an SH-T needs an iHomeManager.
- **The phases are the inverter's too**: it switches a managed wallbox to one phase by itself,
  by owners' reports in PV surplus with grid purchase off, and nothing documented chooses them;
  the wallbox's own 21204 did not ([a managed wallbox's phases](../concepts/managed-wallbox-phases.md)).
  Nor does a managed AC22E-01's 21204 hold a word written from outside: a repair's write of 0 went
  through without an error and did not read back, so a standalone run's snapshot leaves 21204 to
  the managing inverter as it does 21203 ([gerd's switch](../sources/gerd-preview-switch-2026-12-26-summary.md),
  `custom_components/sungrow_modbus/wallbox_capability_test.py`).
  On a wallbox nobody else manages, evcc switches them with 21204, by a report from a standalone
  AC22E-01; evcc talks to unit 248 over RS485 or plain Modbus TCP, having no TLS for port 516
  ([evcc, 2026-11-26](../sources/cross-reference-evcc-2026-11-26-summary.md)).

The app's enable (*Ladegerät aktivieren*) is holding 21211 and its Start/Stop holding 21212 (0
starts). The app's system parameters are the wallbox's own holding registers, not the inverter's:
Plug&Play 21298, the offline current 21299 (0.1 A) and the power limit 21313 (0.1 kW, which the
maximum current at input 21263 and the nominal power at 21273 follow); a disabled charger reads
status **8** ([the app's settings](../sources/gerd-wallbox-app-settings-2026-11-14-summary.md)). A disable written
over Modbus on 2026-11-13 ended a charge that the enable written back did not resume, and offers
of 5 A and 0 left the wallbox suspended ([the run](../sources/gerd-wallbox-capability-test-2026-11-13-summary.md)); the capability test no longer writes either.
A car that stops during the capability test's current steps or follow is read as the setting a
decade too low only on a run where no earlier offer was followed, and only into standby (2) or
suspended by the charge point (4); a stop into any other status (unplugged, suspended by the
vehicle, completed) is inconclusive. A car unplugged at 14 A had read as a decade
([gerd, 2026-11-29](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md);
`src/sungrow_modbus/wallbox/capability_test.py`, `tests/test_wallbox_capability_test.py`).

## Two ways in

| Path | Protocol | Unit | In the integration |
| --- | --- | --- | --- |
| at its own LAN address | Modbus TCP inside TLS, port **516** | **248** | **an entry of its own**, offered by the network search; the preferred path |
| through the [WiNet-S](device-winet-s.md) | Modbus TCP, port 502 | **3** (2 or 4 reported elsewhere: [which unit](../queries/which-unit-does-a-winet-s-give-a-wallbox.md)) | found behind the inverter's entry by itself, and only while no entry of its own has the same serial; never written, but that entry may run the managed test at the inverter |

Unit 3 behind a WiNet-S is not always a wallbox: an [EB80S EnergyBridge](device-energybridge.md) answers there as
the standard Sungrow meter block from 4096 (device code 4212), and not at the wallbox serial,
by its owner's own reading (#806, not yet in a diagnosis). From schema 33 the diagnosis asks
unit 3 for the meter's device code too and reads that block raw when it answers
(`document_probes.meter_unit`, `dump.METER_BANDS`).

At its own address it answers mDNS as `_http._tcp` on port 516, which is its Modbus TLS port,
not a web page (it serves none), with a TXT record naming its model, serial and units 3 and
248 ([gerd](../sources/gerd-mdns-2026-11-11-summary.md)).

The network search looks on port 516 and offers a wallbox that answers there
over TLS as **an entry of its own**, identified by its own serial. An inverter
entry that finds the same wallbox at unit 3 leaves it to that entry and
removes its own sub-device, so one wallbox is one device; only the entry of
its own writes to it (`custom_components/sungrow_modbus/entry_kinds.py`,
`wallbox_capability_test.py`). **A wallbox with no Modbus at its own address**
-- an AC011E-01 whose 502, 516 and 443 refused connections, by its owner's
check in discussion #828, not in a diagnosis -- can only be read behind the
dongle. evcc's users report the same of the AC011E-01 generally: its WLAN
serves the app and OCPP, and Modbus is RTU on its RS485 at unit 248, reached
through the WiNet-S or through an RS485 gateway that takes it from the
inverter; whether a newer firmware opens 516 is unknown
([the reports](../sources/ac011e-01-own-address-2026-12-30-summary.md)). A
plain gateway at unit 248 is only the last unit tried behind another entry
(`src/sungrow_modbus/wallbox/discovery.py`), never an entry of its own. So the inverter entry that reads it runs the managed test itself, with
the experimental *Wallbox test* among its own allowed tests: it writes that
entry's EV charger block on its own session and reads the wallbox at the
dongle's unit, never the wallbox's registers (`tests_dongle_wallbox` in
`custom_components/sungrow_modbus/diagnosis_settings.py`,
`tests/test_wallbox_dongle_managed_ha.py`). **It passed at [Josch](installation-josch.md)** on P023, an AC011E-01
with a car charging, all three checks ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)). A wallbox's own entry has a *Diagnosis: start*
whose read-only mode writes the same wallbox document as `wallbox_direct.py`
(`custom_components/sungrow_modbus/device_diagnosis.py`), and a capability
test of its own in the extended modes, with its own leave and cap in the
entry's options (`custom_components/sungrow_modbus/wallbox_diagnosis.py`).
An inverter entry on the LAN cable never sees the wallbox, so the wallbox
entry's options ask which inverter manages it; the named entry then gets the
EV charger controls and runs the managed test's writes (`CONF_WALLBOX_MANAGED_BY`,
`tests/test_wallbox_pairing.py`; on hardware:
[the pairing](../sources/gerd-wallbox-2026-11-20-pairing-summary.md)).
Never reachable through the inverter's own LAN port
(every unit 0-255 swept). It needs no [iHomeManager](device-ihomemanager.md),
and sweeping for one cannot find it. Where an iHomeManager is installed it
drives the wallbox over 516 itself, so a wallbox entry may find the port taken
(reported to evcc, not measured here:
[evcc cross-reference](../sources/cross-reference-evcc-summary.md)). **The entry may disturb the iHomeManager in turn**: at
[WS](installation-ws.md) Eco Charging did not regulate until the owner disabled the wallbox's entry (one report, no log:
[the report](../sources/wallbox-beside-an-ihomemanager-2027-01-01-summary.md)); how many clients the port serves is [open](../queries/how-many-clients-does-a-wallbox-serve.md). So after a lost link the
entry waits for the next poll, then 30 s, a minute and five minutes before it opens a session again, until the link has held for
30 polls (`RECONNECT_FIRINGS` in `custom_components/sungrow_modbus/coordinator.py`, `tests/test_wallbox_reconnect.py`); and where an
iHomeManager entry reports a charger, adding the wallbox says so first and a repair says so while it runs (`wallbox_manager.py`).
Not yet tried in a house with an iHomeManager. At
[Maximo101](installation-maximo101.md), a house with one, a download got one word and then no answer 45 s after a good poll; what
took the link was not seen ([the download](../sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md)).

**Sixty seconds without Modbus traffic and the wallbox drops the
connection** and applies its fallback current, by evcc's account; evcc reads
the status every 30 s for it
([evcc cross-reference](../sources/cross-reference-evcc-summary.md)). The
integration reads the wallbox on the inverter's fast tier
(`custom_components/sungrow_modbus/coordinator.py`), inside that by default;
a fast tier set above 60 s would let the wallbox drop the session.
What the wallbox does to the output current or to the session on that
fallback is unmeasured: the standalone capability test's fallback step
(75 s of silence) marks both as touched before it falls silent, so the
ordinary restore and the watch for the car apply, and it is confirmed only
where the car still charges as before and the setting reads as the house had
it; anything else is "could not tell" and asked again (`_fallback` in
`src/sungrow_modbus/wallbox/capability_test.py`,
`tests/test_wallbox_capability_test.py`).

**Through a WiNet-S, not faster than every 10 s**: polled faster, the dongle
goes into a fault state, by an ioBroker user's account
([shcshc76 cross-reference](../sources/cross-reference-shcshc76-summary.md));
not measured here. The fast tier's default is exactly 10 s
(`DEFAULT_INTERVALS` in `src/sungrow_modbus/hybrid_inverter/registers.py`),
so the defaults sit on that edge and a shorter fast tier would cross it.

**An owner may type the address instead**, in *Add integration* or the entry's *Reconfigure*; the serial is checked
there. **A wallbox on LAN and WLAN may announce both addresses**, as two mDNS records whose `info` ends in `;1;` and `;2;`
([Omar](installation-omar.md)'s, [the reading](../sources/ac22e01-omar-anon-811635-wallbox-tls-2-summary.md)). An announcement is only remembered: the entry
moves to the other address when its own stays silent for three polls or a setup fails, and back the same way, so a wallbox that got
a new address is still followed. One whose address was typed never moves (`CONF_HOST_TYPED`,
`custom_components/sungrow_modbus/wallbox_address.py`, `tests/test_wallbox_two_addresses.py`). A setup that cannot read the serial says what the link did, after one retry, and
asks for nothing else.

## Reading rules

- **Over TLS a read must start on a data point's first register.** 21295 ×24
  answers, 21296 ×10 times out. A pooled block must begin at one.
- **The TLS port refuses connections opened in quick succession**, for about
  ten seconds to two minutes, the checking client's own included
  ([night of 2026-11-16](../sources/gerd-wallbox-night-2026-11-16-summary.md)):
  keep one session open rather than reconnect per read.
- **A dongle forwards any start**, and answers 0 for several registers the
  direct path reads.
- **The serial (input 21201-21206) sits just below the model name.**
  `wallbox.probe_units` reads the name. The integration reads the serial
  once, for the device page's `serial_number`, and identifies the device by
  the inverter's serial plus `-wallbox`. The serial words are masked when
  the document is published, and replaced by `wallbox.serial_anonymized_hashed`;
  see [serial anonymization](../concepts/serial-anonymization.md).

`sungrow_diagnosis.py` sweeps port 516. A wallbox found there is read by
`device-diagnosis/scripts/python/wallbox_direct.py` into a **wallbox
document** of its own, published in `device-diagnosis/results/wallbox/` beside
`results/inverter/`.

The register map, with how strongly each row is held:
[wallbox registers](../sources/wallbox-registers-summary.md).

## Measured

One AC22E-01 at [gerd](installation-gerd.md): through the dongle in the
[WiNet-S diagnosis](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-summary.md),
and at its own address in the
[wallbox document](../sources/ac22e01-gerd-anon-413469-wallbox-tls-summary.md).
Read directly again on 2026-10-29: holding 21250-21259 is a constant
20-digit ASCII number, shaped like an identifier, and is masked like the serial;
input 21267 ticks about once per 5 s whatever a client reads or writes,
the shape of an uptime counter; the start mode read 3, outside the
documented 0-2. Checked against Sungrow's own portal on 2026-10-30: input
21201-21206 is the serial it shows, and 21300 and 21310 count lifetime and
session energy in Wh; see
[the portal cross-check](../sources/gerd-wallbox-isolarcloud-2026-10-30-summary.md).
After a 7854 Wh session that ended at 11:33 on 2026-11-01, input 21310 still held the session's
energy, input 21313 read 0 and the start mode 3
([the dongle reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-2-summary.md)).
During a session on 2026-11-03, read over TLS and through the dongle, input 21313 read **527**
in both, the start mode 3, and **input 21320 held the time of the reading** rather than an end
([TLS](../sources/ac22e01-gerd-anon-413469-wallbox-tls-2-summary.md),
[dongle](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-3-summary.md)). Over the whole session
([the log](../sources/gerd-wallbox-charging-session-2026-11-03-summary.md))
21313 fell to 0 when the charging ended, 94 s after the power did, as the
status went 3, 5 (suspended by the vehicle), 6 (completed). Whether 21308/21310
are signed is still open: the session never left 10.7 kW.
What is fixed and what moves is in
[wallbox registers](../sources/wallbox-registers-summary.md).
RS485 at unit 248 is reported by others and never measured here; see
[the open query](../queries/does-a-wallbox-answer-unit-248-on-rs485.md).

A second AC22E-01, on the same firmware `LE-01.1E1.001.901.25`, read by a contributor from a
standalone wallbox entry in Home Assistant on 2026-11-10, answered the same 279 addresses over
TLS. With a session completed that morning, **21320 held the session's end**, 07:30:00 on the
wallbox's clock, 3574 s after its start, hours before the reading; 21313 read 0, the start mode 3,
and the phase voltages 0 with no charge
([the diagnosis](../sources/ac22e01-anonymous-anon-125221-wallbox-tls-summary.md)).

A third AC22E-01 on `LE-01.1E1.001.901.25`, at [Omar](installation-omar.md), read over TLS on 2026-11-29 with a
day of plausibility: control pilot against status matched in 553 events, 21313 read 0 throughout with status 1. It
is cabled to the LAN but answers only over WLAN, by the owner's account, and nothing couples it to the SH10T beside
it, whose [33539](register-33539.md) reads 0xFFFF ([the diagnosis](../sources/ac22e01-omar-anon-811635-wallbox-tls-summary.md)).
Three weeks later all five checks of the wallbox alone matched, and 21313 stood at 262-264 while the vehicle had suspended the session
([the second reading](../sources/ac22e01-omar-anon-811635-wallbox-tls-2-summary.md)).

**Input 21211-21214 is `AP001021`, the same on [gerd's](../sources/ac22e01-gerd-anon-413469-wallbox-tls-3-summary.md),
Omar's and Maximo101's AC22E-01**, all on one firmware, so it is not the unit's; what it names is unknown. **Holding 21250-21259, twenty ASCII digits,
differs on each** and stays masked: perhaps the *Charger Code* the manual has sent as the OCPP `idTag`, whose length
limit is twenty characters. A guess, not a finding: the wallbox's labels don't show it, the app is not compared ([the reading](../sources/gerd-wallbox-masked-blocks-2026-12-29-summary.md)).

The [capability test's dry run](../sources/gerd-wallbox-dry-run-2026-11-06-summary.md) on
2026-11-06, with no car: the output current setting (holding 21203) read **0**, against 160
and 151 while charging, and input 21322 read 161 beside it, so 21322 is not the setting
echoed. Nothing is written to a wallbox outside a capability test with leave.
With a car charging on 2026-11-14 it read 316 against a draw of 16.0 A, which rules out 0.01 A
per count before any write ([the session](../sources/gerd-wallbox-inverter-control-2026-11-14-summary.md)).
The map that reads 21203 as 0.01 A is AC011E-based, so the disagreement stood until an
**AC011E-01** was read: one at unit 4 behind a WiNet-S, idle, reads 6.0 A at 0.1 A per count --
the minimum a wallbox offers, where 0.01 A would make it 0.6 A
([the diagnosis](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet-summary.md)).

## The first AC011E-01

Read 2026-11-16 at unit **4** behind a WiNet-S, 16 A over three phases, `AC011K-AE-25_V1.7.18`
where 21216 says `AC011E-01` -- the part number an owner buys against the name the register
holds, so identity keeps to the type code (`0x20DA`) and the `AC` prefix. Its 21272 reads
4140 W and its 21273 11040 W, which are 6 A and 16 A over three 230 V phases: the 4.14 kW
minimum the 2023 EV Power Guide names, now read from a wallbox
([the sources](../sources/wallbox-phase-switching-sources-2026-11-14-summary.md)). It also
settles [which unit a WiNet-S gives a wallbox](../queries/which-unit-does-a-winet-s-give-a-wallbox.md):
not always 3.

## The second AC011E-01

At [Josch](installation-josch.md), unit **3** behind a WiNet-S, read 2027-01-01 while it charged at 10561 W
([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)). The nominal voltage, the 16 A, 21272, 21273, the type code and the start mode
(1, charging or idle) are the first one's, so they are the model's. **Its firmware text is longer than an AC22E-01's**: the app
shows `AC011K-AE-25_V1.7.186`, twenty-one characters, where the diagnosis, reading ten registers, has `V1.7.18`; the first one's
may be cut as well. The field is fifteen registers, 21226-21240: over TLS 21241 is the next start that answers
(`doc/wallbox_registers.md`). `version_string` reads all fifteen now (`src/sungrow_modbus/wallbox/registers.py`), not yet seen on
an AC011E-01; T-383 (Cut wallbox version).
21313 read 233 and 250 in the first two minutes of the session and 0 before it.

## Two versions of the AC011E-01

Sungrow's user manual Ver16 ([summary](../sources/ac011e-01-user-manual-ver16-summary.md)) sells it twice. The plain **AC011E-01** is for an SH5.0-10RT: its RS485 goes to the
inverter, and it is set up in iSolarCloud. The **AC011E-01 L1** stands alone: its RS485 takes an optional DTSU666 meter,
and it is set up in iEnergyCharge. So an L1 is expected to be a wallbox no inverter manages. Whether a register tells
the two apart is unknown: the manual names none, and the one AC011E-01 read does not say which it is. The owner's word
still decides (`Options.standalone`), and the nameplate shows the version. The manual names no setting for the phases
of either, as the [other sources](../concepts/managed-wallbox-phases.md) do not.
