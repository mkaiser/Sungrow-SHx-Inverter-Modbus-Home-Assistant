## [2026-10-29] initialized | wiki

Wiki knowledge base initialized, in the format of `@llmwiki/core` 0.1.2
(microsoft/llmwiki at `e09126f`).

## [2026-10-29] ingested | 23 fingerprints

Every committed document in `device-fingerprints/inverter/` and
`device-fingerprints/wallbox/`, one source page each, with entity pages for
models, firmware and installations.

## [2026-10-29] ingested | register and reference documents

`doc/legacy_entity_map.json`, `doc/wallbox_registers.md`,
`doc/cross_reference_modbus_manager.md`, and
`github-issues-user-findings.md`, which moved into `raw/`.

## [2026-10-29] ported | AGENTS.md

The device knowledge in the root `AGENTS.md` (the control test, register
13074, reading registers, the WiNet-S, finding devices, migration, serials)
moved into concept and entity pages. `AGENTS.md` keeps the rules and links
here.


## [2026-10-29] renamed | fingerprint -> survey

What earlier entries call a fingerprint is a survey document: it records a
device's capabilities and configuration, and identifies nothing.
`device-fingerprints/` is now `device-survey/`, and the library and
integration modules are `survey_document`. Source pages, tags and links
follow.

## [2026-10-29] ingested | firetribe's SH6.0RT-V112 on P023, cable and WiNet-S (#784)

Two readings from Home Assistant, each with a control test: on the cable it
refused because the inverter was starting; through a WiNet-S two other clients
poll, the leg-B writes were refused with 0x04 while the forced charge was
obeyed. Opened the query on 0x04 through a busy dongle.

## [2026-10-29] ingested | gerd's wallbox read directly again

Second direct reading of the registers only the TLS path shows, a fortnight
after the wallbox document. Holding 21250-21259, twenty constant ASCII digits,
is now masked like the serial, in the library and in the committed document.

## [2026-10-29] answered | a busy WiNet-S refuses with 0x04

Reproduced firetribe's 0x04 on gerd's WiNet-S with three concurrent readers,
twice; one reader alone got every answer. 0x04 joins 0x06 in
`model.SETTLES_NOTHING`.

## [2026-10-29] measured | gerd's wallbox input 21267 is not a write counter

With no other client on the wallbox: it ticks about once per 10 s through
quiet, rapid reads and a same-value holding write alike. Likely uptime in tens
of seconds. The integration now shows the wallbox's own serial on its device
page and still publishes only its stand-in.

## [2026-10-30] ingested | ra1k_0's SH20T with a control test (#772), and Korsberg's second reading (#785)

ra1k_0: the first control test on an SH-T, through a WiNet-S. The forced
discharge acted; 13074's write scale was not determined, and with feed-in
limitation off the dongle reported a written word as handed, which contradicts
B001's "ignores writes" if the register took it. Korsberg: the second reading,
now signed peter_sm, so the installation page moved to that handle; 13074 times
ten again, and the forced checks ran against the house's own 10 W battery caps.

## [2026-10-30] ingested | gerd's wallbox beside Sungrow's portal

The owner's iSolarCloud page and a direct read five minutes later: input
21201-21206 is the serial the portal shows, and 21300 and 21310 count in Wh.
The serial's first four characters were in three test fixtures as the
supposed model prefix; they are the placeholder serial's now. The car had
finished charging, so 21313 and the sign of 21308/21310 stay open.

## [2026-10-30] built | the survey reads an iHomeManager

`sungrow_modbus.ihomemanager` maps Sungrow's V1.0.2 document, and the survey
reads a found iHomeManager into a document of its own instead of stopping.
The document lists no serial; text in an undocumented gap is masked and
published as a stand-in. Each port takes one connection, on 502, 503 or 504.

## [2026-10-30] changed | an iHomeManager is identified by 0x072A only

A Logger answers a type code at 8000 on unit 247 too (discussion #262), so
any other code is reported as a unit-247 device and not read as an
iHomeManager.

## [2026-10-30] ingested | the PV cut confirmed on P022 at gerd

A control test over gerd's cable cut DC power 2938 W -> 0 W -> 1913 W; P022
joins `CONFIRMED_ON_FIRMWARE`. Two earlier runs that day cut to 0 W as well
and were called inconclusive by the drift gate, so a stop is now judged by its
bracket (`STOP_BRACKET_W`). The same run: 9/9 readbacks, 13074 x10, restart
181 s in daylight.

## [2026-10-30] decided | an SBR on its own unit is a Sungrow battery

`Capability.SUNGROW_BATTERY` is granted when a pack answers on its own unit
and 5639 names an SBR, so its write bounds come from the datasheet. An SBH
waits on one direct-LAN survey. The holding 21250-21259 digits in old commits
of gerd's wallbox document stay in git history.

## [2026-10-30] built | the survey reads a Sungrow Logger raw

Named by its type code at unit 247, its identity decoded and the rest of its
8000 block published raw with text masked. Behind an inverter, unit 247 is
asked only when the owner answers `logger` for the transport.

## [2026-10-30] changed | forced checks respect the house's battery limits

A forced charge or discharge, and the discharge that manufactures an export,
are commanded under `battery_max_charge_power` / `battery_max_discharge_power`
where those are lower, and skipped with the limit named where too low to
measure: peter-sm's 10 W caps made both forced checks report nothing.

## [2026-10-30] moved | survey documents into device-survey/results/

`device-survey/inverter/` and `device-survey/wallbox/` are now
`device-survey/results/inverter/` and `device-survey/results/wallbox/`;
iHomeManager and Logger documents go in `results/ihomemanager/` and
`results/logger/`. The documents themselves are unchanged.

## [2026-10-31] ingested | peter_sm's third reading (#785), every check confirmed

On 0.1.0a19, with the house's battery limits back at 10000 W: outcome 0, 9/9
readbacks, 13074 x10 by refusal a third time, and forced charge, forced
discharge and the export limit all as commanded over the cable. Committed as
`-2`, the survey's number for a taken name. A run 14 minutes earlier on an
older release was not committed; this one covers it.

## [2026-10-31] moved | findings out of devices-wanted.md

`device-survey/devices-wanted.md` now says only what is wanted. Its findings
moved here: the SBH readings (scales, state of charge, over-rating), the SBR
position encoding, and how an iHomeManager's Modbus TCP is opened. The wiki
keeps frozen copies of the register documents in `raw/`; the `doc/` copies
are ordinary docs, and `doc/cross_reference_modbus_manager.md` is retired.

## [2026-10-31] found | the history registers are cable-only

Inputs 6196-6198 (daily PV yields) answer on every cable survey and are
refused through every WiNet-S. The YAML package's dropped monthly and yearly
sensors (6227 on) are in the same V1.1.16 block, unread so far.

## [2026-10-31] ingested | peter_sm's fourth reading (#785), an SBR224 and GalKar's SH15T (#786)

peter_sm on 0.1.0a23, committed as `-3`: the first cable dump of the whole
history block (6101-6826, every address answered, monthly values up to
October), the forced-charging schedule off, register 32998 at 950; control
test outcome 3 with the battery at 8.7 % in the evening, 13074 x10 by refusal
a fourth time, forced charge as commanded. An anonymous SH10RT-V112 on P023
with a seven-module SBR224, read only: the position words hold up to module 7,
and the discharge schedules have the same layout at a second house. GalKar's
SH15T on P071 through a WiNet-S, from a diagnostics download whose `survey`
section is committed: the first SH-T forced charge (as commanded) and restart
(stopped 2 s, running 145 s), writes and the 13074 read refused by a busy
dongle, and 33149-33150 answering in one round against the capability table.

## [2026-10-31] ingested | the first SH-RS: an SH6.0RS on SUNSTONE-H P068 (#786)

Through a WiNet-S, read only, published as anonymous. 31211 answers 0x55 on
P068; the forced-charging block and the discharge schedules answer with the
SH-RT layout; the history block is refused, as through every dongle; twelve
blocks lost connections in some rounds with the owner's pollers stopped. The
battery firmware string carries bytes after its NUL, which the library now
drops (strings end at the first NUL).

## [2026-11-01] found | the yearly history slots start at 2015

In peter-sm's cable dump (#785) each quantity's 2026 yearly slot (6272, 6451,
6630) holds the sum of its monthly values, which places the first slot at
2015, U32 low word first, 0.1 kWh; the slots after 2029 read 0xFFFF. The
monthly registers hold the current calendar year only. Read by the
integration as this month and this year per quantity.

## [2026-11-01] ingested | Jam3s97's SH10RS on SUNSTONE-H P065, with a control test (#786)

Through a WiNet-S on Ethernet, the owner's pollers running. The PV cut did as it was told
(3465 W, 0 W, 3092 W): the first cut on an SH-RS and the first through a dongle, so P065 joins
`CONFIRMED_ON_FIRMWARE` and a dongle is shown to forward the write. 13074's probe was accepted
with feed-in limitation on: P065 stores a written word as handed, the second firmware to do so.
The stop was refused with an exception, the battery was full, and the SBH300 reads 30.41 kWh.
bicnz's second SH6.0RS attachment is byte-identical to the committed one.

## [2026-11-01] ingested | second readings at mkaiser and fwitten's master, with the timed windows

Both over the inverter's own LAN port on this tree's library, around noon, full control test.
fwitten with the owner's Home Assistant polling, every block still answered. The forced-charging
window did as it was told on P023 (3258.5, 3599, 3339.5 W); on P020 it raised charging from 772 W
to 4499 W and was judged "could not tell" when the house fell afterwards. The discharge window
ran nowhere, both batteries charging. 13074 times ten at both; the PV cut confirmed on P023 a
second time; restarts 186 s and 194 s. Both dumps carry the whole history block, and each 2026
yearly slot equals the sum of its months: the layout holds at three cable houses.

## [2026-11-03] ingested | gerd's wallbox through a charging session

One TLS session, 30 s reads, 11:55-15:07 UTC; the car stopped at 14:50:42. 21313 fell to 0 94 s
after the power did, as the status went 3, 5, 6; the control pilot went 5.94 V to 8.97 V. 21310 kept
the session's energy. 21308/21310 signedness stays open (never above 10.76 kW). 21267 counts one in
about 5.4 s, not one in 10.

## [2026-11-03] ingested | gerd's third readings, cable, WiNet-S and wallbox, while a car charged

Around noon, the owner's Home Assistant stopped, a car charging at about 10.7 kW. Cable: exit 0,
9/9, 13074 times ten, every behaviour check did as told including both windows, Running after
181 s with the start sent three times. WiNet-S: the PV cut did as told, the stop and the window
write were refused with an exception, the battery too low for the rest. Wallbox over TLS and at
unit 3: 21313 read 527 during the session, 21320 held the time of the reading. The cable
snapshot showed a forced-charging window the 2026-11-01 dongle run had left; the dongle run of
today left 33210/33211 at 13:26 although 33211's write was refused with 0x04 (read afterwards
over the cable by the maintainer, then put back to the owner's 00:00-00:00, target 0). The
restore now always writes through a dongle.

## [2026-11-01] ingested | gerd's second readings, cable and WiNet-S, with the timed windows

Both around noon with the owner's Home Assistant stopped, full control test. Cable: 9/9, 13074
times ten, the PV cut and export limit did as told, the charge window raised charging to 4399.5 W
and was judged "could not tell" on drift. WiNet-S: the charge window and the PV cut did as told
through the dongle. With fwitten and mkaiser the charge window raised charging on P020, P022 and
P023 at every run. gerd's history breaks "a year is the sum of its months": PV and export each
sit 1610.3 kWh above. The wallbox read after a 7854 Wh session this morning.

## [2026-11-01] ingested | bar12's second readings, cable and WiNet-S, with the timed windows

Early afternoon, nothing else polling, full control test. Cable: 9/9, 13074 times ten, the PV cut
did as told, the history's yearly slots equal their months (four houses of five), but the battery
swung by about 1000 W on its own, so neither the forced discharge nor the charge window was
measured. WiNet-S: every behavioural check did as told through the dongle; the charge window rose
from 1216 W to 4100 W and swung to -1912 W after it closed.

## [2026-11-01] found | a charge window starts in 4 s and stops in 2 s; a start is judged by its bracket

A 2 s trace of the charge window check at mkaiser (P020): a flat 4499 W charge 4 s after the
enable, 0 W 2 s after it went back, no rebound; the house drifted afterwards as PV fell. Every
charge window of the day had risen clearly, and two were called "could not tell" on drift. A
start standing `WINDOW_START_W` above both neighbours is now confirmed ahead of drift, and the
wait after the window is 20 s. Confirmed live at mkaiser with the fix.

## [2026-11-01] ingested | an anonymous SH10RS on SUNSTONE-H P059 (#786)

Through a WiNet-S on Ethernet, read only, the owner's pollers running: six holding blocks came and
went with exceptions, as through a busy dongle. 31211 answers 0x55 on P059, the third SH-RS
firmware to; the schedules have the SH-RT layout. The pack reports 32.0 kWh at 5639 against a
voltage of about six or seven SBR modules, unexplained. The owner first hit #787's import error.

## [2026-11-02] ingested | an anonymous SH10RT-V112 on P020, through a Modbus proxy and direct (#786)

Two read-only runs ten minutes apart with a BYD HVS 10.2: the first through a modbus-proxy
add-on while the YAML package polled through it, the second straight to the inverter. Both
answered 36 of 36 blocks with no reconnect and decoded the same 233 fields, and 6100 answered
through the proxy, so it is transparent to transport detection. 31211 reads 0xFFFF, the fourth
house on P020 to; the history block answers whole over the cable.

## [2026-11-02] ingested | robbensonmio's SH10RT on P020 with an SBR256, and their SBR cell registers (#786, #788)

Read only over the cable, every block answered. The first eight-module SBR, on the oldest BCU
firmware in the corpus; `cell_type_module_n` reads 1 in every slot where other packs read 66 to
76, so it is not one flag. Issue #788's finding that 10765-10780 are each module's highest and
lowest cell, not sixteen cells, matches the library's reading, and every cable SBR reading in
the corpus agrees with it.

## [2026-11-02] ingested | peter_sm's fifth to seventh readings (#786)

The fifth (evening, 0.1.0a24): the control test declined, Standby. The sixth and seventh, 13
minutes apart over the cable: 9/9 readbacks, 13074 times ten by refusal, the forced charge,
forced discharge and export limit as commanded in both. Both lost the connection on the charge
window's write of 33213, at the same word each time; opened as a query, since fwitten's P023
cable run wrote the same window cleanly.

## [2026-11-02] ingested | ra1k_0's SH20T: the PV cut confirmed on P071 (#772)

Through a WiNet-S at 20 kW PV and a full battery: the PV cut did as told (20421 W, 28 W,
20395 W), the first on an SH-T, and P071 joins `CONFIRMED_ON_FIRMWARE`; the query on P022 and
P071 is answered. A restart: 2 s to stop, 147.5 s to run. The outcome 4 is 13074 written at the
fallback of ten and read back as forwarded through the dongle, the same lead as the first run,
not evidence. The owner says the SH20T has no LAN port of its own.

## [2026-11-02] ingested | bleughb's AC-coupled SH10RS on SUNSTONE-H P057, from a diagnostics download (#789)

The owner attached the integration's diagnostics twice; the second carries a control test, and
its `survey` section is committed under the library's own name for it. No register dump and no
block read test, which a diagnostics download does not take. 13074 stores a written word as
handed, by the probe's acceptance, as on P065; 31211 reads 0x55. The forced checks moved the
battery but the house, with two SG5.0RS beside it, moved more. A restart: 4 s, 291 s.

## [2026-11-04] updated | SBR per-module entities (#788)

[SBR battery](entities/device-sbr-battery.md): each fitted module's highest and lowest cell
are now diagnostic entities, disabled by default, gated on a non-zero cell type. No new
reading; the gate is held to the cable documents already ingested.

## [2026-11-04] ingested | bleughb's two SG5.0RS and the SG power limitation note (#786)

The first string-inverter surveys: two diagnostics downloads of 0.1.0a25 through a WiNet-S on
WiFi, each `survey` section committed unchanged under `device-survey/results/string_inverter/`.
The read block (input 4950-5229 and 7013-7032, holding 5000-5049) answers in one round; the
meter block and the per-string block read 0. Both machines read the power limitation on at 100 %.
With them the owner's note on holding 5007 and 5008, which curtail the output; new entity page
[SG-RS](entities/device-sg-rs.md). No write watched, so no code follows.

## [2026-11-04] ingested | an anonymous SH6.0RT-20 on P023 with an SBR064 (#786)

The first SH6.0RT-20 (`0x0E11`), read only from Home Assistant, through a Modbus proxy with EVCC
polling too. Every block answered in all three rounds. A two-module SBR064, the smallest pack yet;
read nearly empty, the inverter's battery level (1.2 %) sits below the pack's own SoC (6.3 %).

## [2026-11-04] answered | registers 33042 and 33274

Over the corpus, holding 33042 reads 0xFFFF in all 42 dumps that hold it and 33274 reads 0 in all
19 that answered it, so neither becomes an entity:
[registers 33042 and 33274](entities/register-33042-and-33274.md). The SG's phases B and C read 0
on a single-phase machine, so the integration now leaves them out by output type; the
compatibility page has an SG section.

## [2026-11-04] updated | SG entities by tracker and phase count

Because bleughb's SG5.0RS reads MPPT3 to MPPT12 and phases B and C as 0, the integration now
decides an SG's tracker and phase entities by the source's tracker count per model and the
output type ([SG-RS](entities/device-sg-rs.md)). The SG also gets `Fault reported` from its work
state, and `scripts/dev/simulator_sg.json` serves bleughb's survey for the dev loop.

## [2026-11-04] ingested | the discharge window at mkaiser, on P020

Two evening runs with `--discharge-window`, no PV, the owner's Home Assistant restarted. The first
skipped it, the battery discharging 495 W against the 500 W floor; with the house load raised the
second moved every window away from now and the discharge went 722.5, 0, 719 W: it works on P020.
gerd's cable run (3799, 0, 3800 W on P022, 2026-11-03) was the first; the control-test page and
the 2026-11-01 entries said it had run nowhere. Forced charge and discharge obeyed, the restore
left nothing changed, 8 of 9 readbacks matched (13074 kept its word, feed-in limitation being off).

## [2026-11-04] ingested | mahagon's SH5.0RT-V112 on P023 with an SBR096, cable and WiNet-S2 (#786)

The first SH5.0RT-V112 (`0x0E0C`) and the first 5 kW machine on version 1 `.95.14`, two read-only
runs eight minutes apart with the owner's YAML package polling. On the cable 236 of 245 fields
answered, with blocks read inconsistently in one round under the polling; through the WiNet-S2
161 answered, the history, firmware and meter blocks refused as at every dongle. 31211 reads 0x55.
The export-scale probe was refused three times, so 13074 multiplies; a refusal cannot tell ten from
0.1 % of the 5000 W rating, so item 7 of the wanted list stays open for a control test on this
size. The three-module pack's `cell_type_module_n` reads 1, as on the SBR256.


## [2026-11-05] ingested | brendan's SH10RS on P067 with two SBR224, WiNet-S (#786)

The first survey on `SUNSTONE-H_B000.V002.P067` (version 1 `.02.67`), through a WiNet-S on Ethernet
with the owner's pollers running. 31211 reads 0x55, 13087 is 0xAA with 13074 at raw 50. Register
5639 reads 44.8 kWh, twice an SBR224, beside 488.8 V of one stack: the capacity register sums the
packs, the likelier cause of the anonymous P059 survey's 32.0 kWh too. The control test did not run:
the inverter reported "Key stop", nothing was written, the PV cut on P067 stays unconfirmed.

## [2026-11-05] ingested | an anonymous SH6.0RT-20 on P022 with an SBR128 (#786)

The second SH6.0RT-20 and the first on P022 (version 1 `.95.13`), from the preview integration's
diagnostics, through a Modbus proxy on the inverter's own LAN port with the YAML package stopped.
Every block answered in three rounds, no reconnects. 31211 reads 0x55; export limit off with 13074
at raw 7600 (no write, scale unmeasured); a four-module SBR128 reads 12.8 kWh. Read only, so no
code change: P022 is already confirmed.

## [2026-11-05] ingested | Sungrow's register names and issue #554's 0 % shutdown flag

Sungrow's hybrid protocol V1.1.2, V1.1.5, V1.1.9 and V1.1.11 and the SG's V1.1.58, read for the
names of the registers the integration reads; the documents stay outside the repository and the
notes record names only. V1.1.11 names 123 of 138 hybrid registers and V1.1.58 all 57 SG ones;
the 15 unlisted are an open query. The limit family turned from *Export* to *Feed-in* by V1.1.9,
while measured flows stay *export*; 13075 is *Off-grid option*. New pages for holding 13017, a
command that reads 0 on SH-RT, 0x55 on SH-T and is unavailable on SH-RS, and holding 31213, the
undocumented flag issue #554 found: 0xAA on four SH-RS and two SH15T, 0x55 on every SH-RT, which
contradicts the earlier claim in the code that every survey read one value.

## [2026-11-05] ingested | evcc's Sungrow templates and wallbox driver

evcc at `bcea759cd9`, compared register by register, with the issues in which its users read real
devices. The hybrid, SG and wallbox maps agree everywhere evcc reads. Two iHomeManager readings
overturn the map, which followed Sungrow's V1.0.2: holding 8028 answers 0x55/0xAA, not 0/1, and
input 4358/4360/4362 carry the phase voltages no document lists; both are now read, held `field`.
evcc's wallbox driver is not MIT and derives from Louisbertelsmann's map, which corrects
`doc/architecture.md`; the SG resets 5008 to 110 % while its limitation is off; a wallbox drops an
idle session after 60 s. Logger leads (Voyanti's GPL transcription of the 1.0.2.7 protocol) went on
its open query.

## [2026-11-05] answered | do models on one firmware answer alike?

`doc/firmware_support.md`, generated from every survey with a register dump, pools them by platform
and firmware and replays each through the integration's decoding and probe. No model disagrees with
another on its firmware in the five columns that pool two; the SUNSTONE-H firmware each have one
model so far, and stay open.

## [2026-11-05] answered | do battery packs on one firmware answer alike?

`doc/firmware_support.md` gained the SBR and SBH packs, columned by BCU firmware and link, from each
survey's decoded `battery_pack` block. No pack model disagrees with another on its firmware in the
four columns that pool two; unit 2 refuses the cell and module blocks on every pack.

## [2026-11-05] updated | registers 13017 and 31213 in the integration

31213 is decoded to an on/off sensor, its number kept only for legacy ids. 13017 is a *Force startup*
button gated on a watched write, which no firmware has, so it is created nowhere yet; its raw sensor
is gone.

## [2026-11-06] ingested | Sungrow's Logger protocol 1.0.2.9 and the Logger manuals

The protocol, marked public, found on an installer's file server, with 1.0.2.5's text beside it. It
agrees with the identity block mapped before and lists the rest: inputs 8021-8036, the array
8058-8109 with 64-bit totals sent high word first, and holding 8002-8020. All of it is now in
`src/sungrow_modbus/logger/registers.py`, held `spec`; the survey reads the documented blocks first.
The Logger1000 manual Ver129 adds that only port 516, with TLS, is open by default from P044.
Where every document and map was found, and what was not, is a saved answer, so the searches are
not repeated.

## [2026-11-06] ingested | shcshc76/sungrow, the origin of Eisbaeeer/sungrow

Its AC011E-01 tables, read again with their protocol addresses: they agree with the wallbox map
everywhere they overlap, read 21263 as a working mode as two other maps do, and name 21268 an
enable flag. Its README's claim that a WiNet-S faults when the wallbox is polled faster than every
10 s went on the wallbox and WiNet-S pages, unmeasured.

## [2026-11-06] ingested | Sungrow's hybrid protocol V1.1.17

The newest version, found through a third party's guide and served by Sungrow. V1.1.16 was not found
anywhere, but V1.1.17 differs from it in device types only, and no register has changed since
V1.1.11. It answers the open V1.1.16 question for one of the fifteen registers (the serial, 4990);
the other fourteen are unlisted. Its five MG10-25TL types are in `DEVICE_TYPES` as a `Family.TL`
of their own, because the document groups them apart from MG5-12RL. 13017 works only
grid-connected.

## [2026-11-06] answered | what do the registers only V1.1.17 lists read?

The three registers the hybrid map does not read, read off the surveys already committed: 31222 is
13074 divided by ten on all 46 surveys that read both, 13043 is 255 or 0 on every survey (never a
DRM state), and 13080 is 0 on 42, 330 on two houses and 875, then 961, on an SH20T in EMS mode 3, so
it is not the heartbeat setting its name says.


## [2026-11-06] ingested | peter_sm's eighth reading, from a diagnostics download (#786)

Posted by Korsberg, 0.1.0a26 on Home Assistant 2026.11.0: the `survey` section of the integration's
diagnostics, committed as `-7`. Nothing new: the same firmware, probes and answering components as
the seventh reading, live values only, and no control test, register dump or block read test, which a
diagnostics download does not take. The installation's first reading from a diagnostics download and
the first on Home Assistant 2026.11.0.

## [2026-11-06] ingested | gerd's wallbox, the control test's dry run

The wallbox control test's first hardware run, read only over TLS with no car. The output current
setting read 0 idle (160 and 151 while charging), so its scale needs a car charging; input 21322
read 161 beside it, so it is not the setting's echo, as the one earlier reading suggested.

## [2026-11-06] ingested | gerd's TLS certificate, by hash

Port 516 of gerd's WiNet-S and of his wallbox serve the byte-identical certificate, serial number
1, RSA-2048, valid 2024 to 2054; its SHA-256 is now recorded. Two products on one certificate
points to one built into the firmware; the same hash from another house would settle it.

## [2026-11-06] ingested | bar12's TLS certificate: the same as gerd's

bar12's WiNet-S, confirmed by its stand-in through the same address, serves the certificate gerd's
WiNet-S and wallbox serve, byte for byte. Two houses and two products on one certificate: it is
built into the firmware, and port 516's TLS authenticates nothing.

## [2026-11-06] ingested | icefest's SH6.0RS on P066, through a WiNet-S and over RS485 (#786)

Two diagnostics downloads ten minutes apart, both with the control test and a restart. P066 stores
13074's word as handed, answers 31211 with 0x55, and refuses the forced-charging window's days word
(33209) with 0x04 on both paths. The dongle run's code 5 was that refused word, which a dongle cannot
read back and whose refusal proves nothing there; the RS485 run found it holding its original
value. RS485 through a Waveshare converter
answers 6100, so it reads as direct. The first SBR192 read on a direct link.

## [2026-11-07] ingested | the site import power limit, register 32998 (discussion #546)

Three owners on the undocumented register iSolarCloud calls "Site import power limit". Jam3s97
wrote 1300 on an SH10RS and the meter held 13.00 kW, through a WiNet-S and over RS485, and the
device refused 5001 with an exception: the unit is 0.01 kW, which Korsberg's 9.5 kW and ulfben's
11.00 kW readbacks fit. On ulfben's SH10RT-V112 the battery force-charges at full power whatever
the limit says, before and after an update to 95.14; that is open. New: the register's page and
the query; the pages that called its unit unknown now give it.

## [2026-11-07] ingested | mkaiser: the site import limit under a forced charge, on P020

A watched write at night, over the cable, with leave: under a 4500 W forced charge through 13050
and 13051, register 32998 at 200 held import at 1978 W median against 5088 W before, by cutting
the charge to ~1500 W, within one ~5 s sample each way. Every word was restored and read back.
The query is narrowed, not answered: ulfben's SH10RT-V112 is reported to ignore it.

## [2026-11-07] ingested | mkaiser-import-limit-pv-2026-11-07

A watched write of register 32998 on mkaiser's SH10RT (P020) with ~1.1 kW PV:
under a forced charge the cap is on grid import alone, 1 (0.01 kW) charges from PV
only, and 0 and 5001 are refused with exception 0x04. Updated register-32998, the
forced-charge query, P020 and installation-mkaiser.

## [2026-11-07] updated | register-32998, control-test

The integration reads register 32998 as the diagnostic sensor Grid import limit, and the
control test gained `--import-limit` (survey leave, integration option). Not yet run in the
engine on hardware.

## [2026-11-07] ingested | code-imstillalive: an SH25T and an SH15T through a Logger1000A (#791)

Two read-only surveys from the integration's button, four minutes apart, both on
`PEARL-H_B000.V000.P067`: the first SH25T, the first P067 on the T, and the first inverters read
through a Logger. Each answered on a Logger port of its own and refused what a WiNet-S refuses
(6100, 2613, 2629, the history). 31211 answers 0x55 on P067, which joins `ANSWERING`; 33149 and
33150 answer 0xFFFF. Another Home Assistant polled throughout. New: the installation and P067
pages; the SH-T, Logger, 31211 and transport detection pages and the Logger query updated.

## [2026-11-07] ingested | peter_sm's ninth and tenth readings, diagnostics downloads (#786)

Posted by Korsberg on 0.1.0a27. The ninth adds nothing new. The tenth carries a control test:
nine readbacks matched, 13074 times ten by refusal, a Modbus restart in 269 s, and the charge
window's write of 33213 lost the connection a third time. Its file is named `battery-thirdparty`
because its document lost the `battery_pack` section; the pack is the SBR160.

## [2026-11-07] ingested | mkaiser-import-limit-engine-2026-11-07

The first engine run of `--import-limit`, at mkaiser's SH10RT (P020): the cap was met and 0 and
5001 were refused. With the PV isolator open the inverter first went to Standby, and a run
refused. Updated register-32998, control-test, the forced-charge query, P020, installation-mkaiser.

## [2026-11-07] ingested | mkaiser-import-limit-load-2026-11-07

A watched write of 32998 at mkaiser's SH10RT (P020) after dark, the battery held idle by a forced
stop: at a 2.00 kW cap the house imported its whole ~2.2 kW load. The cap limits a charge, not
the house. Updated register-32998, P020, installation-mkaiser.

## [2026-11-07] ingested | bar12-import-limit-2026-11-07 and bar12-forced-startup-2026-11-07

bar12's SH10RT-20 (P023) after dark, the battery empty and the inverter in Standby. 32998 capped a
forced charge over the cable and written through the WiNet-S; with the battery empty it did not cap
the load. A forced charge, EMS or scheduled, woke the inverter in ~2 min. The first watched writes of
13017: a switch, 0xAA on and 0x55 off, every other word refused, so the factory 0 cannot be put
back. Updated register-13017 (overturned: it reads back what is written), register-32998,
register-13000, device-winet-s, P023, installation-bar12, the forced-charge query.

## [2026-11-07] updated | register-13017: a switch in the integration

The *Force startup* button became the switch *Forced startup under low SoC* (0xAA on, 0x55 off,
the factory 0 read as off), confirmed on P023 from the bar12 run.

## [2026-11-07] renamed | the survey is the diagnosis, the control test the capability test

`device-survey/` is now `device-diagnosis/`, its launchers `diagnosis.sh`, `.cmd` and `.ps1`
(`tests` in place of `control`), and the scripts `sungrow_diagnosis.py`,
`sungrow_capability_test.py` and `sungrow_wallbox_capability_test.py`. The library modules are
`sungrow_modbus.diagnosis`, `diagnosis_document` and `capability_test`; the concept pages are
`capability-test` and `capability-test-restore`. Schema 25 puts part B's block under
`capability_test`; the committed documents keep `control_test` at their own numbers and are
unchanged. Entries above this one use the names of their day.

## [2026-11-08] added | the forced startup check (register 13017)

The capability test gains `--forced-startup`: from low-SoC standby it writes 0xAA, watches the
inverter start, writes 0x55, watches it sleep, and restores the register. The restore's one
equivalence, 13017's factory 0 put back as 0x55, is on capability-test-restore. Updated
register-13017. No hardware run yet.

## [2026-11-08] ingested | bar12-import-limit-schedule-2026-11-07 and gerd-import-limit-2026-11-08

bar12 (P023): 32998 capped a charge commanded by the forced-charging schedule, within one sample,
following the load. gerd (P022): it capped an EMS forced charge over the cable and through the
WiNet-S. Under gerd's polling Home Assistant the dongle stopped answering mid-restore and the cable
closed every session for most of an hour; the restore was read back over the other path. Updated
register-32998, P022, P023, installation-gerd, device-winet-s, the forced-charge query.

## [2026-11-08] ingested | gerd-import-limit-schedule-2026-11-08

gerd (P022), through the WiNet-S while the house's Home Assistant held the cable: 32998 capped a
charge commanded by the forced-charging schedule (4399 → 862 W, import 994 W against 1.00 kW).
The dongle read 33208 back current and 33210-33214 as 0 throughout. Updated register-32998, P022,
device-winet-s, the forced-charge query.

## [2026-11-08] ingested | mkaiser-import-limit-export-2026-11-08

mkaiser's SH10RT (P020) with ~1 kW of PV above the load: a 0.01 kW cap left a charge from PV
alone, and with the charge limited to 100 W (which stopped it), export and PV went on unchanged.
Updated register-32998, P020, installation-mkaiser.

## [2026-11-08] added | several capability test runs fold into one block

Home Assistant keeps every capability test run per firmware and folds them into a schema-3 block
with dated runs, `summary`, `still_missing` and `contradictions`, so checks that need different
moments (the import limit after dark, the PV cut in sun) reach one document. Updated
capability-test and the ingest workflow.

## [2026-11-08] added | continuous capability testing

A switch whose on is the leave for runs that start on their own, until switched off or a restart:
it starts a run when the polled readings match what a missing check needs. AGENTS.md's leave rule
names it. Updated capability-test.

## [2026-11-08] changed | the terminal's --merge-into folds runs

`sungrow_capability_test.py --merge-into` keeps the runs a document carries and adds its own;
`--replace` puts it in their place. Continuous mode stays on diagnostics-only entries, by decision.
Updated capability-test.

## [2026-11-08] changed | the diagnosis entities renamed, and the checks counted

Every diagnosis entity is named *Diagnosis: ...* so the device page's *Diagnostic* card keeps
them together; *Capability test status* is *Diagnosis: test summary* and shows how long an
extended run has taken; five counters split the folded checks by outcome (`ledger.counts`).
Updated capability-test.

## [2026-11-08] ingested | mkaiser-import-limit-discharge-2026-11-08 and mkaiser-forced-startup-2026-11-08

mkaiser's SH10RT (P020), cable, after dark. With the battery's discharge limit at 500 W under a
~1.1 kW load, a 0.05 kW cap on 32998 left the battery at 499 W and import at ~700 W. 13017's 0xAA
woke the inverter from low-SoC Standby (Running after 3 min 35 s), 0x55 sent it back within ~21 s,
0x01 is refused; 13017 is left at 0x55. A minimum SoC raised above the SoC made it charge from the
grid at its charge limit, reporting 0x8000. So P020 is confirmed for the forced startup switch, and
32998 is the number *Grid import limit* on P020, P022 and P023. Updated register-32998,
register-13017, P020, installation-mkaiser, the index.

## [2026-11-08] ingested | sh10rt-b001v000p020-3p-anonymous-anon-373233-battery-unknown-meter

mkaiser's SH10RT (P020) from the Marketplace testbed (preview 0.1.0a30, this tree's library), two
extended runs, everything restored. The forced-charging window did as it was told, now established
on P020. Writes lost the connection at four protocol addresses with Home Assistant polling, and
the engine reported such a loss as "refused with an exception", which folds as established; it now
reports a drop. Updated installation-mkaiser, P020, the 33213 query, the index.

## [2026-11-09] changed | the diagnosis mode select, Start and Stop

The device page now chooses what runs in *Diagnosis: mode* (read-only, extended test single run,
extended test auto repeat) and starts it with *Diagnosis: start*; *Diagnosis: stop* ends a run at
its next check, keeps what it measured, restores in full and starts no restart. Auto repeat leaves
out what the kept runs established, the inverter restart included. Updated capability-test.

## [2026-11-09] ingested | issue #786 and #792: peter_sm's eleventh to fifteenth readings, the second SH6.0RT-20 reading, BiergitKraft's SH10T

Korsberg posted five more diagnostics downloads of peter_sm's SH10RT-V112 (P023, cable). The
charge window's write of 33213 lost the connection in all three new runs that tried it, six of six
now; forced discharge and the export limit acted again, nine of nine readbacks matched, 13074
times ten; four restarts, 271-361 s. The anonymous SH6.0RT-20's second
reading (0.1.0a32) repeats the first. BiergitKraft's SH10T (issue #792), the first SH10T and the first
`PEARL-H_B001` firmware, through a WiNet-S2 with an SBH100 at unit 2: 33149-33150 answered through
the dongle; the capability test refused in Standby. New: installation-biergitkraft,
firmware-pearl-h-b001-v001-p038. Updated installation-peter-sm, the 33213 query, P023, device-sh-t,
device-sh-rt, device-sbh-battery, the index.

## [2026-11-09] ingested | mkaiser's night of auto repeat and the development instance's run

Two diagnostics downloads of mkaiser's SH10RT (P020, cable), integration 0.1.0a32. The first holds
19 auto-repeat runs from 20:46 to 11:03 UTC: ten refused in low-SoC Standby without writing; the
others established the forced charge (eight times), the forced-charging window and the site
import limit (seven times each), and in the morning the forced discharge and the charge ceiling, new on
P020. Restarts took 367 s after dark and 186 s in daylight. The discharge windows' raw write lost the
connection three times. The second, from `make dev`, repeated the ceiling; its charge window read
"nothing measurable happened" with the battery already near its charge ceiling, and folded as
established. Updated installation-mkaiser, P020, the index.

## [2026-11-09] changed | auto repeat runs in 30-minute slots from Start, waits for Running

Auto repeat starts at most one run in each 30-minute slot counted from the press of *Diagnosis:
start*, no longer at most twelve a day, and none while the inverter is not running, after a night
at mkaiser's spent ten runs refused in low-SoC Standby. Updated capability-test.

## [2026-11-09] changed | write paths, start thresholds and readings checked over days

The capability test gains write-path checks (no-op writes, window 2 encoding, EMS options, each
number's upper bound), the two start thresholds as behavioural checks, a headroom look before a
charge window is written, and 13088 recorded during the export check. Auto repeat feeds the
polled readings to plausibility checks every minute and counts them with the runs; a check
established by day is measured once more at night. Not run on hardware yet. Updated
capability-test.

## [2026-11-09] changed | the network search finds a wallbox at its own address

The config flow's sweep also looks on port 516 and probes it over TLS at unit 248; a wallbox that
names itself and gives a serial is offered in the picker and set up as an entry of its own (read
only, identified by its own serial, no inverter). Dongle-carried wallboxes (unit 3) are not
searched for. Not run on hardware yet. Updated device-wallbox.

## [2026-11-09] changed | diagnoses for a wallbox, an iHomeManager and a Logger from Home Assistant

A wallbox entry gets a read-only diagnosis that writes the same document as `wallbox_direct.py`;
read at gerd's outside Home Assistant on the same code path, it answered 299 registers and kept
its stand-in. The network search also asks unit 247 (ports 502-505, and TLS 516 where no wallbox
answers) and offers an iHomeManager or a Logger as a diagnosis-only entry, the same document as
`ihomemanager_direct.py`. Neither device has been read here. Updated device-wallbox,
device-ihomemanager, device-logger.

## [2026-11-09] checked | the wallbox entry's diagnosis, run from Home Assistant at gerd's

*Diagnosis: start* on the standalone AC22E-01 entry in the dev Home Assistant read 32 values and
published the stand-in the committed wallbox documents carry, address withheld. The wallbox was
idle, so the document adds nothing to them and is not ingested. Updated nothing else.

## [2026-11-10] changed | the standalone wallbox entry gets its own capability test

The maintainer decided that a wallbox entry at its own address has its own
capability test (leave and cap in its options, its own snapshot, ledger,
plausibility and auto repeat), that no `wallbox_host` is moved onto such an
entry since wallbox support is new, and that the search should show which
inverters sit behind a Logger (how a Logger is handled beyond that is open).
Not run on hardware yet. Updated device-wallbox.

## [2026-11-10] changed | a dongle's "kept its old value" settles nothing

Auto repeat at gerd's through his WiNet-S counted battery_max_charge_power,
battery_max_discharge_power and battery_max_soc as not supported on one
readback each that showed the old value, while the same runs watched the
inverter obey battery_max_soc. The capability test now records such a
readback as inconclusive and auto repeat does not wait for it, as
device-winet-s says of legs A and B; kept runs are read the same way. The
runs are not ingested. Updated nothing else.

## [2026-11-10] ingested | #786: peter_sm x3, ra1k_0's SH20T, an iHomeManager and an AC22E-01

Korsberg's three diagnostics of peter_sm's SH10RT-V112 (P023, cable), integrations 0.1.0a33,
a34 and a36: three new runs, the first ingested with the write-path checks and upper bounds.
33213 lost the connection in all three, nine of nine now, but so did 13059 once and 13050 and
33047 twice, so the query now weighs a link that drops on writes. 13058 and 13059 refuse a step
past their maximum; 33047, 33048, 13052, 33149 and 33150 store it. Restarts 363 s, 271 s, 303 s.
Raik0's SH20T (P071, WiNet-S) ended with outcome 5: 33209's restore refused five times through
the dongle, every write of the value it held; 33048 refused a value above its bound. Two
anonymous documents, kept unconnected to any installation: the first
iHomeManager measured (SV930.001.00.P020, port 503, all 56 mapped fields; 8001 is "AW0" low
word first, which the map misreads) and a second AC22E-01 whose 21320 holds a finished
session's end. Updated installation-peter-sm, installation-ra1k-0, P023, P071, device-ihomemanager,
device-wallbox, device-winet-s, capability-test, the 33213, iHomeManager and busy WiNet-S
queries, the index.

## [2026-11-10] changed | the iHomeManager's protocol number is read low word first

The iHomeManager measured today sends "AW0" at 8001-8002 as `0x3000 0x4157`, low word first like
its U32s, and the map read it high word first and published "0". The map now reads it low word
first; the Logger's, which no unit has answered yet, is unchanged. Updated device-ihomemanager,
the iHomeManager source page.

## [2026-11-11] corrected | after 33213 the next write drops too; 13088 recorded

The 33213 query said the discharge-window write after 33213 dropped because the link was not
back. It was back for reads: that check read the house for 20 s, readings that vary, before its
own write dropped, in all three runs. After the other drops (13059, 13050, 33047) the next write
went through at once, so only 33213's loss is followed by a second. Also recorded what the
ingest left out: the export check's 13088 reads 12.5 % for 1250 W on peter_sm's 10 kW
SH10RT-V112, the limit as a share of the rating. Updated the 33213 query, P023.

## [2026-11-11] changed | 13022 as battery power where 5214 is refused

The inverter's self consumption now takes its battery term from 13022 (U16, W) signed by 13001's
charging and discharging bits where 5214 is refused, as evcc does. Checked against gerd's cable
document of 2026-11-03, which read 3800 W at both (`register_dump`, protocol addresses 13021 and
5213). No committed diagnosis refuses 5214: 60 answered it, two intermittently. Updated nothing
else.

## [2026-11-11] queried | is battery power firmware dependent?

35 readings across ten firmwares with 5214, 13022 and 13001 in one dump: 5214's sign follows
13001's charging and discharging bits in all 35, 13022 holds the same magnitude unsigned, and a
battery-less inverter reads 13022 as 65535. No committed diagnosis refuses 5214; #655 (an SH8.0RS
through a WiNet-S) and #770 (a third-party battery) report it missing, and SAPPHIRE 51.0x is
unread. New query is-battery-power-firmware-dependent, the index.

## [2026-11-11] ingested | gerd's devices over mDNS, and their web pages

Asked over a VPN, unicast to each device's port 5353: gerd's WiNet-S and his wallbox at its own
address answer with a `_http._tcp` service whose TXT record names model, serial and units, and
the dongle's names the inverter and the SBR behind it too. The inverter's LAN port answers
nothing. The dongle's web page is HTTPS on 443; port 80, which its record names, refuses. The
wallbox serves no page. The device page's *Visit* link now opens `https://`. New query on
multicast and other firmware. Updated device-winet-s, device-wallbox, installation-gerd,
identify-by-what-answers, the index.

## [2026-11-11] changed | an iHomeManager entry shows its readings

The integration now polls an iHomeManager entry's device and shows 40 read-only sensors beside
its diagnosis, decoded as the unit measured on 2026-11-10 answered. 8554, the unknown codes
8047, 8048 and 8051-8052, channel 2 and 8029 get none. Updated device-ihomemanager.

## [2026-11-12] changed | a wallbox at its own address is its own entry, and the only one that writes

Decided by the maintainer: the direct path to a wallbox is preferred. The `wallbox_host` option
on an inverter entry is gone (entry minor version 3 drops it and its sub-device); an inverter
entry leaves out a wallbox at unit 3 whose own serial has an entry of its own, and only that
entry writes to a wallbox. No history is carried over: the YAML package never had a wallbox.
Nothing measured changed. Updated device-wallbox, device-winet-s and identify-by-what-answers.

## [2026-11-13] changed | discovery over mDNS, and the diagnosis records what a device announces

The integration's manifest now matches the two records measured at gerd, so Home Assistant offers
a WiNet-S naming an inverter, and a wallbox at its own address, without a search; the owner
confirms and the device is identified over Modbus as the search does. Nothing is read before
that, and an entry already set up is never moved by an announcement. Diagnoses from schema 27
carry `network_names` (mDNS records heard, reverse-DNS label, MAC vendor prefix), which answers
the multicast and other-firmware questions house by house. Nothing new measured. Updated the
query does-a-winet-s-advertise-over-mdns.

## [2026-11-13] ingested | #786: peter_sm, tristangrichard's SH8.0RT, an anonymous SH10RT through a proxy and an SG10RT

Four read-only diagnoses posted to #786 since 2026-11-11, committed unchanged: peter_sm's
nineteenth reading (Home Assistant, after dark; five blocks inconsistent in one round),
tristangrichard's SH8.0RT-V112 on P023 over the cable (the first SH8.0RT on P023; 12 link drops
outside the block read test), and from one anonymous site an SH10RT-V112 on P023 read through
modbus-proxy while the YAML package and evcc polled (37 of 37 blocks, no reconnect; added to
`contention`) and an SG10RT, the first three-phase string inverter (new page `device-sg-rt`).
New installation page tristangrichard.

## [2026-11-13] changed | the wallbox search tries units 2 and 4 behind a dongle

A WiNet-S may forward a wallbox at a unit other than the 3 measured at gerd: 2 and 4 are reported
elsewhere (ioBroker, evcc #7104, ha-modbus-manager #127, an AC011E-01 in #786), none measured
here. The search now tries 3, 2, 4 and 248, and counts a unit only if its model name starts with
`AC`. New query which-unit-does-a-winet-s-give-a-wallbox; updated device-wallbox, the index.

## [2026-11-14] changed | a remote site's link drop, and the tunnel that did not recover

The provider cut gerd's internet line at about 02:52; every read of the wallbox and inverter timed out until the tunnel was restarted at about 07:00. New concept remote-link-loss and its raw note; the index.

## [2026-11-14] answered | register 13023 is the charge within the min-max SoC window

At gerd the inverter's battery level read 1.5 % while the SBR096's own SoC read 11.4 % and the app
11.1 %, at a 10 % minimum: the maintainer's reading, that 13023 is relative to the usable window
between minimum and maximum SoC, fits, and so do 48 of 57 corpus pairs within 2 points (four
misses, all peter-sm). New entity register-13023, new source gerd-battery-level-2026-11-14;
updated device-sbr-battery, installation-gerd (max SoC now 100 %, 90 % until 2026-11-03), and the
SH6.0RT-20 source page that left the question open.

## [2026-11-14] ingested | gerd's wallbox is controlled through the inverter

On site with a car charging: the inverter manages the AC22E-01 and drives its output current
(21203), which the car follows at 0.1 A per count; writes to 21203 are overwritten. Charging
on/off (33540), mode (33541) and the user-defined current (33545, only in user-defined mode, 6 A
up) at the inverter were written over the cable and the WiNet-S and followed by the car; a mode
change can end the session. New source gerd-wallbox-inverter-control-2026-11-14; updated
device-wallbox (new section), installation-gerd, the index. The wallbox capability test now
writes only to a wallbox declared standalone and never disables or offers under 6 A.

## [2026-11-14] ingested | phase switching on a managed wallbox, from Sungrow's documents and owners

Read Sungrow's AC22E-01 datasheet and manual, the SH-RT and iSolarCloud manuals, the EV Power
Guide, ha-modbus-manager's two wallbox pages and Photovoltaikforum's 873-post AC22E-01 thread.
None offers a way to choose the phases of a wallbox an inverter manages: switching is automatic,
by owners' reports to one phase in PV surplus with energy purchase off. New raw note and source
wallbox-phase-switching-sources-2026-11-14, concept managed-wallbox-phases, query
can-a-managed-wallbox-be-set-to-one-phase; updated device-wallbox, where-are-sungrows-documents,
gerd-wallbox-inverter-control-2026-11-14 (no phase setting in the app; 33538/33539 refuse writes),
the index.

## [2026-11-14] measured | gerd's 33538/33539 refuse writes in PV surplus mode too

With charging off and the mode set to PV surplus, 33539 = 160 and 33538 = 0xAA were refused
(0x04) as they were in fast charge; 33539 read 161 in both modes; all put back. Updated the raw
note gerd-wallbox-inverter-control-2026-11-14, its source page, the query
can-a-managed-wallbox-be-set-to-one-phase, concept managed-wallbox-phases, the index.

## [2026-11-14] measured | 33550 is the app's energy purchase (Netzbezug)

At gerd, in PV surplus with charging off, the maintainer switched *Netzbezug* on and off in the
app; the inverter's 33550 read 170 and 85 within 5 s each time, nothing else moved and no charge
started. Updated the raw note gerd-wallbox-inverter-control-2026-11-14, its source page.

## [2026-11-14] ingested | gerd's app settings mapped to the wallbox's registers

The maintainer changed each of the charger's system parameters in iSolarCloud and back while the
wallbox and the inverter were read whole: enable 21211 (status 8 while disabled), Plug&Play 21298,
offline current 21299, power limit 21313, with input echoes; the offline current does not follow
the limit. New raw note and source gerd-wallbox-app-settings-2026-11-14; updated device-wallbox,
the index.

## [2026-11-14] measured | the charger's own app page writes the same words; mileage set back

At gerd, the charger's *Einstellungen* page: its Plug&Play moved holding 21298 and its Netzbezug
the inverter's 33550, as the other screens do; *Fahrstrecke pro kWh* is holding 21232, set back
from 5555.2 (left by the capability test of 2026-11-13) to 5.0. Updated the raw note and source
gerd-wallbox-app-settings-2026-11-14.

## [2026-11-14] measured | the integration's EV charger controls at gerd's, from Home Assistant

The four controls on gerd's inverter entry (P022, cable), each written once from the dev Home
Assistant and put back with no car charging: grid purchase both ways, the user current refused
outside user-defined mode and taken in it, the mode with charging kept off, charging on and off.
The block read as before afterwards. New raw note and source gerd-wallbox-ha-controls-2026-11-14;
the index.

## [2026-11-15] ingested | peter_sm's twentieth reading, the first network_names from a house (#786)

Posted by Korsberg: SH10RT-V112 on P023, the inverter's own LAN port, integration 0.1.0a40, with
a capability test (outcome 3). Its WiNet-S answered Home Assistant's multicast mDNS browse with
gerd's TXT layout and an `ethinfo` address; the inverter's MAC vendor prefix is `AC:19:9F`. EMS
mode 3 was taken; 33213 lost the connection a tenth time of ten, 33047 above its bound a third
time; 13074 times ten again; restart in 271 s. New source page; updated installation-peter-sm,
the P023 page, the 33213 and mDNS queries, the index.

## [2026-11-15] measured | discovery at the maintainer's house; a RAK WiFi module

Through the production Home Assistant on 0.1.0a40: zeroconf heard nothing from Sungrow; a RAK
WiFi module answers HTTP 401 on 80 and DHCP as rakmodule-*, RAKwireless's prefix; Sungrow's one
IEEE prefix is AC:19:9F; the network search missed the inverter twice while the manual step found
it. New raw note and source mkaiser-network-discovery-2026-11-15, entity device-rak-wifi-module,
query why-did-the-search-miss-mkaisers-inverter; updated installation-mkaiser, the mDNS query, the
index.

## [2026-11-15] decided | the owner's controls and a capability test never write at once

While a run writes, the integration's controls refuse; auto repeat waits after the owner wrote;
an owner's write replaces its register's entry in a leftover snapshot. Updated
capability-test-restore.

## [2026-11-15] ingested | mkaiser's sixth reading, the first plausibility block from hardware

A diagnostics download from the maintainer's production Home Assistant (0.1.0a40, SH10RT on P020,
its own LAN port), committed unchanged as -5: three auto-repeat capability-test runs (outcome 3,
0 failed), the forced-charging window now passing, five battery-power upper bounds stored above
their maximum, and the first plausibility block measured on hardware (power balance, tracker V×I
and both meter checks matched; battery idle). New source page; updated installation-mkaiser, the
P020 page, the index.

## [2026-11-15] corrected | auto repeat is on every entry

The integration stopped offering the diagnostics-only setup: there is one setup, it creates
entities, and the diagnosis and capability test are on every inverter's device page under
*Diagnostic*. Updated capability-test, which said auto repeat was a diagnostics-only entry's
alone.

## [2026-11-16] ingested | a Modbus proxy at the maintainer's house, and what 6100 says through one

The house polls its inverter through a modbus-proxy on the production Home Assistant's machine, so
the search finds one inverter at two addresses, with one serial and one route note at both. The
config flow's probe of 6100 answers through the proxy; a config entry's probe of the same address
does not, three times, while the same entry reads `direct` at the inverter's own LAN port. Neither
card could be named a proxy: a proxy is named only where the searching Home Assistant is its host,
and no ARP entry crosses a container bridge. The offer order then fell through to the host string,
which is fixed to compare addresses. New raw note and source mkaiser-modbus-proxy-2026-11-16, query
does-a-modbus-proxy-carry-6100; updated contention, transport-detection, register-6100,
installation-mkaiser, the search query (narrowed), the index.

## [2026-11-16] decided | an entry keeps its own route measurement

Where [register 6100](entities/register-6100.md) says nothing, the entry shows unknown rather
than carrying the config flow's measurement of the same address or retrying the read. The flow's
answer is another session's, and three attempts at a proxy in one evening had already got nothing
where the inverter's own LAN port answered at once. Recorded on the proxy query.

## [2026-11-16] ingested | mkaiser-mac-prefixes-2026-11-16

Two neighbour-cache lookups from the Windows host that carries the dev
container, on the house's own segment: the inverter's own LAN port answers
Sungrow's `AC:19:9F` -- the second reading of one, after peter_sm's
eighteenth diagnosis -- and the proxy beside it answers a locally
administered prefix, because that Home Assistant runs on a virtual machine.
New: [telling a proxy from the inverter](concepts/telling-a-proxy-from-the-inverter.md),
gathering the three tests and the 2x2 with
[register 6100](entities/register-6100.md). Updated:
[installation-mkaiser](entities/installation-mkaiser.md),
[transport detection](concepts/transport-detection.md).

## [2026-11-16] decided | a locally administered MAC ranks a card, a foreign one only notes it

IEEE's U/L bit is clear in every registered prefix, so a prefix with it set
says no manufacturer issued the port -- which neither an inverter nor a
communication module can be, and which no future Sungrow registration can
overturn. A merely foreign registered prefix stays a note: a
[RAK module](entities/device-rak-wifi-module.md) carries RAKwireless's
`AC:1F:09`, so hardware says "not Sungrow" too, and being wrong that way
tells somebody their inverter is a proxy.
`wifi_module.is_locally_administered` and the picker in
`config_flow_schemas.py`.

## [2026-11-16] decided | a short list of hypervisor prefixes ranks a card too

The U/L bit misses a hypervisor that holds an IEEE block, and the common ones
do -- Proxmox's `BC:24:11` has been registered since June 2023, which is the
maintainer's own stack, where only the machine's age put its address on the
invented side of the test. `wifi_module.VIRTUAL_MAC_PREFIXES` names Proxmox,
Hyper-V, VMware, VirtualBox, Xen and Parallels, and ranks a card like an
invented address: the claim is positive, so being wrong would need Sungrow to
ship an inverter with a VMware port. It stays short -- stale costs a label,
never a wrong one -- and
[telling a proxy from the inverter](concepts/telling-a-proxy-from-the-inverter.md)
says why a longer one would be the weaker note's job instead.

## [2026-11-16] decided | the diagnosis measures its reader rather than asking about it

Asked whether the user-data section should record how Home Assistant is
installed -- virtual machine, container, native -- to explain an empty mDNS
browse or an absent MAC prefix. It should not. The answer would be testimony
about Home Assistant while the diagnosis runs wherever it runs, often not on
Home Assistant at all, and Home Assistant OS is a container with host
networking, so the answer would predict a blindness that is not there.

Schema 28 measures it instead: `mdns.services_heard`, every `_http._tcp`
instance that answered rather than only the Sungrow ones, and
`on_device_segment`, whether the reading machine holds an address on the
device's own network. That follows
[identify by what answers](concepts/identify-by-what-answers.md) applied to
the reader, and costs a contributor nothing where a question costs every one
of them a prompt. It is what makes
[does a WiNet-S advertise over mDNS](queries/does-a-winet-s-advertise-over-mdns.md)
answerable: until now `nothing_answered` has been the same word for the
device's silence and the reader's.

Install type, where it is wanted for support, belongs in Home Assistant's own
`diagnostics.py` download, which nothing publishes.

## [2026-11-16] ingested | sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet

A Home Assistant diagnostics download posted to issue #786: an SH10RT-V112 on
P023 through a WiNet-S, with a wallbox behind the dongle. The diagnosis
section alone, so no register dump and no block read test. The inverter reads
as a dongle throughout -- 6100, 5741 and 5744 refused, 2612 and 2628
unanswered.

The wallbox is the news. It is the third read anywhere and the first that is
not an AC22E-01: an **AC011E-01 at unit 4**, 16 A over three phases,
`AC011K-AE-25_V1.7.18` where 21216 says `AC011E-01`. It answers
[which unit a WiNet-S gives a wallbox](queries/which-unit-does-a-winet-s-give-a-wallbox.md)
-- not always 3, and the unit is a property of the installation -- and
confirms 21203 at 0.1 A per count on the very model whose other map reads it
as 0.01 A: 6.0 A idle, where 0.01 A would make it 0.6 A. Its 21272 and 21273
read 4140 W and 11040 W, 6 A and 16 A over three 230 V phases, so the 2023 EV
Power Guide's 4.14 kW minimum is now read from a wallbox.

Updated: [the wallbox](entities/device-wallbox.md),
[P023](entities/firmware-sapphire-h-b001-v000-p023.md), the index, and
`wallbox/discovery.py`'s note, where unit 4 was reported and is now measured.
`devices-wanted.md`'s row 5 asks for a third model or a second of either
instead.

## [2026-11-16] ingested | mkaiser-mdns-2026-11-16

A multicast browse from the maintainer's **Windows host on the house LAN**,
not the dev container -- the point of the run. `probe.py mdns --seconds 15`,
read only.

**44 service instances, 35 service types, four of them `_http._tcp`, and not
one Sungrow record.** No `WiNet-WebServer`, no `SUNGROW*`, and no match for
`sungrow`, `winet` or `solar` in any instance name, server name or TXT value.
The host held an address on the inverter's own /24 and the inverter in its ARP
cache under `AC:19:9F`, so `on_device_segment` was true.

That is the half of the pair schema 28's `mdns.services_heard` was added for:
a `nothing_answered` **with records heard beside it**. Until now every reading
of an inverter's own LAN port was the ambiguous kind, where "the device says
nothing" and "this machine hears nothing" wear the same word. So **an SH10RT's
own LAN port advertises nothing over mDNS** is now measured, and so is the
[RAK WiFi module](entities/device-rak-wifi-module.md)'s silence beside it.

The Windows firewall sub-question, which nobody had written down, is answered
from the rules the firewall holds: a Python process binding UDP 5353 raises the
Defender Firewall dialog **once per interpreter** -- Windows' own `mDNS (UDP-In)`
rule is scoped to `svchost.exe`/`dnscache` and does not cover it -- and
answering it writes a `TCP Query User{...}` and a `UDP Query User{...}` rule
granting inbound TCP and UDP on **any** local port, Private and Public, to that
binary. Both were already present here, so this run raised nothing and added
nothing. Whether *declining* silences the browse is now an explicit open
sub-question: it would be a third silence, indistinguishable from the
container's.

Also recorded: `pip install -e ".[discovery]"` is not enough to start
`probe.py` on a bare interpreter -- `modbus_connection.tmodbus` needs `serialx`,
which comes only with `modbus-connection[tmodbus]`.

Updated: [the query](queries/does-a-winet-s-advertise-over-mdns.md) (two
results to three, two new open sub-questions),
[mkaiser](entities/installation-mkaiser.md), the
[RAK WiFi module](entities/device-rak-wifi-module.md),
[telling a proxy from the inverter](concepts/telling-a-proxy-from-the-inverter.md),
and the index.

## [2026-11-16] ingested | mkaiser-mdns-firewall-2026-11-16

Four 15-second browses from the maintainer's Windows host, changing only the
Windows Defender Firewall state. **A declined prompt does not silence the
browse. It degrades it**: 37 instances and 3 `_http._tcp` where the baseline
had 44 and 4, with the baseline reproduced exactly after restoring, so the
drop is the firewall and not a quiet network.

That is the bad answer to the sub-question the morning's browse left open.
`services_heard` would have read 3 -- non-zero, healthy looking, eight records
short. The field tells a deaf machine from a silent device and **nothing
more**, which `device-diagnosis/reference.md` now says and the new concept
page [a browse is a floor](concepts/mdns-browse-is-a-floor.md) holds.

**Two corrections, both to claims committed earlier today.**

The [RAK WiFi module](entities/device-rak-wifi-module.md) **does** advertise
over mDNS, under `_rak47x._tcp` on port 5000, with its firmware version and
its whole MAC address in the TXT record. It is intermittent: heard in one
browse, missed in two others the same afternoon, all three counting 44
instances. The morning's page said it announced nothing; so did the
2026-11-15 reading. Both were browses that missed it.

And the headline is restated. "An SH10RT's own LAN port advertises nothing"
rested on one browse that heard everything; it now rests on five browses with
no Sungrow record, which is strong and is not proof -- those same browses
missed a device that was advertising.

Also fixed, and found by the run crashing: `probe.py mdns` died with
`UnicodeEncodeError` on a legacy Windows console, because a TXT value that is
not text becomes U+FFFD and cp1252 cannot encode it. Records print sorted by
instance name, so everything after the offender was lost -- `SUNGROW*` and
`WiNet-WebServer` sort after the Thread border router that triggered it. A
contributor would have seen a short list with no Sungrow in it and no reason
to doubt it. `main` now forces UTF-8 on stdout and stderr
(`device-diagnosis/scripts/python/probe.py`), verified under
`PYTHONIOENCODING=cp1252`.

Updated: [the query](queries/does-a-winet-s-advertise-over-mdns.md) (three
results to four), [the morning's browse](sources/mkaiser-mdns-2026-11-16-summary.md),
[the RAK module](entities/device-rak-wifi-module.md),
[mkaiser](entities/installation-mkaiser.md), `device-diagnosis/reference.md`,
and the index.

## [2026-11-16] ingested | the firewall browse, run a second time

[The second run](sources/mkaiser-mdns-firewall-run2-2026-11-16-summary.md) of
the four-browse firewall test at [mkaiser](entities/installation-mkaiser.md),
three and a half hours after the first, with the script unchanged. Restore
verified by read-back, exit 0.

**Answered: it is the same eight records every time.** The counts do not
compare between runs -- more devices were on air in the afternoon, 46 allowed
against 44 -- so the runs were compared per record. Of the 42 instances heard
in an allowed browse in both, 33 survived all four degraded browses and the
**same 8 were lost in all four**: a NAS's three, a door station's three, a
streaming stick's one and the
[RAK module](entities/device-rak-wifi-module.md)'s. One `_matter._tcp` was lost
once per run, in the other state each time. The first run's "why those, and is
it luck" is half settled: it is not luck.

**And it is the record, not the host.** A TV switched off during run 1 was on
for run 2 and published four records from one address: `_airplay._tcp` survived
both degraded browses while `_googlecast`, `_display` and `_ghp` were lost. So
the mechanism is not reachability, a route or a VLAN. Those three records are
also the only apparent disagreement between the runs, and only because the TV
was off the first time. The address family is ruled out too: nearly every
record on both sides publishes IPv4 and IPv6.

**Still open, and now worth asking**: what separates those eight from the 33.
The hypothesis to test is unicast against multicast answers, which Windows'
"allow unicast response to multicast" would split exactly this way. That is a
packet capture, and nothing the integration ships waits on it.

A sixth, seventh, eighth and ninth browse with no Sungrow record of any kind,
so "an SH10RT's own LAN port advertises nothing" now rests on nine. Four
allowed browses across the day heard 44, 44, 46 and 47 and no two were the same
set.

Updated: [an mDNS browse is a floor](concepts/mdns-browse-is-a-floor.md),
[the query](queries/does-a-winet-s-advertise-over-mdns.md) (four results to
five), and the index.

## [2026-11-16] ingested | the forced startup mode's first run on hardware, mkaiser

The capability test engine's own `forced_startup` mode had never run on an
inverter; it ran at [mkaiser](entities/installation-mkaiser.md)'s SH10RT on
P020, over the cable, from Home Assistant's `run_capability_test` action, with
the battery at 0.0 % against its 10 % minimum and no PV
([the run](sources/mkaiser-forced-startup-2026-11-16-summary.md)).

It did what the simulator said it would: 0xAA, left standby after 123 s,
Running after 208 s, 0x55, back in standby 16 s later, verdict "the inverter
did as it was told", outcome 0 and no finding. The guard admitted low-SoC
standby without argument, part B wrote that one probe and nothing else, and
the restore had nothing to put back -- 13017 already held the 0x55 the
2026-11-08 run left there.

Two things worth keeping beyond the verdict. **The timing repeats**: 123 s and
208 s against 121 s and 215 s eight days earlier, same inverter, firmware and
cable. And **a state change is not evidence of a register change**: the same
evening, with 13017 off and nothing written, the inverter took a
fifteen-second running window by itself at 22:48, so the report of 0xAA being
flipped back (issue #444) has to be settled by reading the register, not by
watching the running state.

The same run's part A brought the house's plausibility checks to five matched
of 24 established six.

Updated: [register 13017](entities/register-13017.md) (the mode has run; a
0x55 on B001 firmware says a write has happened there, not that the firmware
differs), [installation mkaiser](entities/installation-mkaiser.md), and the
index.

## [2026-11-17] ingested | an inverter takes a second session from the polling address, mkaiser

The one explanation
[why did the search miss the maintainer's inverter](queries/why-did-the-search-miss-mkaisers-inverter.md)
carried -- that an inverter's own LAN port refuses or stalls a second TCP
connection from an address that already holds one -- is measured and **wrong**
([the run](sources/mkaiser-second-session-2026-11-17-summary.md)).

The dev container swept its own /24 twice while its own Home Assistant had
been polling the inverter without a break since the previous evening: 12 of 12
connects accepted in 7.6 to 21.8 ms, the inverter found by both sweeps, and
the poller lost no connection over either. So [contention](concepts/contention.md)
does not explain the miss.

What is left is narrower and worth saying plainly: the production Home
Assistant reaches this inverter **through a modbus-proxy on its own machine**,
so the session held from that address is the proxy's, not Home Assistant's.
The sweep that would settle it is the same one from the production machine
with the proxy running.

Updated: [the query](queries/why-did-the-search-miss-mkaisers-inverter.md)
(its question is now the open one, two results to three),
[installation mkaiser](entities/installation-mkaiser.md), and the index.

## [2026-11-17] ingested | 13017 left on for 90 minutes, mkaiser

The open half of [register 13017](entities/register-13017.md) -- whether an
inverter flips `0xAA` back by itself or when PV arrives (issue #444 reports
~20 minutes) -- answered at mkaiser's SH10RT on P020, read back from the
register rather than judged by the running state
([the watch](sources/mkaiser-forced-startup-left-on-2026-11-17-summary.md)).

**It does not flip back.** 13017 held `0xAA` for 90 minutes 48 seconds, the
longest watch on record against bar12's 23 minutes, and dawn did not undo it
either: PV rose above 0 W at 59 minutes and the register still read `0xAA`
31 minutes later. The inverter ran 56 minutes in the dark on `0xAA` alone with
the battery at 0 %. So #444 is not reproduced on P020; other firmware, or
iSolarCloud rewriting the register, are what is left to explain it.

The wake timing is now three runs over nine days by three methods at one
house: `Starting` at 121, 123 and 122 s, `Running` at 215, 208 and 207 s.

The restore was late and the page says so: the watcher's Home Assistant token
expired 29 minutes in, so its `finally` block could not write, and the
register was put back by hand 50 minutes after the intended end. The lesson is
on the source page -- a restore that depends on a credential which can expire
mid-run is not a restore.

Updated: [register 13017](entities/register-13017.md),
[installation mkaiser](entities/installation-mkaiser.md), and the index.

## [2026-11-17] ingested | Diagnosis: stop mid part B, on hardware, mkaiser

Only the simulator had seen *Diagnosis: stop* pressed while a capability test
was writing. It was pressed on hardware at mkaiser's SH10RT on P020, 60
seconds into part B, after six settings had been written and during the forced
charge probe ([the run](sources/mkaiser-stop-mid-run-2026-11-17-summary.md)).

[The restore](concepts/capability-test-restore.md) ran to completion in about
50 seconds: all seventeen touched settings read back at their pre-run values
with **zero mismatches**, the snapshot store was dropped, the owner's controls
were released, and the running state read `Running` before and after -- **no
restart started**. The run reported "ran, but checks were skipped or
inconclusive", 0 findings, no error, which is what a deliberately interrupted
run should say.

Updated: [the restore](concepts/capability-test-restore.md),
[installation mkaiser](entities/installation-mkaiser.md), and the index.

## [2026-11-17] ingested | a forced charge from the grid, mkaiser

A 48-minute forced charge at mkaiser's SH10RT on P020, 0.0 % to 25.5 % at a
steady 4501 W, run from the scenes in `doc/scenes.md`
([the charge](sources/mkaiser-forced-charge-2026-11-17-summary.md)).

What it settles about the scenes: a scene **does** set both selects, which is
what the rewrite was for; it moves **no energy** by itself, because the charge
power is a separate number sitting at its factory 0; and the companion
automation's `state_attr(number..., 'max')` renders a real figure on hardware,
7420 W. That last one matters more than it looks: the same `max` read 7148 W
with the pack empty and 7318 W a minute later, because the pack's limit falls
back to what the BMS will take at that moment
(`src/sungrow_modbus/battery/power.py`). A scene storing a fixed watt figure
would be wrong at almost every moment; reading the entity's `max` at
activation is right.

About the battery: the state of charge advances in steps of about **1.1
percentage points**, not the 0.1 its register's scale suggests -- roughly
160 Wh per step on this pack -- so anything comparing an SoC delta with an
energy figure has to allow for it. SoC and energy otherwise agree: 2.25 kWh
delivered against 2.07 kWh implied.

And a caution for whoever reads a counter during a test: register 13040 sits
on the 600 s tier, so it read 0.00 kWh nine minutes into a 4.5 kW charge and
then moved in 0.5-0.8 kWh steps.

Updated: [installation mkaiser](entities/installation-mkaiser.md) and the
index.

## [2026-11-17] ingested | which write bounds the inverter enforces, mkaiser

Run 3 of auto repeat at mkaiser's SH10RT on P020 ran the upper-bound checks
with the battery at ~22 %, and they answer the range-check question directly
([the run](sources/mkaiser-range-checks-2026-11-17-summary.md)).

**Only the state-of-charge bound is the device's.** 13057 refused 101 % with
exception 0x04. Every battery *power* bound was taken and stored above its
maximum: 7374 W against 7274 for max charge and max discharge power, 1010 W
against 1000 for both start-power thresholds. So the entity's maximum is the
only guard there is, which is the measured form of the claim the range-check
work rests on.

The forced charge/discharge power looked like an exception -- 7374 W written,
7370 W stored -- and is not: 7370 W is still above the 7274 W maximum, and the
difference is the register rounding to 10 W. The capability test recorded it
as "the device clamped it" all the same, because
`capability_test/writepath.py` treats any readback word below the written word
as a clamp without asking whether the stored value is inside the bound, and
`CLAMPED` maps to established in `capability_test/ledger.py`. A register that
rounds to its own step is therefore recorded as enforcing a maximum it does
not enforce, and the check is never asked again. Logged here because the fix
is a code change, tracked in `Todo.md`.

Also kept, because they say what a day's testing needs: the charge ceiling
wants the battery charging above 55 %; both start-power thresholds want
battery power between 200 and 800 W; and the pack's own limit moves mid-check
-- a manufactured discharge asked 4823 W and the pack took 4820 W.

Updated: the index.

## [2026-11-17] ingested | what a lived-in house costs the capability test, mkaiser

Runs 3 and 4 of auto repeat each lost a behavioural check to the drift gate,
and the reason is about houses rather than about this inverter
([the runs](sources/mkaiser-drift-gate-2026-11-17-summary.md)).

A behavioural check refuses to attribute a change when the house drifted more
than `max(150 W, 15 %)` across the measurement. That is the right answer -- an
unattributable change is not evidence -- but run 4 shows when it bites: the
quantity under test was a battery flow of about 206 W, so the tolerance was
the 150 W floor, roughly three quarters of the signal, and one appliance
switching on lost the check. Run 3 lost the export power limit the same way,
at the other end of the scale, to 2126 W of drift.

**The conditions fight each other.** Both start-threshold checks need the
battery moving 200 to 800 W with all of it through the battery, and a battery
moves that gently when PV is weak -- which is when household load dominates
the meter and staying inside 150 W is hardest. So they wait not on one
condition but on two that tend to exclude each other: a quiet house with a
gently moving battery.

Also kept, because they say what a day's testing needs: the forced discharge
wants a battery above its minimum, the charge ceiling wants it high enough for
`battery_max_soc` (floor 50 %) to be put under it, and the export limit wants
something to spend on making an export. The forced charge passed.

Updated: the index.

## [2026-11-17] ingested | the charging start threshold settles, mkaiser

The charging start threshold check had never run anywhere: it wants a battery
charging 200 to 800 W, which a forced charge cannot give because it charges at
kilowatts. It settled at mkaiser's SH10RT on P020, in a run auto repeat
started by itself, with the battery at its floor taking a trickle from a
brightening sky
([the run](sources/mkaiser-charging-threshold-2026-11-17-summary.md)).

Commanded 1000 W against 230 W of charging: charging stopped, and came back at
309 W when the threshold went back. "The inverter did as it was told" -- the
behaviour the YAML package's author predicted in a comment and labelled a
guess.

**It corrects this morning's reading.**
[What a lived-in house costs the capability test](sources/mkaiser-drift-gate-2026-11-17-summary.md)
reasoned that the start thresholds might never settle at a house with people
in it, since a gently moving battery and a quiet house tend not to co-occur.
One of the two has now settled, with before and after of 230 W and 309 W
staying inside the gate, where the discharging one failed on 216 W of drift
from a measurement of the same shape and size. So the gate at low power is a
matter of catching the window, not a wall. That page now says so; the
discharging threshold is still open.

Three plausibility checks settled the same hour -- battery, phase and tracker
voltage times current -- the tracker's having waited at 4 of 20 for PV above
300 W, which reached 772 W. The ledger stands at 36 of 54.

Updated: [the drift gate](sources/mkaiser-drift-gate-2026-11-17-summary.md)
and the index.

## [2026-11-17] ingested | the discharging start threshold settles too, mkaiser

An hour after the charging one, the discharging start threshold settled at
mkaiser's SH10RT on P020, in a run auto repeat started by itself: 1000 W
commanded against 205 W of discharge, the discharge stopped, and it came back
at 221 W ([the run](sources/mkaiser-discharging-threshold-2026-11-17-summary.md)).
Both start thresholds are now established on this firmware.

**This finishes a correction made twice in one day.** The morning's note
reasoned that these two checks might never settle at a house with people in
it, because a gently moving battery and a quiet house tend not to co-occur.
Both settled within three hours of each other, on the day the note was
written. The decisive evidence is the same check failing and then passing --
same register, same commanded value, same inverter, starting from 216.5 W and
205.0 W, differing only in whether the house stayed put. So the drift gate at
low power costs **attempts, not outcomes**, and what settles these checks is
leaving auto repeat running so it keeps trying.

The same run recorded `battery_ceiling_w = 5000` for the third consecutive
run, the owner's configured figure, against 7096-7274 before that option
reached the capability test.

Updated: [the drift gate](sources/mkaiser-drift-gate-2026-11-17-summary.md),
whose conclusion is now marked wrong while its reasoning about why these
checks are slow stands, and the index.

## [2026-11-17] corrected | today's pages read the battery level as the pack's

Three pages written today took [register 13023](entities/register-13023.md)
for the pack's absolute state of charge. It is not, and this wiki already
said so: the level is the charge **within the minimum-maximum SoC window**,
0 % being the minimum, established on 2026-11-14 from gerd's reading. Today's
pages were written against an established page by accident, not from new
evidence.

Confirmed again at the maintainer's while correcting: level 3.7 % with the
window at 10-90 % gives a nominal 13.0 %, exactly what
`Derived.battery_level_nominal` computes from the two limits.

What changed:

- **The forced charge page claimed the level and the energy agreed.** They do
  not. With the window at 10-100 %, 14.4 points of level is 13.0 points of
  pack -- about 1.87 kWh against 2.25 kWh delivered, a 17 % shortfall.
  Charging losses and a nameplate capacity that is the owner's configured
  figure both land in that, so nothing is concluded from it yet; it wants a
  longer charge to measure properly. The step size goes with it: ~1.1 points
  of window is ~1.0 point of pack, roughly 143 Wh here rather than 160.
- **The charging threshold page** said the battery was "at its 10 % floor".
  It read 10 % of the window, about 19 % of the pack, and was not at the
  floor.
- **The discharging threshold page** now says which scale its 11 % is.

The raw notes keep what they said, being sources; the pages state what is
true now.

## [2026-11-17] ingested | gerd-wallbox-night-2026-11-16

A VPN night at [gerd](entities/installation-gerd.md)'s, with a car charging
([the source](sources/gerd-wallbox-night-2026-11-16-summary.md), raw
`raw/gerd-wallbox-night-2026-11-16.md`). The managed capability test passed on its first run on hardware
(6, 8, 10 A followed, 5 A refused, stop and start timed). Writing charging on while on, or the mode it
already has, changes nothing; a change of mode to or from user defined while charging ends the session
within 6 s and charging on restarts it; **21203 is the user current exactly in user-defined mode and the
inverter's offer (24-28 A) in fast mode**, above the 16 A a phase the car takes. The managed test's restore changed the mode
back to fast and declared the house back before the inverter ended the session (28 s later): the restore has to
wait for the inverter to settle. A fast charge ran for hours at 0.2-0.5 % without ending, so the battery's
minimum alone does not end one. From 02:19 the car suspended its own charge
for hours with the inverter and the wallbox willing, and the inverter's word went off at 03:50. One ISP
reconnect, about 3.5 min, ridden out by the tunnel watchdog.

Updated: [the wallbox](entities/device-wallbox.md) (what the night added),
[gerd](entities/installation-gerd.md), a new query
[why a managed wallbox stops charging](queries/why-does-a-managed-wallbox-stop-charging.md), and the index.

## [2026-11-17] query | two protocol PDFs from discussion #795

Discussion #795 posted Sungrow's hybrid protocol V1.1.4 and the iHomeManager protocol V1.0.2. Neither
adds anything: the iHomeManager file is byte for byte the `test.1` copy already read (same SHA-256), and
hybrid V1.1.4 (2024-08-20) predates V1.1.11, this project's base. Both are recorded in
[where Sungrow's documents are](queries/where-are-sungrows-documents.md), whose `tmp/manuals/` is now a
bind mount of a folder outside the repository.

## [2026-11-17] ingested | gerd-car-morning-2026-11-17

The owner's report the morning after the wallbox night ([the source](sources/gerd-car-morning-2026-11-17-summary.md),
raw `raw/gerd-car-morning-2026-11-17.md`): the car reached 100 % after sitting `suspended by the vehicle`
from 02:19, so the suspension was a pause; and the car says its Internet connection is not established,
which makes the car app's statuses that night suspect, its "done at 47 %" included.

Updated: [why a managed wallbox stops charging](queries/why-does-a-managed-wallbox-stop-charging.md),
[gerd](entities/installation-gerd.md), [the wallbox](entities/device-wallbox.md), and the index.

## [2026-11-17] ingested | gerd-wallbox-2026-11-17-afternoon

A VPN afternoon at [gerd](entities/installation-gerd.md)'s with the car charging from 80 % to 92 %
([the source](sources/gerd-wallbox-2026-11-17-afternoon-summary.md), raw
`raw/gerd-wallbox-2026-11-17-afternoon.md`). The four EV charger controls were written from Home Assistant,
and each did what it says. Two mode changes while charging (fast to user defined and back) **did not** end the
session, where the night before both did. 21203 follows a user-current change 4-5 minutes late. The car was cut
back four times with nothing written, after house load spikes. The managed test passed again from the terminal,
and the restore that settles and then watches the car held on its first hardware run. From Home Assistant the
managed test took the standalone path and wrote nothing: an inverter entry on the cable never links to the
wallbox entry. Two integration faults were found and fixed in the same change (the extended-test guard on a
wallbox entry, and a standalone snapshot that would have gone back through a managed wallbox).

Updated: [the wallbox](entities/device-wallbox.md) (21203 lags; a mode change does not always end a session),
[gerd](entities/installation-gerd.md), [why a managed wallbox stops charging](queries/why-does-a-managed-wallbox-stop-charging.md)
(three results to four), and the index.

## [2026-11-17] ingested | the midnight-reset check fails on a clock at the maintainer's

The readings checks have been observing between runs at
[mkaiser](entities/installation-mkaiser.md)'s SH10RT since the evening of 2026-11-16. After 932
observations one of them has **failed** -- their first failure on hardware -- and the inverter
did nothing wrong
([the midnight reset](sources/mkaiser-midnight-reset-2026-11-17-summary.md)).

`daily counters reset at midnight` recorded `daily_pv_generation fell from 4.4 to 0 at 23:04`.
The development instance keeps UTC; the inverter keeps German local time, measured an hour ahead
of it in run 2's `inverter_clock`. So the fall happened at **00:04 on the inverter's clock**, to a
clean zero: a textbook pass, judged against the wrong midnight. The observation is stamped with
`dt_util.as_local(now)` and `_near_midnight` spans 23:30 to 00:30 of *that* clock.

The clock that would settle it is already collected, in every run's `conditions`. A failed
readings check counts as answered, so auto repeat will not wait for a second midnight: the row
stands as the house's one failure until the ledger is cleared or the check's revision is raised.

What changed:

- **`concepts/capability-test.md`** said the readings checks were not measured on hardware yet.
  They have been, at mkaiser's, and the page now carries both the passes and this failure.
- **`entities/installation-mkaiser.md`** gains the failure and the 926 passes of
  `lifetime counters never fall`, still short of its day of polls.

## [2026-11-18] ingested | the midnight reset repeats, to the minute

A second night of observing at [mkaiser](entities/installation-mkaiser.md)'s SH10RT, read at 1440
observations ([the second night](sources/mkaiser-midnight-reset-night-2-2026-11-18-summary.md)).

The inverter reset `daily_pv_generation` from 1.6 to a clean 0 at 00:03 on its own clock, against
4.4 to 0 at 00:04 the night before: different days, different totals, the same minute. **Its
counters are sound, measured twice.** What repeats with them is the false failure, because the
development instance still keeps UTC while the inverter keeps German local time.

That changes the defect's status rather than its diagnosis. It is not an occasional artefact but
one failure a night, for as long as the two clocks disagree. Each night's sentence carries that
day's kWh figure, so it is distinct and is appended: the row grows until five are kept.

What changed:

- **`concepts/capability-test.md`** said a failed readings check "counts as answered". True of the
  verdict, but it understated the behaviour: the check keeps judging and accumulating distinct
  failures, and `verdict()` cannot recover while any is held. The page now says so.
- **`entities/installation-mkaiser.md`** carries the second night and the counts at 1440
  observations: `lifetime counters never fall` at 1434 passes with no failure, `running states`
  with its day of polls seen.

## [2026-11-18] ingested | the first day of polls anywhere

The two readings checks that wait for **a day of polls** reached their minimum at
[mkaiser](entities/installation-mkaiser.md)'s SH10RT, the first time either has anywhere
([the day of polls](sources/mkaiser-day-of-polls-2026-11-18-summary.md)). Over 1470 observations
spanning 30 hours -- a day, a night, a forced charge from the grid, five hours of low-SoC standby
and a six-minute burst of lost connections -- `lifetime counters never fall` passed on 1464 judged
steps with none going backwards, and `running states` passed on four codes, all in the decode
table. The house stands at **39 of 54**.

The running-state counts carry a sampling lesson worth keeping: `Starting` was caught **once** in
1470 polls, so a code's absence from such a listing is not evidence the inverter never entered it.

What changed:

- **`entities/register-13000.md`** gains what a day of polling actually produces, and the warning
  that a one-minute cadence samples a transient state by luck.
- **`entities/installation-mkaiser.md`** carries the settle and the new count.

## [2026-11-18] ingested | peter_sm's twenty-first and twenty-second readings (#786)

Two more readings of [peter-sm](entities/installation-peter-sm.md)'s SH10RT-V112 on P023, 79
minutes apart on 2026-11-16, posted by Korsberg
([the twenty-first](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-19-summary.md),
[the twenty-second](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-20-summary.md)).
The second is the first committed document written by **schema 28**, and names integration
0.1.0a43.

**The site import limit holds on an SH10RT-V112.** The capability test's `--import-limit` check ran
at this house for the first time and ran twice: under a forced charge over the cable, caps of
800 W and 1730 W took import from 1438 W to 768 W and from 2359 W to 1702 W, each returning when
the cap came off. That is ulfben's model, on ulfben's firmware family, obeying -- so neither the
model nor the firmware explains the one report against
[register 32998](entities/register-32998.md), and only how that charge was commanded is left.

What changed:

- **`entities/register-32998.md`** gains the SH10RT-V112 confirmation, and the one difference in
  the range words: 5001 **lost the connection** here instead of being refused with 0x04.
- **`queries/does-the-import-limit-hold-during-a-forced-charge.md`** narrows to the command path.
- **`entities/installation-peter-sm.md`** carries both readings: the forced charge measured again
  for the first time since the third reading (the house had held `battery_max_charge_power` at
  10 W), an eleventh and twelfth link drop on 33213, a third on EMS mode 3, and restarts ten and
  eleven, both back at 271 s.

## [2026-11-18] ingested | Maximo101's SH10RS on P067, with an iHomeManager and an AC22E-01 (#786)

A read-only diagnostics download from an Australian house with an
[SH10RS](entities/device-sh-rs.md) on [P067](entities/firmware-sunstone-h-b000-v002-p067.md), two
[SBR192](entities/device-sbr-battery.md), an [iHomeManager](entities/device-ihomemanager.md) and an
AC22E-01 [wallbox](entities/device-wallbox.md) on its own entry
([the reading](sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-summary.md)).
Six downloads were posted, three pairs of the same entry seconds apart; all six agree on what they
establish, so the one taken after the owner answered the diagnosis's questions is committed.

**Version 1 and version 2 moved under an unchanged P067**: `.02.69` and `.03021.01.16` here
against `.02.67` and `.01.15` at the first P067 reading twelve days before. The inverter firmware
string alone does not say what an SH-RS is running.

What changed:

- **`entities/firmware-sunstone-h-b000-v002-p067.md`** leads with the moving versions.
- **`entities/device-sh-rs.md`** gains two standing overrides of the family table: 13250 answers on
  every SH-RS read, against V1.1.16's remark, and the SH8/10RS's four MPPTs answer although `MPPT3`
  lists the RS family absent. The probe keeps both, so nothing is lost.
- **`entities/device-sbr-battery.md`** gains "two packs read as one capacity", now measured at two
  houses: 44.8 kWh for two SBR224 and 38.6 kWh for two SBR192.
- **`entities/installation-maximo101.md`** is new.

Left open: the house's AC22E-01 could not be ingested. A **wallbox-only entry's diagnostics report
carries no `diagnosis` section** although the entry runs one -- `diagnostics.py` returns its entry
and device rows and stops -- so three downloads of it hold nothing to read. Noted in `Todo.md`.

## [2026-11-18] ingested | swo14's cluster: two SH10RT-20 on 01011.95.03, a BYD pack, a proxy (#786)

Three readings from a **second master/slave cluster**, each with a capability test
([the host](sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-summary.md),
[the host again](sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-2-summary.md),
[the slave](sources/sh10rt-20-3p-sw14-anon-256171-battery-none-direct-lan-summary.md)). Both
inverters are on the older [`SAPPHIRE-H_01011.95.03`](entities/firmware-sapphire-h-01011-95-03.md),
reached through a Modbus proxy on a port each, with a **third-party BYD HVM 11 kWh** pack on the
host and none on the slave.

Five things it settles or moves:

- **[13074](entities/register-13074.md) is 1:1 on `.95.03` at a second installation**, and on a
  model that is not fwitten's SH10RT-V112. The firmware decides, not the model.
- **A cluster slave's unit id is 2 and it answers 0 for what it lacks**, twice now, so
  `device-diagnosis/devices-wanted.md` no longer asks for a cluster.
- **Register 5214 answers `0x7FFFFFFF` with no battery**, undeclared until now, so the slave's
  battery power read 2,147,483,647 W. Declared in
  `src/sungrow_modbus/hybrid_inverter/registers.py` with a test of its own.
- **[Register 6100](entities/register-6100.md) answers through a Modbus proxy** on both entries,
  on the entry's own polling connection -- the case mkaiser's proxy would not answer
  ([the query](queries/does-a-modbus-proxy-carry-6100.md) narrows to the address, not proxies).
- **[Register 32998](entities/register-32998.md) did not hold** on `.95.03`: a 520 W cap against
  1030 W of import moved nothing. The first SH-RT where it failed, and the integration already
  gates the control to P020, P022 and P023.

What changed:

- **`entities/installation-swo14.md`** is new.
- **`entities/firmware-sapphire-h-01011-95-03.md`** gains the second installation, the two ways
  13250 fails (a closed connection at fwitten, an exception here), and 13017's silence.
- **`entities/register-13023.md`** gains what a battery-less slave answers: 0xFFFF on P023, 0 here.
- **`queries/is-battery-power-firmware-dependent.md`** gains the S32 sentinel and a real BYD pack
  answering 5214, which bears on #770.

## [2026-11-18] ingested | bigz2012's SH10RS: the PV cut works on P067 (#786)

A read-only run after dark on 2026-11-16 with a **daylight capability test merged into the same
document** on 2026-11-17, through a wired WiNet-S2, the inverter restart deliberately left out --
the owner has servers on the backup circuit
([the reading](sources/sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)).

**[Register 31211](entities/register-31211.md) cuts PV on
[P067](entities/firmware-sunstone-h-b000-v002-p067.md)**: 3467 W before, 0 W during, 3641 W
after, `established: true`. The behavioural leg is the whole evidence through a dongle, and it is
the kind a dongle cannot spoil. `CONFIRMED_ON_FIRMWARE` gains the firmware, so the switch now
ships on P065 and P067 (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).

**The run's outcome 4 is not a device finding**, and the owner's reading of it is right: 13074 was
written divided by ten because the scale could not be asked with feed-in limitation off, and the
60 that came back is the dongle's cache echoing the word it forwarded. The write scale on P067 is
unmeasured, not wrong. That **narrows the P071 lead** at
[ra1k-0](entities/installation-ra1k-0.md), where the same pattern was kept open as possible
evidence of a 1:1 firmware: two dongles on two firmware families now produce it, which a cache
explains and "the register took it" does not.

**The dongle's mDNS record names both SBR224**, `battery1` at units 2 and 200 and `battery2` at
**3 and 201**, each with its own serial. Unit 3 behind a dongle is a
[wallbox](entities/device-wallbox.md) at every other house measured -- here it is a battery, which
is why devices are identified by
[what answers](concepts/identify-by-what-answers.md). The first real reverse-DNS label in the
corpus comes with it: **`espressif`**, not a Sungrow name.

What changed:

- **`entities/installation-bigz2012.md`** is new.
- **`entities/firmware-sunstone-h-b000-v002-p067.md`** leads with the confirmed cut, and carries
  the 13974 W battery ceiling and the absent start-power registers.
- **`entities/register-31211.md`**, **`entities/device-sh-rs.md`**: P067 in the table and in the
  confirmed list.
- **`entities/register-13074.md`**: the second echoed word, and what it does to the P071 lead.
- **`entities/device-sbr-battery.md`** gains "a second pack has units of its own".
- **`queries/does-a-winet-s-advertise-over-mdns.md`** gains the WiNet-S2's record and the label.
- **`device-diagnosis/devices-wanted.md`**: item 8 drops P067.

## [2026-11-18] changed | the midnight check names every counter that fell; consumed energy holds at zero

[#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797) reports
what [#708](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/708)
reported before it: `daily_consumed_energy` spikes deeply negative at midnight. The YAML
package's share of the cause -- a template recomputing on each of its five inputs separately --
is already gone, since the integration computes a derived value from one coherent poll. What was
left open is the device's share: an inverter that zeroes its eight daily counters across several
polls would still give one poll some of today and some of yesterday.

**That is now measured rather than assumed.** `daily counters reset at midnight` names every
counter that fell in the one poll, with before and after, and every counter still standing, and
it says so whether it passes or fails -- a passing judgement may now leave a *note*, which is
reported behind the verdict either way (`EventCheck.notes`,
`src/sungrow_modbus/capability_test/plausibility.py`). At
[mkaiser](entities/installation-mkaiser.md)'s the row is red on a clock, not on the inverter, and
the nightly failure sentence carries the measurement all the same. The two nights observed there
named only `daily_pv_generation`, so **nothing is established yet**: one more night says it.

**`daily_consumed_energy` and `total_consumed_energy` are held at zero as a floor** regardless
(`_consumed`, `src/sungrow_modbus/hybrid_inverter/derived.py`). A house cannot consume a negative
amount, and at the only moment the sum goes negative the true value is a few minutes of
consumption, so zero is the better answer and not merely the floor. It is the one place the
integration's arithmetic departs from the YAML package's on purpose; the entity ids, units and
state classes are untouched, so history is unaffected. `inverter_self_consumption` stays signed,
for the reason its docstring gives: it is an instantaneous balance whose mean clamping would
bias.

What changed:

- **`concepts/capability-test.md`** gains "a check can measure while it judges", and what is
  still unmeasured.
- **`doc/capability_tests.md`**: what the midnight check records beyond its verdict.
- **`doc/integration_migration.md`**: consumed energy never reads below zero.
- Tests: a staggered midnight in `tests/test_plausibility.py`, and `tests/test_derived.py`
  reading a half-done reset as 0 rather than -18 kWh.

## [2026-11-19] ingested | Maximo101's SH10RS, read again: a tracker granted a string it has not got

[Maximo101](wiki/entities/installation-maximo101.md) posted four downloads of their
[SH10RS](wiki/entities/device-sh-rs.md) entry to #786, two on 0.1.0a43 and two on 0.1.0a44, plus
two of the AC22E-01 entry. The 0.1.0a44 inverter download is committed as
`device-diagnosis/results/inverter/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2.json`
([the reading](wiki/sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2-summary.md));
the other three say nothing about the hardware that it does not.

**The first `plausibility` block from a contributor's machine**, and it runs two minutes, so only
the two tracker checks answered -- and `mppt4 carries a string` answered **wrong**. That input
reads 39.5 V to 53.6 V with 0.0 A in all five downloads of this machine, at 3.8 kW of PV and at
10.5 kW alike, while the other three trackers account for `total_dc_power` to within 1 %.
`TrackerCheck` grants a tracker on a voltage above 50 V alone, and an unloaded input drifts past
that. Open: whether the check should require the tracker's current.

**The implausible lifetime total is a broken high word, on every P067 machine read.**
`total_battery_charge` is 13041 and 13042; at Maximo101's the low word counts properly -- it rose
by the 38.0 kWh the battery took in two days -- while 13042 reads `0xFFFF`, the specification's
*unavailable*, composed into the total as data. [bigz2012](wiki/entities/installation-bigz2012.md)
and [brendan](wiki/entities/installation-brendan.md), the other two
[P067](wiki/entities/firmware-sunstone-h-b000-v002-p067.md) machines, read 14,844.2 and 6,374.1
kWh against discharge totals of 20,874.6 and 12,708.0, which no battery can do. Restoring the
wraps their high words have lost puts the three at 21,397.8, 12,927.7 and 17,226.5 kWh, each just
above its own discharge, and exactly one whole number of wraps does that for each. Every other
lifetime total on the three is exact. Nothing downstream rejects the figure as it stands: it is a
`total_increasing` sensor at 429 million kWh that then rises plausibly.

**The AC22E-01 is still unread, and now the reason is known.** Its 0.1.0a44 download carries
`"diagnosis": null` where the 0.1.0a43 one had no such key: the report asks for the document now,
and a wallbox entry's download serves the *last run's*, which is held in memory and does not
survive the restart an upgrade brings. What it needs is *Diagnosis: start* on the wallbox's own
device page, then the download in the same session.

**And the inverter's EV charger block is a default, not a report of a wallbox.** Holding 33541
reads 161 (*PV surplus*) at 16.0 A here, and the same at
[mkaiser](wiki/entities/installation-mkaiser.md)'s,
[swo14](wiki/entities/installation-swo14.md)'s and
[peter-sm](wiki/entities/installation-peter-sm.md)'s, none of which has a wallbox.
`Capability.EV_CHARGER` grants itself on a named code alone, so it is granted where there is
nothing to charge; what that costs, and when, is Todo item 18.

What changed:

- **`wiki/entities/installation-maximo101.md`**, **`device-sh-rs.md`** and
  **`firmware-sunstone-h-b000-v002-p067.md`**: the second reading, the three strings on four
  trackers, the moving lifetime total.
- **`wiki/concepts/capability-test.md`** and **`doc/capability_tests.md`**: what a *matched*
  tracker verdict does and does not say.
- **`wiki/entities/device-wallbox.md`**: nothing on the inverter tells a managed wallbox from a
  standalone one either.

## [2026-11-19] changed | a wallbox entry's download reads the wallbox, and the EV controls ask for one

**The download no longer depends on a run having happened.** A wallbox entry's diagnostics report
served the document the last run left, which is held in memory, so a restart emptied it and an
upgrade is a restart. It now reads the wallbox and builds the document, as an inverter entry's
download does, with the kept capability test and readings' checks behind it -- both outlive a
restart, because the ledger and the plausibility store are loaded at setup
(`WallboxDiagnosisRunner.async_read_document`, `custom_components/sungrow_modbus/diagnostics.py`).
A run in flight is left alone: it is writing and watching a car, and the document it has already
left says the same things.

**And the inverter's wallbox controls ask for a wallbox.** `Capability.EV_CHARGER` is granted by
holding 33541 reading a named mode, which is the block's factory state on houses with no wallbox
([the wallbox](wiki/entities/device-wallbox.md)), so the four controls now require one answering
on the inverter's bus as well (`SungrowRuntimeData.has_wallbox`). Nothing changes for a house with
a wallbox; what it prevents is the next firmware joining `CONFIRMED_ON_FIRMWARE` and handing
somebody four controls for a wallbox they have not got.

What changed:

- `custom_components/sungrow_modbus/diagnostics.py`, `wallbox_diagnosis.py`, `coordinator.py`,
  and `Capability.EV_CHARGER`'s own words in
  `src/sungrow_modbus/hybrid_inverter/capabilities.py`.
- Tests: a download with no run before it, a download during a run, and an inverter with the
  capability but no wallbox.

## [2026-11-19] changed | a broken high word is refused by its size, and found by what it contains

**T019.** `total_battery_charge` published 429,494,295.3 kWh at
[Maximo101](wiki/entities/installation-maximo101.md)'s and reached the recorder, because a
high word of `0xFFFF` over a sound low word is a number and not a sentinel. Two defences
now, and the corpus says neither does the other's half
([a million kWh is not a reading](wiki/concepts/a-million-kwh-is-not-a-reading.md)):

- **A ceiling of a million kWh on every energy counter wider than one word** -- all 74 of
  them, across the six device maps -- as a property of the field, so that the sensors, the
  diagnosis's readings and the plausibility checks refuse the same reading
  (`src/sungrow_modbus/model.py`). The largest honest counter in the corpus is 79,459.6 kWh.
- **`lifetime battery counters contain each other`**, judged on one poll, which is what
  catches the two machines whose high word is only a wrap short and whose readings are
  otherwise perfectly plausible. Margin 10 % over a floor of 100 kWh, measured against the
  four machines that cross the line honestly by up to 4.17 %.

Maximo101's reading **passes** the containment -- 429 million is larger than everything it
is compared with -- so the division is exact: the ceiling takes the absurd reading, the
containment takes the plausible one.

What changed:

- `src/sungrow_modbus/model.py` (`CeilingField`, `energy_counter`), the six
  `*/registers.py` maps, and `src/sungrow_modbus/capability_test/plausibility.py`.
- `doc/integration_migration.md` says that a statistic already recorded is the owner's to
  delete, and how (**Developer tools -> Statistics**); the integration deletes nobody's data.
- Tests: `tests/test_energy_ceiling.py` (every multi-word energy counter, and every
  committed document against the ceiling) and the corpus section of
  `tests/test_plausibility.py`.
- [SUNSTONE-H_B000.V002.P067](wiki/entities/firmware-sunstone-h-b000-v002-p067.md) says how
  the integration answers it.

## [2026-11-19] changed | the midnight check judges on the inverter's clock, and a corrected check forgets

**T016.** The readings checks' first failure on hardware was a clock, not an inverter
([mkaiser](wiki/entities/installation-mkaiser.md)'s, two nights running): a daily counter
resets on the **inverter's** midnight, and the check judged the fall by Home Assistant's
local time, so an hour of timezone difference recorded a clean reset at the inverter's 00:04
as `daily_pv_generation fell from 4.4 to 0 at 23:04`.

- **Judged on the inverter's clock**, read from the six `system_clock_*` fields the `clock`
  component already polls (holding 5000-5005). Where the inverter's clock did not read,
  Home Assistant's is used and the sentence says so.
- **Both readings, not an offset.** Where the two clocks differ by two minutes or more the
  sentence prints each one -- `reset at 00:04 by the inverter's clock, where Home Assistant
  read 23:04` -- because the inverter's clock is polled every 600 s and an offset computed
  from a stale reading would understate it. A difference is not a fault: nothing requires a
  Home Assistant to keep its inverter's timezone.
- **Readings checks now carry revisions**, which answers a question the plan left open.
  `CHECK_REVISIONS` in `plausibility.py` -- not `coverage.py`'s, which is the write paths'
  and which a readings row never passes through. A stored state whose revision has moved is
  dropped for **that check alone**, so a corrected check forgets what it judged by the rule
  it no longer runs while its neighbours keep days of evidence. Checked against the real
  store read that night: the failure goes, `lifetime counters never fall` keeps its 926
  passes. Nothing has to be pressed afterwards; ordinary polling fills the row again.

A `SCHEMA` bump would have thrown away every check's evidence at every house to correct one,
and is still there for when the shape itself changes.

What changed:

- `src/sungrow_modbus/capability_test/plausibility.py`, and `doc/capability_tests.md`, whose
  table also gains the containment check added with T019.
- Tests: the hardware failure replayed as a pass, a fall at noon still a finding, clocks that
  agree not both printed, an unread and an impossible clock, and the revision drop against
  the state read off hardware.
- [The capability test](wiki/concepts/capability-test.md) and
  [mkaiser](wiki/entities/installation-mkaiser.md) say what is true now; the two source pages
  keep what was measured then.

## [2026-11-19] ingested | all seven scenes on hardware, and a scene is not atomic

**T009 and T013.** The scenes of `doc/scenes.md` beyond the one press, at
[mkaiser](wiki/entities/installation-mkaiser.md)'s SH10RT on P020, 12:35-13:11 CET
([the run](wiki/sources/mkaiser-scenes-2026-11-19-summary.md)). The pack was **empty**, so a
forced charge made the battery scenes testable: 0.0 % to 8.7 % in 14 minutes at -4502 W.

- **Both forced scenes move what they are told**, to within two watts, and both need the
  `number..._power` line the 2026-11-17 fix added. The discharge scene **overwrote** the power
  the charge left, so the line writes rather than filling a blank.
- **Bypass holds the battery at 0 W** and sends the PV it was absorbing to the grid: -814 W out
  of the battery's column and 1057 W into the grid's in the same poll, against an unmoved load.
- **Both export scenes work**, and *Max Export Power* is half a thing without its automation --
  which was not installed here. The document now names the automation at the scene that needs it.
- **A scene is not atomic.** Three of seven presses did nothing first time and worked on a
  retry; one named the cause: `Could not write ...: Connection lost before response was
  received`. Both registers of that scene were written singly between the failures and both took.
  This inverter carries the production Home Assistant and the development instance at once and
  logged 34 lost connections in the hour ([contention](wiki/concepts/contention.md)). A scene
  abandons the rest of its writes when one raises, so it fails more readily than a single write.

Every setting was restored to the snapshot and verified by read-back, and a detached restore was
armed before the first write -- it logs in afresh each time, because an access token lasts thirty
minutes, which is how a watch once left 13017 on for fifty minutes past its window.

What changed:

- `doc/scenes.md`: the retry lesson where a reader meets it, the automation named at each scene
  that needs one, and why the automations read the maximum rather than storing it -- the ceiling
  moves with the pack (7148 W empty, 7420 W at 25 %, 7318 W a minute later), which was T009's
  one remaining need.
- [mkaiser](wiki/entities/installation-mkaiser.md) says what the house showed.

## [2026-11-19] answered | a tracker needs current, and who drives a wallbox

Two open questions settled in the code rather than by a new reading, and the pages they were
open on now state the rule.

- **A tracker carries a string only if current comes with the voltage.**
  [Maximo101](wiki/entities/installation-maximo101.md)'s floating `mppt4` drifts to 53.6 V at
  0.0 A and was called *matched*; the check now wants at least one count of current beside the
  voltage, keeps the voltage rule where a model reports no tracker current, and both tracker
  checks carry revision 2 so every house drops what the old rule gathered
  ([the capability test](wiki/concepts/capability-test.md),
  [SH-RS](wiki/entities/device-sh-rs.md)).
- **Who drives a wallbox is inferred from 21203, shown, and never acted on.** Moving twice
  during a charge says managed, 30 charging polls without a move suggest standalone, an idle
  wallbox says nothing; writing its own registers waits for the owner's answer in the entry's
  options ([the wallbox](wiki/entities/device-wallbox.md)).

Beside them, from the same session: the managed wallbox's user current is now bounded by the
rating the wallbox reports at input 21263 rather than a flat 32 A, and
[the restore](wiki/concepts/capability-test-restore.md) carries the rule a watch broke on
2026-11-17 -- a restore that depends on a credential which can expire is not a restore.

## [2026-11-20] ingested | the daily counters reset in one step

`.wiki/raw/mkaiser-midnight-reset-answered-2026-11-20.md`, the third night of auto
repeat at mkaiser's SH10RT on P020 and the first on the corrected midnight check.
**Eight daily counters fell to zero in the same one-minute poll**, none left
standing, at 00:09 by the inverter's clock against 23:09 by Home Assistant's: this
inverter resets them in one step, which is what T017 asked. The check passes where
three nights had failed on a clock, and the row cleared itself when its revision
rose rather than needing the ledger wiped. `lifetime battery counters contain each
other` settled in the same stretch, 175 passes, the first time anywhere. A second
night of auto repeat in low-SoC Standby started zero runs, as designed
([eight in one poll](wiki/sources/mkaiser-midnight-reset-answered-2026-11-20-summary.md),
[the capability test](wiki/concepts/capability-test.md),
[SH-RT](wiki/entities/device-sh-rt.md), [mkaiser](wiki/entities/installation-mkaiser.md)).

## [2026-11-20] ingested | gerd-wallbox-2026-11-20

An afternoon at gerd's over a tunnel from the devcontainer, a car charging
([the source](sources/gerd-wallbox-2026-11-20-summary.md), raw `raw/gerd-wallbox-2026-11-20.md`). Mode 162
mapped (scheduled charging: target and departure words, minimum or full power, ends at its target); a stopped
car restarted by charging on; a charging off reads back on for about 10 s; the mode select's writes ended no
session with one client per path. `entities/device-wallbox.md` and the query
`queries/why-does-a-managed-wallbox-stop-charging.md` updated.

## [2026-11-20] ingested | gerd-wallbox-2026-11-20-user-window

The evening at gerd's ([the source](sources/gerd-wallbox-2026-11-20-user-window-summary.md), raw
`raw/gerd-wallbox-2026-11-20-user-window.md`): 33546-33549 mapped as the user-defined mode's daily window, its end
ending a session; an hour of the block through the WiNet-S with none lost. `entities/device-wallbox.md` and the
query `queries/why-does-a-managed-wallbox-stop-charging.md` updated.

## [2026-11-20] ingested | gerd-wallbox-2026-11-20-test4

The last hour at gerd's ([the source](sources/gerd-wallbox-2026-11-20-test4-summary.md), raw
`raw/gerd-wallbox-2026-11-20-test4.md`): the window's start switches charging on; the window takes a write only in
mode 163 as one four-word write; the block put back as found. Test 4 did not run (the car unplugged).
`entities/device-wallbox.md` updated.

## [2026-11-20] updated | legacy-id-adoption

#798: a re-added entry's entity ids come back from the registry's deleted entities ahead of the claim's
`suggested_object_id`; the claim now renames onto a free legacy id. Area-prefixed device-scoped ids still
switch to legacy ids. [Adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-11-20] ingested | sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2

icefest's third reading, over RS485 through a Waveshare converter, a diagnostics download posted on #786
([the source](sources/sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2-summary.md)).
The PV cut (811 W, 0 W, 576 W) and the site import limit (1040 W, 528 W at 520 W, 1029 W) watched on
`SUNSTONE-H_B000.V001.P066`; the forced-charging window refused again. `installation-icefest.md`,
`firmware-sunstone-h-b000-v001-p066.md`, `register-31211.md`, `register-32998.md` and `device-sh-rs.md`
updated; P066 added to both controls' `CONFIRMED_ON_FIRMWARE`.

## [2026-11-20] ingested | gerd-wallbox-capability-test-2026-11-13

The wallbox capability test's first writing run at gerd's
([the source](sources/gerd-wallbox-capability-test-2026-11-13-summary.md)), frozen in `raw/` since that
day and now given its page: a disable ended the session and writing the enable back did not undo it; no
write of 21203 changed the car's draw, the inverter managing the wallbox. Linked from
`installation-gerd.md` and `device-wallbox.md`; nothing on them changes, the later sessions already carry
what it settled.

## [2026-11-20] ingested | gerd-wallbox-2026-11-20-pairing

The evening at gerd's with no car ([the source](sources/gerd-wallbox-2026-11-20-pairing-summary.md)), read
only: the pairing of a TLS wallbox entry with the inverter entry on the cable works on hardware, and an
inverter entry through the WiNet-S gives the wallbox up to its own entry and takes it back when that is
deleted (T059's step 2). `installation-gerd.md` and `device-wallbox.md` updated.

## [2026-11-21] ingested | gerd-ha-migration-2026-11-21

The integration's first setup on a production Home Assistant that had run the YAML package, behind a
modbus proxy on both paths ([the source](sources/gerd-ha-migration-2026-11-21-summary.md)): 150 legacy ids
adopted from placeholders; a gap of more than ten days in the old statistics restarted every lifetime sum at
0, so the Energy dashboard showed a huge negative hour, repaired with `recorder/adjust_sum_statistics`. The
proxy add-on ignores its top-level upstream once `devices:` is set; a pending discovery card aborts a manual
add as `already_in_progress`. `legacy-id-adoption.md` updated.

## [2026-11-21] ingested | mkaiser-production-install-2026-11-21

The integration (0.1.0a46) on the maintainer's production Home Assistant beside the still-running YAML
package, both through one modbus-proxy add-on, neither losing reads
([the source](sources/mkaiser-production-install-2026-11-21-summary.md)). Extended test: 21/54 passed,
every readback matched. The site import limit held with PV below the load (engine) and, by hand under
passing clouds, with PV above it; the engine's fixed 1250 W charge cannot take the PV-above-load case.
Through the proxy the entry read 6100 while its *Connection* stayed unknown. `register-32998.md`,
`installation-mkaiser.md` and `does-a-modbus-proxy-carry-6100.md` updated.

## [2026-11-21] ingested | mkaiser-production-sweep-2026-11-20

The setup search from the maintainer's production Home Assistant, with the modbus-proxy running and the
YAML package polling through it, found the inverter's own LAN port and the proxy as one inverter
([the source](sources/mkaiser-production-sweep-2026-11-20-summary.md)), with the sweep code unchanged
since the a40 that missed it. `why-did-the-search-miss-mkaisers-inverter.md` answered (does not
reproduce), `installation-mkaiser.md` updated. The dialog's summary came in the system language beside
an English step.

## [2026-11-21] ingested | gerd-auto-repeat-2026-11-21

A day of the diagnosis in extended auto repeat on gerd's own Home Assistant, ten runs on P022
([the source](sources/gerd-auto-repeat-2026-11-21-summary.md)): 37/55 passed, none failed. 13052's hard
limit is the inverter's rated power (8000 W), so the house's 10000 W could not be restored (exit 5); set to
8000 W by hand. P022 enforces the SoC limits' upper bounds and not the five power limits', as P023. Forced
discharge, the export limit, the charging start threshold and the charge ceiling confirmed; run 4's
discharge-window verdict was a procedure error (charging read as a discharge). New page
`register-13052.md`; `installation-gerd.md`, `firmware-sapphire-h-b001-v000-p022.md` and
`capability-test.md` updated.

## [2026-11-21] ingested | gerd-t076-2026-11-21

The day's three capability-test fixes installed on gerd's Home Assistant over a new SSH add-on, as a
local build of 0.1.0a46 with them ([the source](sources/gerd-t076-2026-11-21-summary.md)). With the
restart permission off and the test history cleared, one run: exit 0, the discharge window confirmed
(533.5 W, 0 W, 468 W) and the discharging start threshold confirmed, overturning the morning's
"not supported". `installation-gerd.md` and `firmware-sapphire-h-b001-v000-p022.md` updated.

## [2026-11-21] ingested | pvsonnenfreund-sbr096-cell-registers-788

An owner's raw-socket reads of the SBR cell block on an SBR096 of three modules, BCU `.01.30`, behind an
SH10RT-V112 on P023 ([the source](sources/pvsonnenfreund-sbr096-cell-registers-788-summary.md)): the
per-module cell extremes hold in 12 of 12 reads, the module serials carry data on this BCU, and two
mismatched frames past the cell block (protocol addresses 10750 for 41 words, and 10791 alone). New page
`installation-pvsonnenfreund.md`; `device-sbr-battery.md` and `padded-frames.md` updated.

## [2026-11-21] retired | legacy_entity_map.json

The YAML package's entity record moved from `doc/legacy_entity_map.json` into
`scripts/generate/tables/legacy_entities.py`, row for row, and the tests that
held the Python to the YAML were removed. The source page and its index entry
went with the file; `legacy-id-adoption.md`, `legacy-slot.md`,
`device-sbr-battery.md` and `register-13074.md` now cite the table, the
readings or the register map instead of the removed tests.

## [2026-11-21] updated | capability-test check revisions

`capability-test.md` says what voids a kept run: firmware, transport, a
simulated run, age, or a raised `CHECK_REVISIONS` entry, never an update by
itself; and that 0.1.0a48 raised three checks after the signed stop fix.

## [2026-11-21] ingested | mkaiser-self-consumption-standby

The inverter self-consumption estimate over 2.5 h of Standby at the maintainer's SH10RT
([the source](sources/mkaiser-self-consumption-standby-2026-11-21-summary.md)): median 0.6 W, range
-181 to 174 W, since in Standby it is import minus load and the inverter counts its own draw as load.

## [2026-11-21] ingested | mkaiser-mppt-energy-day

One day of *MPPTn energy* against *Daily PV generation* at the maintainer's SH10RT over the cable
([the source](sources/mkaiser-mppt-energy-day-2026-11-21-summary.md)): 22.93 against 23.3 kWh, a ratio
of 0.984; hourly ratios 0.88-1.04 because 13002 steps on a slow tier. Whether 13002 is DC or AC is open.

## [2026-11-22] ingested | fwitten-import-limit-engine

The capability test's `--import-limit` check at fwitten's master SH10RT-V112 on P023, over the cable
after dark ([the source](sources/fwitten-import-limit-engine-2026-11-22-summary.md)): a 1090 W cap
under a 1250 W forced charge left import at 1718 W, the first failure of register 32998 on P023 and
a contradiction of peter-sm on the same model and firmware. `register-32998.md`, the forced-charge
query, `installation-fwitten.md` and the P023 page say so; both failures on record are cluster masters.

## [2026-11-22] ingested | gerd-forced-startup-and-restart

A watched night window at gerd's SH8.0RT-V112 on P022, over the cable
([the source](sources/gerd-forced-startup-and-restart-2026-11-22-summary.md)): register 13017 is a
switch on P022 as on P020 and P023 (left standby 163 s, Running 208 s, back 17 s after 0x55), and a
restart needs one start command: the night boot waits ~4.5 min in Standby before Starting, Running at
369 s, the same as with the engine's four re-sends. `register-13017.md`, `register-13000.md`,
`installation-gerd.md` and the P022 page say so; the code grants the switch on P022 and stops
re-sending into Standby.

## [2026-11-22] ingested | sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4

gerd's fourth cable reading, downloaded from his own Home Assistant
([the source](sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4-summary.md)): the kept capability run of 2026-11-21 evening and the
plausibility checks over 1706 polls; every established check matches, export-side checks still wait.

## [2026-11-22] updated | auto repeat runs the forced startup; a stuck daily counter is named

`capability-test.md` and `register-13017.md`: auto repeat runs the forced startup mode by itself
in low-SoC standby until a kept run has established it, with no option of its own. A new readings
check, *daily counters keep up with the totals*, names a daily counter that stands still while its
lifetime counter rises 1 kWh -- what #797 reports, and what the pair checks cannot see, since their
trails start only when the daily counter steps (`doc/capability_tests.md`).

## [2026-11-22] ingested | sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-21

peter_sm's twenty-third reading, posted by Korsberg to #786
([the source](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-21-summary.md)).
Its run of 2026-11-18 after dark ended in **outcome 5**, the one code that means a house may be
left changed, and on reading it is a false alarm: every setting read back, no poll was refused,
and the restart's "the link dropped" is an inverter that stayed in Standby with its pack at 1.0 %,
under the 5 % minimum, as it would have without the test. The plausibility section's running
states (154 Running to 57 Standby over the following three days) show it ran again.
`installation-peter-sm.md`, `register-13000.md`, `capability-test.md` and the 33213 query (now
thirteen of thirteen, with the eleventh and twelfth it was missing) say so.

## [2026-11-23] updated | device-wallbox

How a plugged-in car is told: the control pilot's three bands, from the readings at gerd, behind the
new binary sensor *Car connected*. The pilot while the wallbox is disabled is unmeasured and asked for
in `devices-wanted.md`.

## [2026-11-23] changed | register-13017

Its switch is *Low-SoC standby* now, on where the inverter may sleep (`0x55`, the factory 0) and off where
it stays awake (`0xAA`): the measurements show a state, not a wake. A new entity; the old one is removed.
Unmeasured: `0xAA` written while the inverter still runs, before the battery is low.

## [2026-11-23] changed | capability-test

Auto repeat's fixed 30-minute slots became a wait by what the last run settled, and the minimum SoC and
backup reserve readbacks wait for a battery above 15 %. At mkaiser's on 2026-11-22 seventeen runs were due
for those two alone, at 0 to 3.7 %, where they have no safe probe value, and none settled a check.

## [2026-11-23] ingested | sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2

GalKar's second reading (#786), a capability test while exporting in daylight
([the source](sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)). Word 125 to 13074 held export at 106.5 W, so **P071 stores the word as
handed**, by one watched limit; `register-13074.md`, which called P071 undetermined, the P071 and SH-T pages and
`installation-galkar.md` say so, with what is not exact (no readback, 13088 at 0.5 %). Outcome 5 on 33208, a
busy dongle's refusal of the value held.

## [2026-11-23] ingested | sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6

The maintainer's completed auto-repeat collection, 56 of 56 over 26 runs ([the source](sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6-summary.md)).
New on P020: 13059 refuses 51 %, the export limit holds, the forced discharge acts. `installation-mkaiser.md`
and the P020 page say so.

## [2026-11-24] ingested | gerd-wallbox-2026-11-24

A morning at gerd's from his own Home Assistant ([the source](sources/gerd-wallbox-2026-11-24-summary.md)): the managed test passed there, grid
purchase chooses the phases in PV surplus and no block word does, Plug&Play decides a plug-in. The wallbox and phases
pages and both queries say so.

## [2026-11-24] updated | mkaiser-import-limit-pv-2026-11-07

The run's second half already had PV above the load with a bracket after the cap (PV ~1.05-1.1 kW, load ~0.6 kW).
`register-32998.md` and the summary say so; T001 is closed on it.

## [2026-11-24] ingested | four readings of swo14's cluster

Host and slave, without and with the car charging (#786): [host](sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3-summary.md), [host, car](sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md),
[slave](sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-summary.md), [slave, car](sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-2-summary.md). The slave's second run ended in
**outcome 5** and nothing is left changed; a query opened on a slave mirroring the master's EMS mode. 13022 is signed on
01011.95.03, which overturns "never signed". Two cluster masters now miss the export limit under a manufactured
discharge. The earlier host page's "communication module: none fitted" is corrected: both inverters have a WiNet-S.

## [2026-11-24] ingested | fwitten-import-limit-cluster-2026-11-24

32998 at fwitten's cluster, over the cable, on the master, the slave and both, under 1250 W and 3601 W
forced charges ([the source](sources/fwitten-import-limit-cluster-2026-11-24-summary.md)): four caps, each read back, none held. The register, installation, P023 and SH-RT
pages and the forced-charge query say so; a slave's 32998 is no longer unmeasured.

## [2026-11-24] ingested | fwitten-cluster-mirror-2026-11-24

A cluster slave's 13050 follows the master's on P023, and 33500 tells a cluster member from a lone inverter
([the source](sources/fwitten-cluster-mirror-2026-11-24-summary.md)). The query is answered, `register-33500.md` is new.

## [2026-11-24] updated | register-13074: a skipped readback still asks the write scale

With the readback of 13074 skipped and feed-in limitation off, the capability test left the scale unasked and
divided by ten (T088, measured at swo14). It now lifts the mode for the probe, on the same leave as the readback;
the export check's revision is 2, so a kept verdict is asked again.

## [2026-11-24] ingested | cluster-mode-33500-reads-2026-11-24

33500-33502 at three houses, cable and WiNet-S ([the source](sources/cluster-mode-33500-reads-2026-11-24-summary.md)). The register dumps compared for T090: backup mode
(13075, and 33000 with it) fits the import limit's failures as well as a cluster does; `register-32998.md` and the query say so.

## [2026-11-24] ingested | mkaiser-import-limit-backup-mode-2026-11-24

Backup mode, the other thing both failing clusters share, does not stop the import limit at mkaiser's lone SH10RT
([the source](sources/mkaiser-import-limit-backup-mode-2026-11-24-summary.md)): it held with 13075 on as off. `register-32998.md` and the query say so.

## [2026-11-24] changed | register-32998

A cluster member (33500 = 0xAA) is no longer offered the number; the page says so.

## [2026-11-24] ingested | cluster-mode-33500-two-words-2026-11-24

33500-33502 in one request, cable and WiNet-S ([the source](sources/cluster-mode-33500-two-words-2026-11-24-summary.md)); `register-33500.md` says so.

## [2026-11-24] changed | is-battery-power-firmware-dependent

The fallback reads 13022 as two's complement on 01011.95.03; the page says so.

## [2026-11-24] ingested | cluster-mode-33500-bar12-2026-11-24

bar12's 33500 ([the source](sources/cluster-mode-33500-bar12-2026-11-24-summary.md)); `register-33500.md` has a third lone inverter.

## [2026-11-24] changed | capability-test-restore

A second capability test in a cluster is refused; the page says so.

## [2026-11-24] ingested | github-ulfben-cluster-2026-11-24

ulfben's plant, the third import-limit failure, is a cluster by the owner's posts ([the source](sources/github-ulfben-cluster-2026-11-24-summary.md)); the register page and the query say so.

## [2026-11-24] changed | energy-history

The yearly slots against the lifetime counters, over the committed diagnoses: PV and export carry the same excess at six inverters, direct consumption none; the page says so.

## [2026-11-25] ingested | gerd-entity-id-switch-2026-11-25

The switch to device-scoped ids at gerd's ([the source](sources/gerd-entity-id-switch-2026-11-25-summary.md)); `legacy-id-adoption.md` and the migration source have the cause of the `_2` ids corrected.

## [2026-11-25] ingested | gerd-entity-id-switch-followup-2026-11-25

Older restarts in joined sums ([the source](sources/gerd-entity-id-switch-followup-2026-11-25-summary.md)); the switch's open points are answered there.

## [2026-11-25] changed | legacy-id-adoption

The switch moves an adopted id with a number on it; the page says so.

## [2026-11-25] opened | can evcc drive a managed wallbox through Home Assistant

A query for what `doc/evcc.md` claims and nobody has watched. No measurement was taken.

## [2026-11-25] ingested | firetribe's SH6.0RT-V112 on P023, second cable reading (#786)

The first capability test on this model ([the source](sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)). 13074 is 10 W per count, not 0.1 % of the rating; the discharge windows obey on P023,
so it joins `CONFIRMED_ON_FIRMWARE`; the import limit holds there with backup mode on. The forced charge verdict is spoiled by a charge the run did not command.

## [2026-11-26] ingested | mkaiser-t096-recheck-2026-11-26

Two runs at mkaiser's SH10RT with the established checks included ([the source](sources/mkaiser-t096-recheck-2026-11-26-summary.md)): the forced
discharge (1252 W for 1250 W) and the charge ceiling (69 % stopped 4499 W) act on P020. The 2026-11-25 discharge miss ran at 8.8 % with the
minimum at 0 %, where the pack keeps a floor of its own; the capability test now asks for a discharge only above 15 %. Updated P020,
installation-mkaiser, capability-test.

## [2026-11-26] ingested | daily-reset-midnight-2026-11-26

The daily consumed energy's `last_reset` through a midnight at mkaiser's and gerd's, and one restart at gerd's
([the source](sources/daily-reset-midnight-2026-11-26-summary.md)): set once, in the poll where the five counters fell together; the
statistics' change over the new day equals the state, with no negative hour; a restart kept it. Updated device-sh-rt.

## [2026-11-26] queried | what register 5639 reads across the diagnoses

Every house with a pack reads a non-zero capacity at 5639, both BYD packs included; only the maintainer's Pylontech Force H1 and
battery-less inverters read 0. So 0 is no reading there, and the owner can enter a capacity in the options instead (T098).
Updated zero-means-absent, installation-mkaiser.

## [2026-11-26] ingested | mkaiser-t007-spacing-2026-11-26

Auto repeat's spacing at mkaiser's SH10RT, five runs from 15:49 to 17:32 CET ([the source](sources/mkaiser-t007-spacing-2026-11-26-summary.md)):
5 min after a run that settled something, 30 after a vain one (shortened once by a newly possible check), 60 after the
second, and the house deciding after sunset. *Next attempt* kept the later time through the shortening; it now names the
earlier start. Not seen: an unshortened 30 min wait, the SoC readbacks' 15 % rule. Updated capability-test, installation-mkaiser.

## [2026-11-26] ingested | cross-reference-evcc-2026-11-26

evcc's Sungrow wallbox driver read again at `49b5a8d10`, after a maintainer's colleague reported evcc switching their
standalone AC22E-01 between one and three phases ([the source](sources/cross-reference-evcc-2026-11-26-summary.md)):
holding 21204 written with the charge stopped, input 21270 read back, nothing new in the map; evcc has no TLS, so it
reaches unit 248 over RS485 or plain Modbus TCP, not port 516. Consistent with 21204 not taking on gerd's managed wallbox. Updated
managed-wallbox-phases, device-wallbox, cross-reference-evcc.

## [2026-11-26] ingested | mppt-energy-days-2026-11-26

*MPPTn energy* against *Daily PV generation* over 2026-11-21 to 11-26 at mkaiser's SH10RT (P020) and gerd's SH8.0RT-V112
(P022), both on the cable ([the source](sources/mppt-energy-days-2026-11-26-summary.md)): 0.992 over five days and 0.985 over
six. 13002 follows the integral of 5017 within 0.4 % at mkaiser's, so it counts DC, and it equals the sum of its three PV
splits; the shortfall is in V x I against 5017, not in the polling. Updated device-sh-rt, installation-mkaiser,
installation-gerd and the 2026-11-21 source, whose DC-or-AC question this settles.

## [2026-11-28] corrected | concept pages against the code

The concept pages that name modules, functions and files, checked against them (T100, the documents pass). A diagnosis
publishes the MAC prefix as the document's `mac_vendor_prefix` field; there is no `network_names.mac_vendor_prefix`. The
dated "since" phrasing went from the readings check's revision, the tracker rule, the midnight check's clocks and the
switch's handling of a numbered id. legacy-slot says the options flow measures again only for a slot stored as `None`;
it also measures for an absent key (`custom_components/sungrow_modbus/config_flow.py`, `SungrowOptionsFlow._async_slot`), which is a hard-constraint question for
the maintainer, so the page was left as it is. Updated telling-a-proxy-from-the-inverter, legacy-id-adoption,
capability-test.

## [2026-11-28] corrected | code that breaks the concept pages' rules

The code review's open findings (T101-T104, T109, T112 in `Todo.md`) said on the pages whose rules the code
breaks, as the ingest rule asks for a contradiction: capability-test-restore (a restore cut short by a fourth
cancel, a lost stop answer, a failed flush; 13074's probe; snapshots not on disk or left behind), legacy-slot
(an absent key measured again), failed-read-is-not-refusal (busy answers and a unit-2 timeout). Found from the
source, not on hardware; the pages' rules stand as the intended behaviour.

## [2026-11-28] ingested | nicklas-la's SG15RT (#786)

nicklas-la's SG15RT, no battery, read through its WiNet-S from Home Assistant's diagnosis entry at night with the
panels under snow ([the source](sources/sg15rt-3p-nicklas-la-anon-404658-summary.md)). Type code `0x2435`, the
SG10RT's BERYL-S firmware; the SG read block answers through the dongle as on the SG10RT; holding 5007 / 5008 read the
power limitation on at 110.0 %, where every other SG read 100.0 %. Every tracker and the meter block read 0, so the
SG15RT's tracker count of 2 stays unmeasured. The owner answered *direct LAN*; the mDNS record marks the address read
as the WiNet-S. New page installation-nicklas-la; updated device-sg-rt, does-a-winet-s-advertise-over-mdns.

## [2026-11-28] corrected | T103 and T104 fixed in the code

The shortfalls these two tasks named are gone from capability-test-restore and failed-read-is-not-refusal. The managed
wallbox test asks a 0x04 or 0x06 again and believes a refusal only when every ask was refused and a read after each
answered, as `export_scale._ask` does; the field script's scan writes such an answer down as unsettled and goes on past a
timeout. The CLI's inverter snapshot is fsynced before the first write, a stopped wallbox run that put everything back
leaves no snapshot, and removing a wallbox entry removes its snapshot store. Found from the source, not on hardware.


## [2026-11-28] corrected | addresses held to stand-ins

[Serial anonymization](concepts/serial-anonymization.md): `tests/test_no_real_addresses.py` now holds every
private-range address in the tree to a list of stand-ins, and the diagnosis summary no longer prints the host
(`<host>` in the run-later command, the last two octets for an unreadable port). Four test addresses that could not be
traced to an invention moved to `192.0.2.0/24`.

## [2026-11-28] ingested | the SG's, iHomeManager's and Logger's documented controls

`raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`, from SG protocol V1.1.58, iHomeManager V1.0.2
and Logger 1.0.2.9, for the capability tests T119-T121. The SG's 5006 is Start/Stop and reads 0xCF in all
four SG diagnoses; the SG15RT's 110 % limit reads 16.5 kW at 5039. The SG device pages, the iHomeManager's
and the Logger's say what each documents as writable.

## [2026-11-28] updated | the SG is written by its capability test

The SG-RS page and the bleughb power limitation source now say the integration writes an SG's 5006-5008
only in its capability test, with the owner's leave (`src/sungrow_modbus/string_inverter/capability_test.py`);
nothing is watched until an SG owner runs it.

## [2026-11-29] ingested | gerd's wallbox uncoupled, tested standalone, coupled again

`raw/gerd-wallbox-uncoupling-2026-11-29.md` (T122, on site and over the VPN). The wallbox has no RS485 link; the
coupling is the inverter's *Charger access port*, the new [register 33539](entities/register-33539.md) page (161
RS485-1, 162 RS485-2, 85 Off), which the bigz2012, peter-sm and firetribe dumps read as 85. Unit 3 through the WiNet-S
answers only on RS485-1. Standalone, five runs wrote 21203 and 21204 over TLS without the car following, all exit 5;
a new open query, [what a wallbox does without its inverter](queries/what-does-a-wallbox-do-without-its-inverter.md).
Updated [the wallbox](entities/device-wallbox.md) (33539 tells a coupled wallbox; 21314 read 3 idle, unlike earlier
readings), [gerd](entities/installation-gerd.md), [the phase query](queries/can-a-managed-wallbox-be-set-to-one-phase.md)
and [a managed wallbox's phases](concepts/managed-wallbox-phases.md).

## [2026-11-29] built | register 33539 tells a coupled wallbox

T123: the integration reads [register 33539](entities/register-33539.md) with the EV charger block. A port (161, 162)
grants `Capability.EV_CHARGER_PORT`, which `has_wallbox` counts, so an inverter on its LAN cable gets the EV charger
controls without a wallbox entry named; a port or a wallbox at unit 3 behind the WiNet-S make the diagnosis say
*managed* ahead of the 21203 inference, and Off stops the managed test before it writes. Updated
[the wallbox](entities/device-wallbox.md).

## [2026-11-29] updated | a forced charge into a battery already charging is not measured

T094: the forced charge and discharge answer "not measured" when the battery already stood at or above the
command and held there, and their revisions are raised to 2, so firetribe's established `NO_EFFECT` is asked
again. Updated [the capability test](concepts/capability-test.md) and
[firetribe's run](sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md).

## [2026-11-29] decided | every RFC 1918 address may stand in the tree

T105: the maintainer allowed every address in 10/8, 172.16/12 and 192.168/16; the address guard now watches only
link-local and carrier-grade addresses, and its list of exceptions is empty. Updated
[serial anonymization](concepts/serial-anonymization.md).

## [2026-11-29] ingested | firetribe's SH6.0RT-V112, third cable reading: eight runs

[The reading](sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md),
#786: the forced charge (1248 W for 1250 W) and discharge (1251 W), the export limit's effect and the charge ceiling
did as told on P023, nothing left unrestored. Every plausibility check matched but the battery level, which fell
while 1 kWh went in, twice: [an open query](queries/does-the-battery-level-fall-while-charging-near-empty.md).
Updated [firetribe](entities/installation-firetribe.md), [the SH-RT](entities/device-sh-rt.md),
[13052](entities/register-13052.md), [13074](entities/register-13074.md) and
[the capability test](concepts/capability-test.md), whose T094 case now has its kept verdict.

## [2026-11-29] ingested | Omar's SH10T on P041: two capability tests, outcome 5

[The diagnosis](sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-direct-lan-summary.md), #786,
through a WiNet-S2 behind a proxy. New [P041](entities/firmware-pearl-h-b001-v001-p041.md): 13074 stored as handed;
the battery's live ceiling enforced on [33047, 33048](entities/register-33047-and-33048.md) and 13052, so the house's
15000 W and 5000 W could not be written back (run 1's outcome 5; run 2 left them alone); run 2's outcome 5 is
[33209](entities/register-33209.md), refused as on P066 and P071. New [Omar](entities/installation-omar.md); updated
[the SH-T](entities/device-sh-t.md), [13052](entities/register-13052.md), [13074](entities/register-13074.md) and
[33539](entities/register-33539.md) (0xFFFF). The iHomeManager entry's download carried no diagnosis.

## [2026-11-29] ingested | Omar's AC22E-01 over TLS

[The diagnosis](sources/ac22e01-omar-anon-811635-wallbox-tls-summary.md), #786: the third AC22E-01 on
`LE-01.1E1.001.901.25`; control pilot against status matched over a day; cabled but reachable only over WLAN, and
not coupled to the inverter. Updated [the wallbox](entities/device-wallbox.md).

## [2026-11-29] ingested | an SH15T through an iHomeManager, anonymous

[The diagnosis](sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md), #786, a
diagnostics download from 0.1.0a43: through the iHomeManager the inverter answered with no identity and zeros at
night, its rating, capacity and pack right. Narrows "not a gateway" on [the iHomeManager](entities/device-ihomemanager.md);
updated [the SH-T](entities/device-sh-t.md).

## [2026-11-30] updated | nicklas-la's SG15RT has two MPPTs

The owner reports four strings on two MPPTs (#786), the 2 `MPPT_COUNTS` already gives the SG15RT; the read-only
diagnosis was all they found in Home Assistant. Updated [installation nicklas-la](entities/installation-nicklas-la.md).

## [2026-11-30] updated | a dongle restore leaves alone what was only sent its own word

From Omar's two exit 5 runs (#786): the upper-bound check no longer writes a control preflight left out as
unrestorable, and a restore through a WiNet-S leaves alone a register the run sent only its own word. Updated
[the restore](concepts/capability-test-restore.md).

## [2026-11-30] updated | the repair works from a change log

The leftover holds only what a run may still have changed and is cut down as each field goes back; what
the device refuses can be kept as the owner's. Updated [the restore](concepts/capability-test-restore.md).

## [2026-11-30] updated | the iHomeManager has a capability test, the SG and it auto repeat

The iHomeManager's two limitation readbacks are built, writing only from a documented state with the
limitation off; an SG and an iHomeManager now repeat their tests. Updated
[iHomeManager](entities/device-ihomemanager.md).

## [2026-11-30] updated | the restore's last gaps from the code review are closed

No number of cancellations cuts a restore short, a stop whose answer was lost still gets its start, a failed
snapshot save during the restore no longer ends it, and 13074's probe puts 13087 back on every path; a restart
finishes the restore within Home Assistant's 100 s. Updated [the restore](concepts/capability-test-restore.md).

## [2026-11-30] updated | the maintainer's review of the documented-device engine's restore

A run cancelled in its restore is cancelled once the restore is done, in the documented engine and the managed
wallbox test as in the hybrid's; only a word that changes the device is sent; a leftover stopped device is the
repair's, never written at setup; an unproven readback is judged by effect. Updated
[the restore](concepts/capability-test-restore.md).


## [2026-11-30] updated | llmwiki v1.1.0, the schema split into a core and schema/

The wiki follows llmwiki v1.1.0 (`@llmwiki/core` 0.1.2, unchanged): the index, log and frontmatter
formats and the lint rules are as before; `wiki_fix` and `wiki_delete_page` are new. The schema is a
short core in `.wiki/AGENTS.md`, read at session start, and its detail in `.wiki/schema/`.

## [2026-11-30] updated | the memory sweep's findings

From the agents' auto-memory (T-129 (Memory sweep)): a refusal by a closed connection, and repetition
as what tells it from contention, in `failed-read-is-not-refusal`; the wallbox's TLS port refusing
connections in quick succession in `device-wallbox`; Git history not rewritten for an old serial
fragment in `serial-anonymization`.

## [2026-11-30] updated | a charge window's rise confirms over a battery already charging

T-099 (Forced-charge 300 W floor): in `capability-test`, a clear rise confirms a forced-charging
window whatever charged before; the `WINDOW_START_W` floor now meets only a window that raised
nothing, and stays fixed rather than following the battery's estimated ceiling.

## [2026-11-30] updated | a lost readback in the write-path checks is inconclusive

T-127 (Code review round), unit *Capability test: running it*: in `capability-test`, an upper-bound
or window 2 check whose readback was lost now reads inconclusive; before, it read as a bound not
enforced or a mismatch, which the ledger keeps as established.

## [2026-12-01] updated | a check that saw nothing reports nothing

T-127 (Code review round), unit *Capability test: judging it*: in `capability-test`, the forced
startup check and the documented-device engine's start/stop no longer read a lost write or a wait
through lost reads as `NO_EFFECT`, and a busy answer (0x06) is no refusal there or in the import
limit's probe words. The revisions of forced startup, window 2 and the upper bounds were raised, so
each house measures them again.

## [2026-12-01] updated | the managed wallbox test restores a write whose answer was lost

T-127 (Code review round), units *Other devices*, *Library core* and the integration's setup and
entities: in `capability-test-restore`'s terms, the managed wallbox test (`wallbox/managed_test.py`)
and its Home Assistant driver decided whether to restore by the writes that were *answered*; a
first write that landed and lost its answer left the house changed with `restored` true. They now
decide by `touched`, recorded before each write, as every other engine does. A busy answer (0x06)
is no refusal in the standalone wallbox test, and the SG coordinator no longer counts a tier that
heard only busy answers as answered.

## [2026-12-01] updated | an empty leftover, a stopped run's repair, exit 5 on interrupt

T-127 (Code review round), units *Integration: diagnosis and capability test*, *Diagnosis scripts*,
*Generators and helpers* and *Dev, release and CI*: in `capability-test-restore`, a leftover whose run
moved nothing is dropped when read; an owner's stop that leaves a wallbox or documented device changed
raises its repair at once; the capability test's CLI exits 5 on an interrupt only with a snapshot on
disk, and its `--restore` keeps the snapshot when the inverter is not seen running.

## [2026-12-01] updated | one restore shield; a busy block read is no layout evidence

T-135 (One restore shield): in `capability-test-restore`, the shield every restore runs behind is one
function, `src/sungrow_modbus/shield.py`, where four copies were. T-144 (Busy block outcome): the block read
test records 0x06 as `answered busy`, kept out of the evidence `layout.py` is changed from, and `blocks.py`
advises `layout.py` only for what `block_test.findings` calls isolate. T-146 (Wallbox identify three-valued):
the diagnosis sweep no longer reports a TLS read the link lost as an unreadable WiNet-S port.

## [2026-12-01] updated | the maintainer's decisions, implemented

The decided tasks went in, each with its pages: T-110 (Unknown-transport runs) folds a run of unknown
transport with either ledger; T-134 (Restore order: SoC pair) names why 13087 goes back after 13074;
T-136 (Wallbox stop as decade) reads a stop as a decade only first and into standby or suspended by the
charge point; T-137 (Pack probe evidence) and T-147 (Generator lost reads) record refusals and lost reads
apart, name an unproven battery `battery-unknown`, and keep a lost read out of the firmware differences
(document schema 31); T-138 (Export scale key) keys 13074's write scale on both firmware strings;
T-139 (Owner writes and tests) and T-140 (Setup checks the serial) in `doc/architecture.md`; T-145
(Restore without full poll) in `capability-test-restore`; T-074 (Energy sums after gap) in
`legacy-id-adoption`.

## [2026-12-01] updated | Home Assistant documents carry the pack evidence

T-149 (Pack evidence follow-ups), decided by the maintainer: setup's pack search keeps what units 200
and 2 answered (`battery.search_units`), and the integration's diagnosis document publishes it as the
pack units' probe states, so a refusal at both can name a third-party pack there too
(`failed-read-is-not-refusal`). Gateway exceptions stay refusals until a diagnosis shows 0x0B.

## [2026-12-01] ingested | mkaiser's pack units, and the filename stops naming third-party packs

T-149 (Pack evidence follow-ups)'s live check: without an SBR the maintainer's SH10RT drops the
connection at units 200 and 2 instead of refusing (`mkaiser-pack-units-2026-12-01`). Decided by the
maintainer: `battery-thirdparty` is no longer a filename word, and the Home Assistant pack-search
evidence added earlier today is removed again; the wanted list counts third-party packs from the
owners' answers (`failed-read-is-not-refusal`, `installation-mkaiser`).

## [2026-12-02] ingested | Mike Grant's SH15T on P067 (#786)

The first capability test on P067 (`sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan`),
31 runs through a WiNet-S2: the PV cut acts on P067 (now in `CONFIRMED_ON_FIRMWARE`), and so do the forced
charge and discharge, the discharge windows and a restart. Writes 100 W over the battery's ceiling to 33047,
33048 and 13052 are taken there, where P041 refuses them; 13074 stores as handed by the no-op probe; 33209
refuses every write. The first run's outcome 5: it wrote 33047/33048's upper bound over a house value of
30000/15000 W, which could not be written back. Pages: `installation-mike-grant`,
`firmware-pearl-h-b000-v000-p067`, `device-sh-t`, `register-31211`, `register-13074`, `register-13052`,
`register-33047-and-33048`, `register-33209`.

## [2026-12-02] updated | the discharge windows confirmed on P067; 33209 against the protocol

Decided with the maintainer: P067 joins `DISCHARGE_SCHEDULE_CONTROL` on Mike Grant's watched
window (1889 W, 0 W, 1996 W) through a WiNet-S2, the behaviour standing in for the readback a
dongle cannot give. Cross-checked against Sungrow's protocol, which lists the forced-charging
block for the SH-T while every SH-T firmware refuses 33209: T-155 (Forced-charging schedule gate).
Pages: `capability-test`, `firmware-pearl-h-b000-v000-p067`, `register-33209`.

## [2026-12-02] updated | auto repeat stops writing what it cannot settle

T-154 (Stop futile dongle retries): a run started by auto repeat now also leaves out every check
`ledger.futile` names, tried three times in vain or noted as waiting cannot change it, and an
upper bound taken through a known dongle is noted so the first time. Pages: `capability-test`.


## [2026-12-02] decided | LAN addresses stay in Git history

T-111 (Addresses in history): the private-range addresses old test fixtures carried, one other
owner's network among them, are not rewritten out of history, and that owner is not told; the
tree carries stand-ins only, as for the wallbox serial prefix. Pages: `serial-anonymization`.

## [2026-12-02] decided | four installations' addresses may be published

The maintainer cleared the plain device addresses of the installations mkaiser, gerd, fwitten and
bar12 for anything tracked; every other owner's address, and every serial, stays a stand-in.
Pages: `serial-anonymization`; the rule in `AGENTS.md` and `.wiki/AGENTS.md`.

## [2026-12-02] fixed | no page links the index

llmwiki's lint counts only pages as link targets, never `index.md` or
`log.md`, so the links to the index in [the SH-RT](entities/device-sh-rt.md)
and [the capability test](concepts/capability-test.md) were broken links
there while `tests/test_wiki.py` passed them. Both name the index in
backticks now, and the test applies llmwiki's rule (`.wiki/schema/lint.md`).

## [2026-12-03] ingested | Mike Grant's schedules set in iSolarCloud

Two read-only readings of Mike Grant's SH15T on P067 through a WiNet-S2 (#786), taken after the
owner set a forced-charging window (03:00-03:30, 20 %, every day) and moved the discharge window in
the app. The forced-charging schedule lands in 33208-33214, in the layout the integration reads,
though every Modbus write to 33209 there is refused; the app's discharge window is written to the
weekday and the weekend block alike, window 2 zeroed. The change took minutes to reach the
inverter. The backup reserve 13100 moved from 5 % to 60 % unexplained; holding 33001 mirrors it in
every diagnosis. Evidence for T-155 (Forced-charging schedule gate). Pages: `register-33209`,
`firmware-pearl-h-b000-v000-p067`, `installation-mike-grant`, `device-sh-t`.

## [2026-12-03] measured | block writes to the schedules at mkaiser's SH10RT

Asked by the maintainer for T-155 (Forced-charging schedule gate): on P020, function 0x10 is taken
on 33209 alone, 33208-33219 and 33151-33158, as 0x06 is, and 33209 takes 0 by either. A refused block is taken in part: the words before the refused one are stored. The
charge window check now leaves 33209 alone where it reads 1, and writes it its own word by 0x06 and,
refused, by 0x10. Pages: `register-33209`, `capability-test`, `installation-mkaiser`.

## [2026-12-03] ingested | nicklas-la's SG15RT across a recorded sunny day

nicklas-la's diagnostics download on #786: the diagnosis section, read after sunset, committed as
`sg15rt-3p-nicklas-la-anon-404658-2.json`, and the day's recording taken into
`raw/nicklas-la-sg15rt-recording-2026-12-03.md`. MPPT1 and MPPT2 produce and MPPT3-12 read 0 all day,
which measures the SG15RT's two trackers; the peak, 1058 W, stayed under the extended test's 20 %
floor, so the power limitation is still unwatched on any SG. Pages: `installation-nicklas-la`,
`device-sg-rt`, two source pages.

## [2026-12-03] changed | the SG's limit check judges half the output, not a share of the rating

The maintainer's decision after nicklas-la's recorded day: the power limitation check waited for
output over 20 % of the rating, which a northern winter never reaches. It now writes half the output
from 400 W and 4 % of the rating, and keeps a CONFIRMED only if the output rises again once the
limit is put back, so a cloud falling with the limit reads INCONCLUSIVE. Pages: `device-sg-rt`,
`installation-nicklas-la`, the recording's source page.

## [2026-12-04] ingested | nicklas-la's SG15RT across a second recorded day

nicklas-la's diagnostics download on 0.1.65 (#786): the reading after sunset committed as
`sg15rt-3p-nicklas-la-anon-404658-3.json`, the day's recording taken into
`raw/nicklas-la-sg15rt-recording-2026-12-04.md`. Two trackers again; peak 1273 W, 8.5 % of the
rating, so 0.1.65's 20 % floor kept the limitation check from running. Pages:
`installation-nicklas-la`, two source pages.

## [2026-12-04] ingested | Mike Grant's capability test on 0.1.65

Mike Grant's SH15T on P067 through a WiNet-S2 (#786), one run with the restart and the app's
forced charging off. 33209's own word is refused by 0x10 as by 0x06, and 33210 refuses the check's
start hour and the restore's original 3: outcome 5 on 33210, the first time a schedule time was
tried on PEARL. Six writes taken in the first run were refused with 0x04 in this one, a read of
13074 too, while their restores were taken: a busy dongle. The backup reserve's move to 60 % was
the owner's. Evidence for T-155 (Forced-charging schedule gate). Pages: `register-33209`,
`firmware-pearl-h-b000-v000-p067`, `installation-mike-grant`, one source page.

## [2026-12-04] changed | the forced-charging schedule is gated, and a dongle's 0x04 settles nothing

The maintainer's decision on T-155 (Forced-charging schedule gate) after Mike Grant's run on
0.1.65: the schedule's controls need `FORCED_CHARGING_CONTROL`, confirmed on P020, P022 and P023,
and every inverter that answers the schedule gets it read only, as two window sensors, their targets
and two flags. The capability test still tries the window everywhere, but stops where 33209 refuses
its own word by 0x06 and 0x10, so it writes no time it cannot put back. The feature report reads a
write refused with 0x04 or 0x06 through a dongle as inconclusive. Pages: `register-33209`,
`firmware-gating`, `failed-read-is-not-refusal`.

## [2026-12-05] corrected | nicklas-la's second day had the half-output check

0.1.65, published 2026-12-03 18:45 UTC, already carries the SG limitation check's half-output rule,
so the 2026-12-04 ingest was wrong to say its 20 % floor kept the check from running: output passed
600 W for four hours, and the download holds no capability test result. Whether a run was started
is a query for the owner. `raw/nicklas-la-sg15rt-recording-2026-12-04.md` keeps the wrong sentence,
as raw notes are immutable; the recording's source page says so. Pages: `installation-nicklas-la`,
the recording's source page.

## [2026-12-05] ingested | Omar's SH10T, second reading, read only

Omar's SH10T on P041 through its WiNet-S2 (#786), with three days of readings checks and a log. With
this entry's polling held off no block came and went, where twelve holding blocks did on 2026-11-29:
the busy dongle, as the log with the entry polling again shows. 33209 reads its original 1, so the
first reading's outcome 5 left nothing changed there. 13023 read 0.0 % at a pack SoC and minimum of
8 %, the SoC window on an SH-T. Running state 0x4001 (Emergency Charging) seen for the first time.
The owner reports every control unavailable at times on the control dashboard: for the maintainer.
Pages: `installation-omar`, `firmware-pearl-h-b001-v001-p041`, `register-13023`,
`does-a-busy-winet-s-refuse-with-0x04`, one source page.

## [2026-12-05] evaluated | Omar's second SH10T reading against the code

The control dashboard's *unavailable* is the busy WiNet-S's 0x04 on `fast_holding`: one refusal puts
the component in `UpdateReport.failed`, which takes every control on it unavailable until the next
good poll, though the value is kept. The readings check's midnight sentence names a clock offset
that is only the clock block's 600 s poll. The wallbox is offered as an entry of its own, as
designed. Pages: the source page.

## [2026-12-06] changed | a busy dongle's 0x04 no longer takes a control away; the midnight clock is advanced

From Omar's second SH10T reading (#786). A component that has answered before keeps its entities on
their last value through `UNSETTLED_POLLS` polls in a row of 0x04 or 0x06, on every coordinator;
any other failure still takes them away at once (T-159 (Busy-dongle availability)). The readings
check's midnight sentence advances the inverter's clock, read every 600 s, to the poll it judges,
so a stale reading is no longer printed as an offset between the clocks (T-160 (Midnight clock
staleness)). Pages: `does-a-busy-winet-s-refuse-with-0x04`, Omar's second source page.

## [2026-12-06] changed | a check puts back what it sent, not what answered

Code review of the capability test's running half. The readback walk, the lift of 13087 for
13074's probe, window 2 and the upper bounds put the snapshot's word back straight after their
own write only when that write answered; a lost answer may have landed, and then sat in the
house until the final restore. Each now puts back whatever the answer was. Pages:
`capability-test-restore`.

## [2026-12-06] changed | migration docs: no adopted entity changes its InfluxDB measurement

Doc review of the migration unit. The InfluxDB guide said *Daily consumed energy (filtered)*
had no unit in the YAML package; a `filter` sensor takes its source's unit, so it wrote `kWh`
then too, and no adopted entity changes measurement. The helper's InfluxDB 1.x `sed` required a
comma after the `entity_id` tag, which with Home Assistant's own tags alone is the last tag and
ends in a space, so it rewrote nothing; it now takes either. Pages: `legacy-id-adoption`.

## [2026-12-06] changed | a capacity of 0 reads unknown, and the Energy dashboard takes none

T-158 (Battery capacity row live), on Home Assistant 2026.12 and the simulator. With 5639 at 0
the capacity sensor reads *unknown*; the Energy dashboard, given it as `entity_capacity`, takes
no capacity and validates clean. Its sensor list offers every kWh sensor, so the owner picks by
name (`doc/energy_dashboard.md`). Pages: `zero-means-absent`.

## [2026-12-06] changed | a wallbox's other masked blocks get a short stand-in

T-161 (Masked block stand-ins), for T-040 (Wallbox unit identity). Document schema 32 adds
`wallbox.masked_stand_ins`: an eight-digit stand-in for input 21211-21214 and holding
21250-21259, keyed like the dump, from both the terminal diagnosis and Home Assistant's dump.
Two documents now say whether a block identifies the unit; the documents before 32 cannot, as
their words are gone. Pages: `serial-anonymization`.

## [2026-12-06] ingest | gerd's wallbox over TLS, the first document on schema 32

`ac22e01-gerd-anon-413469-wallbox-tls-3.json`, read by the maintainer over the container's
WireGuard tunnel, idle, on this tree's library. Verifies T-161 (Masked block stand-ins) on
hardware: `wallbox.masked_stand_ins` carries both blocks, their words `null`, the serial's
stand-in unchanged. The first of the two readings T-040 (Wallbox unit identity) needs. The
closing line names the inverter for a wallbox's dropped connections (`probe.py`). Pages: the
source page, `installation-gerd`.

## [2026-12-06] ingest | anonymous SH10RT on B001.V000.P023, direct LAN, with capability test

`sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan.json`, read from
Home Assistant diagnostics (schema 31) with a register dump, block read test (39/39 blocks, 0
reconnects), `export_scale` probe, schema-3 capability test (outcome 0), and plausibility block,
from #786. First original `SH10RT` (`0x0E03`) on `SAPPHIRE-H_B001.V000.P023`, completing the
`SH10RT, direct_lan` `P020` vs `P023` firmware pair. Confirms times-ten write scaling on 13074,
watched 1250 W export capping (`feed_in_ratio` 100.0 % → 12.5 %), discharge window control, and
that 13052 refuses 10100 W (`0x04`) while 33047/33048 store 10100 W. Owner comment also reports
1:1 writes on `SAPPHIRE-H_01011.95.07` prior to the upgrade. Pages: the source page,
`device-sh-rt`, `firmware-sapphire-h-b001-v000-p023`, `register-13052`, `register-13074`,
`register-33047-and-33048`.

## [2026-12-08] corrected | 32998 on the anonymous SH10RT is not known to be the owner's setting

The #803 ingest wrote that this SH10RT's 1000 (10.00 kW) on 32998 was set by its owner, and in
doing so dropped peter-sm, the exception whose owner does set it. Nothing in the document says who
set the 1000. `device-sh-rt` names both exceptions again, and `register-32998`'s table gains the
reading. Pages: `device-sh-rt`, `register-32998`.

## [2026-12-08] ingested | BiergitKraft's SH10T, second reading, 40 capability test runs

`sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2.json`, the
`data.diagnosis` section of a 0.1.65 download posted in #786 (schema 31, no dump). Through a WiNet-S2,
by the behavioural leg: the PV cut (1344 → 1 → 1338 W), forced startup at a low battery, the site import
limit (1190 W cap, 1787 → 1021 W) and the discharge windows (549.5 → 0 → 628 W) did as they were told,
so `CONFIRMED_ON_FIRMWARE` gains `PEARL-H_B001.V001.P038` for all four; forced startup is now also
confirmed from a diagnosis check (`tests/test_pv_generation_cut.py`). 33209 refused every write.
**The outcome 4 is not a device finding**: with 13074's scale undetermined at 0 W the run wrote 90 for
900 W and read 90 back through the dongle; P038's write scale stays unmeasured. The owner's 0x04 on the
forced-charging schedule came from 0.1.65's ungated controls, gated since 0.1.66. A Logger's VPP
heartbeat countdown, from another owner's screenshot, is recorded as a lead on 13080. Pages: the source
page, `installation-biergitkraft`, `firmware-pearl-h-b001-v001-p038`, `device-sh-t`, `register-13074`,
`register-13017`, `register-31211`, `register-32998`, `register-33209`, `capability-test`, the V1.1.17
query; `devices-wanted.md` rows 11 and 13 narrowed to SH-T firmware other than P038.

## [2026-12-08] changed | a 13074 readback at a guessed scale is not a finding; P038's forced discharge is open

T-162 (Undetermined export readback): where the export scale probe could not answer, leg B now
records a 13074 readback a decade off as *could not tell* (`UNDETERMINED_SCALE`), and `ledger.fold`
reads kept runs the same way; a run's outcome 4 stands only while one of its findings, measured with
current logic, still does. BiergitKraft's SH10T folds from 4 to 3. Reading that run again showed the
forced discharge did not act on P038 (the battery kept charging 2299 W under a 1250 W command), which
the first ingest had put down to an empty battery: corrected, and asked as a query. Pages:
`capability-test`, the BiergitKraft source page, `firmware-pearl-h-b001-v001-p038`, the new query.

## [2026-12-08] ingested | 13080 is the External EMS countdown

`mkaiser-ems-heartbeat-2026-12-08.md`, a read and two write tests on the maintainer's SH10RT (P020),
with the owner's leave: entering EMS mode 3 starts 13080 at 20 s, a write restarts it, it counts down
once a second, and at 0 the inverter puts 13050 back to 0 itself; outside mode 3 it reads 0 and holds
no write. The integration reads it as the diagnostic sensor `ems_heartbeat`. T-035 (Register 13080
meaning) answered. Pages: the source page, the new `register-13080`, the V1.1.17 query, the
BiergitKraft source page.

## [2026-12-08] changed | the export limit writes on firmware measured without 13250

From #802 (Tsopic): on `SAPPHIRE-H_01011.95.03`, whose `ABSENT_ON_FIRMWARE` entry skips 13250,
the export limit refused every write as "firmware not read yet". It now takes 2582 alone as the
identity there and stores the write scale with 13250 as None; a 13250 that only refused a read
still refuses the write. Pages: `firmware-gating`, `register-13074`.

## [2026-12-08] ingested | 95.07 on the anonymous SH10RT, from a #802 comment

The owner of the anonymous SH10RT (#803) reports in #802 that on `SAPPHIRE-H_01011.95.07` 13250
answered exception 0x02 and the export-scale probe stored 1, and that after the upgrade to P023 the
factor was measured again as 10. A report without a document: recorded on the source page and as a
report row in `register-13074`; 95.07 stays out of `ABSENT_ON_FIRMWARE`.

## [2026-12-09] changed | a cluster's slave is added to its master's load

The integration adds a master/slave cluster up on a *Site* device (T-057), on swo14's measurement that
a host's load power leaves the slave out. Pages: `external-generator`.

## [2026-12-10] ingested | Mike Grant's SH15T, fifth reading, four runs on 0.1.68

`sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5.json` (#786, schema 32). Everything put
back. The site import limit held (13339, 12132, 13366 W under 12720 W), so `CONFIRMED_ON_FIRMWARE` gains
`PEARL-H_B000.V000.P067` for it. 33210 reads the owner's 3: the fourth reading's outcome 5 had changed nothing. **The
forced discharge read 0 W at the backup reserve**, as in the fourth reading; set beside firetribe's and mkaiser's runs,
that is the new page `register-13100`, and T-167 (Forced discharge at reserve). The battery discharged 10687 W against
a computed ceiling of 2023 W, which is the charge limit: T-168 (Battery discharge ceiling). The midnight check's
"off by something else" is its own 0.5 kWh threshold: T-169 (Midnight import threshold). Pages: the source page,
`installation-mike-grant`, `firmware-pearl-h-b000-v000-p067`, `device-sh-t`, `register-32998`, `register-33209`,
`register-33047-and-33048`, `register-13100`, `capability-test`, the P038 query.

## [2026-12-10] ingested | nicklas-la's SG15RT, fourth and fifth readings and a third recorded day

`sg15rt-3p-nicklas-la-anon-404658-4.json` and `-5.json` (#786, schema 32), and
`raw/nicklas-la-sg15rt-recording-2026-12-08.md`. The power limitation is still unwatched. An SG's download leaves its kept
test runs out, so the absent results of this day and of 2026-12-04 say nothing: T-165 (SG download runs). Pages: the
three source pages, `installation-nicklas-la`, `device-sg-rt`.

## [2026-12-10] recorded | the SG-RT-P2 type codes, and Omar's wallbox link

From #786, without a document. kev-wegn's SG15RT-P2 answers `0x2445`, refused at setup; Sungrow's SG protocol V1.1.53
lists it with twelve more P2 codes: T-166 (SG-RT-P2 models). Omar's AC22E-01 is found only at its WLAN address, whose
link drops. Pages: `device-sg-rt`, `installation-omar`, the documents query.

## [2026-12-10] updated | what the readings of 2026-12-09 changed in the code

The forced discharge waits for the backup reserve (T-167 (Forced discharge at reserve)), a battery's discharge is bounded by the BMS's discharge
current (T-168 (Battery discharge ceiling)), the midnight check allows for what a house can have moved since (T-169 (Midnight import threshold)), an SG's and an
iHomeManager's download carry their kept runs (T-165 (SG download runs)), and the RT-P2 models are named (T-166 (SG-RT-P2 models)). Pages:
`capability-test`, `register-13100`, `register-33047-and-33048`, `device-sg-rt`, `installation-nicklas-la`.

## [2026-12-10] updated | an SBH takes its datasheet power

The maintainer's decision on T-168 (Battery discharge ceiling). The battery firmware string (13280) names the family, so an
SBH is granted `SUNGROW_BATTERY`; the capability test keeps the live limit for it, which P041 enforces. Pages:
`device-sbh-battery`, `device-sbr-battery`, `register-33047-and-33048`.

## [2026-12-10] updated | a restart is not asked of an inverter already asleep

T-079 (Night restart Standby). peter-sm's restart that "did not come back" read Standby 2 ms after the stop, so the inverter
slept before it; two other restarts there came back after dark at 0.0 % and 1.4 %. The capability test reads the running
state just before the stop, and a restart that ends in Standby names the state. The legacy slot's page now says which
entries an absent slot is the unsuffixed one for: T-109 (Entry without stored slot). Pages: `capability-test`, `register-13000`,
`installation-peter-sm`, `legacy-slot`.

## [2026-12-10] updated | an iHomeManager added by its address, and moved

T-170 (iHomeManager by address). Second report of an iHomeManager passing an inverter on (Jellyneck, no document). The address
form asks unit 247 too, and *Reconfigure* moves such an entry. Page: `device-ihomemanager`.

## [2026-12-10] updated | an inverter that did not come back raises its repair

T-079 (Night restart Standby). Home Assistant dropped the leftover of a run whose settings were all back and whose inverter was
not seen running, so the repair for it never came. It comes now, and goes by itself once the inverter runs. Standby at the
deadline stays outcome 5, the maintainer's decision. Page: `capability-test-restore`.

## [2026-12-10] updated | a wallbox added by its address, and a dead link named as one

T-172 (Wallbox by address). "The wallbox serial did not read" at Omar's (#786) was any lost first read, and the address
form never asked for a wallbox. Both changed; a typed address is not moved by an announcement. Pages: `device-wallbox`,
`installation-omar`.

## [2026-12-10] updated | the address alone finds an iHomeManager on any of its ports

T-173 (Address without port). The address form tries the ports nobody typed where nothing answers on the typed one. Page:
`device-ihomemanager`.

## [2026-12-10] updated | a slave is not offered its master's old ids under Configure either

Setup refused a slave the plain file's ids, the options flow only once the master had taken them. Both refuse now, unless a
recorded serial says the ids were the slave's. Page: `legacy-slot`.

## [2026-12-10] measured | the "RAK WiFi module" is a Sungrow WiFi dongle; its linking feature is removed

The stick beside the maintainer's inverter is Sungrow's own older WiFi dongle (label: model `WiFi`,
CMIIT ID `2019DP0025`, SUNGROW POWER SUPPLY; the EyeM4 generation before the WiNet-S), built on a
RAKwireless module — which is why it shows `rak_mini_server`, a `rakmodule-` hostname and `AC:1F:09`.
Its port-80 page is the RAK module's own, behind a vendor login: `admin`/`admin`, blank, `pw1111`,
`pw8888`, `root`/`root` and the device serial were all refused (401) over the LAN. Sungrow's config UI
is not on the LAN at all — it is at `11.11.11.1` over the dongle's own hotspot (`admin`/`pw1111` for
this generation). The integration's `rakmodule-` linking feature was removed: a cloud-only dongle with
no Modbus and a dead LAN login earned no place; the `AC:19:9F` inverter-port DHCP offer stays. Page:
`device-rak-wifi-module`. Code: `mac.py` (was `wifi_module.py`), `config_flow.py`.

## [2026-12-10] ingested | Daniel J's iHomeManager, the second unit

Posted to #786, read on 0.1.70, firmware `SV930.001.00.P023`. The same registers answer as on P020. Settled: 8157 is positive on
import; 8554 = 0 is not single phase; 8047, 8051 and 8052 hold the same undocumented values on both. Changed: T-042 (Second
iHomeManager diagnosis) done, T-006 (iHomeManager unmapped fields) unblocked, T-174 (iHomeManager protocol label) filed. Asked: whether a charger is there,
and an extended test. Pages: `device-ihomemanager`, `installation-daniel-j`, `what-does-an-ihomemanager-answer`.

## [2026-12-10] updated | an iHomeManager is named by its protocol number

T-174 (iHomeManager protocol label). The name made at setup read 8001-8002 high word first and said "protocol 0"; it says "AW0" now.
Page: the source page of Daniel J's iHomeManager.

## [2026-12-10] updated | an iHomeManager's forced charge, written and not run

T-120 (iHomeManager capability test). The library has a table for it, checked against a fake and the simulator only; the integration
does not load it until a recording shows what 8025 and 8026 hold outside compulsory mode. Page: `device-ihomemanager`.

## [2026-12-11] ingested | Daniel J's iHomeManager, the second reading

Posted to #786 in place of the first, read 67 minutes later on 0.1.70. Only live values differ. Settled: 8157's import sign holds
(the import counter rose 1.4 kWh beside 0.4-0.9 kW read); the owner has a Hager witty share and no Sungrow wallbox, so 8552 = 0,
8048 = 0xA0 and 8049 = 0x55 are the charger registers with none. Asked by the owner: whether the extended test risks anything.
Pages: `device-ihomemanager`, `installation-daniel-j`, both source pages.

## [2026-12-12] updated | a table of new and YAML ids for users

`doc/entity_ids.md`, generated by `scripts/helpers/review_names.py --ids`, lists every entity's new id beside the YAML package's,
the legacy-mode-only and the unported ones too. Asked for by the maintainer with T-058 (Renames outside HA). Page: `legacy-id-adoption`.

## [2026-12-12] updated | changed entity ids are reported for the stores outside Home Assistant

T-058 (Renames outside HA). The options switch and a fresh setup beside recorded YAML history record each old and new id, raise
the `ids_changed` repair and put the list in the diagnostics download, which the Influx helper reads with `--pairs`. A rename in a
release goes into the tag note under *Renamed entities*. Page: `legacy-id-adoption`.

## [2026-12-12] updated | an SBH has cell data; per-module registers not withdrawn on a cable

From #786 (GalKar83's SH15T and SBH150 behind a WiNet-S; code-imstillalive's report that Sungrow disabled the per-module
registers). The committed SBH150 reading through an iHomeManager answered cells and modules, so an SBH has them and the dongle
refuses them; 24 cable readings up to 2026-11-28 answer the per-module block, against the report. Pages: `device-sbh-battery`,
`device-sbr-battery`.

## [2026-12-12] updated | a block refused from the start is not asked again

T-175 (Refused blocks polled), from GalKar83's SH15T behind a WiNet-S (#786). The integration's polled devices skip a component
refused with 0x02 before it ever answered until the entry reloads, and log it at debug. Pages: `failed-read-is-not-refusal`,
`device-winet-s`.

## [2026-12-12] updated | the Site starts every member's diagnosis

T-176 (Site diagnosis button). One Start on a cluster's Site runs each member's diagnosis, extended tests one after another,
master first, so no forced charge moves what another member measures. Page: `capability-test-restore`.

## [2026-12-12] updated | the address-tail box is never folded away

T-178 (Address tail default). The maintainer kept *publish the last two octets* on by default and had its
section open on every options page, so nobody saves it unseen. Page: `serial-anonymization`.

## [2026-12-13] updated | three restart and export-scale holes the code review found

T-127 (Recurring code review), unit *Capability test: running it*. A stop a WiNet-S refused with 0x04 is no
longer taken as nothing stopped: the start goes out. A restore that failed is no longer read as a setting the
restart lost. And the export limit's write scale is asked when the ledger left 13074's readback out as futile,
not only as established. Pages: `capability-test-restore`, `register-13074`.

## [2026-12-13] ingested | kev-wegn's SG15RT-P2 and iHomeManager, and an anonymous SH10RT-20

T-061 (Ingest new diagnoses), #786. The first P2 model (SG15RT-P2, `0x2445`): the inputs answer as the RT's map,
5007/5008 refused with 0x04 through a WiNet-S2 on 19 runs, and auto repeat kept starting runs that could not try
anything, now a try (`documented.py`). The first iHomeManager capability test: 8031 refused while 8028 is off,
8145 counts the inverters awake, one masked serial per managed inverter; a check tried in vain is no longer
written again by a run started for another (`documented_ledger.given_up`). An anonymous SH10RT-20 under an
external EMS: 13050 = 3, its meter and load read 0; filed T-186 (Load under external EMS). Pages: the three
sources, `installation-kev-wegn`, `device-ihomemanager`, `device-sg-rt`, `firmware-sapphire-h-b001-v000-p023`.

## [2026-12-13] updated | a refusal through a dongle settles no check

T-185 (Dongle refusals settle checks). The readback, the write paths, the upper bounds and the EMS options
read a write refused through a WiNet-S, or a link not known to be a cable, as *could not tell*; before, a
bound read as enforced and an EMS option as missing. Their revisions are raised, so every house measures them
again. Page: `capability-test`.

## [2026-12-13] updated | the diagnosis asks unit 3 for a meter

T-187 (EnergyBridge meter device), option 1. Schema 33: a probe of input 4127 at unit 3 (the
meter's device code, clear of its serial at 4097-4106), and where a code answers and no wallbox
does, the window 4096-4300 read raw into a `meter` section, serial masked, stand-in beside it.
No device yet: an EB80S EnergyBridge's diagnosis is what the map follows. Page: `device-wallbox`.

## [2026-12-13] updated | the wallbox's never-run checks are shown, not counted

T-183 (Wallbox never-run rows), option 1. Enable and below minimum stay in the test summary with their
reason, as a row of kind "never run" (`capability_test.ledger.NEVER_RUN`), and leave progress, the counters
and the waiting list, so a fully tested wallbox reaches its total. Page: `device-wallbox`.

## [2026-12-13] created | the EnergyBridge as a device, from its point table

T-187 (EnergyBridge meter device). The maintainer's order: a map starts from the manufacturer's
document, diagnoses confirm it (AGENTS.md). A read-only EB80S device at unit 3 from the point table
quoted in #806; unavailable while the house islands and asked once a minute then; channel 2's
entities only where it had counted. Home Assistant's diagnosis reads its window too. Pages:
`device-energybridge`, `device-wallbox`.


## [2026-12-13] update | the wallbox's user-defined window as two controls

The maintainer chose to write the user-defined window (33546-33549) from two time entities rather
than leave it to the app or write a whole day with every mode change: the one four-word write the
evening of 2026-11-20 watched, in mode 163 only, and only what the app's dial sets. Gated by
`EV_CHARGER_WINDOW_CONTROL`, confirmed on no firmware until the integration's own write is read back
at gerd's (a raw note named `wallbox-window`). Pages: `device-wallbox`.

## [2026-12-13] ingest | the window write at gerd's

`raw/gerd-wallbox-window-2026-12-13.md`, over VPN, no car: `ev_charger.window_words` as one four-word
write in mode 163 read back word for word on P022, so `EV_CHARGER_WINDOW_CONTROL` is granted there. In
163 the inverter moves a window whose end has passed on within seconds; the four words are one window
whatever the mode. Everything put back word for word. Pages: `device-wallbox`, `installation-gerd`, the
new source summary.

## [2026-12-13] update | no reading under an external EMS

An inverter with 13050 = 3 whose load (13008), meter (5601) and export (13010) all read 0 has its meter
on the energy manager's side: the integration shows its load, meter, grid power and daily import and
export as unavailable rather than 0 W (`Derived.grid_unmeasured`). Pages: the anonymous SH10RT-20
summary.

## [2026-12-13] update | an iHomeManager's grid in the dashboard

The consumption and the load and grid flags computed from those zeros are unavailable too. The default
dashboard gives an iHomeManager entry a tab of its own, and where an inverter's grid reads unavailable its
flows take the iHomeManager's grid and house (`standIn` in the dashboard's `shared.js`). Pages: none; the
design is `doc/architecture.md`'s.

## [2026-12-13] ingest | Mike Grant's sixth reading and an anonymous SH20T

`sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-6.json` (#786): 45 capability test runs on auto repeat. P067's export cap is watched now, 1225 W and 1251 W under
1250 W, so 13074 stores as handed there by watching, not by the probe alone; the forced charge, the forced discharge
and the PV cut did as told by day. The battery power limits stay unwritten, the house's 15000 W above the live limits.
No code change: the scale is probed per device and P067 is already confirmed for what was watched.
`sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan.json` (#786): read only, the first SBH100 on an SH20T; it answers and refuses as ra1k_0's SH20T. Its WiNet-S2 came
with only 516 on, which neither the diagnosis nor the integration reads for an inverter: T-189 (Inverter over TLS 516).
Pages: `register-13074`, `firmware-pearl-h-b000-v000-p067`, `firmware-pearl-h-b000-v000-p071`, `installation-mike-grant`,
the two source summaries, the wanted list's row 3.


## [2026-12-13] change | The energy manager's house and grid counters in the dashboard

Where an iHomeManager stands in for an inverter's unmeasured grid, the power flow's house is the iHomeManager's
*Load power* rather than a balance of the one inverter's PV, and the Energy view suggests its grid counters and grid
power for Home Assistant's Energy dashboard (`managedGrid` in `energy-setup.js`). Checked on the simulator only;
no iHomeManager house has seen it. Pages: none; `doc/energy_dashboard.md` and `doc/architecture.md` say how.

## [2026-12-14] ingest | KuzonCode's SH10RS and the first EnergyBridge reading

`sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan.json` (#786, for #806): read only, schema 33, the first document with a meter section. The EB80S at unit 3
decodes every field the integration maps from the point table as the table says; its maker reads `LAZZEN`; 4179
and 4190 read as currents at 0.01 A and 4193 as reactive power, unmapped (T-191 (EnergyBridge currents)); the window
ends at 4250. The inverter, on the new P073, leaves meter channel 2 (an AC-coupled SolaX) out of 13008, so its load
read -3224 W against a house of about 1.49 kW: T-192 (Channel 2 house load). Pages: `device-energybridge`,
`device-sh-rs`, `firmware-sunstone-h-b000-v002-p073` and `installation-kuzoncode` (new), the source summary.

## [2026-12-14] change | What is on the meter's channel 2

Configure asks what the meter's channel 2 measures where it carries power (20 W or more), since no register says:
another inverter, a load in the house, or not set. A generator there joins the corrected load and site PV as -channel 2,
the clamp reading production negative, as at KuzonCode's (an AC-coupled SolaX, 13008 at -3224 W against a house of
about 1.5 kW). An answer keeps the channel through a night at 0 W, which the probe alone reads as no channel. 13200
answers on that SH10RS although V1.1.16 says the SH-RS does not support it. Pages: the KuzonCode source summary.

## [2026-12-14] moved | the manufacturers' documents

The protocol PDFs and manuals now sit in one folder, the maintainer's `~/.claude/sungrow/manuals/`,
which the host's sessions and the container share; the wallbox manuals of
[the phase sources](sources/wallbox-phase-switching-sources-2026-11-14-summary.md) moved there from
`tmp/wallbox-sources/`, and the `tmp/manuals/` bind mount is gone. Recorded in
[where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-14] query | searched again for Sungrow's documents (T-194)

No newer register document is public: no hybrid protocol past V1.1.17, SG past V1.1.58, iHomeManager past V1.0.2,
Logger past AW0 1.0.2.9, and no wallbox, SBH, SBR or EnergyBridge point table. New manuals: the WiNet-S/S2
safety manual (502 off and 516 on with TLS by default, replaceable certificates), the iHomeManager datasheet,
the SH-RS and SH-T user manuals and an integrator's guide; KRoperUK/sungrow-hass is a map not yet read. Pages:
[where Sungrow's documents are](queries/where-are-sungrows-documents.md), [WiNet-S](entities/device-winet-s.md).

## [2026-12-14] ingested | SG protocol V1.1.58 and V1.1.85 (T-193)

The SG map was built from V1.1.53. V1.1.58 (the maintainer's English copy) and V1.1.85 (2026-03-27, Chinese, on
Sungrow's info-support site, found during the audit) add no register the map lacks except the export limit (holding
5010, 5011, 5015), now documented for the RS and RT; 139 type codes went into `MODELS`. V1.1.85 gives 5011 0.01 kW,
which reads the SG10RT's 866 as 8.66 kW where the page had 866 W: open. Pages: the new source summary,
[SG-RT](entities/device-sg-rt.md), [where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-14] query | the support portal's hybrid protocol (T-194)

Read in a browser by the maintainer: the portal's "Ver11, updated 2026-11-05" is V1.1.17, the copy already held. The
manuals are named after their covers. Page: [where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-14] query | nine more manuals and datasheets held

The maintainer downloaded the WiNet-S/S2 manual Ver12, the EnergyBridge datasheet and installation guide, the
AC011E-01 manual Ver16, the SBR and SBH manuals and SBH datasheet, and the SH-RT and SH-RS datasheets; each is a
row in [where Sungrow's documents are](queries/where-are-sungrows-documents.md), its content left to T-196
(Ingest the manuals folder).

## [2026-12-14] hardware | a one-off charge under the External EMS heartbeat (#808)

On the maintainer's SH10RT (P020): 1000 W, a charge command, External EMS and a heartbeat of 900 s charged the pack at
1000 W; the heartbeat counts down, takes a shorter value mid-count, and at 0 the inverter returns to
self-consumption and clears the command and its power. Built on it: the `charge_battery` and `end_battery_charge`
actions, granted on P020 (`TIMED_CHARGE_CONTROL`). Pages: the new
[source summary](sources/mkaiser-ems-charge-2026-12-14-summary.md), [register 13080](entities/register-13080.md).

## [2026-12-14] change | the timed-charge actions withdrawn

The maintainer wants the integration to carry Modbus features, not actions built on top of them: `charge_battery`,
`end_battery_charge` and `TIMED_CHARGE_CONTROL` are removed again. The measurement stands, on
[register 13080](entities/register-13080.md) and the [source summary](sources/mkaiser-ems-charge-2026-12-14-summary.md).

## [2026-12-14] hardware | iSolarCloud's rapid charge over Modbus (#808)

Read only at the maintainer's SH10RT (P020) while the app ran a 0.5 h rapid charge: VPP (13050 = 4), 0xAA at 5300 W,
and the heartbeat 13080, topped up to 600 by the cloud every five minutes and left to run out at the end; 33145-33148
copy it. Pages: the new [source summary](sources/mkaiser-rapid-charge-2026-12-14-summary.md),
[register 13080](entities/register-13080.md), [register 13052](entities/register-13052.md), [P020](entities/firmware-sapphire-h-b001-v000-p020.md).

## [2026-12-18] ingested | ulfben's cluster master on P023, with a capability test (#786)

The first diagnosis of [ulfben](entities/installation-ulfben.md)'s SH10RT-V112 master (P023, SBR256), over the cable
after dark with nothing else polling: the site import limit (1330 W cap, ~1960 W import) and the export limit (1250 W
cap, 2540 W export) did nothing, every word read back; forced charge and discharge obeyed exactly. The owner's report
now measured: three cluster masters fail, every single inverter obeys, all three with backup mode on. Pages: the
[source](sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan-summary.md),
[register 32998](entities/register-32998.md), [the query](queries/does-the-import-limit-hold-during-a-forced-charge.md),
[register 13074](entities/register-13074.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md),
[SBR](entities/device-sbr-battery.md). No code change: a cluster member already keeps 32998 read-only.

## [2026-12-18] ingested | nicklas-la's SG15RT runs: the power limitation obeys (#786)

The first download from 0.1.75 carries the SG's 13 kept extended-test runs: on 2026-12-04 a 2.1 % limit took 627 W
to 295 W and the output came back, the first power limitation watched on any SG. The owner's "finished almost
immediately" on 2026-12-16 was a run at 12 W with nothing left open. Pages: the
[source](sources/sg15rt-3p-nicklas-la-anon-404658-6-summary.md), [SG-RT](entities/device-sg-rt.md),
[nicklas-la](entities/installation-nicklas-la.md).

## [2026-12-18] ingested | owners' reports from #786, #806 and #808

The SH-T has no LAN port of its own (two owners, Sungrow's manual): [SH-T](entities/device-sh-t.md) and the wanted
list's row 14 now ask for RS485. code-imstillalive names `SBHBCU-S_22011.04.10` as the firmware that muted the SBR's
cell registers ([SBR](entities/device-sbr-battery.md)). #808 asks for 13080 writable. Page: the
[source](sources/github-786-808-2026-12-14-to-16-summary.md).

## [2026-12-18] change | an inverter inside TLS on 516 (T-189)

The integration now reads an inverter over TLS on 516 where no wallbox and no plain port answered, for a WiNet-S with
502 off as at s-hamann's SH20T; the standalone diagnosis says where the inverter is and to switch 502 on. Unrun at a
house. Page: [WiNet-S](entities/device-winet-s.md).

## [2026-12-18] query | the SG's export limit unit asked for (T-197)

5015's 69.9 % beside 5011's 866 on the SG10RT fits neither 8.66 kW nor 866 W; devices-wanted row 15 asks for an SG
with an export limit set and its value as the owner sees it. Page: [SG-RT](entities/device-sg-rt.md).

## [2026-12-18] ingested | an inverter read over TLS 516 at bar12 (T-201, T-189)

Through bar12's WiNet-S, 516 and 502 gave the same polled blocks, the same refusals and the same dumped addresses;
no first-register rule. Pages: the [source](sources/bar12-tls-516-inverter-2026-12-18-summary.md),
[WiNet-S](entities/device-winet-s.md), [bar12](entities/installation-bar12.md).

## [2026-12-18] cleanup | the claims counted over the diagnoses, recounted (T-131)

Lint clean, no removed paths, no stale source summary. Counts and value tables recounted over the 115 inverter documents.
Corrected: ulfben's master reads 10.00 kW at [32998](entities/register-32998.md), not 20.00, and bigz2012's SH10RS 10.00,
not 13.00; [33274](entities/register-33042-and-33274.md) reads 200 at one anonymous SH10RT-20, where the page said 0
everywhere; ra1k-0's 0 at [31213](entities/register-31213.md) is the dongle's, the same documents' dumps read `0x55`; an SG
has run the power limitation test ([SG-RS](entities/device-sg-rs.md)); gerd's is not the only wallbox measured
([gerd](entities/installation-gerd.md)). Diagnoses missing from the P020, P022 and P023 pages and seven sources no page
linked are linked now.

## [2026-12-18] ingested | two whole diagnoses inside TLS on 516 (T-201)

bar12 (P023) and gerd (P022) through their WiNet-S on 516: the same five blocks refused as on 502, packs and wallbox
answered. At bar12 13017 was written and restored over TLS, awake and asleep again in the times the maintainer's P020
took on 2026-11-16, and the cable confirmed the restore. The standalone diagnosis now reads an inverter there where 502 found none. Pages:
[bar12's](sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3-summary.md), [gerd's](sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-4-summary.md),
[WiNet-S](entities/device-winet-s.md).

## [2026-12-18] change | 13080 is a writable number on P020 (T-200, #808)

The maintainer's decision: the External EMS heartbeat becomes a number where its write was watched, so a charge under
External EMS ends at the inverter when Home Assistant stops writing. Other firmware keeps the sensor until a watched
write there. Page: [register 13080](entities/register-13080.md).

## [2026-12-18] ingested | WiNet-S/S2 user manual Ver12 (T-196)

Read whole: no registers, Modbus or ports in it. New: which module fits which inverter (the SH-T and SH8.0/10RS take the
WiNet-S2 alone, the SH-RT the WiNet-S alone), LAN before WiFi, the button, the cloud switches, the forced update. Pages:
[the manual](sources/winet-s-s2-user-manual-ver12-summary.md), [WiNet-S](entities/device-winet-s.md),
[SH-T](entities/device-sh-t.md), [SH-RS](entities/device-sh-rs.md).

## [2026-12-18] change | the capability test watches 13080 end a charge (T-200, #808)

A new optional check, *EMS heartbeat*: a charge under External EMS with 13080 at 40 s, judged by when the battery stops.
Not run on an inverter yet. Pages: [capability test](concepts/capability-test.md), [register 13080](entities/register-13080.md).

## [2026-12-18] ingested | EnergyBridge datasheet V1 and quick guide Ver13 (T-196)

Read whole: no registers. New: the EB80T is the three-phase model, the bridge takes the inverter's DO relay and RSD input,
no EV charger is supported beside it, channel 2 is for a third-party PV inverter only, and the minimum firmware. Pages:
[the documents](sources/energybridge-datasheet-and-guide-ver13-summary.md), [EnergyBridge](entities/device-energybridge.md).

## [2026-12-18] ingested | AC011E-01 user manual Ver16 (T-196)

Read whole: no registers. New: the AC011E-01 for an SH-RT and the standalone L1 are two versions, the fault thresholds and
the light codes. Pages: [the manual](sources/ac011e-01-user-manual-ver16-summary.md), [wallbox](entities/device-wallbox.md).

## [2026-12-18] updated | What later diagnoses settled (T-030, T-112, T-120)

Read again, nothing new ingested. A pack at unit 2 refuses 5000 at four houses, so a lost answer there no longer names a
pack. The SH-T's export and output counters are separate on three units; they read equal on two, both behind WiNet-S P032.
8025/8026 stand still in self-consumption, so the iHomeManager's forced charge is in its test, off until switched on. Pages:
[failed reads](concepts/failed-read-is-not-refusal.md), [SH-T](entities/device-sh-t.md),
[iHomeManager](entities/device-ihomemanager.md).

## [2026-12-18] ingested | SBR manual Ver22, SBH manual Ver15 and datasheet V3.1 (T-196)

No registers in any. New: 20 A for an SBR064 on an SH-RT, the SBH's standard V11 and heating V12, temperature and SoC
ranges. Corrected: the SBR is a high-voltage pack. Pages: [SBR manual](sources/sbr064-256-user-manual-ver22-summary.md),
[SBH manual](sources/sbh100-400-user-manual-ver15-summary.md), [SBR](entities/device-sbr-battery.md),
[SBH](entities/device-sbh-battery.md).

## [2026-12-18] updated | The SG15RT's power limit is a control (T-031)

The maintainer's decision on the write watched on 2026-12-04: a number on the one type code, ARM and DSP it was watched
on, no switch. Pages: [SG-RT](entities/device-sg-rt.md), [firmware gating](concepts/firmware-gating.md),
[bleughb's note](sources/bleughb-sg-power-limitation-registers-786-summary.md).

## [2026-12-18] ingested | The heartbeat check passed at mkaiser and bar12 (T-200, #808)

13080 at 40 s ended a 1250 W charge by itself on P020 and P023, so P023 gets the writable number. 13017 took 11 minutes to
wake mkaiser's inverter, longer than the forced startup check waits. Pages:
[bar12's run](sources/bar12-ems-heartbeat-2026-12-18-summary.md), [mkaiser's](sources/mkaiser-ems-heartbeat-check-2026-12-18-summary.md),
[register 13080](entities/register-13080.md), [register 13017](entities/register-13017.md), [capability test](concepts/capability-test.md).

## [2026-12-18] ingested | SH5.0-10RT datasheet V17 and SH8.0/10RS datasheet V2 (T-196)

Read whole: no registers. New: the SH-RT's battery power is above its AC rating, which is what 5628 reads; the battery
voltage ranges; five SH-RT in parallel. Pages: [the datasheets](sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md),
[SH-RT](entities/device-sh-rt.md), [SH-RS](entities/device-sh-rs.md),
[registers 33047 and 33048](entities/register-33047-and-33048.md).

## [2026-12-19] change | The forced startup check waits 20 minutes (T-200)

mkaiser's inverter took 664 s to leave standby, past the 600 s the check watched. The check's revision is 3, so kept runs
are measured again. Page: [register 13017](entities/register-13017.md).

## [2026-12-19] ingested | The SH-RT, SH-T, SH8.0/10RS, Logger1000 and iHomeManager user manuals

No registers in any. New: the SH-RT LAN port off by default from 95.05; an emergency charge ignores discharge commands;
the SH-T battery charge rating of 15000 and 30000 W; the Logger white list and its output on a silent client; the
iHomeManager one-phase rule, 1.38 to 4.14 kW. Pages: [the inverter manuals](sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md),
[Logger manual](sources/logger1000-user-manual-ver129-summary.md), [iHomeManager manual](sources/ihomemanager-user-manual-ver14-summary.md),
[SH-RT](entities/device-sh-rt.md), [SH-T](entities/device-sh-t.md), [SH-RS](entities/device-sh-rs.md),
[Logger](entities/device-logger.md), [iHomeManager](entities/device-ihomemanager.md), [wallbox](entities/device-wallbox.md),
[registers 33047 and 33048](entities/register-33047-and-33048.md).

## [2026-12-19] ingested | The iSolarCloud manual and the smaller wallbox, Logger, iHomeManager and integrator documents

No registers in any. New: a Logger takes Modbus power commands only with its active control mode on Remote power control;
EnWG 14a caps the battery at 4.2 kW from the grid under an iHomeManager; the app heats the battery in winter, from the
grid too; what stops an AC22E-01. Pages: [iSolarCloud manual](sources/isolarcloud-user-manual-v146-summary.md),
[the guides](sources/wallbox-logger-and-integrator-guides-summary.md), [Logger](entities/device-logger.md),
[what a Logger answers](queries/what-does-a-logger-answer.md), [iHomeManager](entities/device-ihomemanager.md),
[SBR](entities/device-sbr-battery.md), [wallbox](entities/device-wallbox.md),
[managed wallbox phases](concepts/managed-wallbox-phases.md).

## [2026-12-19] ingested | The full capability test over TLS 516 at bar12

Every check the battery's 2.3 % allowed did as told, the restart included. The restore put a switched-off charge window
back as 0, the dongle's stale word; the cable found it and put it back. The dongle gives real or stale words by the
read's first register. Pages: [the source](sources/bar12-tls-516-capability-test-2026-12-19-summary.md),
[WiNet-S](entities/device-winet-s.md), [the restore](concepts/capability-test-restore.md),
[bar12](entities/installation-bar12.md).

## [2026-12-19] updated | The firmware page: settings, registers and evidence without a dump

`doc/firmware_support.md` opens with the settings, each with its register, and marks a control the gate keeps a
reading as *read*. Capability tests in documents without a register dump now count, so `SUNSTONE-H P066` has
columns. A Logger has its own column: pooled with a WiNet-S it read as models disagreeing on P067. Pages:
[do models on one firmware answer alike](queries/do-models-on-one-firmware-answer-alike.md),
[firmware gating](concepts/firmware-gating.md).

## [2026-12-19] ingested | A WiNet-S answers by the read's first register (T-210)

The dump's blocks matched the cable at all 487 holding addresses at bar12 and gerd; single registers were wrong at 18 and
8. The capability test now compares both before it writes. Pages: [the source](sources/dongle-read-framing-2026-12-19-summary.md),
[WiNet-S](entities/device-winet-s.md), [the restore](concepts/capability-test-restore.md).

## [2026-12-19] updated | Two large modules cut up; the pages name the new files

The capability test's leg C is `effects.py` (the order of the checks) with `effects_bracket.py` (how a write is
judged), `effects_schedules.py`, `effects_grid.py` and `effects_modes.py` beside it; the setup flow is `config_flow.py`
(every way in) with `config_flow_search.py`, `config_flow_entry.py` and `config_flow_probes.py`. No behaviour changed.
Pages: [the capability test](concepts/capability-test.md), [register 33209](entities/register-33209.md),
[WiNet-S](entities/device-winet-s.md), [iHomeManager](entities/device-ihomemanager.md).

## [2026-12-19] ingested | The heartbeat check on P022 at gerd (T-200)

40 written to 13080 ended a 1250 W charge under External EMS 38 to 40 s later, as on P020 and P023, so P022 gets the
number. Every setting was back. Pages: [the source](sources/gerd-ems-heartbeat-2026-12-19-summary.md),
[register 13080](entities/register-13080.md), [P022](entities/firmware-sapphire-h-b001-v000-p022.md),
[the capability test](concepts/capability-test.md), [gerd](entities/installation-gerd.md).

## [2026-12-19] updated | Three more large modules cut up; the pages name the new files

The capability test's data is no longer one `procedure.py`: `probes.py` (the registers), `thresholds.py` (budgets and
limits), `states.py` (register 13000's words), `verdicts.py`, `choosing.py` (what to write) and `records.py` (what a run
takes and returns), with the restore's order in `restore.py`. An entry's setup is `__init__.py` with `entry_setup.py`,
`entry_kinds.py` and `entry_subdevices.py`; the options flow is `options_flow.py` with `options_flow_page.py`,
`options_flow_devices.py` and `options_flow_ids.py`. No behaviour changed.
Pages: [the capability test](concepts/capability-test.md), [the restore](concepts/capability-test-restore.md),
[register 13100](entities/register-13100.md), [wallbox](entities/device-wallbox.md),
[serial anonymization](concepts/serial-anonymization.md), [register 13074](entities/register-13074.md).

## [2026-12-19] ingested | The forced-charging window behind a WiNet-S, and the heartbeat number (T-211, T-200)

The poll reads the forced-charging block from 33207, where bar12's dongle passes the inverter's words on; from 33208 it
showed the window as zeros. The number External EMS heartbeat, set from Home Assistant at mkaiser's, let the inverter
end a charge after 41 s. Pages: [the poll's blocks](sources/dongle-window-poll-2026-12-19-summary.md),
[the number](sources/mkaiser-ems-heartbeat-number-2026-12-19-summary.md), [WiNet-S](entities/device-winet-s.md),
[register 13080](entities/register-13080.md).

## [2026-12-19] updated | The plausibility checks, the diagnosis document and the diagnosis scripts cut up; the pages name the new files

The kinds of plausibility check are in `plausibility_checks.py` and the relations they hold in `plausibility_relations.py`;
`plausibility.py` keeps the list of checks, their revisions and the observer. A diagnosis document is
`diagnosis_document.py` over `document_probes.py`, `document_sections.py`, `document_privacy.py`, `document_transport.py`
and `document_label.py`. `probe.py` shares its link, questions and reads with the diagnosis through `probe_link.py`,
`probe_asking.py` and `probe_reading.py`. No behaviour changed.
Pages: [the capability test](concepts/capability-test.md), [the restore](concepts/capability-test-restore.md),
[a million kWh is not a reading](concepts/a-million-kwh-is-not-a-reading.md),
[a failed read is not a refusal](concepts/failed-read-is-not-refusal.md),
[transport detection](concepts/transport-detection.md), [wallbox](entities/device-wallbox.md),
[WiNet-S](entities/device-winet-s.md), [EnergyBridge](entities/device-energybridge.md).

## [2026-12-19] ingested | The restore through a WiNet-S, checked over the cable at bar12 (T-044)

The capability test ran through the dongle alone with the battery at 35 %: 26 settings written back, 20 left alone, and
all 487 holding words as before but the clock. Pages: [the source](sources/bar12-restore-through-dongle-2026-12-19-summary.md),
[the restore](concepts/capability-test-restore.md), [bar12](entities/installation-bar12.md).

## [2026-12-19] ingested | How many connections a WiNet-S serves at once (bar12)

Three, shared by 502 and 516; a fourth is refused at once. Pages: [the source](sources/bar12-winet-connections-2026-12-19-summary.md),
[contention](concepts/contention.md), [WiNet-S](entities/device-winet-s.md), [bar12](entities/installation-bar12.md).

## [2026-12-19] ingested | A search over WiFi that missed devices, and a dongle called a proxy (bar12)

A lost first packet is sent again after one second, when the sweep gave up; it waits 2.5 s now. A foreign prefix is called
a relay only where register 6100 answered. Pages: [the source](sources/bar12-search-misses-2026-12-19-summary.md),
[the search's miss](queries/why-did-the-search-miss-mkaisers-inverter.md),
[telling a proxy from the inverter](concepts/telling-a-proxy-from-the-inverter.md), [bar12](entities/installation-bar12.md).

## [2026-12-19] ingested | The search of 0.1.77 finds both addresses at bar12

The LAN port first, the WiNet-S beside it and not called a relay; one search. Pages: [the source](sources/bar12-search-0-1-77-2026-12-19-summary.md),
[the search's miss](queries/why-did-the-search-miss-mkaisers-inverter.md), [bar12](entities/installation-bar12.md).

## [2026-12-19] review | The capability test's restore: nothing is written that the snapshot cannot put back

A code review of the snapshot and the restore, with failing tests first. New: no check writes a control the snapshot lacks; 13074 off a cable
only at a factor saved in the snapshot, or a held 0 W; only an answered read counts; one field's error no longer ends the restore; three reads
compared. Pages: [the restore](concepts/capability-test-restore.md), [the test](concepts/capability-test.md), [13074](entities/register-13074.md).

## [2026-12-19] decision | A dongle's control without a block read is never written

The maintainer's answer to T-212 (Unchecked dongle snapshot): where the dump's block never answers, the control is left out instead of
restored on the two reads left. Page: [the restore](concepts/capability-test-restore.md).

## [2026-12-19] review | Sentinels nobody documented

The hybrid map's 13089/13090, 5741-5746 and 5723-5725 hold all ones or the largest positive value where there is nothing
to read. Page: [zero means absent](concepts/zero-means-absent.md).

## [2026-12-20] review | An iHomeManager's unset limit and a moving export

The maps declare 8052 = 0x7FFF as no reading, and the iHomeManager's feed-in check judges the export in its own direction with
a return after the release. No run had confirmed it, so no evidence changes.

## [2026-12-20] review | A cached second point, and ids nobody registered

No hardware run: found reading the code and proven with synthetic tests. Pages: [the capability test](concepts/capability-test.md)
(a clamp needs a cable) and [adopting the legacy entity ids](concepts/legacy-id-adoption.md) (`created_at`, unregistered ids).

## [2026-12-20] updated | a Site without a cluster

The integration's Site covers every inverter behind one grid meter: a retrofitted hybrid, another make's, and
what the meter's channel 2 measures (`doc/master_slave.md`). [Firetribe](entities/installation-firetribe.md):
the retrofitted SH5.0RT of discussion #809 and what is not read there yet.
[Register 33500](entities/register-33500.md): setup reads it.

## [2026-12-20] review | A stopped car stays stopped through a mode change

No hardware run: the word that reads on after an off (2026-11-20) was kept until the next poll and written back by a mode
change. Page: [the wallbox](entities/device-wallbox.md). A poll group of one block also keeps its last values through a busy
dongle's answers now, as `doc/architecture.md` says of every coordinator.

## [2026-12-20] review | A write that was never sent, and one whose answer was lost

No hardware run: found reading the code and proven with synthetic tests. Page:
[the capability test's restore](concepts/capability-test-restore.md).

## [2026-12-20] review | An error's text names the host

No hardware run: the Modbus library's own wording, checked against the library
in a test. Page: [serial anonymization](concepts/serial-anonymization.md).

## [2026-12-20] review | The energy history at New Year

No hardware run: what happens when the year turns, read in the code and tested
with synthetic readings. Page: [energy history](concepts/energy-history.md).

## [2026-12-20] review | A snapshot is replaced whole

No hardware run: found reading the scripts and proven with synthetic tests. Page:
[the capability test's restore](concepts/capability-test-restore.md).

## [2026-12-20] review | The energy ceiling of a large string inverter

No hardware run: the ceiling was a house's, and the SG and Logger maps hold devices that pass it by their rating. Page:
[a million kWh is not a reading](concepts/a-million-kwh-is-not-a-reading.md).

## [2026-12-20] ingested | A silent unit costs the next question

Read at gerd's, over VPN, read only. Source: [the reads](sources/gerd-silent-unit-2026-12-20-summary.md). Pages:
[contention](concepts/contention.md), [gerd](entities/installation-gerd.md), and
[identify by what answers](concepts/identify-by-what-answers.md), which now says a missed device is looked for again.

## [2026-12-20] review | The car after a standalone wallbox's test

No hardware run: proven with synthetic tests. Page: [the capability test's restore](concepts/capability-test-restore.md).

## [2026-12-20] ingested | A silent unit with and without a Modbus proxy

Read at bar12 and at gerd's, over VPN, read only. Source:
[the comparison](sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md). It overturns the open question in the
morning's note: the proxy holds the link, not the dongle. Pages: [contention](concepts/contention.md), and
[does a Modbus proxy carry 6100](queries/does-a-modbus-proxy-carry-6100.md), answered; register 6100, transport detection
and the three installations follow it.

## [2026-12-20] updated | Firetribe runs a Site

The owner's picture on #786: [firetribe](entities/installation-firetribe.md). No reading taken from it.

## [2026-12-20] ingested | An entry of 0.1.79 through the maintainer's proxy

[The setup](sources/mkaiser-proxy-setup-0-1-79-2026-12-20-summary.md): *Connection* reads direct, and the look for devices
that are not there takes 101 s. Pages: [contention](concepts/contention.md),
[does a Modbus proxy carry 6100](queries/does-a-modbus-proxy-carry-6100.md), [mkaiser](entities/installation-mkaiser.md).

## [2026-12-20] updated | History that is statistics alone

T-220 (Purged history ids): an id whose states are purged still has its statistics, and the migration now sees it. Page:
[adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-20] updated | The migration at production scale

T-050 (Migration at production scale), on local copies of two production databases. Page:
[adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-20] updated | The export limit on PV and under a discharge

T-199 (Export limit at clusters): the claim that three cluster masters ignore 13074 was too strong. swo14's held PV export,
fwitten's fell short of the cap and ulfben's did nothing, both under a forced discharge. On PV export only three houses are
on record. Page: [register 13074](entities/register-13074.md).

## [2026-12-20] updated | The switch from every release

T-221 (Switch from every release): an id made from an earlier name is not the owner's choice. Page:
[adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-20] updated | Moving from the 2025 YAML file

T-222 (Migrate from 2025 file): what that file called its sensors, and its second inverter's `_2`. Pages:
[adopting the legacy entity ids](concepts/legacy-id-adoption.md), [the legacy slot](concepts/legacy-slot.md).

## [2026-12-20] updated | The old sensors move to device-scoped ids in one step

T-223 (Move with history): claim, then rename, in one setup. Pages:
[adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-20] updated | The heartbeat's old sensor goes when the number comes

T-224 (Replaced twin cleanup): an "unknown" heartbeat was the sensor the number had replaced, still in the registry. Page:
[register 13080](entities/register-13080.md).

## [2026-12-20] ingested | An owner's S1600S register list

For T-225 (S1600S microinverter support). Pages: [S1600S microinverter](entities/device-s1600s.md),
[the list](sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md).

## [2026-12-20] ingested | Sungrow's microinverter datasheet and manual

Port 502 is documented, and off by default. Pages: [S1600S microinverter](entities/device-s1600s.md),
[the documents](sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md),
[where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-20] ingested | Microinverter registers from a forum thread and openWB

S800S owners read the S1600S list's PV registers, and holding 32214. What finding one takes is on the device page. Pages:
[S1600S microinverter](entities/device-s1600s.md), [the posts](sources/microinverter-registers-forum-and-openwb-2026-12-20-summary.md),
[where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-20] update | The search finds a microinverter, for its diagnosis

By its model text at 2516 and serial at 5378, where 4990 names nothing; an entry of its own, read raw. Page:
[S1600S microinverter](entities/device-s1600s.md).

## [2026-12-21] ingested | An SH20T on P073 under an iHomeManager, and an empty wallbox download

From #786. The first P073 on an SH-T: 31211 answers, nothing watched, grid registers 0 under External EMS, the battery's
lifetime totals older than the inverter. A wallbox download that read nothing passed as whole. To code:
T-226 (iHomeManager over mDNS), T-227 (Empty wallbox diagnosis). Pages:
[P073](entities/firmware-pearl-h-b000-v000-p073.md), [SH-T](entities/device-sh-t.md), [SBR](entities/device-sbr-battery.md),
[register 13080](entities/register-13080.md), [iHomeManager](entities/device-ihomemanager.md), [wallbox](entities/device-wallbox.md),
[Maximo101](entities/installation-maximo101.md).

## [2026-12-21] updated | An announced iHomeManager is offered, an empty wallbox read is an error

T-226 (iHomeManager over mDNS), T-227 (Empty wallbox diagnosis). Pages: [iHomeManager](entities/device-ihomemanager.md),
[mDNS](queries/does-a-winet-s-advertise-over-mdns.md),
[the empty download](sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md).

## [2026-12-21] ingested | adelin's SH6.0RS on P070 with three SBS050

From #786. The import limit and the External EMS heartbeat obeyed, so both are controls on P070; the first SBS battery; the
daily import counter stands at 0 while the lifetime one rises. Pages: [P070](entities/firmware-sunstone-h-b000-v001-p070.md),
[adelin](entities/installation-adelin.md), [SBS](entities/device-sbs-battery.md), [SH-RS](entities/device-sh-rs.md),
[register 32998](entities/register-32998.md), [register 13080](entities/register-13080.md),
[register 13074](entities/register-13074.md), [register 31211](entities/register-31211.md).

## [2026-12-21] updated | The seven scenes became blueprints

T-228 (Battery modes as blueprints): `doc/scenes.md` no longer carries scenes, so the pages that measured them say
which blueprint took over what they found. Pages: [the scenes](sources/mkaiser-scenes-2026-11-19-summary.md),
[mkaiser](entities/installation-mkaiser.md), [the forced charge](sources/mkaiser-forced-charge-2026-11-17-summary.md).

## [2026-12-21] ingested | peter-sm's SH10RT-V112, twenty-fourth reading

From #786, posted by Korsberg. The inverter was in Stop since 07:00 local, together with three settings changing, not by the
capability test; the import limit held a third time; 33213 lost the connection again, and 33154 without it. Pages:
[the source](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-22-summary.md), [peter-sm](entities/installation-peter-sm.md),
[P023](entities/firmware-sapphire-h-b001-v000-p023.md), [register 32998](entities/register-32998.md),
[the 33213 query](queries/does-writing-33213-drop-the-link-at-peter-sm.md).

## [2026-12-21] ingested | the blueprint modes on hardware

T-228 (Battery modes as blueprints): all six modes and bypass at mkaiser's SH10RT, each at the first press. Pages:
[the run](sources/mkaiser-blueprint-modes-2026-12-21-summary.md), [mkaiser](entities/installation-mkaiser.md).

## [2026-12-21] ingested | the first SH-T without a module, Oliver Graf's SH25T over RS485

From #786, posted by oligraf. 33149/33150 and the energy history are not on the T; 0x8100 is its own word; the SBH400 reads its
cells at unit 200; the inverter's battery counters say 102 % came out. Pages: [the source](sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md),
[oliver-graf](entities/installation-oliver-graf.md), [P071](entities/firmware-pearl-h-b000-v000-p071.md),
[SH-T](entities/device-sh-t.md), [SBH](entities/device-sbh-battery.md), [register 13000](entities/register-13000.md).

## [2026-12-21] updated | the inverter's battery counters against the battery's own

Compared over 33 inverters: exact on the SH-RT, a few percent off on the SH-T and SH-RS. The anonymous SH6.0RS on P068, so far
called honest, is one wrap too high. Pages: [the comparison](concepts/battery-energy-counters.md),
[a million kWh](concepts/a-million-kwh-is-not-a-reading.md), [SH-T](entities/device-sh-t.md), [SH-RS](entities/device-sh-rs.md),
[P068](entities/firmware-sunstone-h-b000-v001-p068.md).

## [2026-12-21] ingested | Omar's SH10T and AC22E-01 again, and an anonymous iHomeManager on P014

From #786. The wallbox announces two addresses and its entry follows both, readable 55 % of the time (T-234 (Wallbox address flipping)); its
short masked code is gerd's too, its twenty digits are not. Consumption is unavailable by design where the iHomeManager
holds the meter. The iHomeManager answers as the other three. Pages: [the wallbox](sources/ac22e01-omar-anon-811635-wallbox-tls-2-summary.md),
[the inverter](sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-winet-lan-2-summary.md), [the iHomeManager](sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md),
[Omar](entities/installation-omar.md), [wallbox](entities/device-wallbox.md), [iHomeManager](entities/device-ihomemanager.md),
[P041](entities/firmware-pearl-h-b001-v001-p041.md), [13080](entities/register-13080.md).

## [2026-12-21] updated | a wallbox's entry keeps the address that works

T-234 (Wallbox address flipping): an announcement is remembered, and followed only once the entry's own address is silent. Pages:
[wallbox](entities/device-wallbox.md), [Omar's second AC22E-01 reading](sources/ac22e01-omar-anon-811635-wallbox-tls-2-summary.md),
[Omar](entities/installation-omar.md).

## [2026-12-21] updated | Omar's wallbox gone for stretches of up to 42 minutes

From the screenshot of #786: the entry was not loaded, rather than polls lost. Page:
[the wallbox](sources/ac22e01-omar-anon-811635-wallbox-tls-2-summary.md).

## [2026-12-21] ingested | the first capability test of an SH-T without a dongle

oligraf's SH25T on P071 over RS485 (#786): [the reading](sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md). P071 stores 13074 as handed, 33209's refusal is the
firmware's, and a forced charge stood at 0 W for its whole window. Pages: [oliver-graf](entities/installation-oliver-graf.md),
[P071](entities/firmware-pearl-h-b000-v000-p071.md), [SH-T](entities/device-sh-t.md), [13074](entities/register-13074.md), [13052](entities/register-13052.md),
[31211](entities/register-31211.md), [33209](entities/register-33209.md), [33047 and 33048](entities/register-33047-and-33048.md),
[capability test](concepts/capability-test.md).

## [2026-12-21] updated | the export limit's scale asked with the limit wanted

From 0 W the first write of 13074 above a tenth of the maximum measures the write scale itself. Page: [13074](entities/register-13074.md).

## [2026-12-21] ingested | peter-sm's SH10RT-V112, twenty-fifth reading

From #786, posted by Korsberg: the changing settings are the owner's automations, and a YAML package polls the same port. The battery
charged at its limit while the state read Stop; a run lost no write. Omar answered too: `select.charger_mode` is another integration's, and the
wallbox seems to stay available on 0.1.85. Pages: [the source](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23-summary.md), [peter-sm](entities/installation-peter-sm.md),
[P023](entities/firmware-sapphire-h-b001-v000-p023.md), [register 13000](entities/register-13000.md), [33047 and 33048](entities/register-33047-and-33048.md),
[the 33213 query](queries/does-writing-33213-drop-the-link-at-peter-sm.md), [Omar](entities/installation-omar.md).

## [2026-12-21] ingested | peter-sm's SH10RT-V112, twenty-sixth reading

From #786, posted by Korsberg: the run before repeated, the forced-charging end hour left alone, and a restart of 530 s, the longest measured. Pages:
[the source](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-24-summary.md), [peter-sm](entities/installation-peter-sm.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md),
[capability test](concepts/capability-test.md).

## [2026-12-21] updated | the restore leaves alone what someone else changed

Over a cable too, a setting the run never wrote is not written back, and is named in the report. Pages: [the restore](concepts/capability-test-restore.md),
[peter-sm's twenty-fifth reading](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23-summary.md).

## [2026-12-21] corrected | 33539 was only ever offered a value it does not know

The page said it refuses Modbus writes; only 160 was written, never 85, 161 or 162, so that is open. Pages:
[register 33539](entities/register-33539.md), [the wallbox](entities/device-wallbox.md),
[what a wallbox does without its inverter](queries/what-does-a-wallbox-do-without-its-inverter.md).

## [2026-12-21] measured | gerd's wallbox detached and attached again over Modbus

33539 takes 85 and 161 over the cable; nothing else changed. Pages: [the source](sources/gerd-wallbox-detach-2026-12-21-summary.md),
[register 33539](entities/register-33539.md), [the wallbox](entities/device-wallbox.md), [gerd](entities/installation-gerd.md),
[what a wallbox does without its inverter](queries/what-does-a-wallbox-do-without-its-inverter.md).

## [2026-12-21] reported | 5214 answers its unavailable value during a restart

A user saw 0x7FFFFFFF at 5214 on an SH10RT-20 with a battery while it restarted (PR #807); four sibling registers are open. Page: [battery power by firmware](queries/is-battery-power-firmware-dependent.md).

## [2026-12-21] updated | the standalone wallbox test stops and starts a car that started by itself

21212 at 1 while charging no longer skips start/stop or the phases, and the restore leaves the start. Pages:
[the restore](concepts/capability-test-restore.md),
[what a wallbox does without its inverter](queries/what-does-a-wallbox-do-without-its-inverter.md).

## [2026-12-21] updated | the standalone wallbox test waits for a current that goes back late

And takes 0 as back once the car is unplugged. Page: [the restore](concepts/capability-test-restore.md).

## [2026-12-21] updated | another entry's readings warn about who controls a wallbox

Page: [the wallbox](entities/device-wallbox.md).

## [2026-12-21] ingested | peter-sm's SH10RT-V112, twenty-seventh and twenty-eighth readings (#786, Korsberg)

The first `.95.15`, under the package name P023: holding 31248-31252 answer, unnamed. The test was refused in Standby once; the run minutes after the
update saw no forced charge while the inverter was not settled, which the test records as an answer (T-241 (Forced charge while starting)). 33213 lost the
connection a fifteenth time. Pages: [the twenty-seventh](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-25-summary.md),
[the twenty-eighth](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26-summary.md), [peter-sm](entities/installation-peter-sm.md),
[P023](entities/firmware-sapphire-h-b001-v000-p023.md), [register 13000](entities/register-13000.md),
[the capability test](concepts/capability-test.md), [the 33213 query](queries/does-writing-33213-drop-the-link-at-peter-sm.md).

## [2026-12-21] updated | what `.95.15` changed, and a forced charge judged only on a running inverter

31248-31252 belong to a second voltage curve that the SH-T has in full. An SH's ARM and DSP strings do not change with an update, so the kept runs did
not start again. Pages: [registers 31230-31252](entities/register-31230-to-31252.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md),
[firmware gating](concepts/firmware-gating.md), [the capability test](concepts/capability-test.md).

## [2026-12-21] updated | a firmware update starts the kept test results again

One rule for every device: an SH by 2582, 13250, 13280 and 13265, a wallbox by 21226, an iHomeManager by 8318. An SG reports nothing known to change. Pages: [the capability test](concepts/capability-test.md), [firmware gating](concepts/firmware-gating.md).

## [2026-12-21] updated | a new diagnosis schema starts the kept test results again

Schema 34 is the first: before it, a document's kept runs can be from an earlier schema or, on an SH, an earlier firmware. Page: [the capability test](concepts/capability-test.md).

## [2026-12-22] ingest | #786: Maximo101's SH20T, iHomeManager and AC22E-01; peter-sm's twenty-ninth reading

Maximo101's four Home Assistant downloads on 0.1.87 (hand-trimmed; their diagnosis sections committed unchanged): the SH20T on P073 of the morning's anonymous readings, now signed, with the iHomeManager commanding a ~1 kW discharge; the fifth iHomeManager, whose charger reads status 6 with 8049 = 0x55, so 8552 is the register that tells; the AC22E-01 read in full, the empty download of 0.1.75 explained by the owner's second poller. The owner's report of one connection at a time is recorded, not measured (T-244 (iHomeManager connections per port)). peter-sm's twenty-ninth reading: three runs refused in Standby; 33047/33048 at the integration's SBR160 ceiling of 8100 W and 32998 at 11.74 kW, the owner expecting 10 kW for both; the meter probe unanswered once. Pages: [Maximo101](entities/installation-maximo101.md), [peter-sm](entities/installation-peter-sm.md), [iHomeManager](entities/device-ihomemanager.md), [register 13080](entities/register-13080.md), [register 32998](entities/register-32998.md), [the empty download](sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md).

## [2026-12-22] updated | a meter probe without an answer, the panel's grid limits

A file name keeps `meter` where 5741's probe got no answer and the poll read the meter; peter-sm's twenty-ninth reading is committed under the series' name. The panel's export and import limits are typed into a box, and the forced-charging targets read *Target SoC*. Pages: [a failed read is not a refusal](concepts/failed-read-is-not-refusal.md), [the reading](sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-27-summary.md).

## [2026-12-22] updated | Omar's wallbox drops out after 0.1.85 too

The owner's screenshot after twelve hours shows the AC22E-01 unavailable in stretches as before; the address fix did not settle it. Page: [Omar](entities/installation-omar.md).

## [2026-12-22] ingested | the import limit and export price blueprints on hardware

T-228 (Battery modes as blueprints): at mkaiser's SH10RT the grid import limit script held about 1 kW under a forced charge, and the
negative export price automation worked with both reactions. A stop reads Key stop, which the blueprint's start guard missed; fixed and
run again through a start of Home Assistant. Pages: [the run](sources/mkaiser-blueprint-import-limit-export-price-2026-12-22-summary.md),
[mkaiser](entities/installation-mkaiser.md), [register 13000](entities/register-13000.md).

## [2026-12-22] updated | the export price blueprint leaves a switched-off feed-in limitation alone

T-228 (Battery modes as blueprints): above the threshold, *no feed-in* no longer switches the limitation on at the maximum. Page:
[the run](sources/mkaiser-blueprint-import-limit-export-price-2026-12-22-summary.md).

## [2026-12-22] updated | a forced check whose read-back fails is could not tell

T-235 (Slow forced charge): a failed read of 13050 or 13051 at the end of the window no longer lets `NO_EFFECT` stand. Page:
[the capability test](concepts/capability-test.md).

## [2026-12-22] updated | the YAML serial is NUL-padded

T-248 (Padded YAML serial): the two-inverter slot lookup cuts the YAML serial sensor's trailing NULs, live and in the recorder (issue 811). Page:
[the legacy slot](concepts/legacy-slot.md).

## [2026-12-22] ingest | adelin's second SH6.0RS reading: the PV cut on P070

[The reading](sources/sh60rs-b000v001p070-1p-adelin-anon-713131-battery-sungrow-winet-lan-summary.md): the PV cut watched on P070 through a WiNet-S (976 W, 0 W, 819 W), so P070 is confirmed for it; every stand-in changed for the same device (T-249 (Stand-in drift)). Pages: [installation adelin](entities/installation-adelin.md), [P070](entities/firmware-sunstone-h-b000-v001-p070.md), [register 31211](entities/register-31211.md), [SH-RS](entities/device-sh-rs.md).

## [2026-12-22] updated | the iHomeManager's charger power settles a wallbox's management

T-238 (Wallbox under iHomeManager): 8594 against 21308 during a charge turns probably managed into managed, or rules the iHomeManager's charger out. Page: [wallbox](entities/device-wallbox.md).

## [2026-12-23] ingest | four readings: an SH8.0RT on 95.01, an SH10RT-V112 on 51.05, an SH25T on P073, a sixth iHomeManager

[Oliver Schlecht's SH8.0RT](sources/sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan-summary.md) on 95.01 and [an anonymous SH10RT-V112](sources/sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan-summary.md) on 51.05 (#813): 13200 and 13250-13280 time out on both, as the blocks 95.03 fails; neither version is in `ABSENT_ON_FIRMWARE` yet. [WS's SH25T](sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md) on P073 (#817): 13074 took the integration's write with feed-in limitation off and stored it as handed, so the divide-by-ten fallback set a tenth. [A sixth iHomeManager](sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-summary.md) (#815): 8031 holds the app's 60 % while 8028 reads off. Pages: [95.01](entities/firmware-sapphire-h-01011-95-01.md), [51.05](entities/firmware-sapphire-h-01011-51-05.md), [95.03](entities/firmware-sapphire-h-01011-95-03.md), [P073](entities/firmware-pearl-h-b000-v000-p073.md), [register 13074](entities/register-13074.md), [SH-RT](entities/device-sh-rt.md), [SH-T](entities/device-sh-t.md), [iHomeManager](entities/device-ihomemanager.md), [Oliver Schlecht](entities/installation-oliver-schlecht.md), [WS](entities/installation-ws.md).

## [2026-12-23] updated | 95.01 and 51.05 gated: 13200 and 13250-13280 are not asked

On the SH8.0RT and SH10RT-V112 readings, both versions join `ABSENT_ON_FIRMWARE` (#813). Pages: [firmware gating](concepts/firmware-gating.md), [95.01](entities/firmware-sapphire-h-01011-95-01.md), [51.05](entities/firmware-sapphire-h-01011-51-05.md), [the SH8.0RT](sources/sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan-summary.md), [the SH10RT-V112](sources/sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan-summary.md).

## [2026-12-23] updated | 13074: no more divide-by-ten guess when the probe cannot answer

`export_scale.fallback`: the factor measured on the exact firmware (`WRITE_SCALE_ON_FIRMWARE`), else as handed while feed-in limitation is off, else the write is refused (#817). Pages: [register 13074](entities/register-13074.md), [WS's SH25T](sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md).

## [2026-12-23] updated | the capability test writes the feed-in ratio (13088)

A write-path check, *feed-in ratio write*: one ratio that caps no less than the house's own, read back with 13074 beside it; only where the run measured 13074's write factor; restored 13088, then 13074, then 13087. Wanted list item 20. Page: [register 13074](entities/register-13074.md).

## [2026-12-23] updated | the dashboard names the controls a test could unlock

`capabilities.awaiting_test` lists the controls `resolve` would grant but for a firmware entry in `CONFIRMED_ON_FIRMWARE`; the results card names them, asks for the extended test, and links #786 beside the download. Page: [firmware gating](concepts/firmware-gating.md).

## [2026-12-23] updated | a device's own capability test unlocks its controls

`capability_test.unlock` grants a control on the inverter whose kept runs watched it work (behavioural checks only, the newest settling run decides, no outcome 5, nothing simulated); the entry reloads once nothing runs. The notice after a run says what makes the document worth sending, from `hybrid_inverter/seen_firmware.py`. Page: [firmware gating](concepts/firmware-gating.md).

## [2026-12-23] updated | a silent block no longer takes the next one with it (#818)

After a block's timeout or lost connection the poll waits for the inverter (`_async_link_back`, at most three asks of 5000) before the next block, so behind a proxy only the silent block fails. Page: [contention](concepts/contention.md).

## [2026-12-23] ingested | peter-sm's thirtieth reading, signed anonymous (#786)

Posted by Korsberg on 1.0.2 with the health dialog and two log excerpts. Every block answered three rounds with this
entry's polling held off, while the owner's log before the run held ten 10 s timeouts and two whole polls lost: contention
with the other Home Assistant the owner named before, not a refusal. The capability test checked readbacks only (empty
pack, dark, 33047 held at 10 W); a restart took 363 s. The health dialog counts *Diagnosis: stop* as unavailable whenever no
run is in flight; filed as a task. Pages: the source, [installation peter-sm](entities/installation-peter-sm.md).

## [2026-12-23] updated | the diagnosis buttons stay available when idle

An unavailable entity reads as a fault in Home Assistant's health dialog, so Start, Stop and the two clear buttons no
longer grey themselves out; a press with nothing to do is refused with a translated error, and the dashboard's run card
greys Start and Clear from the run's step. Page: the thirtieth reading's [source](sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-2-summary.md).

## [2026-12-23] updated | the iHomeManager document a user attached is V1.0.2 under a V1.0.1 cover (#815)

Its change list and tables match the map; page: [iHomeManager](entities/device-ihomemanager.md).

## [2026-12-24] updated | the iHomeManager test writes the feed-in limitation in both orders, and holds the battery for the cap (#815)

Every unit refused 8031 while 8028 was off, so the readback also runs switch first, the cap is written switch first, and where the house does not export the battery is paused or discharged for it; the forced charge consent is on by default. Page: [iHomeManager](entities/device-ihomemanager.md).

## [2026-12-24] ingested | sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan

jusmop's SH15T, the first reading on [P069](entities/firmware-pearl-h-b000-v000-p069.md), through a WiNet-S `P032` (#786). **Daily import (13036) and daily export (13045) stand at 0 while their totals rise** -- the owner's two zero entities, and *daily counters keep up with the totals* named five 1 kWh steps of 13046-13047 with 13045 at 0; export from PV counts. The PV cut was confirmed (7580 W, 30 W, 7411 W), so P069 joins `CONFIRMED_ON_FIRMWARE`; 13074 stores 1:1, so it joins `WRITE_SCALE_ON_FIRMWARE`; 33209 refused its own word. Pages: [the diagnosis](sources/sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-summary.md), [jusmop](entities/installation-jusmop.md), [P069](entities/firmware-pearl-h-b000-v000-p069.md), [SH-T](entities/device-sh-t.md), [13074](entities/register-13074.md), [31211](entities/register-31211.md), [33209](entities/register-33209.md).

## [2026-12-24] ingested | mkaiser-global-mpp-scan-2026-12-24

Register 30230 on the maintainer's SH10RT (P020), for #819: 0x55 before, 0xAA starts a global MPP scan that sweeps both trackers within 1.6 s, and the inverter writes 0x55 back itself. The integration gains a button gated by a watched scan, and the capability test a *global MPP scan* check, which confirmed it here. Pages: [the measurement](sources/mkaiser-global-mpp-scan-2026-12-24-summary.md), [register 30230](entities/register-30230.md).

## [2026-12-24] ingested | mkaiser-self-consumption-balance-2026-12-24

For #820: on the maintainer's SH10RT, the inverter's self consumption as PV + battery − its AC output (13034) matched the meter's balance PV + battery − export − load, medians 200 W and 198 W over three minutes, the battery idle. The first needs no meter, which a cluster slave or an independent inverter lacks. Page: [the measurement](sources/mkaiser-self-consumption-balance-2026-12-24-summary.md).

## [2026-12-24] ingested | global-mpp-scan-sites-2026-12-24

Register 30230 on four more inverters, for #819: bar12's SH10RT-20 (cable and WiNet-S), fwitten's master and slave on P023, gerd's SH8.0RT on P022. Every one read 0x55, swept both trackers on 0xAA and was back at full PV within 2.2 s; through the WiNet-S the button's probe and the write both work. P020, P022 and P023 join `CONFIRMED_ON_FIRMWARE` for the button. Pages: [the sites](sources/global-mpp-scan-sites-2026-12-24-summary.md), [register 30230](entities/register-30230.md).

## [2026-12-24] concluded | the inverter's self consumption needs no meter

130 committed diagnoses hold PV, battery, export, load and AC output (13034). With a meter on the inverter, PV + battery − AC output matches the meter's balance within 50 W in 52 of 55 producing readings, a battery at kilowatts included; without one the meter's balance returns the whole PV power. The integration now uses the first (#820). Page: [the inverter's self consumption](concepts/inverter-self-consumption.md).

## [2026-12-24] updated | 13250 left out of the diagnostics download

On firmware measured not to answer 13250 (95.03, 95.01, 51.05) the download's probes leave it out: behind a proxy it cost the running poll its next read (#813). Page: [51.05](entities/firmware-sapphire-h-01011-51-05.md).

## [2026-12-24] updated | daily grid registers that stand still

The integration now counts the day's import and export from the totals once 13036 or 13045 is seen at 0 while its total rises 1 kWh. Pages: [SH-T](entities/device-sh-t.md), [SH-RS](entities/device-sh-rs.md).

## [2026-12-24] ingested | sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2

mahagon's SH5.0RT-V112, the first capability test on 5 kW (#786). [13074](entities/register-13074.md) writes ten watts per count there too, and 13088 is a share of 13074's maximum (6020 W), not of the rating: the check had called a write that worked "nothing measurable happened", and is corrected. Page: [the diagnosis](sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md).

## [2026-12-24] ingested | sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3

The thirty-first reading of that SH10RT-V112 (#786): the first effects watched on version 1 `.95.15`, all as commanded. Page: [the diagnosis](sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md).

## [2026-12-25] updated | copying InfluxDB history across an id move

`scripts/helpers/influx_copy.py` copies the old ids' points to the new ids (1.x and 2.x), only up to each new series' first point, read-only without `--write`; first run on a maintainer installation found overlapping series after a pre-release and old points under other units. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] updated | skills for users' assistants

`skills/sungrow-install` (download, device, the Sungrow and the Energy dashboard) joins `skills/sungrow-migration`. Both are one-shot: README, `llms.txt`, installing.md and integration_migration.md give the raw URL, and an assistant fetches and follows it. No plugin or marketplace: an agent given only the repository link finds no skill on its own, it reads the README. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] updated | an interrupted InfluxDB copy resumes

On a maintainer installation's InfluxDB 1.x the copy filled the server's write caches faster than they flushed (each old shard keeps its cache until idle for 10 minutes) and the kernel killed the server for memory; its restart replayed the writes. A rerun then found nothing to copy: the copied points had moved the new series' first point, so the cut-off with it. `influx_copy.py` now keeps the cut-offs in `influx_copy_plan.json` (added to, never re-planned), compares each time window before writing it, counts per window instead of over the whole history, and has `--pause`. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] updated | the InfluxDB copy as a skill of its own

`skills/sungrow-influx-migration` guides an assistant through `influx_copy.py`: whether anything needs copying, where to run it, the dry run (cut-off, overlap, unit change, disk), one pair, the rest with the server's memory and disk watched, resuming, and what keys on the id afterwards. The migration skill's InfluxDB section now points to it. The guide no longer calls adopting the YAML ids the default (setup fills in *Move to new IDs*). Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] fixed | a changed unit: two copies in one measurement

Where an old series sits under two units (a current under `V`, later `A`), both copies land in the new series' measurement. Counted per plan, one plan took the other's copies for its own and skipped windows; on a maintainer installation the old `V` points of three phase currents were found missing that way. `influx_copy.py` now gives every plan of such a pair the same windows and counts a window, and the final check, against all old measurements landing there. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] added | silent blocks are learned while polling

A block that never answered and got nothing three polls running, the inverter answering right after each, is no longer asked until the entry reloads, and a Repairs issue names the blocks and the firmware and asks for a diagnosis. Firmware that stays silent instead of refusing (13200 and 13250-13280) no longer needs a release before it stops costing every poll 10 s and, behind a proxy, the other clients their link (T-263, #824, PR #823). Page: [firmware gating](concepts/firmware-gating.md).

## [2026-12-25] ingested | three sites updated within the preview channel

bar12, fwitten and gerd still installed from the archived preview repository, so no release from main reached them; each was updated in place to the preview's last commit (0.1.88) and restarted, every entry loaded, no unique id changed. gerd's diagnostics download lacks the pairs of his switch of 2026-11-25, which came before the integration kept `id_changes`; his wallbox entry still carries an unfinished capability-test repair from 2026-11-29. Pages: [the update](sources/sites-preview-update-2026-12-25-summary.md), [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-25] fixed | a managed wallbox's repair leaves 21203 to the inverter

A standalone wallbox test's snapshot on a wallbox the inverter manages again could never be put back: the inverter overwrites holding 21203 within seconds, so the read-back never matched and gerd's repair stayed open from 2026-11-29. The repair now leaves 21203 to the managing inverter and puts the rest back (T-264). Page: [the restore](concepts/capability-test-restore.md).

## [2026-12-25] ingested | two SH10RT-V112 on P023 (#826, #822)

peter-sm's thirty-second reading, signed anonymous: every block answered three rounds with the polling held off, while the owner's log on 1.0.7 loses one read and the session every 6 to 16 minutes with nothing else polling, so the second Home Assistant the installation page blamed is no longer the explanation; riding a lone reset out filed as T-265 (Ride out session resets). An anonymous SH10RT-V112 from a diagnostics download (#822): an SBR128's four modules' cell extremes over the cable (#827 asks for them; whether they start enabled is T-266 (Module cells by default)), and 13074's maximum 18000 W with 13088 a share of it. Pages: [the thirty-second reading](sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-4-summary.md), [the SBR128 reading](sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-376457-battery-sbr128-meter-direct-lan-summary.md), [peter-sm](entities/installation-peter-sm.md), [contention](concepts/contention.md), [register 13074](entities/register-13074.md), [SBR](entities/device-sbr-battery.md).

## [2026-12-25] updated | pairs from before the list, and the preview switch's step zero

`influx_copy.py --pairs` takes a file of `old -> new` lines beside the diagnostics download, and the influx skill tells an assistant to derive them from `doc/entity_ids.md` where the switch came before the integration kept `id_changes` (0.1.72), as at gerd's. The install skill names the preview update entity as the reason no release is offered, and `doc/installing.md`'s switch from the preview starts with updating the preview to its last commit, so the entry migrations run before the entries are deleted. Pages: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-26] changed | session resets ridden out, module cells enabled

On the hybrid inverter a block that answered before and got no answer is asked once more as soon as the inverter answers again, and a lone miss keeps its entities on their last value for up to three polls, so peter-sm's session resets (#826) no longer blink entities unavailable or raise *No register block answered* (T-265 (Ride out session resets)). The SBR per-module cell voltages are enabled where they are created, which is only for fitted modules on a path that answers them; an entry's minor version 5 enables the ones earlier versions created disabled, not the ones an owner disabled (#827, T-266 (Module cells by default)). Pages: [contention](concepts/contention.md), [peter-sm](entities/installation-peter-sm.md), [SBR](entities/device-sbr-battery.md).

## [2026-12-26] ingested | bar12 switched from the preview to the release

The five steps over the API at bar12: entry deleted, preview uninstalled and forgotten, 1.0.7 installed from this repository, restart, entry added again. 285 of 286 entity ids and both device areas came back by unique id; statistics carried on. The diagnostics download redacts the address, the options form wants every section, the diagnosis mode comes back without its test history. fwitten left alone: its entries were disabled by a user. Pages: [the switch](sources/bar12-preview-switch-2026-12-26-summary.md), [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-26] ingested | gerd's InfluxDB copy, killed for memory twice and stopped

The copy of gerd's YAML-package series to his device-scoped ids ran beside InfluxDB, some 300 times faster than over the VPN, and got InfluxDB killed for memory twice on his 4 GB host: pair after pair after eight minutes, then window by window before the first window, from 189 first-point queries in a row with swap already full. Home Assistant lost 40 and 72 events. Stopped with a few pairs copied. Pages: [the copy](sources/gerd-influx-copy-2026-12-26-summary.md), [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-26] ingested | gerd's paced InfluxDB copy took the host down

The paced resume (`--since`, `--max-heap-mb 700`) wrote 2023-11 to 2025-03-13 without a kill of InfluxDB, then gerd's 3.8 GB host ran out of memory and stopped answering; added to [gerd-influx-copy-2026-12-26.md](sources/gerd-influx-copy-2026-12-26-summary.md).

## [2026-12-25] ingested | sh10rt-v112-3p-thesimplez-anon-558035-battery-sbr128-meter-direct-lan

[TheSimpleZ](entities/installation-thesimplez.md)'s SH10RT-V112 on `SAPPHIRE-H_01011.71.21`, the first reading of that version: 13200, 13250, 13265 and 13280 never answer, as on 95.03, 95.01 and 51.05. Pages: [the diagnosis](sources/sh10rt-v112-3p-thesimplez-anon-558035-battery-sbr128-meter-direct-lan-summary.md), [71.21](entities/firmware-sapphire-h-01011-71-21.md).

## [2026-12-25] updated | 71.21 gated off 13200 and 13250-13280

On that reading `SAPPHIRE-H_01011.71.21` joins `ABSENT_ON_FIRMWARE`. Pages: [firmware gating](concepts/firmware-gating.md), [71.21](entities/firmware-sapphire-h-01011-71-21.md).

## [2026-12-26] ingested | bleughb's SG5.0RS pair, second readings (#786)

Two diagnostics downloads: South's eight-day recording shows the output following every power limitation (5008) the owner's export-limiting automation set, 17 to 92 %, within 4 %, with work state 0x8200 (dispatch run) while limited. North carries the first SG capability test on an SG-RS: the readback matched, and the effect runs said "nothing measurable" and "could not tell" while the same automation moved 5008 from 23 to 26 %. The documented-device engine now reads its written controls after the watch and calls a run whose value moved inconclusive. Pages: [the recording](sources/bleughb-sg-limit-recording-2026-12-26-summary.md), [North](sources/sg5-0rs-1p-bleughb-anon-916278-2-summary.md), [South](sources/sg5-0rs-1p-bleughb-anon-855412-2-summary.md), [SG-RS](entities/device-sg-rs.md), [bleughb](entities/installation-bleughb.md), [the capability test](concepts/capability-test.md).

## [2026-12-26] ingested | gerd's InfluxDB copy finished while the host was unreachable

All 158 groups ok at 07:08; the host answered nothing on the network from about 03:45 until restarted; added to [gerd-influx-copy-2026-12-26.md](sources/gerd-influx-copy-2026-12-26-summary.md).

## [2026-12-26] ingested | gerd from the preview to 1.0.8

337 of 344 ids back; the managed wallbox refuses the phase setpoint 21204 from outside, so its repair stays open; [gerd-preview-switch-2026-12-26.md](sources/gerd-preview-switch-2026-12-26-summary.md).

## [2026-12-26] built | iHomeManager: second connection per port, charger-mode readback, feed-in limit under a manager

The iHomeManager diagnosis asks each of 502-504 on a second connection (T-244 (iHomeManager connections per port)); the capability test gains an opt-in readback of the charger's mode (8048) while no car is plugged in (T-260 (Charger mode through iHomeManager)); one owner's report that the manager switches the inverter's 13087 back off is on the page, and the help sends the limit to the iHomeManager (T-261 (Inverter limits under iHomeManager)). Page: [device-ihomemanager](entities/device-ihomemanager.md).

## [2026-12-26] ingested | an SH15T on PEARL-H 01011.01.30 over RS485 (#786)

The oldest PEARL-H read, anonymous, through a Modbus server on the inverter's RS485 port, with two capability-test runs. 13250-13280 and 13200 drop the connection as on the old SH-RT versions: 01.30 is gated in `ABSENT_ON_FIRMWARE`, and its watched heartbeat, site import limit and global MPP scan put it in `CONFIRMED_ON_FIRMWARE`. RS485 reads as direct again; no transport answer fits it, T-270 (RS485 transport answer). Pages: [the reading](sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md), [01.30](entities/firmware-pearl-h-01011-01-30.md), [SH-T](entities/device-sh-t.md), [firmware gating](concepts/firmware-gating.md), [13080](entities/register-13080.md), [30230](entities/register-30230.md), [32998](entities/register-32998.md).

## [2026-12-27] code | MPPT3 kept through a night's zeros (#831)

An update after dark reloaded SH-T entries while MPPT3 read 0 V and 0 A, and `ZERO_MEANS_ABSENT` hid it until sunrise. A tracker the probe once granted is now kept in the entry (`seen_trackers.py`, `KEPT_ONCE_SEEN`), T-271 (MPPT3 kept at night). Page: [zero means absent](concepts/zero-means-absent.md).

## [2026-12-27] page | register 5017 reads 0 at low PV on P023

Four committed readings from three P023 SH10RTs show 5017 at 0 W while the MPPTs carry 104-160 W and the inverter feeds AC; P020 and P022 report low power, and one P023 reading did too, so power alone does not decide it. A dusk recording on P023 is wanted before T-272 (PV power below 5017). Pages: [register 5017](entities/register-5017.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md), [inverter self consumption](concepts/inverter-self-consumption.md).

## [2026-12-27] page | capability-test-restore: the global MPP scan is the third control never snapshotted

Found in the code review: `NEVER_SNAPSHOTTED` in `capability_test/probes.py` holds the start word, the heartbeat 13080 and the global MPP scan; the page named two.
## [2026-12-27] page | register-13000: on the YAML package's ids the running state is the package's text

Found in the code review: `sensor.py` shows the YAML package's text ("Stop", "Key stop") on legacy ids, so the export price blueprint's start guard compares it normalised.
## [2026-12-27] page | capability-test-restore: no 100 s wait at a stop; capability-test: the cable rule and the battery-moved rule

Doc round. The restore writes through the entry's shared connection, which Home Assistant closes on unload, reload and stop (read in its source, no test; T-294 (Restore under closed link)). The capability-test page carries the forced checks' revisions 5 and 6 and the feed-in ratio write's revision 2 (`capability_test/coverage.py`).
## [2026-12-27] page | serial-anonymization: the closing summary counts what answered unread on port 516

Doc round. `device-diagnosis/scripts/python/diagnosis_summary.py` gives a count per port, no longer the host's last two octets.

## [2026-12-27] page | emhass-plans-the-integration-applies: EMHASS refuses to plan without history of its load sensor

New concept from T-093 (EMHASS for Sungrow) at the maintainer's house (EMHASS 0.21.0): no plan until the load sensor has history, the add-on's config path and API token, deferrable hours counted down. See [EMHASS plans, the integration applies](concepts/emhass-plans-the-integration-applies.md).

## [2026-12-27] ingested | five readings: an SH15T on P073, oliver-graf's third, the #815 iHomeManager's extended test, an SH10RT-V112 on 51.04, the #831 download

Four from #786 and #815, one from #831. **P073's first capability test** (anonymous SH15T, WiNet-S2): the PV cut and the global MPP scan act and join `CONFIRMED_ON_FIRMWARE`; the EMS heartbeat did not end a charge within 66 s, the first such result, cause open (wanted list item 16). **oliver-graf's SH25T on P071 over RS485, in sunshine**: forced charge and discharge at the power asked at once, export 1253 W under a 1250 W cap (not judged, PV moved), 13088 written and 13074 following, a global MPP scan (P071 confirmed for it); items 14 and 20 narrowed. **The sixth iHomeManager's extended test** (#815): 8031 refuses while 8028 is off and stores the write once 8028 is switched on first; the cap's effect still unwatched. **JP's SH10RT-V112 on SAPPHIRE-H 01011.51.04**, a new firmware: 13200 and 13250-13280 time out, so 51.04 is gated in `ABSENT_ON_FIRMWARE`; heartbeat, site import limit, charge window and discharge windows watched and confirmed; its document's transport verdict *not determined* is the probe order behind a proxy, T-314 (Transport probe order). **The #831 download** (anonymous SH15T on P069, after dark): four trackers at 0 and no `mppt3` capability, which is what T-271 (MPPT3 kept at night) fixed; its daily import and export count, unlike jusmop's on the same firmware and dongle. Pages: [P073 reading](sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md), [oliver-graf's third](sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md), [the iHomeManager run](sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2-summary.md), [JP's reading](sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md), [the #831 download](sources/sh15t-b000v000p069-3p-anonymous-anon-820508-battery-sbh150-winet-lan-summary.md), [51.04](entities/firmware-sapphire-h-01011-51-04.md), [JP](entities/installation-jp.md), [P073](entities/firmware-pearl-h-b000-v000-p073.md), [P071](entities/firmware-pearl-h-b000-v000-p071.md), [P069](entities/firmware-pearl-h-b000-v000-p069.md), [iHomeManager](entities/device-ihomemanager.md), [13080](entities/register-13080.md), [30230](entities/register-30230.md), [32998](entities/register-32998.md), [31211](entities/register-31211.md), [13074](entities/register-13074.md), [firmware gating](concepts/firmware-gating.md), [zero means absent](concepts/zero-means-absent.md), [the capability test](concepts/capability-test.md).

## [2026-12-27] page | emhass-plans-the-integration-applies: the count-down is the car's, in wallbox.yaml

The skill keeps only the Sungrow devices (T-268 (EMHASS skill)): `doc/emhass/loads.yaml` became `doc/emhass/wallbox.yaml`. See [EMHASS plans, the integration applies](concepts/emhass-plans-the-integration-applies.md).

## [2026-12-28] page | capability-test-restore: a run holds the link itself

T-294 (Restore under closed link): core closes a shared Modbus connection when its last holder lets go, and an entry lets go first thing at an unload, so a restore wrote to a closed connection. Every writing run and repair now takes a hold tied to no entry (`write_owner.async_test_owns_writes`), the next setup waits for it, and a shutdown job waits for the run within core's 20 s. See [the restore](concepts/capability-test-restore.md).

## [2026-12-28] page | legacy-id-adoption: a silent recorder is not an empty one

T-297 (Recorder silence at claim): setup waits while a claim depends on the recorder's answer, the setup question is asked with a note that it could not check, and a switch of ids is not planned without it. See [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-28] page | emhass-plans-the-integration-applies: with one fixed price the battery plan is a tie

Found by the fresh-agent run of the skill against the simulator (T-268 (EMHASS skill)); the package now leaves the battery in self consumption under a fixed price. See [EMHASS plans, the integration applies](concepts/emhass-plans-the-integration-applies.md).

## [2026-12-28] page | serial-anonymization: a LAN address may be published, and the hooks read what the tests read

T-309 (Privacy guards reach): the maintainer's rule is that a LAN address (RFC 1918) may be published and a public address, a hostname or a DynDNS name never; the address test now flags every dotted quad outside the ranges that are nobody's. The shapes and lists moved to `scripts/dev/check_privacy.py`, which the hooks run over the staged files, the commit message and every pushed commit. See [serial anonymization](concepts/serial-anonymization.md).

## [2026-12-28] page | capability-test-restore, device-wallbox: three restores that could leave a house changed

From the code review (T-127 (Code review round)), decided on 2026-12-27. T-287 (Restart after failed run): no restart check after a run that ended on a lost link. T-277 (Managed restore by touched): the managed wallbox's restore writes back every word the run wrote, whatever a readback says. T-278 (Wallbox fallback step): the silence step marks the output current and start/stop as touched and is confirmed only where the car still charges and the setting is unchanged. See [the restore](concepts/capability-test-restore.md) and [wallbox](entities/device-wallbox.md).

## [2026-12-28] page | capability-test-restore: the documented engine starts a device after a refused stop too

T-288 (Documented engine and dongles): the SG and iHomeManager engine took a refused stop as nothing to undo; a dongle can refuse a stop it carried out, so the start now goes out after any stop attempt, and a 0x04 is a lost answer there. See [the restore](concepts/capability-test-restore.md).

## [2026-12-28] page | capability-test-restore: Ctrl+C from a terminal

T-292 (Second Ctrl+C in restore): a second Ctrl+C raised KeyboardInterrupt inside the loop and cut the restore short; the scripts' runner now cancels once and afterwards only says a restore is going on, and the finished restore decides the exit and the snapshot. See [the restore](concepts/capability-test-restore.md).

## [2026-12-28] page | capability-test: no check says "no effect" of an inverter that was not running

T-290 (Running guard everywhere): the guard of the two forced checks now holds for every bracket, with one revision up for each check it changes; the site import limit checks that its forced charge took. See [the capability test](concepts/capability-test.md).

## [2026-12-28] page | capability-test: the documented ledger gets revisions, and a dispute ends

T-289 (Documented ledger revisions): per-check revisions for the SG's and the iHomeManager's ledger, a disputed check given up after three tries, the card's verdict from a run that tried, and one module for the three ledgers' try limit. See [the capability test](concepts/capability-test.md).

## [2026-12-28] page | capability-test-restore: an unknown snapshot field is not restored; dead paths out

T-291 (Capability test leftovers): a leftover naming a field this version does not have is exit 5 unless its change log shows it unwritten; the documented engine's unread "unverified" restore, the ledger's notification text, a verdict nothing produced and the run budget option are deleted; the level check counts nothing at 100 % or at the minimum level. See [the restore](concepts/capability-test-restore.md) and [the capability test](concepts/capability-test.md).

## [2026-12-28] page | register-13074: no writer guesses the factor, and the field is plain

T-276 (Export limit map scale): the capability test wrote a tenth of the watts where its probe could not ask; it now writes at the factor measured on the exact firmware, and not at all on an unmeasured one, on a cable and at 0 W too. The field lost its divide-by-ten, PEARL-H_01011.01.30 joined the factor table from its committed probe answer, and the wanted list asks for the two firmwares where the question is open. Pages: [register 13074](entities/register-13074.md), [the capability test](concepts/capability-test.md), [the restore](concepts/capability-test-restore.md).

## [2026-12-28] page | capability-test: a run from Home Assistant against the simulator is stamped

T-295 (Simulator runs from HA): the integration built its runs without the stamp, so a run against the dev simulator was kept as a device's and could unlock a control. It now stamps a run where the device answers the placeholder serial or sits on a loopback address, in all three drivers, and each ledger keeps such runs apart. See [the capability test](concepts/capability-test.md).

## [2026-12-28] page | contention: a silent unit is asked once more before it is kept

T-298 (Lost reads at setup): one lost read at a pack, wallbox or EnergyBridge unit was stored as silence until *Look for new devices*. The prober now asks such a unit once more, after the inverter answers again and the backoff's first pause. In the integration, a pack's cell block and modules and an EnergyBridge's second channel are rechecked after each poll and reload the entry on growth, and the correction entities are dropped by the owner's options alone. Tests on a simulated link only.

## [2026-12-28] page | installation-code-imstillalive: a meter probe's 0 names no meter

T-280 (Meter label on zero): the document label called a meter probe that answered 0 a meter, against zero means absent; only the fallback to the poll's reading checked. The probe now needs a non-zero word. The two documents of this installation, written before, keep their names, and the corpus test allows `-meter-` from a 0 only below schema 34.

## [2026-12-28] page | capability-test-restore: the owner's controls refuse again right before each write

T-302 (Half-applied entity writes): a control checked the hold once and then waited on round trips (the export limit's scale probe, a read before a window write), so a run that started meanwhile got an owner's write inside its snapshot and restore. One helper now sends every owner's write: refusals before each, the lost-answer rule once, a read back after a write that failed part way. The EV charger's mode select decides its charging word after the mode is written, and a scale probe that left a register changed raises a repair. Simulated only.

## [2026-12-28] page | contention: a pack's read rides out the inverter's session reset

T-275 (Pack timeout after reset): the pack's coordinator took its entities away on one timeout or lost connection at its summary read, about once a night at two SH10RT-V112 (#826); the inverter's own blocks had been taught to ride that out. The pack's poll now waits for the inverter to answer, asks the block once more, and keeps its values for a few polls. From log lines only; no diagnosis.

## [2026-12-28] page | transport-detection: the probes ask 6100 before a register that may stay silent

T-314 (Transport probe order): a document read through a Modbus proxy gave the transport as not determined, because its probes asked 13250 first, the proxy left it unanswered and lost 6100's answer with it; its first probe, 5000, was lost the same way after the block read test. The probes now ask 6100 before 13250, wait for the link once after a probe left unanswered, and ask the first probe again when the link is back (`src/sungrow_modbus/document_probes.py`, `src/sungrow_modbus/diagnosis.py`). Held by `tests/test_diagnosis_api.py`, with a simulated link; not yet read on a proxy.

## [2026-12-28] page | serial-anonymization: a document carries a LAN address whole, and is not asked

T-317 (Full LAN address): the maintainer decided on 2026-12-27 that a LAN address may be published, anyone's, so a document now carries the address it was read at in `lan_address` where it is RFC 1918, loopback or link-local, and the tail in `ip_address_last_two_octets` as before; of any other host (public, 100.64.0.0/10, IPv6, a name) nothing, not even the tail a consenting owner used to give. The question in the diagnosis (`--address`), the options box *Publish the last two octets of the address* and the wiki test that kept documents' octets off the pages are gone (`src/sungrow_modbus/document_privacy.py`, `device-diagnosis/reference.md`, *How much of the address*).

## [2026-12-28] page | capability-test: a read that was lost is no sample

T-286 (Lost reads as samples): from the code review, not from hardware. A component that did not answer kept the poll before, and the behavioural checks counted it: a window read through contention repeated the one before it, a heartbeat charge stayed held, a snapshot stored a decoded value older than its raw word, the guards passed on an old running state, a forced startup was "still in standby" on one early read, and a scan "not seen" by readings that all came after it. A sample now gives None for such a field, a window needs three real samples, single-sample decisions ask three times, and every check judged by power or state went up one revision (`coverage.CHECK_REVISIONS`), so kept runs measure them again.

## [2026-12-28] page | transport-detection: the generated tables read the measurement first

T-306 (Measured transport first): `doc/compatibility.md` let an owner's `direct_lan` outrank a refused 6100 and took the dongle mark from the cell's words, so omar's SH10T and two of maximo101's SH10RS documents printed MPPT3 and MPPT4 "yes" from a module's zeros and were compared as cable readings. One helper, `route_of`, now gives all three generators the measured claim first; the cell shows a contradiction as both, and the page says that wallbox, iHomeManager and Logger documents have no table.

## [2026-12-28] page | serial-anonymization: a serial is blanked wherever its words appear

T-282 (One-shot serial word mask): the recording blanked any run of words spelling a known serial and dropped a reading whose text held one; the one-shot document masked only the documented block and filtered readings by field name, and the meter's and the wallbox's sections likewise. All three now run the same mask, moved to `document_privacy`. From the code review; no document is known to have carried a serial this way, and the committed ones cannot be assembled again to check, since their serials are stand-ins.

## [2026-12-28] page | mdns-browse-is-a-floor: instances nobody answers for share one wait

T-284 (mDNS browse blocks loop): `async_mdns_services` resolved each instance inside a threaded `ServiceBrowser`'s handler, one 2 s timeout after another, and cancelled the browsers on the loop thread while handlers were still waiting. Reproduced with five instances advertised by PTR record alone: 13.3 s for a 2 s browse, and `EventLoopBlocked`. It now uses `AsyncServiceBrowser`, takes names down in the handlers and resolves all of them at once (`RESOLVE_MS`, shared with the Sungrow browse): 5 and 40 such instances both took 5.0 s. Instances that do resolve did not show the stall.

## [2026-12-28] page | failed-read-is-not-refusal, padded-frames: the block read test's two false evidences

T-283 (Block test timeout evidence): a block that answered on the raw client's retry was reported as a dropped connection whatever made the client reconnect, so a timeout over a cable ended as advice to isolate a register that reads; the client now counts the reconnects a timeout had a part in, and such a read is a timeout. A frame shorter than its declared byte count was raised as a padded frame and printed "ask for 0"; it is `TruncatedFrame` now, reported as a rejected frame with no count.

## [2026-12-28] page | capability-test-restore: three wrong exits of the capability test script

T-293 (Diagnosis script exits): `--export-scale` writes without a snapshot, so Ctrl+C after its write ended as "nothing is left changed", exit 1; the probe now announces its first write and an interrupt or lost link after it is exit 5 with what 13074 and 13087 held, and `--export-scale --simulated --merge-into` is refused. A snapshot save that failed before the restart's stop was re-raised outside the engine's handling and ended a complete, restored run as "nothing ran -- could not connect"; it now costs only the restart. `--restore` given damaged JSON ended in a traceback; it is a sentence and exit 5. Printed commands name `diagnosis.cmd` and quote for `cmd.exe` on Windows (`launcher`, `quoted` in `probe.py`); not run on Windows.

## [2026-12-28] page | capability-test-restore: a repair lists what is still changed, for every driver

T-296 (Capability test drivers): the documented driver kept a whole leftover when its restore put back only part, and the wallbox driver never recorded what a restore had put back, so their repairs listed settings that were already back. The documented one now keeps the remainder; the wallbox one records `back` beside its touched list, which stays whole for the restore's order. A wallbox leftover is announced by the repair alone: only a wallbox entry may write, so the log line on inverter entries could never fire, and on wallbox entries it contradicted the repair. The ledger loader and the download notification's text exist once (`kept_firmware.kept_runs`, `download.async_offer_text`), and the device summaries and the repair's stop line are translated.

## [2026-12-28] page | contention: a promotion set the entry up twice

T-300 (Options flow double work): the options flow wrote the entry's data and then let the flow write its options; each update called the listener, and each call set the entry up again, measured as two setups for one promotion with a changed poll interval (`tests/test_config_flow_promote.py`). Both go in one update now. The options page words the route setup measured and asks 6100 itself only where setup got no answer; an EnergyBridge is not asked for where a wallbox answered at unit 3 and was left to an entry of its own; a confirmed id switch stores the slot its plan was made for; a Site connects the entry-changed signal once.

## [2026-12-28] page | failed-read-is-not-refusal: a busy dongle is not an absent EnergyBridge

T-279 (Device package duplication): `energybridge.async_probe` read a dongle's 0x04 or 0x06 as "no bridge here"; it raises now, as the pack's probe does (`SETTLES_NOTHING`), so a caller can tell it from a refusal. Both callers treat a raise as "not found this time", so nothing changes for a user. The rest of the task is one definition where there were several, with no change in behaviour: the on/off word pair (`const.MODE_ENABLED`, `MODE_DISABLED`), the wallbox's charging code and its tests' plan, the holding-or-input reader (`addresses.read_words`), the filename part of a reporter's name (`document_privacy.filename_part`), a code's meaning (`model.meaning`), runs of consecutive numbers (`model.runs`). A test holds each control of the SG's and the iHomeManager's capability tests to the address its map declares (`tests/test_documented_controls_match_maps.py`); the tests' own decode and scales stay hand-typed.

## [2026-12-28] ingested | four readings from #786: the first K (an SH5K-30), an SH25T behind a wired WiNet-S2, jusmop's second, an SH15T on PEARL-H 01011.01.31

**ScotchlineHome's SH5K-30 over its own LAN port, read-only, the first reading of the K family** (`device-sh-k`): version 1 is `LCD_SH5K-30_V01_V01_U`; 5720 for 27, 13200, 13250, 13265 and 13280 time out three rounds of three, and every fast input field is empty in the reading and in 1030 recorded polls while the dump holds the trackers and the phase, so the integration grants no battery and shows no forced-charge controls there; 0xFFFF decodes as 655350 W at 33047 and 33048. Read from the document, not reproduced: T-321 (K family silent block). **Adam Grieger's SH25T on P071 through a wired WiNet-S2, two SBR192 and an EnergyBridge EB80T**: the PV cut (13878 W to 53 W and back) and the global MPP scan (445 V to 306 V) act, both already confirmed on P071; forced discharge could not tell, 13074 was not written (its scale undetermined at 15000 W), 33209 refuses 0x04. The file is committed under the name the document derives (`battery-sungrow`), not the uploaded `battery-sbr192`. **jusmop's second reading of the SH15T on P069, on 1.0.9**: its outcome 4 is a forced discharge of 1250 W commanded and 10 W measured at 100 % state of charge, judged *off by a decade*; a battery that did not move settles nothing, which `capability_test/effects_bracket.py` already asks for on main (`EFFECT_FLOOR_W`), unreleased. 13088 written at 99 % with 13074 following from 15000 to 14850 W; the daily import and export counters still stand at 0. **brucesm's SH15T on PEARL-H 01011.01.31, a new firmware, from a Home Assistant diagnostics download** (posted by StepsInTime, 37 kept runs, SBH400, WiNet-S over WiFi): the EMS heartbeat ended a charge 42 to 44 s after the last write and the global MPP scan moved tracker 1 from 327 V to 780 V, so 01.31 joins `CONFIRMED_ON_FIRMWARE` for both (`capabilities.py`); the site import limit could not tell three times and is not added; 13250 is refused, so the document names its firmware by 2582 alone, and `scripts/generate/firmware_readings.py` now takes version 1 from the reading where there is no dump (which also places swo14's seven dumpless SH10RT-20 readings in the firmware table). Wanted list: items 1 and 16 reworded.

## [2026-12-28] concept | a sum over members has no statistics

The Site's lifetime totals lose their state class: the sum steps by a whole counter when an inverter joins, leaves or is swapped, which Home Assistant's statistics book as energy, and a moved `last_reset` books the whole value (1900 kWh plus a named 1 MWh sensor gave a row with sum 2900, measured in a throwaway test). New page `concepts/a-sum-over-members-has-no-statistics`.

## [2026-12-28] convention | a stand-in has six digits

Every stand-in in the tree is cut to its first six digits, file names and wiki page names included (150 stand-ins, none sharing its six digits; 340 files renamed), and both producers make six (`document_privacy.STAND_IN_DIGITS`, the wallbox's block stand-ins with it). As long as its serial, a stand-in left one or two candidates to anyone hashing every serial. The raw sources in `device-diagnosis/results/` and `.wiki/raw/` were changed for this once, by the maintainer's decision. Git history and the files posted in issues keep the long form. Page: `concepts/serial-anonymization`.

## [2026-12-28] ingest | fwitten's pair at first light: 5017's zero, measured

`raw/witten-low-light-5017-2026-12-28.md`, read-only at both P023 inverters' LAN ports every 5 s: 5017 reads 0 W on every poll below a tracker sum of about 100 W, flickers between 0 W and the real figure up to about 200 W, and holds above; 13002 stepped with 5017's integral, so it leaves that energy out. The integration now shows the tracker sum for that 0 (`Derived.pv_power`, handed out by `SungrowInverter.shown`), T-272 (PV power below 5017). Pages: sources/witten-low-light-5017-2026-12-28-summary (new), entities/register-5017 (rewritten, the wanted recording dropped), entities/firmware-sapphire-h-b001-v000-p023, index.

## [2026-12-28] ingested | an anonymous SH15T over RS485, the 01.30 machine updated to P073

`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json` from #786, its stand-in cut to six digits: the machine read on PEARL-H 01011.01.30 two days before, now on P073, with one capability-test run at dawn. Every block answers (the firmware block and meter channel 2 hung up on 01.30), so that hang-up is 01.30's own. The EMS heartbeat ended a 1249 W charge after 37 to 40 s with the EMS mode read at 0, which settles the run through a WiNet-S2 that saw a charge go on as the dongle's or the house's; a 3720 W site import cap held; 13088 stored 99 % and 13074 followed. Code: P073 joins `EMS_HEARTBEAT_CONTROL` and `SITE_IMPORT_LIMIT_CONTROL` in `CONFIRMED_ON_FIRMWARE`. Wanted list: items 13, 14, 16 and 20 name P073. Evaluated, nothing else to change: the unenforced bounds of 33047, 33048 and 13052 and 33208's refusal are as on the other PEARL-H; 32998 takes 5001 on this SH15T with no dongle in the path. Pages: the source summary (new), firmware P073 and 01.30, registers 13080, 32998 and 13074, device-sh-t, index.

## [2026-12-28] updated | a run's hold of the connection names the link as setup did

[The restore](concepts/capability-test-restore.md): on 1.0.10 every capability test and repair of a wallbox with an entry of its own was refused by core, "already in use with different link settings", before its first write. Seen confirming the wallbox repair at gerd's; nothing was written. Code: `links.link_of` is the one place setup and the runs take the link from.

## [2026-12-28] ingested | Tobi's SH15T on P073 through a WiNet-S2: daily import falls behind its total

`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan.json` from #786 and #832, its stand-in cut to six digits. 13036 stood at 0, 1.8 and 1.9 kWh while its total rose 1 kWh each time, so a register can stand still above 0 and count short. Code: `src/sungrow_modbus/hybrid_inverter/grid_day.py` compares what both rose over a kWh, not only a register at 0, and believes the register again only after a day it kept up. The EMS heartbeat ended a charge through a WiNet-S2, so the other P073 machine's miss was not the dongle as such. Two checks no run here can settle keep auto repeat going without end: a task. No other code change: the PV cut, the MPP scan, 13088 and 13074 act as P073 is listed. The wanted list is unchanged, every row it bears on names P073 already. Pages: the source summary and the installation (new), firmware P073, registers 13080, 30230 and 31211, device-sh-t, index.

## [2026-12-28] updated | 5017's 0 W is not the inverter's own consumption

[Register 5017](entities/register-5017.md): checked against the first-light recording of fwitten's pair. Where it answers it equals the tracker sum, and while it reads 0 the inverters feed out, so nothing is being subtracted.

## [2026-12-28] updated | 8029 is not tied to 8031 on the iHomeManager

Prompted by #815, where the owner says the app's 60 % applies to the PV array's kWp. Across the six units read, 8029 is 7.3 kW beside 60.0 % on one, but 4.9 kW and 15.0 kW beside 0.0 % on two others, and 0.0 kW on the rest, all with 8028 = 0x55. So 8029 is not the ratio times the rated power; what sets it is open. Page: [iHomeManager](entities/device-ihomemanager.md).

## [2026-12-28] updated | 8029 matches 60 % of the array's kWp on the iHomeManager

The #815 owner gives the PV array as 12.22 kWp; 60 % of it is 7.33 kW, the 7.3 kW in 8029. So 8029 is likely the limit in kW the app derives from the ratio and the array's size; one match, not a watched change, which T-326 (Guided steps) will take. The array's size is in no register documented for an iHomeManager or a hybrid; the SG protocol's holding 5016 has it for string inverters. Pages: [iHomeManager](entities/device-ihomemanager.md), [its sixth reading](sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-summary.md).

## [2026-12-28] created | Guided steps

T-326 (Guided steps): the dashboard's steps card has the owner change one setting in the app while Home Assistant reads the registers that should follow; read only, kept per firmware, carried in the document as `interactive_diagnosis` (schema 35). Two steps, no run on hardware yet: the iHomeManager's feed-in limit (8028, 8029, 8031, with the array's kWp) and the SG's export limit (holding 5010, 5011, 5015, mapped as `SgExportLimit` and left unpolled). Pages: [Guided steps](concepts/interactive-diagnosis.md), [iHomeManager](entities/device-ihomemanager.md), [SG-RT](entities/device-sg-rt.md).

## [2026-12-28] renamed | Guided steps are the interactive diagnosis

The maintainer found "guided steps" unclear; the feature is now *Interactive diagnosis* (*Interaktive Diagnose*) on the dashboard, and `interactive_diagnosis` in the code, the websocket commands and the document key, before any release carried the old name. The entries above name it as it was then. Page: [Interactive diagnosis](concepts/interactive-diagnosis.md).

## [2026-12-28] updated | The "Name and assign" screen renames the legacy ids

#834: on Home Assistant 2026.12.3, an area set on the config flow's last screen made the frontend rename every entity of the device to its automatic id, the legacy ids setup had claimed included (0 of 269 left). Read in the frontend bundle (`_flowDone`, `get_automatic_entity_ids`). Page: [Adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-28] updated | An id preset by the entity outlives the area, and the package's split series

A throwaway test: with `entity_id` set before the entity is added, Home Assistant's automatic id stays the legacy one after the device gets an area and a name. And the package's own history shows where it split a series at an update. Page: [Adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-28] updated | Adopted ids survive naming the device

Built for #834: the preset id, the way back in the options in one step, and the list of changed ids following a rename. Page: [Adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-28] updated | Joining the years the YAML package left behind

Built: a repair that puts the plain id's older hours in front of the adopted `_2` series, and how Home Assistant counts a series' first hour. Page: [Adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-28] updated | The inverter's clock

Two sensors, a check and a button for 5000-5005, restored by offset; no document names NTP over Modbus. Pages: [Registers 5000-5005](entities/register-5000-to-5005.md), [The capability test's restore](concepts/capability-test-restore.md), [The capability test](concepts/capability-test.md).

## [2026-12-28] ingested | ST's SH10RT, the first on P019 (#835)

Read only: no PV cut, charge from PV 17 % above the charge with no broken word (the containment check's margin is 25 % now), a charger port set beside an Elli wallbox. Pages: [the diagnosis](sources/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan-summary.md), [P019](entities/firmware-sapphire-h-b001-v000-p019.md), [ST](entities/installation-st.md), [A million kWh is not a reading](concepts/a-million-kwh-is-not-a-reading.md), [Energy history](concepts/energy-history.md), [Register 33539](entities/register-33539.md).

## [2026-12-29] updated | What names a house besides an IPv4 address

IPv6 and MAC addresses and DynDNS names are refused by the hooks and the gate. Page: [Serial anonymization](concepts/serial-anonymization.md).

## [2026-12-29] updated | evcc through Home Assistant alone

A skill for owners' assistants, and no Sungrow device in evcc, a standalone wallbox included. Page: [Can evcc drive a managed wallbox through Home Assistant?](queries/can-evcc-drive-a-managed-wallbox-through-ha.md).

## [2026-12-29] ingested | gerd's wallbox: the two masked blocks, read raw

Input 21211-21214 is AP001021 on three wallboxes and is published; the twenty digits at holding 21250-21259 differ, are not on the labels and stay masked. An image needs a recorded look before it is committed. Pages: [the reading](sources/gerd-wallbox-masked-blocks-2026-12-29-summary.md), [the wallbox](entities/device-wallbox.md), [Serial anonymization](concepts/serial-anonymization.md).

## [2026-12-29] ingested | the first clock write, at mkaiser's SH10RT on P020

Registers 5000-5005 set 60 s ahead in one write, ran on from there, went back by their offset. *Set clock* is granted on P020; elsewhere a device's own test unlocks it, and the dashboard names it only while that check is switched on. Pages: [the run](sources/mkaiser-inverter-clock-2026-12-29-summary.md), [registers 5000-5005](entities/register-5000-to-5005.md), [P020](entities/firmware-sapphire-h-b001-v000-p020.md), [mkaiser](entities/installation-mkaiser.md), [the capability test](concepts/capability-test.md), [firmware gating](concepts/firmware-gating.md).

## [2026-12-29] code | MPPT3 after an update installed at night (#831)

The list of seen trackers started empty, so the first setup after dark still read a night's zeros as absence. Setup now also takes in the trackers the saved daylight readings watched carrying current. Page: [zero means absent](concepts/zero-means-absent.md).

## [2026-12-29] ingest | bigz2012's SH10RS on P073 and ScotchlineHome's SH5K-30, second reading (#786)

The PV cut is watched on P073 (10046 W, 68.5 W, 10027 W) and offered there; the charge total still misses a wrap; the forced discharge judged off by a decade came with PV at the inverter's rating. The SH5K-30 leaves the same five blocks unanswered without a second client, so they are absent on its firmware and 5720 is a component of its own. Pages: [the SH10RS](sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md), [the SH5K-30](sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md), [P073](entities/firmware-sunstone-h-b000-v002-p073.md), [SH-K](entities/device-sh-k.md), [firmware gating](concepts/firmware-gating.md), [31211](entities/register-31211.md).

## [2026-12-29] finding | a daily export that runs ahead of its total (#832)

Reported on an SH15T on P073: daily export crept up at night with the total standing, then stood while the total rose. The stand-in took the lead for keeping up and came 1 kWh late; now a lead is no credit. Page: [SH-T](entities/device-sh-t.md).

## [2026-12-29] code | hours of the old id inside a gap of the living series (#836)

Where the package's two ids took turns, the repair joined only the hours before the living series. It fills gaps of a day and more too, and offers them to whoever confirmed the first join. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2026-12-29] ingest | the first beta at bar12 and gerd

1.0.13b1 installed at both through the Marketplace; with the *Pre-release* switch on, the update entity still offered v1.0.12 until the version was picked by hand. No id lost. Page: [sites-beta-install-2026-12-29.md](sources/sites-beta-install-2026-12-29-summary.md).

## [2026-12-29] finding | deleting the old InfluxDB series after a copy

Step 6 of the InfluxDB guide tested on a local InfluxDB 1.13.2: its bound matches nothing after a copy, the plan's cut-off does; space comes back at the next full compaction. Page: [The old InfluxDB series after a copy](concepts/influxdb-old-series.md).

## [2026-12-30] update | switched-off tests said

A run records the permissions it lacked (`not_allowed`); the feature report says *switched off* for a set whose only check had no leave; the clock and wallbox switches are labelled experimental. Page: [The capability test](concepts/capability-test.md).

## [2026-12-30] update | managed wallbox test from the inverter entry

An inverter entry that reads its wallbox behind its own dongle may run the managed test itself, by the experimental *Wallbox test* among its allowed tests; for an AC011E-01 with no Modbus at its own address (#828). Page: [Sungrow AC wallbox](entities/device-wallbox.md).

## [2026-12-30] update | one sweep of the units behind a dongle

#839: an SH25T's WiNet-S2 forwards two SBR192 at 2 and 3 and an EB80T at 4, so the bridge, asked at 3 alone, was never found. Setup now sweeps the units once and names each by what it answers (`src/sungrow_modbus/sweep.py`): 2 to 4 always, past 4 while the unit before answered; the diagnosis asks unit 4 for a meter where unit 3 answered. A second pack is found and logged, not yet read. Pages: [Sungrow EnergyBridge (EB80S)](entities/device-energybridge.md), [Identify by what answers](concepts/identify-by-what-answers.md), [SBR battery](entities/device-sbr-battery.md).

## [2026-12-30] update | the diagnosis reads a second pack

The diagnosis asks unit 3 (behind a pack at 2) or 201 (behind one at 200) for a second pack and reads its registers into `battery_pack.further_packs`, so a two-pack reading can confirm its map before a device is built on it (T-347 (Second battery pack)). Page: [SBR battery](entities/device-sbr-battery.md).

## [2026-12-30] update | Home Assistant's diagnosis reads a second pack

Home Assistant's diagnosis reads each pack after the first that setup's sweep found into `battery_pack.further_packs`, as the terminal diagnosis does, so a two-pack owner can supply the reading from the Diagnosis tab (T-347 (Second battery pack)). Page: [SBR battery](entities/device-sbr-battery.md).

## [2026-12-30] ingested | seven diagnoses from #786 and #839

An anonymous SH10RT-V112 on 01011.95.01 through a WiNet-S: the EMS heartbeat, the site import limit and the global MPP scan watched, so 95.01 joins `CONFIRMED_ON_FIRMWARE` for the three; the discharge windows not. Wayne's SH5K-V13, the second K model: the SH5K-30's silent blocks again, so `LCD_SH5K-V13_V40` joins `ABSENT_ON_FIRMWARE`. Stefan's two SH6.0RT-V112 on the new 01011.51.08: 13200 and 13250-13280 drop the connection, in `ABSENT_ON_FIRMWARE`. PVSonnenfreund's two S1600S, the first microinverters read: model and firmware answer, no SG or hybrid block. Adam Grieger's SH25T read again for #839. Pages: [95.01](entities/firmware-sapphire-h-01011-95-01.md), [51.08](entities/firmware-sapphire-h-01011-51-08.md), [SH-K](entities/device-sh-k.md), [S1600S](entities/device-s1600s.md), [13080](entities/register-13080.md), [32998](entities/register-32998.md), [Wayne](entities/installation-wayne.md), [Stefan](entities/installation-stefan.md), [PVSonnenfreund](entities/installation-pvsonnenfreund.md), [Adam Grieger](entities/installation-adam-grieger.md).

## [2026-12-30] update | parallel stacks get their datasheet limit

A summed capacity above the family's largest model, with the family's word from 13280, is read as parallel stacks: the family's watts per kWh times the sum, which is the same however it splits (T-346 (Parallel stacks power limit), #839). Page: [SBR battery](entities/device-sbr-battery.md).

## [2026-12-30] update | a discharge held back by a full AC side is no scale fault

The effect judge takes a decade within the command's own 25 %, not 35 %, and a forced discharge is not commanded where PV leaves the inverter's rating no room for it (T-332 (Discharge at full PV), bigz2012's SH10RS on P073). Page: [the bigz2012 P073 test](sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md).

## [2026-12-30] update | the InfluxDB copy fills the gaps where two ids took turns

On 1.x `influx_copy.py` also copies the old id's points inside each gap of a day or more in the new series, found day by day a week per query, kept in the plan file as `gaps`; the delete stays bounded at the cut-off (T-336 (InfluxDB copy fills gaps), #836). Page: [deleting the old series](concepts/influxdb-old-series.md).

## [2026-12-30] update | a microinverter gets the guided step *Power limit in the app*

`micro_inverter_power_limit` watches input 5506 and 5509 while the owner sets a limit in iSolarCloud and types it in W, and judges 5509's unit; the micro entry reads it over its unit and files runs under the firmware read at setup. Pages: [interactive diagnosis](concepts/interactive-diagnosis.md), [S1600S](entities/device-s1600s.md). T-225 (S1600S microinverter support).

## [2026-12-30] ingest | Rittek's SH8.0RT on 95.03 and the anonymous SH15T's third reading

Rittek's SH8.0RT-V112 on 01011.95.03 over its LAN port watched the EMS heartbeat, the site import limit, the forced-charging window, the discharge windows and the clock: 95.03 joins each in `CONFIRMED_ON_FIRMWARE` (the discharge windows with swo14's). Its outcome 5 is a night restart that stayed in Standby at the 20 % floor, every setting restored; a counterexample to peter-sm's night restarts, so the battery level stays no reason to skip it. The SH15T on P073 over RS485 watched the discharge windows (3599, 0, 1334.5 W): P073 joins `DISCHARGE_SCHEDULE_CONTROL`. Pages: [Rittek's reading](sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md), [installation](entities/installation-rittek.md), [the SH15T's](sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485-summary.md), [95.03](entities/firmware-sapphire-h-01011-95-03.md), [P073](entities/firmware-pearl-h-b000-v000-p073.md), [13080](entities/register-13080.md), [32998](entities/register-32998.md), [5000-5005](entities/register-5000-to-5005.md), [the capability test](concepts/capability-test.md), [SH-RT](entities/device-sh-rt.md). T-061 (Ingest new diagnoses).

## [2026-12-30] fix | anon-400533's summary: P073's heartbeat

The summary said P073 stays out of `EMS_HEARTBEAT_CONTROL`; two other P073 machines put it in since. It now says so, and that a second Modbus client in that house (a Nibe heat pump, by the owner in #786) is the likelier cause of its one charge that went on. Pages: [the reading](sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md).

## [2026-12-30] ingested | the S1600S register overview, by its owner

PVSonnenfreund's overview from #773, frozen in `raw/` with their leave to use it: the power limitation is holding 31204 (switch, followed when switched in the app) and 31206 (the limit in 0.1 W, one value), input 5506 and 5509 its readback, and the codes of 5221. The diagnoses' dumps are keyed by protocol address, so the "5 and 0" the S1600S page gave for 5506 and 5509 were 5507 and 5510: the two hold 0 and 800. Their scans got exception responses where the diagnoses recorded `no_answer`, and a read across input 30339 shifted by one. Pages: [the overview](sources/s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md), [S1600S](entities/device-s1600s.md), [the October list](sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md).

## [2026-12-30] update | the S1600S power-limit step watches the settings too

`micro_inverter_power_limit` now watches holding 31204 and 31206 beside input 5506 and 5509 and judges 31206's unit too; a step reads once per register space, and a refused read leaves out only its fields (`refused_fields`, section schema 2). The microinverter's diagnosis reads holding 31200-31229. Pages: [interactive diagnosis](concepts/interactive-diagnosis.md), [S1600S](entities/device-s1600s.md).

## [2026-12-30] ingested | whether an AC011E-01 answers Modbus at its own address

#828's owner found 502, 516 and 443 refused on an AC011E-01 on WLAN; four evcc discussions, evcc's template and KevinD987/sungrow-ac011e agree that its WLAN serves the app and OCPP and that Modbus is RTU on its RS485 at unit 248, reached through the WiNet-S or a gateway that takes it from the inverter. Whether a newer firmware opens 516 is unknown. Pages: [the reports](sources/ac011e-01-own-address-2026-12-30-summary.md), [wallbox](entities/device-wallbox.md).

## [2026-12-31] ingested | the clock set on P022 and P023, on 1.1.0b1

1.1.0b1 installed at gerd and bar12 through their Marketplaces, then each Home Assistant's extended
run with every *Allowed tests* switch on (`raw/hardware-session-2026-12-31.md`). Both clocks moved
59 s of 60 s and ran on 12 s: P022 and P023 join `CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]`. 20 passed,
5 not supported, none failed at each; everything restored at the first attempt. Pages: the two
source pages, register 5000-5005, P022, P023, the installations gerd and bar12, the index.

## [2026-12-31] update | upper bounds on P022 and P023 with an SBR096

From the same two runs: 13058 refuses 101 %, while 33047, 33048 and 13052 store 4960 W over a
4860 W ceiling and the start powers 1010 W, at gerd (P022) and bar12 (P023). Pages: P022, P023.

## [2026-12-31] update | a battery already near the forced command is not measured

An MG6RL in #786 held 537 W from PV under a 700 W forced charge, which the bracket took for landing
on the command. Staying within the tolerance it was already in is now not measured; forced charge
revision 7, forced discharge 8. Page: the capability test.

## [2026-12-31] ingested | the first MG, an MG6RL on BARITE-H P021, and a second SH5K-30 on version O

AndreSteynPersonal's MG6RL (#840, #786), anonymous, through a WiNet-S2: read only and two extended runs. The global
MPP scan watched (tracker 2 from 297 V to 137 V), so P021 joins `CONFIRMED_ON_FIRMWARE[GLOBAL_MPP_SCAN_CONTROL]`;
the export limit watched, 13074 as handed. The BMS limits and BDC rating read 0 without BMS communication; the forced
charge was not measured (537 W throughout), the forced discharge and the charge ceiling could not tell (T-355
(Forced discharge settling), T-356 (Charge ceiling recovery wait)); 33208 two answers through the dongle, as at bar12
and gerd; Fault in 13000 with the fault words at 0 (T-028 (Fault words in fault)). agrow74's SH5K-30, anonymous,
with a BYD battery: version O times out on the same five blocks as version U, so it joins `ABSENT_ON_FIRMWARE`; read
before 1.0.13b1, it missed the battery as T-321 (K family silent block) describes. Pages: [MG](entities/device-mg.md),
[P021](entities/firmware-barite-h-b001-v001-p021.md), [SH-K](entities/device-sh-k.md),
[WiNet-S](entities/device-winet-s.md), [30230](entities/register-30230.md), [13074](entities/register-13074.md), the
four source pages.

## [2026-12-31] ingested | the MG5-12RL user manual: no LAN port of its own

Sungrow's MG5/6/8/10/12RL user manual (UEN-Ver13-202604) and the MG datasheets: the inverter's only network path
is the WiNet-S2 at COM1, whose Ethernet socket is the datasheets' "Ethernet (optional)"; COM2's RS485 is the
meter's and the BMS port's is reserved. So every MG is read through its dongle and none can be compared over a
cable. Pages: [the manual](sources/mg5-12rl-user-manual-ver13-summary.md), [MG](entities/device-mg.md),
[where Sungrow's documents are](queries/where-are-sungrows-documents.md).

## [2026-12-31] update | The diagnosis compares single reads with the dump's blocks through a module
From schema 36 a diagnosis through a communication module reads every holding word its dump answered once more,
alone, and publishes `read_framing`: what differs twice, what moved, what was lost (`src/sungrow_modbus/read_framing.py`),
so a WiNet-S2 shows whether it answers some registers from a copy of its own without a cable beside it. Pages:
[WiNet-S](entities/device-winet-s.md).

## [2026-12-31] ingested | the diagnosis's single-read comparison at bar12 through its WiNet-S
Its first run on hardware, read only. Nine of 487 holding words read 0 alone, the same nine twice and all on the list of
2026-12-19; the other nine of that list, the charge window 33210-33214 among them, agree now, with the block words
unchanged. So the dongle's copy goes stale and is refreshed, and agreement in one diagnosis clears nothing. 84 s for the
comparison. Pages: [the source](sources/dongle-read-framing-2026-12-31-summary.md), [WiNet-S](entities/device-winet-s.md),
[bar12](entities/installation-bar12.md).

## [2026-12-31] update | Setup asks a typed address again after a dropped session
#842: an SH10RT-20 reset setup's session on its LAN port, and setup had one try. It now asks again after 5 and 20 seconds
and has an error of its own. Not proven at that house. Pages: [contention](concepts/contention.md).

## [2026-12-31] update | A landing is judged ahead of drift, a stopped charge is waited for, Fault counts as a fault
From the MG6RL's extended runs (#786) and the published runs the same rules had left open: a forced power on its command
and clear of both neighbours is confirmed, and the charge ceiling waits up to 120 s for the charge to come back. *Fault
reported* is on in the Fault state too (#840). None of it seen on hardware yet. Pages:
[capability test](concepts/capability-test.md), [MG](entities/device-mg.md).

## [2026-12-31] update | An empty unit no longer costs every start
Discussion #828: 1.1.0's unit sweep asked each empty unit behind a dongle again at every start where the house has a pack
or a wallbox. A kept silent unit is now asked only for a device that was not found. Shown in a test, not at that house.
Pages: [contention](concepts/contention.md).

## [2027-01-01] ingest | A backup download fills the link to gerd's Pi
A one-stream download from gerd's Home Assistant Pi kept the router-to-Pi hop full; the Pi took 6-8 s to
accept a connection and a Modbus reading through its proxy slowed, while the Pi itself was idle. Pages:
[the source](sources/gerd-link-saturation-2027-01-01-summary.md), [installation gerd](entities/installation-gerd.md).

## [2027-01-01] ingest | Single reads against blocks at gerd with the cable beside it, and a cable control at mkaiser
Through gerd's WiNet-S the same eight words as on 2026-12-19 read 0 alone; the cable holds the block's word at each, and
over a cable no single read differs at either house. The 180 s budget ended 13 words early. Pages:
[the source](sources/dongle-read-framing-2027-01-01-summary.md), [WiNet-S](entities/device-winet-s.md),
[gerd](entities/installation-gerd.md), [mkaiser](entities/installation-mkaiser.md).

## [2027-01-01] lint | Contention names the public link-back wait
Code review (integration setup): the poll's wait for the inverter after a lost block is `SungrowInverter.async_link_back`, no longer private. Pages: [contention](concepts/contention.md).

## [2027-01-01] lint | The pre-push privacy check reads a pushed tag's message
Code review (dev and CI): an annotated tag's message is the published release note, and a tag of a commit already pushed
added nothing the check read; `check_privacy.py --push` reads it now. Pages: [serial anonymization](concepts/serial-anonymization.md).

## [2027-01-01] lint | Three measured 13074 factors reach the fallback, and the MG is single-phase in the family table
Code review (hybrid inverter map): 51.04, 01.31 and BARITE-H 01.21 had answered 1:1 to the probe in committed diagnoses and were missing from `export_scale.WRITE_SCALE_ON_FIRMWARE`; `tests/test_export_scale.py` now holds the table to every probe answer. MG joins THREE_PHASE in `ABSENT_IN` from the MG6RL's 5002. Pages: [register 13074](entities/register-13074.md), [01.31](entities/firmware-pearl-h-01011-01-31.md).

## [2027-01-01] lint | A busy dongle is no absent wallbox; a pack is named within its family
Code review (other devices): the wallbox's model-name probe raises on 0x04/0x06 as the EnergyBridge's does, and the battery device's name and `doc/firmware_support.md` look in the family 13280 names; a diagnosis's file name waits on T-369 (Battery word family). Pages: [a failed read is not a refusal](concepts/failed-read-is-not-refusal.md), [SBR battery](entities/device-sbr-battery.md).

## [2027-01-01] lint | A damaged snapshot is exit 5 in both wallbox tests
Code review (diagnosis scripts): `--restore` given an unreadable snapshot ended in a traceback in the wallbox and managed wallbox tests; it is exit 5 now, as the inverter's. Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] lint | A cancellation while the restart's stop is on the wire keeps it marked
Code review (CT running): `_restart` cleared `stopped_at` on any exception from the stop's write, a cancellation while 0xCE waited for its answer included, so a reload then could leave an inverter stopped with no repair; the saves before the stop now sit in one guarded block and the write is left alone. Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] update | A busy answer in setup's sweep is asked again, and a busy unit later
T-366 (Busy answer in sweep): the prober asks a 0x04 or 0x06 once more after the inverter answers and `RETRY_PAUSE`; a unit busy still is `busy`, neither answered nor silent, so the sweep does not walk past it and the entry looks again for the kinds it left open. Read from the code, not seen at a house. Pages: [identify by what answers](concepts/identify-by-what-answers.md), [a failed read is not a refusal](concepts/failed-read-is-not-refusal.md).

## [2027-01-01] lint | The hand-written legacy descriptions are held to their rows
T-373 (Legacy rows test): `tests/test_legacy_entities.py` holds each hand-written description with a legacy id to its row's name, id, unit, device class, state class and platform. Page: [adopting the legacy entity ids](concepts/legacy-id-adoption.md).

## [2027-01-01] update | The tree carries no long stand-in, and the hooks refuse one
T-375 (Long stand-ins in tree): the last real long stand-ins replaced with synthetic ones; `scripts/dev/check_privacy.py` refuses `anon-` and seven or more digits outside `SYNTHETIC_STAND_INS`, and a push counts only what each commit adds to a file, without long stand-ins, which history keeps ([serial anonymization](concepts/serial-anonymization.md)).

## [2027-01-01] update | The dashboard's refusals carry translation keys
T-365 (Dashboard refusals translated): the websocket commands' refusals (no loaded device, a diagnosis running, a setting's value, no interactive steps) and each interactive diagnosis refusal (`REFUSALS`) carry a key of `strings.json`'s exceptions, which the cards show in the reader's language. Page: [interactive diagnosis](concepts/interactive-diagnosis.md).

## [2027-01-01] update | The caps are measured again for the narrower decade window
T-370 (Cap decade revisions): both export power limit checks at revision 5, the site import limit at 4 (`src/sungrow_modbus/capability_test/coverage.py`), since the decade window they share is the command's 25 %, no longer 35 %; a site import limit control its own run unlocked is read-only until a run at 4 confirms it. Page: [the capability test](concepts/capability-test.md).

## [2027-01-01] update | A diagnosis's file name names a pack by its family from schema 37
T-369 (Battery word family): `document_label.battery_word` looks for the model in the family 13280 names (`family_of`), as the power limit does; `diagnosis_document.SCHEMA` is 37, and older files keep the capacity-only word (`tests/test_document_filenames.py`), so bleughb's and WS's SBH250 stay `battery-sungrow`. Pages: [SBR battery](entities/device-sbr-battery.md), [SBH battery](entities/device-sbh-battery.md).

## [2027-01-01] update | Home Assistant's stop asks every capability test to end
T-367 (Stop asks every test): the documented engine (SG, iHomeManager) ends at its next check on Home Assistant's stop, and each wallbox run is cancelled so its shielded restore runs on the link still open; what outlasts core's 20 s for shutdown jobs stays a repair. Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] update | Ctrl+C at a question of the diagnosis scripts stops there
T-372 (Ctrl+C at a prompt): the five `input()` prompts of the scripts go through `probe_asking.prompt`, which swaps Python's own SIGINT handler in around the question, so a Ctrl+C there ends the run cancelled with nothing written instead of waiting for Enter under `probe.run`'s handler and printing "restoring, please wait" on a second press. Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] update | Auto repeat waits for room under the rating before a forced discharge
T-371 (Discharge need at rating): ledger.NEEDS' forced discharge asks the check's own rule (`choosing.room_for_discharge`), PV plus FORCED_EFFECT_W under the house's cap within 5001, so a sunny afternoon no longer starts runs for a check they skip. Pages: [the capability test](concepts/capability-test.md), [bigz2012's SH10RS](sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md).

## [2027-01-01] ingested | Seven diagnoses: a second battery stack, an MG cluster, a microinverter's limit, a dropping link
T-061 (Ingest new diagnoses). [bigz2012](sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2-summary.md): the second SBR224 answers at unit 3 in the first one's map, and the two stacks' charge equals the inverter's plus exactly one wrap. An MG6RL cluster, [master](sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md) and [slave](sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md): nine registers 0 alone on both dongles, 33214 follows the app, fault words 0 in a second kind of fault. [S1600S](sources/s1600s-pvsonnenfreund-anon-067133-2-summary.md), three runs: 31206 in 0.1 W, 5509 in W, 31205 new. [#842's SH10RT-20](sources/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan-summary.md): 2216 drops through its WiNet-S. Corrected: the battery counters page said an SH-RS is never exact.

## [2027-01-01] update | A dongle's lone 0 against its block: the block's word is restored
T-357 (WiNet-S2 forced-charging read): through a link the transport check names a dongle, a control that reads 0 alone while the dump's block and its neighbours agree on another word takes that word into the snapshot (`from_block`, `conditions.words_from_block`), and the restore confirms it by both blocks, never alone; every other disagreement stays two answers. Pages: [the restore](concepts/capability-test-restore.md), [the capability test](concepts/capability-test.md), [WiNet-S](entities/device-winet-s.md).

## [2027-01-01] update | A second battery stack is a device of its own
T-347 (Second battery pack): each stack the sweep finds gets a coordinator and a device, a further one with its number in the unique ids; one past a silent unit is not taken for the one before it, so its counters never go on in the other's history. Simulated only. Page: [SBR battery](entities/device-sbr-battery.md).

## [2027-01-01] update | A snapshot store that fails is reported as itself
T-374 (Store failure label): the inverter engine's saves raise \`SnapshotNotSaved\` from whatever the caller's store raised, so a full disk ends the run with exit 1 and \`snapshot_not_saved\`, not as a lost link; Home Assistant's Store swallows a \`WriteError\` (T-377 (HA store swallows failure)). Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] update | An SH5K-V13 without a battery keeps its other settings
T-321 (K family silent block): a second SH5K-V13 on V40 gives up the battery's settings after every reload (#786, its owner's log), and the whole fast settings group went with them. 33047-33048 and 33149-33150 are components of their own, and without a battery the battery's silent blocks raise no repair. Simulated only. Pages: [SH-K](entities/device-sh-k.md), [33047 and 33048](entities/register-33047-and-33048.md), [firmware gating](concepts/firmware-gating.md).

## [2027-01-01] update | In Home Assistant a snapshot is read back before the first write
T-377 (HA store swallows failure): core's Store logs a full disk and returns, so the capability tests wrote on with no snapshot on the disk; the three drivers now read it back and raise. Page: [the restore](concepts/capability-test-restore.md).

## [2027-01-01] ingested | Home Assistant stopped mid part B, twice
T-316 (Stop during a run): at the maintainer's SH10RT a stop during the forced charge's watch put nothing back in core's 20 s, and the repair did; the watch now ends on a stop, and the second stop had everything back in 2.8 s. Pages: [the two stops](sources/mkaiser-ha-stop-mid-run-2027-01-01-summary.md), [the restore](concepts/capability-test-restore.md), [mkaiser](entities/installation-mkaiser.md).

## [2027-01-01] update | A microinverter has readings
T-225 (S1600S microinverter support): the owner's map, held by the five documents of two S1600S, is polled and shown, read only. Simulated from their words only: no entry has polled a real unit yet. Page: [S1600S](entities/device-s1600s.md).

## [2027-01-01] ingested | An SH8.0RT-20 behind a WiNet-S that forwards little, and a wallbox beside an iHomeManager
T-061 (Ingest new diagnoses). [The SH8.0RT-20](sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md), the first: its dongle refuses 5115, 5214, 5242 and 13200 with exception 0x00, so the integration's fast block fails as a whole and no battery is granted, T-379 (Sparse WiNet-S live values). T-378 (Wallbox entry disturbs iHomeManager): [the report of #816](sources/wallbox-beside-an-ihomemanager-2027-01-01-summary.md) and the open question [how many clients a wallbox serves](queries/how-many-clients-does-a-wallbox-serve.md). Pages: [WiNet-S](entities/device-winet-s.md), [wallbox](entities/device-wallbox.md), [iHomeManager](entities/device-ihomemanager.md), [WS](entities/installation-ws.md), [SH-RT](entities/device-sh-rt.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md), [a failed read](concepts/failed-read-is-not-refusal.md).

## [2027-01-01] changed | The fast block survives a WiNet-S that forwards little
T-379 (Sparse WiNet-S live values): 5115-5116, 5242 and 5631 are components of their own, and exception 0x00 three times in a row counts as a refusal. Simulated from the words of [the SH8.0RT-20](sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md); no entry has polled that dongle with it yet. Pages: [WiNet-S](entities/device-winet-s.md), [a failed read](concepts/failed-read-is-not-refusal.md).

## [2027-01-01] changed | A wallbox's entry gives way to an iHomeManager
T-378 (Wallbox entry disturbs iHomeManager): the entry waits longer after each lost link, up to five minutes, and the owner is told where an iHomeManager reports a charger. Simulated only; how many clients a wallbox serves is still [open](queries/how-many-clients-does-a-wallbox-serve.md), now with a limit of one as a candidate. Pages: [wallbox](entities/device-wallbox.md).

## [2027-01-01] ingested | The SH8.0RT-20 again: the clock through a WiNet-S
T-061 (Ingest new diagnoses). [The second reading](sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md), still on 1.1.0: the clock took a write through the dongle and ran on from it, the first WiNet-S tried; 13036 and the daily direct consumption stand over another midnight, the latter filed as T-380 (Stuck direct consumption). Pages: [the clock](entities/register-5000-to-5005.md), [WiNet-S](entities/device-winet-s.md), [SH-RT](entities/device-sh-rt.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md).

## [2027-01-01] ingested | A car follows the inverter on P023, through a WiNet-S
T-061 (Ingest new diagnoses). [Josch's SH6.0RT-V112 with an AC011E-01](sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md), from discussion #828: the managed wallbox test passed from the inverter's own entry, so P023 joins P022 in `EV_CHARGER_CONTROL`; the window stays on P022. The second AC011E-01 shows which values are the model's, and that the version text is cut at twenty characters, T-383 (Cut wallbox version). Pages: [Josch](entities/installation-josch.md), [wallbox](entities/device-wallbox.md), [P023](entities/firmware-sapphire-h-b001-v000-p023.md), [WiNet-S](entities/device-winet-s.md), [33539](entities/register-33539.md), [13080](entities/register-13080.md), [32998](entities/register-32998.md), [SH-RT](entities/device-sh-rt.md), [which unit](queries/which-unit-does-a-winet-s-give-a-wallbox.md).

## [2027-01-01] changed | A wallbox's firmware text is read over fifteen registers
T-383 (Cut wallbox version): the next data point starts at 21241, by the starts measured over TLS, so 21226-21240 is one field; an AC011E-01's text passes twenty characters (#828). Not yet seen on an AC011E-01. Page: [wallbox](entities/device-wallbox.md).

## [2027-01-02] changed | The self consumption is unknown in Standby
T-384 (Night draw reads zero), from issue #843: all eleven Standby inverters diagnosed read AC output at 0 W, while 19 of 24 that run with nothing to convert read -22 to -81 W, so the balance sees the draw in the second case only. Within 10 W of 0 on all three inputs the sensor is unknown now. Page: [inverter self consumption](concepts/inverter-self-consumption.md).

## [2027-01-02] ingested | Two SBR192 stacks as two devices, and the clock through a WiNet-S2
T-061 (Ingest new diagnoses). [Adam Grieger's third reading](sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md) on 1.2.0b2 (#839): both stacks read at units 2 and 3, the EB80T at 4 (device code 4213), and the clock moved 59 s and ran on through the WiNet-S2, so P071 joins `CLOCK_CONTROL`. The BMS reads 30 A for both stacks, and Sungrow Australia's chart (`.wiki/raw/sungrow-au-sbr-sbh-cross-reference-chart-v2-2.md`) says parallel stacks add capacity, not current: the linear limit of T-346 (Parallel stacks power limit) is contradicted and back to a decision. Pages: [SBR battery](entities/device-sbr-battery.md), [EnergyBridge](entities/device-energybridge.md), [P071](entities/firmware-pearl-h-b000-v000-p071.md), [the installation](entities/installation-adam-grieger.md).

## [2027-01-02] ingested | An SH5K-30 on 1.2.0b3: the battery, and all-ones readings
T-061 (Ingest new diagnoses). [ScotchlineHome's third reading](sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md), the diagnosis section of a diagnostics download (#844): the battery is granted and the trackers read, the SH5K-30 half of T-321 (K family silent block). 5214, 5242, 5601-5608 and 5631 answer all ones and show as -1 W, 655.35 Hz and -0.1 A: T-388 (K family all-ones readings). The owner's forced discharge (9.9 kWh from 100 % to 0 %) is the BMS's level and the inverter's counter, not in the file. Pages: [SH-K](entities/device-sh-k.md), [the installation](entities/installation-scotchlinehome.md).

## [2027-01-02] ingested | Two MG6RLs sharing one battery, by their owner
From #786 (`.wiki/raw/github-786-839-844-2027-01-02.md`), no diagnosis: a command to the master moves the battery through the slave, the slave follows the master's EMS mode, supply stops at about 0.3 C, and an iSolarCloud setting stops charging. Page: [MG](entities/device-mg.md).

## [2027-01-02] changed | Parallel stacks get the BMS's figure
T-346 (Parallel stacks power limit), the maintainer's decision: stacks in parallel add capacity, not current (Sungrow Australia's chart V2.2, the BMS at 30 A on #839), so a capacity read as parallel stacks still grants `SUNGROW_BATTERY` but takes its limit from the BMS, no longer 506.25 W per kWh times the sum. [SBR battery](entities/device-sbr-battery.md).

## [2027-01-02] changed | An SH5K's all ones are no value
T-388 (K family all-ones readings), the maintainer's decision: on the K family all ones at 5214, 5601-5608 and 5631 read as no value (`ALL_ONES_ON_K`), so the battery's power comes from 13022 and 13001 and no meter is granted on -1 W; 0xFFFF at 5242 is no value on every model. [SH K](entities/device-sh-k.md), [zero means absent](concepts/zero-means-absent.md), [ScotchlineHome's third reading](sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md).

## [2027-01-02] changed | A cluster member's run records the others' battery power
T-389 (Shared battery in cluster), its first step: on an inverter a Site names in a cluster with a slave, each bracketed check of the capability test records the other members' battery power by role, before, during and after (an effect row's `members`), as their own entries polled it; no verdict looks at it. So a run on a master whose battery moves through its slave can show it. [MG](entities/device-mg.md).

## [2027-01-02] changed | A loopback host no longer marks the simulator
The integration tells the development simulator by its placeholder serial alone; `scripts/dev/simulator.py` answers no other. A real inverter behind a Modbus proxy on the Home Assistant machine, reached at 127.0.0.1, was stamped simulated, so [Stefan](entities/installation-stefan.md)'s extended runs in #845 tested nothing. [Capability test](concepts/capability-test.md).

## [2027-01-02] ingested | Five readings: the clock and the MPP scan on 51.04, an MG6RL's battery controls, a sample without battery power
T-061 (Ingest new diagnoses). [JP's second reading](sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2-summary.md) (#847): the clock and the global MPP scan on 51.04, into `CLOCK_CONTROL` and `GLOBAL_MPP_SCAN_CONTROL` by version 1. [The MG6RL's fifth](sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md) (#840): forced charge and discharge, the charge ceiling and the EMS heartbeat work on the master alone, the heartbeat into `EMS_HEARTBEAT_CONTROL`; 33209 and 33180 refuse with their schedules off, and 33180's refused restore left outcome 5: T-392 (Disabled schedule refuses hours). [Anderas00001's SH8.0RT-20](sources/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan-summary.md) (#846): with 5214 refused the test's sample has no battery power: T-391 (Sample battery fallback). [Stefan's host](sources/sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan-summary.md) and [client](sources/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2-summary.md) (#845): both runs stamped simulated through a proxy on 127.0.0.1, T-390 (Proxy on loopback). Pages: [the clock](entities/register-5000-to-5005.md), [51.04](entities/firmware-sapphire-h-01011-51-04.md), [P021](entities/firmware-barite-h-b001-v001-p021.md), [MG](entities/device-mg.md), [WiNet-S](entities/device-winet-s.md), [JP](entities/installation-jp.md), [Anderas00001](entities/installation-anderas00001.md), [Stefan](entities/installation-stefan.md).
