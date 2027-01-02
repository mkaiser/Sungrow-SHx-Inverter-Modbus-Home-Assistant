# Devices wanted

**Which measurements are still missing, and what each one would settle.**
What has been measured is [compatibility.md](../doc/compatibility.md).

**How to send one:** [Contributing your device diagnosis](README.md#contributing-your-device-diagnosis).

**A recording of 24 hours or longer** is worth more than one diagnosis for the
devices marked *recording* below: a single reading shows a moment, and a
tracker, a limit or a state that only appears in daylight is missed at night.
In Home Assistant, switch on *Diagnosis: record* on the device's page and
leave it on for at least a full day, longer if the day was dull. Then press
*Diagnosis: start* -- the *Extended test* adds the most, though for the
recording alone *Read-only* will do -- or *Download diagnostics*, and send
the file as you would a diagnosis: the recording travels inside it. It writes
nothing, survives a restart, and blanks the serial number.

## Most wanted

In the order it would help. Each line names what one diagnosis settles;
details are under [Why each one](#why-each-one).

| # | Device or situation | What one diagnosis settles |
| --- | --- | --- |
| 1 | **An SH*K with a battery and the extended test, on integration 1.2.0 or later**; or an MG*RL whose battery talks to the inverter (BMS communication), with a run after dark | Two SH5K-30 and an SH5K-V13 have been read: five blocks stay silent, and before 1.0.13b1 the integration lost the battery with them. On 1.2.0b3 an SH5K-30 has its battery, and by its owner forced charge and discharge work; no extended test has judged them on a K yet. On an MG6RL the forced charge and discharge, the charge ceiling, the EMS heartbeat, the MPP scan and the export limit have been watched, with a battery that reports no limits. See [item 1](#1-an-inverter-of-the-k-or-mg-family) |
| 2 | **An iHomeManager** (unit 247, port 502, 503 or 504): a **recording** of 24 hours or longer, and the extended test in continuous mode, **on a day the house exports over 1 kW** | Six units have been read and agree; three ran the extended test on winter days without export, so whether it obeys its feed-in limitation is still unwatched. One stored the ratio once the limitation was switched on first. Its Modbus TCP must be opened in the app first, see [item 2](#2-an-ihomemanager-recorded-for-a-day) |
| 3 | **An SH10T (or any SH-T on P038 or P041) through its WiNet-S**, with the capability test and feed-in limitation allowed, in daylight with export, and nothing else polling it | Two SH15Ts held their export limit with register 13074 storing the word as handed, on P071 and on P067; on the SH10T's P041 that answer is the probe's alone, with no export to cap. A cap watched holding export there settles it for the SH10T too |
| 4 | **A Sungrow Logger1000, 3000 or 4000**; **recording**, 24 hours or longer | The first reading of the Logger itself: inverters have been read through one, the Logger not. A recording shows its array power through a day, which its capability test will be judged by. Answer *a Logger* to the transport question so the diagnosis also reads the Logger itself |
| 5 | **A third wallbox model** (AC007-00) | Two AC011E-01s and four AC22E-01s have been read; an AC007-00 is unread entirely |
| 6 | **A Sungrow wallbox that no inverter manages** (not set up as an inverter's EV charger in iSolarCloud), with a car charging, set up as an entry of its own with its extended test allowed | Whether its current, start/stop and phases can be set at the wallbox itself. Every wallbox tested so far was an inverter's, which overwrites those settings |
| 7 | **Version 1 between `.95.03` and `.95.12`**, with the capability test and feed-in limitation on | Where the export limit's write scale changes ([#763](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/763)) |
| 8 | **An SH-RS on `SUNSTONE-H` P057, P059 or P068**, with the capability test, in daylight with over 500 W of PV | Whether the PV cut (register 31211) works there: it answers on all three, and has been watched cutting on P065, P066, P067, P070 and P073 only |
| 9 | **Any SG string inverter**, above all one **over its own LAN port or a WiNet-S** (not a WiNet-S2): a **recording** of 24 hours or longer across a sunny day, and the extended test in continuous mode | Its tracker and phase count, which decide its entities: the source's table is unverified for most models, and an SG answers 0 for hardware it lacks. Measured in daylight on the SG15RT, one SG15RT-P2 and an SG5.0RS. The extended test has watched the documented power limitation once, on the SG15RT through a WiNet-S (627 W cut to 295 W); through a WiNet-S2 the SG15RT-P2 refused its registers; on an SG5.0RS the owner's own limiting overtook it |
| 10 | **Any inverter on a three-wire grid (3P3L, no neutral)**: the diagnosis shows the output type it reads from register 5002 | On 3P3L, registers 5019-5021 carry line voltages, and the integration creates no phase voltages or phase powers there. One reading shows what to create instead |
| 11 | **Any hybrid in low-SoC standby**: the battery at its minimum, no PV, usually at night. Run `scripts/diagnosis.sh tests <host> --forced-startup`, or in Home Assistant the `run_capability_test` action with *Forced startup only* | Whether register 13017 (the *Low-SoC standby* switch) wakes this firmware and sends it back to sleep. Watched on P020, P022, P023 and one SH-T firmware (P038) only, so the switch is created there only: an SH-T on other firmware above all, and an SH-RT that has never run it, whose factory 0 the restore puts back as `0x55` |
| 12 | **A Sungrow wallbox switched off (disabled) in the app**, once with a car plugged in and once without | What the control pilot (register 21312) reads then, which is what *Car connected* is made from: it has been read unplugged, connected and charging, but never while the wallbox is disabled |
| 13 | **A hybrid whose grid import limit nobody has watched**: an SH-T on other firmware than P038, P067, P073 and version 1 `01011.01.30`, an SH-RS on other firmware than P066 and P070, or, above all, **any master/slave cluster**; with `--import-limit` (in Home Assistant, the `run_capability_test` action), after dark | Which firmware and models obey the site import limit (register 32998), and whether a cluster is what stops it: it held at every single inverter tried and failed at all three clusters, each with backup mode on. A cluster with backup mode off tells the two apart |
| 14 | **An SH-T (SH10T, SH15T, SH20T, SH25T) on other firmware than P071 and P073 read over RS485**, through a Modbus RTU adapter (the T series has no LAN port of its own), **with the extended test**, on a steady sunny day with the battery above 50 % and more than 2 kW going into the grid | Two have been tested this way: an SH15T on version 1 `01011.01.30` and again on P073, both times with the battery near empty, and an SH25T on P071, also at 60 % with 9.7 kW of export, where the forced charge and discharge followed at once and export fell to the 1250 W cap while PV moved too much to judge it. Still unmeasured without a WiNet-S are an export limit judged on a steady day, and the forced discharge and export limit on any other firmware |
| 15 | **An SG string inverter with an export (feed-in) limit set**: the interactive diagnosis step *Export limit in the app* on the Sungrow dashboard's Diagnosis, or its value as the app or the inverter's web page shows it written in the diagnosis's comment, read by the standalone diagnosis (its register dump) | What unit holding 5011, the export limit's value, has: Sungrow's documents disagree (0.01 kW, or none printed), and the one SG read with a limit set (an SG10RT: 5011 = 866, 5015 = 69.9 %) fits neither reading. See [item 15](#15-an-sg-with-an-export-limit-set) |
| 16 | **Any hybrid with a battery on other firmware than P020, P022, P023, the SH-RT's version 1 `01011.51.04`, `01011.95.01` and `01011.95.03`, the SH-RS's P070, the SH-T's P073 and version 1 `01011.01.30` and `01011.01.31`, and the MG's version 1 `01011.01.21`**, with the capability test's `--ems-heartbeat` (in Home Assistant, an extended test), the battery under 85 % and not charging | Whether the External EMS heartbeat (register 13080) ends a charge there, which is what makes it a setting on that firmware ([#808](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/808)). See [item 16](#16-a-heartbeat-watched-on-other-firmware) |
| 17 | **A hybrid with its own LAN port and a WiNet-S2, both connected** (an SH8.0RS or SH10RS, for example): one diagnosis over each, a few minutes apart, with the register sweep on and no setting changed in between | Whether a WiNet-S2 answers some reads from an old copy of its own, as the WiNet-S does, so that a setting shows a value the inverter does not hold: one WiNet-S2 gave two answers for 33208, with no cable to say which was right. See [item 17](#17-a-winet-s2-beside-the-inverters-own-lan-port) |
| 18 | **An SH-RT exporting more than 2 kW from PV**, above all **in a master/slave cluster**, in daylight, with the capability test and feed-in limitation allowed | Whether the export limit (register 13074) holds back PV. On the SH-RT's current firmware (P020, P022, P023) it was only ever watched against an export made by discharging the battery: single inverters held that, two cluster masters did not. Until a cluster is watched holding PV export, the limit is a reading there, not a control. See [item 18](#18-an-export-limit-watched-on-pv) |
| 19 | **A Sungrow microinverter** (S450S, S800S, S1000S, S1600S) with Modbus TCP switched on in the app's local access, **in daylight** | Two S1600S have been read, and which registers hold the power limit is known. The other three models have not been read at all, and on any of them a run on a bright day says whether the output stays under a limit set in the app. See [item 19](#19-a-microinverter) |
| 20 | **Any hybrid with a battery or PV on other firmware than P023 and the SH-T's P071 and P073, the capability test with feed-in limitation allowed, over a cable or through a dongle**, on integration 1.0.2 or later | Whether register 13088 (the feed-in ratio) stores a written ratio as handed, and whether 13074 follows it. Both hold on P023 and, over RS485, on the SH-T's P071 and P073; through a WiNet-S on P069 the answer may be the dongle's cache. If it does on every firmware, the feed-in limit can be written as a ratio and the ×10 question is gone. The check runs only where the same run measured 13074's write factor. See [item 20](#20-a-feed-in-ratio-written) |
| 21 | **An SH10T on P038, or an SH-RS on `SUNSTONE-H` B000.V002.P067**, with feed-in limitation on: the export limit set once through the integration's number, to more than a tenth of the inverter's maximum, and then the diagnostics download | How these two firmwares write register 13074: multiplied by ten, or as handed. The capability test writes the limit only at a measured factor, so its export checks wait for this there. See [item 21](#21-an-export-limits-write-factor) |
| 22 | **Any hybrid on other firmware than `SAPPHIRE-H_B001.V000.P020`, `P022`, `P023`, `PEARL-H_B000.V000.P071` and version 1 `SAPPHIRE-H_01011.95.03` and `01011.51.04`, on integration 1.0.12 or later**, with *Experimental: set the inverter's clock a minute ahead and back* switched on (the dashboard's Diagnosis tab, *Settings → Allowed tests*; or *Configure*), then an extended test, not around midnight; over the inverter's own LAN port if there is one | Whether the inverter's clock (registers 5000-5005) can be set, as Sungrow documents, three SH10RT, three SH8.0RT and an SH25T did. A clock that runs on from the written time gives that inverter the *Set clock to Home Assistant time* button, and its firmware can then have it everywhere |
| 23 | **A Sungrow wallbox an inverter manages, on inverter firmware other than `SAPPHIRE-H_B001.V000.P022` and `P023`**, with a car charging: in Home Assistant the extended test with *Experimental: test the wallbox's charging at the inverter while a car charges* switched on (the inverter's entry, where it reads the wallbox behind its WiNet-S) or *Experimental: write to the wallbox while a car charges* (a wallbox entry of its own), or `python/sungrow_managed_wallbox_test.py` from a terminal | Whether the inverter's EV charger controls (charging on and off, the mode, the user current) do what they say there: they are offered only on P022 and P023, where a car was watched following them. See [below](#23-a-managed-wallbox-on-other-firmware) |

## Not needed any more

Already read several times over. Please send one of these **only** if it
differs from what is in [`results/inverter/`](results/inverter/) in one of the ways below:

- an **SH10RT-20 or SH10RT-V112 on P023**, on either path (nine
  inverters);
- an **SH8.0RT-V112 on P022** or an **SH6.0RT-V112 on P023**;
- an **SBR096** behind any of those;
- a **WiNet-S certificate hash**: two houses, a WiNet-S and a wallbox all
  serve one certificate, so another hash adds nothing.

It is still worth sending when it brings **a firmware update** since your
last diagnosis (that is how a silent change is noticed), **the first capability
test** for its model and firmware, **both paths** of one machine minutes
apart, or a **battery size** nobody has read.

A **second master/slave cluster** has been read and kept both rules the
config flow rests on -- a slave's own unit id is 2, and it answers 0 where a lone
inverter answers 0xFFFF -- so a third is no longer wanted on its own account.

## Where the coverage is today

<!-- coverage: generated by scripts/generate/generate_devices_wanted.py -->

Generated from [`results/`](results/) by `scripts/generate/generate_devices_wanted.py`; edit that, not this.

77 inverters, each counted once by its stand-in serial however many times it was read: 72 hybrids and 5 SG string inverters. Beside them 6 wallboxes read, 4 at their own address and 2 on an inverter's bus, and 6 iHomeManagers.

| Axis | Covered | Missing |
| --- | --- | --- |
| Hybrid inverter model | **18 of 61**: MG6RL, SH10RS, SH10RT, SH10RT-20, SH10RT-V112, SH10T, SH15T, SH20T, SH25T, SH5.0RT-V112, SH5K-30, SH5K-V13, SH6.0RS, SH6.0RT-20, SH6.0RT-V112, SH8.0RT, SH8.0RT-20, SH8.0RT-V112 | the other models |
| Product family | K, MG, RS, RT, T | CX, RL, TL |
| SG string inverter model | **4 of 196**: SG10RT, SG15RT, SG15RT-P2, SG5.0RS | the other models |
| Phase / output type | single phase, three phase 3P4L | three phase 3P3L |
| Inverter firmware | PEARL-H `B000.V000.P067`, `B000.V000.P069`, `B000.V000.P071`, `B000.V000.P073`, `B001.V001.P038`, `B001.V001.P041`; SAPPHIRE-H `B001.V000.P019`, `B001.V000.P020`, `B001.V000.P022`, `B001.V000.P023`; SUNSTONE-H `B000.V001.P066`, `B000.V001.P068`, `B000.V001.P070`, `B000.V002.P057`, `B000.V002.P059`, `B000.V002.P065`, `B000.V002.P067`, `B000.V002.P073` | any other |
| Version 1 | BARITE-H `01011.01.21`; LCD `SH5K-30_V01_V01_O`, `SH5K-30_V01_V01_U`, `SH5K-V13_V40`; PEARL-H `01011.01.30`, `01011.01.31`, `01011.01.41`, `01011.01.42`, `01011.01.43`, `01011.01.45`, `01011.01.47`, `01011.94.41`, `01011.95.41`; SAPPHIRE-H `01011.51.04`, `01011.51.05`, `01011.51.08`, `01011.71.21`, `01011.95.01`, `01011.95.03`, `01011.95.10`, `01011.95.11`, `01011.95.12`, `01011.95.13`, `01011.95.14`, `01011.95.15`; SUNSTONE-H `01011.02.57`, `01011.02.61`, `01011.02.65`, `01011.02.67`, `01011.02.69`, `01011.02.73`, `01011.03.66`, `01011.03.68`, `01011.03.70` | see item 7 |
| Communication module | `WINET-SV200.001.00` P036, P038, P040, P043, P044, P045; `WINET-SV300.001.03` P021, P024, P030, P031, P032, P033, P035, P036 | any other |
| Sungrow battery | SBH100, SBH150, SBH200, SBH250, SBH300, SBH400, SBR064, SBR096, SBR128, SBR160, SBR192, SBR224, SBR256 | SBH350 |
| Third-party battery (as reported) | 6 inverters | other packs |
| Transport | Logger, RS485, WiNet-S, WiNet-S or Logger, WiNet-S over WiFi, WiNet-S wired, direct LAN; 23 inverters through a Modbus proxy | any route not listed |
| Capability test | 38 of 72 hybrid inverters | every other model and firmware |
| Wallbox | AC011E-01, AC22E-01 | AC007-00 |
| iHomeManager | `SV930.001.00.P014`, `SV930.001.00.P020`, `SV930.001.00.P023` | any other firmware |
| Sungrow Logger | the Logger itself unread; 2 inverters read through one | the Logger's own registers |

<!-- coverage: end -->

## Why each one

What has been measured, and what each answer would change, is in the
[wiki](../.wiki/wiki/index.md); these say only why a diagnosis is wanted.

### 1. An inverter of the K or MG family

Three K machines have been read over their own LAN ports
([the K family](../.wiki/wiki/entities/device-sh-k.md)): two SH5K-30, on
versions U and O, and an SH5K-V13. On all three the same five blocks time out,
and before 1.0.13b1 the integration lost the trackers, the phase and the
battery with one of them, so the extended test skipped every battery check. On
1.2.0b3 an SH5K-30 has its battery back, and its owner forces it to charge and
discharge; an extended test on 1.1.0 or later is what judges those writes on a K.

Two MG6RL of one cluster have been read, each through a WiNet-S2, the master with five extended runs
([the MG family](../.wiki/wiki/entities/device-mg.md)): the global MPP scan,
the export limit, forced charge and discharge, the charge ceiling and the EMS
heartbeat work, with master/slave mode off and a battery that reports no
limits. A schedule that is switched off refuses its hours there. The import
limit needs a night, and a battery with BMS communication is unread. Every
other capability the two families are given in
[compatibility.md](../doc/compatibility.md) is inferred from the family. Fewer
entities than the YAML package gave on the same machine is itself a finding.

### 2. An iHomeManager, recorded for a day

Six units have been read, on `iHomeManager-SV930.001.00.P014`, `P020` and `P023`, and
answered the same registers. Three ran the extended test on winter days:
no house exported 1 kW, so the export cap was never tried, and the feed-in
limitation's ratio (8031) refused a write while the limitation was off. On the
third, with the limitation (8028) switched on first, it took 100 % and read it
back. What is
missing is a day with export: a recording of 24 hours or longer through export
and import, with the extended test in continuous mode. **Open its Modbus TCP first**, in the iSolarCloud app:
*iHomeManager settings → Forwarding channel settings*, port 502, 503 or 504,
SSL off. Sungrow's document says each port takes one connection, so stop other
clients. The diagnosis finds it at unit 247 and writes a document of its own,
and asks each port once on a second connection, which settles whether that
rule holds (open all three ports in the app for the clearest answer). In Home Assistant,
*Add integration* → *Search my network* offers it too; add it and press
*Diagnosis: start*. Then, with *Diagnosis: record* on, set *Diagnosis:
mode* to *Extended test*, leave *Diagnosis: mode, continuous* on and press *Diagnosis: start* again: it
reads back the feed-in and the active power limitation, each switched on at
100 % and put back, and while the house exports it caps export for half a
minute and watches it follow. It writes only where a limitation is off, and
the dashboard's Diagnosis tab (*Settings → Allowed tests*) or *Configure* switches either check off. A third one, off until you switch it on there, forces the
battery to charge and to discharge for a minute each; one unit allowed it with its battery at 10 %, too low to try, so no unit has run it yet. It may also silence
inverter registers 5741-5746 (#647, #651). See
[iHomeManager](../.wiki/wiki/entities/device-ihomemanager.md).

### 3. An SH10T through its WiNet-S, in daylight, with export

Every T but one was read through a WiNet-S or a Logger, and the T seems to have no LAN
port of its own (an SH20T owner says so; Sungrow's SH5T-SH25T manual lists a
WiNet-S2 and a COM2 terminal). Run it with the capability test, feed-in
limitation allowed, while the house exports, with every other poller stopped: through a dongle only
what the inverter does counts. One SH15T held 106.5 W for a word of 125, which says P071 stores
the word as handed, and a second, on P067, held 1225 W under a cap of 1250 W. An SH10T on
P041 took its held 8200 W back, where ten times that would have been refused:
the same answer, but by the probe alone, with no export to cap. See
[SH-T](../.wiki/wiki/entities/device-sh-t.md) and [register 13074](../.wiki/wiki/entities/register-13074.md).

### 4. A Sungrow Logger1000, 3000 or 4000

The Logger itself never measured: two inverters have been read through a Logger1000A, each on a
port of its own, but the Logger refused the integration's identity read. It fronts a whole installation, the shape the
one-entry-per-endpoint design was built for. **Answer "a Logger" to the
transport question** so the diagnosis also reads it at unit 247, and say which
unit ids it lists. A current Logger1000 opens only port 516 with TLS; the
diagnosis tries that too, so no setting needs changing. In Home Assistant,
*Search my network* offers it too; add it and press *Diagnosis: start*.
Then switch on *Diagnosis: record* for 24 hours or longer: the array's power
through a day is what the Logger's capability test will be judged by, and
nothing from a real Logger has been recorded. See
[Logger](../.wiki/wiki/entities/device-logger.md).

### 5. A third wallbox model

Sungrow publishes no register document, so every name in the map comes from
reading. An AC011E-01 settled the output current setting's
scale -- 0.1 A per count, against 0.01 A in another source's AC011E-based map
([wallbox_registers.md](../doc/wallbox_registers.md)) -- and found a wallbox
at unit 4 behind a WiNet-S, where the only one measured before answered at 3.
Two AC011E-01s and four AC22E-01s have been read, which tells one unit's
values from a model's constants. What is left is the AC007-00, which is
unread. The
diagnosis finds one behind a WiNet-S, or at its own address on port 516.

### 6. A Sungrow wallbox that no inverter manages

A managed wallbox is controlled at its inverter, which is tested with a car charging
([wallbox](../.wiki/wiki/entities/device-wallbox.md)). On one nobody else drives, the wallbox's own
registers are the control, and none of them has been watched with a car: the current and its scale,
start and stop, the phase switch, and what it falls back to when nobody reads it. The test runs from the
wallbox's own entry in Home Assistant, interrupts the charge for a few minutes and puts everything
back. If evcc drives yours, stop evcc first. A standalone wallbox has been reported switching between
one and three phases under evcc's own Sungrow charger, and nobody here has watched one: say in the issue
how evcc reaches it (RS485, a gateway onto it, or plain Modbus TCP), and allow the phase steps.

### 7. Version 1 between `.95.03` and `.95.12`

13074 stores a written word 1:1 only on `.95.03` and multiplies it by ten on
every later firmware measured ([register 13074](../.wiki/wiki/entities/register-13074.md),
[#763](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/763)).
A machine in between places the change (one on `.95.11` has been read, but
without the scale): `diagnosis.sh tests <host>
--export-scale` asks with one write that changes nothing. That the factor is ten
watts, and not a share of the rated power, was settled on a 6 kW inverter.

### 8. An SH-RS on P057, P059 or P068

Register 31211, the PV cut, answers on all three, and has been watched cutting
on P065, P066, P067, P070 and P073, so the integration offers the switch on those
([register 31211](../.wiki/wiki/entities/register-31211.md)). A capability test
in daylight, with the PV cut allowed, watches it on one more. P066 was settled
over RS485: 811 W before, 0 W during, 576 W after.

### 9. Any SG string inverter, recorded across a sunny day

The SG map is from another project's source and unmeasured for most models,
and an SG answers 0 for hardware it lacks, so its tracker and phase count
decide its entities ([SG-RS](../.wiki/wiki/entities/device-sg-rs.md), [SG-RT](../.wiki/wiki/entities/device-sg-rt.md)).
One P2 model has been read, an SG15RT-P2 through a WiNet-S2: its inputs answer as
the RT's map has them, and it refused the power limitation's holding registers
(5007, 5008) on 19 runs, so the extended test had nothing to snapshot.
One SG15RT and one SG5.0RS (through a WiNet-S, eight days) have been recorded across sunny days: on each two
trackers produce and the rest read 0. The SG15RT's power limitation obeyed the extended test once; the SG5.0RS's
output followed every limit its owner's automation set, which also overtook the extended test's own. Every other SG was
read at night or at dusk, where a tracker at 0 says nothing about its count. A recording of 24 hours or
longer, across a sunny day, shows each tracker produce and the work state go
from standby to running and back. With the recording on, set *Diagnosis:
mode* to *Extended test*, leave *Diagnosis: mode, continuous* on and press *Diagnosis: start*: whenever
the inverter feeds in over 400 W, it limits it to half of that, watches the
output follow and come back once the limit is put back, until each check has
an answer. Stopping and
starting the inverter is a further check, off until allowed in the dashboard's Diagnosis tab
(*Settings → Allowed tests*) or under *Configure*.

### 10. An inverter on a three-wire grid (3P3L)

Register 5002 says 3P3L when there is no neutral; then 5019-5021 carry line
voltages, and the integration creates no phase voltages or phase powers.
Nothing on 3P3L has been read.

### 11. A hybrid in low-SoC standby

Register 13017 wakes a standby inverter and sends it back to sleep on P020, P022,
P023 and the SH10T's P038, watched ([register 13017](../.wiki/wiki/entities/register-13017.md)); the
switch is created only there. A run in standby, battery at its minimum and no
PV, watches it on one more firmware.

### 12. A wallbox switched off in the app

*Car connected* is made from the control pilot (register 21312), read unplugged, connected and charging
but never while the wallbox is disabled (*Ladegerät aktivieren* off, status 8). Two read-only runs, with a car
plugged in and without, say whether it can be trusted then.

### 13. A hybrid whose grid import limit nobody has watched

Register 32998 held on P020, P022, P023, the SH-RT's version 1 `01011.51.04`, `01011.95.01` and `01011.95.03`, the SH-RS's P066 and P070 and the SH-T's P038, P067, P073 and version 1 `01011.01.30`
([register 32998](../.wiki/wiki/entities/register-32998.md)). It did not at three
clusters, each with backup mode on. The `--import-limit` check
measures it and puts everything back; it writes only with your leave.

### 14. An SH-T read over RS485

An SH25T on P071 and an SH15T on version 1 `01011.01.30`, and again after its update to P073, have been tested over
RS485. Their settings were stored as written. The SH15T, with a nearly empty
battery and no export both times, did as told on the forced charge, the site import limit
and the heartbeat; its forced discharge and export limit could not be tried.
The SH25T, at 60 % with 9.7 kW of export, charged and discharged at the 1250 W
asked, and its export fell from 9.7 kW to 1253 W under a 1250 W cap, but PV
moved by 2.8 kW across the measurement, so the cap is not judged; its import
limit and heartbeat were not tried in daylight. Every other test of an SH-T went through a WiNet-S, whose readbacks
and refusals settle nothing about the inverter. The T series has no LAN port of its own, so a Modbus RTU adapter on
its RS485 is the only direct route. With
the capability test allowed, the battery above 50 % and more than 2 kW going
into the grid, one run measures all three.

### 15. An SG with an export limit set

An SG with a smart meter wired to it can limit what it feeds into the grid
(holding 5010 switch, 5011 value, 5015 ratio; Sungrow's SG protocol V1.1.85,
[SG-RT](../.wiki/wiki/entities/device-sg-rt.md)). V1.1.85 gives 5011 a unit of
0.01 kW, V1.1.58 none, and the one SG10RT read with a limit set answered 866
beside a ratio of 69.9 %, which is neither 8.66 kW nor 866 W of 10 kW. The
setting as the owner sees it, beside the diagnosis's register dump, decides
the unit, and with it whether these become entities. In Home Assistant the
interactive diagnosis step *Export limit in the app* (*Diagnosis → Run → Start*) does it:
you set a limit in the app, type it, and the card watches 5010, 5011 and 5015
follow. Without Home Assistant, the standalone diagnosis reads them; please
write the limit as set, with its unit, into the comment.

### 16. A heartbeat watched on other firmware

Under External EMS the inverter counts register 13080 down and goes back to self-consumption at 0, so a charge an
energy manager started ends even when the energy manager is gone. That was watched on P020, P022, P023, the SH-RT's version 1 `01011.51.04`, `01011.95.01` and `01011.95.03`, the SH-RS's P070, the SH-T's P073 and version 1 `01011.01.30` and `01011.01.31`, and the MG's version 1 `BARITE-H_01011.01.21` only
([register 13080](../.wiki/wiki/entities/register-13080.md)), so the setting is offered there only. The
`--ems-heartbeat` check charges the battery for about 40 seconds and watches the inverter end the charge by itself; it
writes only with your leave and puts everything back.

### 17. A WiNet-S2 beside the inverter's own LAN port

A WiNet-S answers a read from a copy of its own when the read starts on certain
registers, and that copy can be old: at one house it showed an empty charge
window while the inverter held one ([the comparison](../.wiki/wiki/sources/dongle-read-framing-2026-12-19-summary.md)).
A WiNet-S2 shows a sign of it now: at an MG6RL it read 33208 as 0 when the
read started there and as 85 in a block, twice, and so did a second one
([the run](../.wiki/wiki/sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)).
That machine has no cable beside it, and only the cable shows which of the two
the inverter holds. From 1.2.0 a diagnosis through any dongle reads each setting
alone as well and lists where the two answers differ, so a WiNet-S2 alone
already shows whether it has them; the cable beside it says which is right. The register
sweep is part of the diagnosis unless you switch it off. An SH-T has no LAN
port of its own, so this is mainly one for an SH-RS. It reads only; the
capability test is not needed.

### 18. An export limit watched on PV

The capability test measures the export limit twice, as two checks: against PV export where the house has more
than about 1.8 kW of it, and otherwise against an export it makes by discharging the battery. One does not answer
for the other. At the clusters tried, the second failed on P023, and the first has been watched once, on older firmware
([register 13074](../.wiki/wiki/entities/register-13074.md)). In Home Assistant, continuous mode picks the sunny hour
by itself; a single run needs one, with the battery full or not taking the whole surplus.

### 19. A microinverter

Sungrow publishes no register list for its microinverters, and owners have found some values by trying
([S1600S](../.wiki/wiki/entities/device-s1600s.md)). The search recognises one by its model text, its entry shows what
that list names, and its diagnosis reads its ranges raw. It answers only in daylight, and only once Modbus TCP is switched on in
the iSolarCloud app's local access; a unit that joined the others' mesh instead of the WLAN may not answer at all.

Its power limit is what a control would set. On an S1600S the setting is holding 31204 (the switch) and 31206 (the limit
in 0.1 W), read back at input 5506 and 5509 (W), measured at two limits. Open is whether the output obeys, which needs
sun: set a limit in iSolarCloud well under what the unit gives at that moment, and run one diagnosis before and one
after; set it back afterwards. In Home Assistant the interactive diagnosis step *Power limit in the app* (Run → Start →
Interactive diagnosis) records the registers while you do it. On an S450S, S800S or S1000S any diagnosis says whether the
map is the same.

### 20. A feed-in ratio written

Register 13074, the feed-in limit in watts, is multiplied by ten on some firmware and stored as handed on others
([register 13074](../.wiki/wiki/entities/register-13074.md)). Register 13088 holds the same limit as a share of 13074's
maximum, and Sungrow's document says it takes precedence. The capability test's *feed-in ratio write* writes it once, to a
ratio that caps no less than the house's own, reads it and 13074 back, and puts both back. One reading per firmware says
whether a ratio is the write path that needs no factor.

### 21. An export limit's write factor

Register 13074 is multiplied by ten on some firmware and stored as handed on others
([register 13074](../.wiki/wiki/entities/register-13074.md)), and neither the integration nor the capability test guesses
which: they ask the inverter with a write that changes nothing. At a house holding 0 W there is no such write, and with
feed-in limitation off the register may ignore every write, so on the SH10T's P038 and on the SH-RS's B000.V002.P067 the
question is still open. The integration's number asks with the limit it is given: more than a tenth of the maximum is
set where the firmware stores it as handed and refused where it multiplies, and the answer is in the diagnostics
download (`export_scale`).

### 22. Setting the inverter's clock

The forced-charging and discharge schedules and the daily counters run on the
inverter's own clock, and up to 29 of the 52 hybrids read here were more than
two minutes off. Sungrow lists registers 5000-5005 as writable, and one
SH10RT on P020, one SH8.0RT on version 1 `01011.95.03`, an SH8.0RT on P022
and an SH10RT-20 on P023 took a write over their LAN port and ran on from it.
An SH8.0RT-20 on `01011.95.14`, the version 1 of P023, took it through a WiNet-S,
an SH25T on `PEARL-H_B000.V000.P071` through a WiNet-S2, and an SH10RT-V112 on version 1
`01011.51.04` over its LAN port behind a proxy. No other firmware has been tried. The *inverter clock* check sets the clock a minute
ahead, reads it twice, and gives it back the offset it had, about 15 seconds
in all. Through a WiNet-S a confirmed check counts as well; one that sees
nothing move does not, because the dongle may answer from an old copy.

### 23. A managed wallbox on other firmware

A wallbox on a hybrid inverter's bus is controlled at the inverter (holding 33540, 33541 and 33545), and
those writes were watched with a car only on P022 and P023 ([wallbox](../.wiki/wiki/entities/device-wallbox.md)).
The managed test switches to user-defined mode, offers 6, 8 and 10 A, offers 5 A for the inverter to refuse,
stops and starts the charge once, and puts the inverter's settings back, the charge included: a few minutes
of one charging session. It writes only the inverter and reads the wallbox, so it runs through the WiNet-S
alone, also for a wallbox with no Modbus at its own address.

## Also worth sending

- **Both transports of one machine**, minutes apart: every such pair so far
  produced a rule.
- **The same machine after a firmware update**: updates arrive silently.

## Not wanted

- Readings from an installation whose owner has not agreed. A stand-in serial
  is not consent.
- A reading taken while something else polled the inverter.
