# The wallbox registers, and how each one was established

Sungrow publishes no register document for its AC wallboxes. What follows was
read off one — an **AC22E-01**, through the WiNet-S of an SH8.0RT-V112 at
unit 3 (on 2026-09-08 while a car charged, on 2026-10-13 with none
connected) and at its own LAN address over TLS at unit 248 (2026-10-14) —
and then compared against every other source that could be found: two community projects that measured their own, a discussion
on this repo covering the same model, and a GPL-licensed project read for
what exists rather than copied. Every row says how strongly it is held and by
whom, and [where they disagree](#where-the-sources-disagree-and-what-settles-it)
says which won and why.

The measurement is worth more than a table usually would be, because it caught
a **charging session ending**: two full dumps 157 s apart, then 21 samples over
ten minutes during which the car finished. A register that resets, one that
keeps climbing and one that freezes are three different things, and only a
session boundary tells them apart.

## The sources

| Source | Device | Licence | Notes |
| --- | --- | --- | --- |
| **Here** | AC22E-01, one firmware: two readings via a WiNet-S, a session ending (single phase) and idle with no car (three phase); one at its own address over TLS, idle | MIT, this repo | Published as a dongle section in an inverter document and as a wallbox document in `device-diagnosis/results/wallbox/`, serial masked. `probe.py dump --save` writes unmasked raw readings beside the script, which stay local |
| [Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant](https://github.com/Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant) | Not stated | **No licence file** — used with the author's permission, and only for *which register means what* | Its charging-status enum is the single most useful thing any of the three has |
| [KevinD987/sungrow-ac011e](https://github.com/KevinD987/sungrow-ac011e) | AC011E-01, by measurement | **MIT** | Carries its own confidence marks — VERIFIED, LIKELY, UNVERIFIED — and says plainly that the allocation is not manufacturer-confirmed and may move between firmwares |
| [Discussion #571](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions/571) on this repo | AC22E-01 | this repo's own tracker | The **same model measured here**, which none of the other sources is. Gives names in the manufacturer's own idiom — `SetOutI`, `PhaseSwitch`, `Availability`, `RemoteControl`, `State` — and one scale that this project's reading contradicts, below |
| [evcc's `charger/sungrow.go`](https://github.com/evcc-io/evcc/blob/master/charger/sungrow.go) | AC011E-01, AC22E-01 | **Not MIT**: its header reserves all rights, unlike the rest of evcc | Written from Louisbertelsmann's map ([evcc#11742](https://github.com/evcc-io/evcc/issues/11742)), so where the two agree that is one source, not two. Its behaviour notes come from users' chargers: see [what evcc adds](#what-evcc-adds) |
| [Eisbaeeer/sungrow](https://github.com/Eisbaeeer/sungrow), a fork of [shcshc76/sungrow](https://github.com/shcshc76/sungrow) with the same files | AC011E-01 | **No licence file** in either, and no permission asked -- so a lead to measure, never a definition | The only source that names input 21267 (protocol 21266), below. Its README: a WiNet-S faults when the wallbox behind it is polled faster than every 10 s -- the integration's default fast tier is exactly 10 s |
| [Jam3s97/sungrow_ihomemanager](https://github.com/Jam3s97/sungrow_ihomemanager) | iHomeManager, tested with AC22E-01 | **GPL-3.0** | Read for *what exists*, never copied. GPL-3.0 is incompatible with this repo's MIT, so no definition here comes from it — what it contributed is the name of an **official Sungrow document**, `iHM.Communication.Protocol`, which is the licence-clean route to the same registers |

Descriptions here are written from this project's own readings. Where a source
named something this project had not identified, that is marked, and the
wording is still ours.

## How to read the confidence column

| Mark | Means |
| --- | --- |
| **three sources** | Measured here and named the same way by both projects. As solid as this gets without a manufacturer document |
| **two sources** | Measured here and named by one of them |
| **measured here** | Established from how it behaved across the session; neither project names it |
| **named elsewhere** | One or both projects name it, and the value read here is consistent but does not by itself prove it |
| **open** | Nobody, including this measurement, can name it |

Addresses are protocol addresses, one below the register number, as everywhere
in this project. **The tables below give register numbers**, and so does the
prose unless it says "protocol". Everything is at the unit the wallbox
answered on — 3 through a WiNet-S, 248 at its own address — never at unit 1.

## Two ways in

| Path | Protocol | Unit | In the integration |
| --- | --- | --- | --- |
| through the WiNet-S, at the dongle's address | plain Modbus TCP, port 502 | 3 | found behind the inverter's entry by itself |
| at the wallbox's own LAN address | Modbus TCP inside TLS, port 516 | 248 | an entry of its own, found by the network search; preferred where it answers |

Same wallbox both ways: firmware string, lifetime energy and the live block
agree word for word. Over TLS only unit 248 answers (0-255 swept); the
wallbox has no port 502 and no web interface. Its certificate is
Sungrow-signed (issuer `OT.SUNGROW`, CN `sun`) and byte-identical to the
WiNet-S's at the same house, so it authenticates nothing and is not
verified (`ModbusTlsParams(verify=False, check_hostname=False)`).

**Not through the inverter's own LAN port.** No unit from 0 to 255 answers
the model name there, while unit 1 answers its device type on the same link:
the inverter goes silent on the wallbox's addresses rather than refusing
them. RS485 at unit 248 (9600 8N1, per [evcc discussion
#20739](https://github.com/evcc-io/evcc/discussions/20739)) is reported, not
measured; `wallbox.UNITS` tries 248 behind a plain endpoint for it.

**Over TLS a read must start on a data point's first register**; any other
start times out, reproducibly on fresh connections (protocol 21295 x24
answers, 21296 and 21300 time out). Through a WiNet-S any start answers.
The valid starts, from one-register reads at every address (serial
skipped), in **protocol** addresses:

- input: 21210, 21212, 21214, 21215, 21223, 21224, 21225, 21240, 21243,
  21258, 21261-21272, 21274-21279, then every second address 21281-21299,
  21301-21307, 21309, 21311-21317, 21319, 21321, 21322, 21326, 21330,
  21331, 21336, 21337, 21339-21345, 21347, 21349-21355, 21357,
  21359-21365, 21369, 21373, 21374;
- holding: 21200, 21202-21204, 21206, 21208, 21210-21212, 21214-21216,
  21220, 21222-21233, 21249, 21281, 21297-21301, 21311-21317.

Every mapped field starts on one, so the list is also **the wallbox's own
field layout**, undecoded registers included. The integration polls in
reads that each begin on a field, so the same components serve both paths
(protocol addresses): identity input 21215 x25, ratings input 21261 x12,
live input 21299 x23, settings holding 21202 x10 and 21231 x1, app settings
holding 21297 x16. The live read runs on every fast poll; the other four
every 30th, five minutes on the default ten-second interval. Only the
capability test writes to a wallbox, at its own address and with the owner's
leave ([the options](integration_options.md#a-wallboxs-own-entry)).

**The direct path reads what the dongle zeroes.** Where both answer, the
dongle returns 0 for input registers 21211-21214 (the text `AP001021`, the same
on all three AC22E-01 read there, meaning unknown),
21241-21250 (a second version string, `V1.0...`), 21267, and 21332-21336
(0xFFFF directly). Input 21360 and 21363-21365 hold values directly and lie
beyond what the dongle bands read. The firmware string at 21226 reads whole
directly. Holding: the same 50 addresses either way below 21249, and
21250-21313 only directly.

Read again directly on 2026-10-29, a fortnight after the wallbox document
and with no car connected, which says what is fixed and what moves:

- **Fixed:** input 21241-21250 (`V1.01.1.000.0.0.000` and padding),
  21332-21336 (0xFFFF), 21360 (2), 21363 (60), 21364 (1); holding 21260-21281
  and 21286-21311 except as below; holding 21282-21285, ASCII `20240115`, a
  date, earlier than the date of manufacture on the type plate; holding 21298 (1) and 21299 (60), the same pair as input 21364 and
  21363, so most likely a setting and its echo (input 21362 reads 1 too, and
  is the echo the map names); holding 21313 (220).
- **Holding 21250-21259: twenty ASCII digits, constant.** Shaped like an
  identifier, so `WALLBOX_MASKED` masks it as it does the serial, and the
  committed wallbox documents carry it masked. It differs on each of three
  wallboxes and shares nothing with the serial. Perhaps the *Charger Code* that
  the user manual (Ver18, *Plug & Play Setup for Third-Party Platforms*) has
  sent as the OCPP `idTag`: a guess, which the app's charger page could settle; the labels don't show it.
- **Moves:** input 21267 counts up, about one every 8 to 10 s across three
  reads four minutes apart, yet read 1754 on 2026-10-15 and 21154 now, so it
  wraps or restarts. Eisbaeeer/sungrow names it "holding register changed";
  KevinD987 lists its meaning as open. **It counts neither writes nor
  reads** (2026-10-29, one TLS session, no other client on the wallbox): +12
  across two quiet minutes with one read every 20 s, +1 across twenty reads
  in under two seconds, and no step at a write of holding 21203 to the value
  it held. It ticks on its own at about one per 10 s -- 21690 tens of
  seconds is 60 hours, which would make it an uptime counter wrapping after
  7.6 days, and fits the low value of 2026-10-15. Not yet confirmed by a
  restart.
- **A holding read straight after a write, in the same TLS session,
  answered with input 21267's value** instead of holding 21203's; on fresh
  connections 21203 read 0, as in the wallbox document. One observation, so
  a reader should open a new connection after a write before trusting a
  readback. Input 21365 is signed and wanders, -66 then -59 to -61:
  the shape of a signal strength in dBm, not confirmed. Holding 21312 went
  from 0 to 2.
- **Input 21314, the start mode, read 3**, outside the 0-2 the table names.

Checked against every other project this document cites, evcc's driver and
Eisbaeeer/sungrow on 2026-10-29: none names input 21211-21214, 21360-21365,
holding 21250-21259, 21282-21285, 21298/21299 or 21312, nor a start mode 3.

Still undecoded: whether 21267 is uptime, 21365, the setting at holding 21298/21299
and its echo, holding 21312, and what start mode 3 means.

## Input registers

| Register | Type | Scale | Meaning | Read here | Confidence |
| --- | --- | --- | --- | --- | --- |
| 21201-21206 | ASCII | — | Serial number. **Never published**; masked out of every diagnosis | 11 characters | three sources |
| 21216-21220 | ASCII | — | Model string, spelled out | `AC22E-01` | two sources |
| 21224 | u16 | — | Device type code: `0x3F80` AC22E-01, `0x20DA` AC011E-01, `0x20ED` AC007-00 | `0x3F80` | two sources |
| 21225 | u16 | — | Phase count in use. **Follows the phase mode**, not the wiring: 1 in single-phase mode, 3 in three-phase mode, on the same three-phase installation | 1 / 3 | two sources |
| 21226-21240 | ASCII | — | Firmware version string; on an AC011E-01 longer than twenty characters (`AC011K-AE-25_V1.7.186` by its app). Whole only when read in one request starting at 21226; a read that starts inside it gets zeros for the rest | `LE-01.1E1.001.901.25` | measured here |
| 21262 | u16 | 1 V | Nominal voltage | 230 | three sources |
| 21263 | u16 | 0.1 A | Rated current — 32.0 A, which is what a 22 kW three-phase unit draws. The AC011E project reads this address as a work mode and marks it UNVERIFIED; an enum would not be 320, so either the models differ or that mark is optimistic. It held 320 across a change of both phase mode and start mode, which a work mode would not. **Follows the app's power limit** (holding 21313): 160 at 11 kW, 320 at 22 kW | 320 / 160 | measured here, and the app |
| 21268 | u16 | — | Remote control status. **0 while the charger is disabled** in the app (holding 21211), 1 enabled | 1 / 0 | named elsewhere, and the app |
| 21270 | u16 | — | Actual phase mode: 0 three phase, 1 single phase. The holding setpoint agrees | 1 | three sources |
| 21272 | u16 | 1 W | Minimum charging power: 6 A at 230 V on each phase in use, so it follows the phase mode | 1380 / 4140 | named elsewhere |
| 21273 | u16 | 1 W | Nominal (maximum) charging power. 22080 names the model as surely as the type code does, **at the app's power limit**: 11040 at 11 kW | 22080 / 11040 | two sources, and the app |
| 21300/21301 | u32, **low word first** | 1 Wh | Lifetime energy. **32-bit, not 16** — see below | 280.157 → 280.305 kWh | measured here |
| 21302, 21304, 21306 | u16 | 0.1 V | Charging voltage, phases A/B/C. **0 when not charging** | 2279, 0, 0 | three sources |
| 21303, 21305, 21307 | u16 | 0.1 A | Charging current, phases A/B/C | 88-146, 0, 0 | three sources |
| 21308/21309 | u32, low word first | 1 W | Charging power | 1995-3324 W | three sources |
| 21310/21311 | u32, low word first | 1 Wh | **This session's** energy. Reset to 15 when a new session began, which is what separates it from 21300 | 15 → 124 Wh | three sources |
| 21312 | u16 | 0.01 V | **Control-pilot voltage.** 5.97 V charging, 9.03 V connected and not, 11.91 V with no vehicle — the levels IEC 61851 defines for states C, B and A, drifting as an analogue reading should | 597 / 903-893 / 1191 | two sources |
| 21313 | u16 | — | **Open.** 131-256 at 2-3 kW, 297-527 at a steady 10.7 kW, 0 when not charging and with no vehicle: it fell to 0 94 s after a session ended. Not proportional to power. Neither project documents it | 192-527 | open |
| 21314 | u16 | — | Start mode: 0 stopped, 1 start with EMS, 2 start by swiping | 1 | two sources |
| 21315 | u16 | — | Power request | 1 | named elsewhere |
| 21316 | u16 | — | Power control allowed | 1 | named elsewhere |
| 21317 | u16 | — | **Charging status.** Codes below | 1 / 3 / 4 / 6 | three sources |
| 21318/21319 | u32, low word first | epoch | Charging **start** time. See the note on the clock. 0 with no vehicle connected, as is 21320 | 17:25:24 | named elsewhere |
| 21320/21321 | u32, low word first | epoch | Charging **end** time; it advances while charging and freezes when the session ends | 17:28:28 | named elsewhere |
| 21322 | u16 | 0.1 A | Tracks the output current setting in holding 21203 — 160 against 160 — but read 161 once while the setting stayed at 160, so "available current" fits better than "the setting, echoed"; idle with no car it read 161 while the setting read 0 (2026-11-06) | 160-161 | measured here |
| 21362 | u16 | — | Echo of holding 21298, Plug&Play | 1 / 0 | measured here, and the app |
| 21363 | u16 | 0.1 A | Echo of holding 21299, the offline current | 320 / 160 | measured here, and the app |
| 21364 | u16 | — | **Open.** Reads what 21362 reads in every wallbox document: 1 with Plug&Play on, 0 with it off | 1 / 0 | open |
| 21365 | u16 | — | **Open.** Drifts by itself, read as signed about -62 (65473-65476 over 20 minutes, idle) | 65474 | open |

## Holding registers

Every one is a **setting**. The integration's polls and the read-only
diagnosis only read them. The wallbox capability test, in Home Assistant or
`device-diagnosis/scripts/python/sungrow_wallbox_capability_test.py`, writes
21203, 21204 and 21212 with the owner's leave and puts each back; it never
writes 21211, because a disable ended a charge the enable written back did
not resume.

| Register | Type | Scale | Meaning | Read here | Confidence |
| --- | --- | --- | --- | --- | --- |
| 21203 | u16 | 0.1 A | Output current setting. The AC011E project gives its range as 60-160, i.e. 6-16 A — that is an 11 kW unit's range, and a 22 kW unit should go to 320. **Under an inverter's energy management the inverter writes it** and a write from outside is overwritten ([below](#under-an-inverters-energy-management)); the car follows it at 0.1 A per count | 160 → 16.0 A | two sources, and behaviour |
| 21204 | u16 | — | Phase mode setpoint: 0 three phase, 1 single phase | 1 | three sources |
| 21211 | u16 | — | Availability / charger enable: 0 disabled, 1 enabled. The iSolarCloud app's enable switch writes it | 1 | two sources, and the app |
| 21212 | u16 | — | Start/stop: 0 start, 1 stop. The app's Start/Stop writes it | 0 / 1 | two sources, and the app |
| 21225-21230 | u16 × 6 | — | **The wallbox's clock**, local time: year (two digits), month, day, hour, minute, second. Read 26, 10, 13, 21, 12, 23 at 21:12 local on 2026-10-13, and 26, 9, 8, 17, 57, 44 during the run of 2026-09-08 | 26-10-13 21:12:23 | measured here |
| 21231 | u16 | — | Configured unit id, read-only | 248 | named elsewhere |
| 21232 | u16 | 0.1 km/kWh | Mileage per kWh, the app's *Fahrstrecke pro kWh*: set to 5.0 in the app, it read 50 | 50 → 5.0 | named elsewhere, and the app |
| 21233 | u16 | — | Configured minimum current | 6 | named elsewhere |
| 21263 | u16 | — | Working mode: 0 network, 2 plug and play, 6 EMS, says one project. **No answer through the dongle**; 0 inside a block read at its own address, where no read may start on it | no answer / 0 | named elsewhere |
| 21298 | u16 | — | **Plug&Play**: 1 a plugged-in car starts charging by itself, 0 it waits for a start. Echoed at input 21362 | 1 / 0 | measured here, and the app |
| 21299 | u16 | 0.1 A | **Offline current** (*Offline-Ladestrom*), the app's range 6-32 A. Echoed at input 21363. Does not follow the power limit: 32 A stayed at 11 kW | 320 / 160 | measured here, and the app |
| 21313 | u16 | 0.1 kW | **Power limit** (*Leistungsgrenze*), offered by the app only while the charger is disabled; input 21263 and 21273 follow it. Not input 21313 | 220 / 110 | measured here, and the app |

## Under an inverter's energy management

A wallbox on a hybrid inverter's bus (set up as the inverter's EV charger in
iSolarCloud) is **driven by the inverter**, which writes its output current
(21203) every few seconds. Writes to the wallbox's own registers are then
overwritten within seconds and change nothing the car does; the charge is
controlled at the **inverter, unit 1, holding**. Measured at one SH8.0RT-V112
with this AC22E-01 on 2026-11-14, over the inverter's LAN cable and through
the WiNet-S alike, judged by what a charging car drew; the meanings were first
named in an ioBroker thread (post 85, 2025-05-19).

| Register | Meaning | Values | Measured |
| --- | --- | --- | --- |
| 33540 | Charging on/off | 0xAA on, 0x55 off | off stopped the car within a second; on started it within 7-15 s, ramping from 6 A |
| 33541 | Charging mode | 160 fast, 161 PV surplus, 162 quantity and time, 163 user defined | 160, 161 and 163 seen and written; 162 not tried |
| 33545 | User-defined current | 0.1 A | followed by the car at 6, 8, 10 and 12 A; **refused (0x04) unless 33541 is 163**; 5 A refused, 33 A taken on a 32 A unit |
| 33550 | Surplus from the grid in PV-surplus mode: the app's *Netzbezug*, on the charging mode screen and on the charger's page alike | 0x55 no, 0xAA yes | followed the app's switch both ways within 5 s; written, with 1.7 kW of sun and the battery at its minimum it did not keep a charge going |

**A mode change has side effects.** To 163 switches charging on by itself;
163 to 160 and 160 to 161 end the session, and charging on written after it
starts the next. In fast charge the inverter ramps 21203 by about 1.4 A every
5 s from 6 A towards the rating, past what the car takes; in user-defined mode
it sets 21203 to the user current, a lower one at once and a higher one
ramped. The car drew about 0.5 A under the setting.

Nothing on the wallbox alone was seen to tell a managed wallbox from a
standalone one: input 21314 read 1 idle and 3 during a session, input 21268
1, the same as on every earlier reading.

## The charging status codes

Nine codes, from the wallbox project; the five measured here are marked.

| Code | Meaning | Seen |
| --- | --- | --- |
| 1 | Idle | **yes**, with no vehicle connected |
| 2 | Standby | |
| 3 | Charging | **yes** |
| 4 | Suspended by the charge point | **yes**, briefly, between two sessions |
| 5 | Suspended by the vehicle | |
| 6 | Completed | **yes**, and it stayed there |
| 7 | Reserved | |
| 8 | Disabled | **yes**, while the app's *Ladegerät aktivieren* was off; 1 again when on |
| 9 | Fault | |

This is where a cross-check earns its keep. Watching one session, `6` looks
like "idle" — it is what the register reads when nothing is happening. It is
*Completed*, and an integration showing it as idle would be wrong every time a
car finished charging and stayed plugged in.

## Three things this measurement settled

**The lifetime counter is 32-bit.** The two projects disagree: one reads
address 21299 as a word-swapped `uint32`, the other as a 16-bit value with the
next register "not part of the meter". Here register 21301 held `4` while
21300 read 18013, and `4 × 65536 + 18013` is 280,157 Wh — 280.157 kWh, which
is a plausible lifetime for this unit and moved by 148 Wh over ten minutes in
step with the power reading. For that to be coincidence, an unrelated register
would have to hold exactly the right high word. On an AC011E with under 65 kWh
lifetime the two readings are indistinguishable, which is presumably how the
disagreement arose.

**The control-pilot voltage was a guess here and is VERIFIED there.** Register
21312 read 597 while charging and 903 when connected and idle. Those are 5.97
and 9.03 volts, the levels IEC 61851 defines for states C and B, which made it
a hypothesis worth writing down — and the AC011E project, measured
independently on different hardware, names that address exactly. Two
measurements, one on each model, agreeing on a register neither manufacturer
documents.

**The end time is a timestamp, not energy.** Register 21320 climbed by 251
over ten minutes while the session counter climbed by 148, and "a second
energy counter" is a reasonable-looking wrong answer. Decoding it as a
word-swapped epoch gives the day's date and a plausible minute, and it
freezes the moment charging stops.

## The clock is local, not UTC

Both timestamps decode as a word-swapped 32-bit Unix epoch whose value is the
**wall clock where the wallbox is**, not UTC: the end time decoded to 17:28:28
at a moment when local time was 17:29 and UTC was 15:29. So decode as an
epoch, then read the result as local time — the same quirk the inverter's own
clock registers have.

The wallbox's own clock agrees: holding 21225-21230 spell out the date and
time field by field, and both readings showed local summer time (UTC+2), not
UTC. Nothing decodes them yet; they are in the dump.

## What answers at all

Measured across the whole span through the WiNet-S, so a reader knows where
to look and where not to:

- **input 21201-21280 and 21297-21340 answer; 21281-21296 refuse.**
- **holding 21201-21248 answers**, then only scattered addresses up to 21328.

`WALLBOX_BANDS` in `src/sungrow_modbus/dump.py` is those ranges, 206
addresses, with the firmware string in a band of its own so it is read
whole. `WALLBOX_TLS_BANDS` is the direct path's: twelve reads, each starting
on a valid start, 299 addresses. The diagnosis dumps a wallbox whenever one
answers — independently of the inverter's own dump question, because the
dump is a fraction of the inverter's cost and a wallbox is the rarest thing
this project sees. `WALLBOX_MASKED` masks the serial (input 21201-21206) and
the twenty digits at holding 21250-21259, and the document carries a hashed stand-in
for the serial, as it does for the inverter's.

## What a diagnosis carries

Through a dongle, the `wallbox` section of the inverter's document. At its
own address, a **wallbox document** of its own (`"document": "wallbox"`, no
`device` section, `connection` naming TLS on 516), written by
`wallbox_direct.py` and published in `device-diagnosis/results/wallbox/`. The
section is the same either way:

```json
"wallbox": {
  "unit": 3,
  "path": "dongle",
  "serial_anonymized_hashed": "anon-515520",
  "readings": {
    "charging_status": {"register": 21317, "value": 3, "means": "charging",
                        "held": "three sources"},
    "control_pilot_voltage": {"register": 21312, "value": 5.97, "unit": "V",
                              "held": "two sources"},
    "lifetime_energy": {"register": 21300, "value": 279949, "unit": "Wh",
                        "held": "measured here"},
    "unnamed_register_21313": {"register": 21313, "value": 261, "held": "open"}
  },
  "register_dump": {"input": {"21299": 17805, "…": 0}, "holding": {"…": 0}}
}
```

Up to thirty-five named readings, each carrying **the register it came from** and
**how many independent sources hold it** — so a reader of one diagnosis does
not have to come and find this document to know how much to trust a line. The
words stay beside them, for anybody who disagrees with an interpretation here.

Three properties worth stating, because each is the sort of thing that is
easier to get right once than to notice later:

- The decode runs on the **masked** dump, not the raw one, so a reading can
  never come from a register the document is refusing to publish. The field
  table not listing the serial is then a second line of defence rather than
  the only one.
- A field with a word missing is **absent**, not zero. Publishing a failed
  read as `0` would make a claim about somebody's configuration out of
  nothing.
- `path` says which way the wallbox was reached, `dongle` or `tls`, because
  the two do not read alike. The terminal diagnosis's dongle section omits it.

The model string is `AC22E-01`, not truncated: the diagnosis decodes it from
the field table, never by eye. The type code `0x3F80`, the 22080 W maximum
and the 32.0 A rating all agree it is an AC22E-01, not an AC011E-01.

## Where the sources disagree, and what settles it

Discussion #571 names the **same model** measured here, and it disagrees in
two places. Searching for other people's work is worth repeating
periodically.

### Holding 21203, the output current setting: 0.1 A, not 0.01

Discussion #571 gives `SetOutI (21202)` a scale of **0.01 A**. This project
reads 0.1 A, and the reading settles it from inside one document:

| Register | Raw | At 0.1 | At 0.01 |
| --- | --- | --- | --- |
| holding 21203, output current setting | 151 | **15.1 A** | 1.51 A |
| input 21322, available current | 161 | **16.1 A** | 1.61 A |
| input 21263, rated current | 320 | **32.0 A** | 3.2 A |

The same wallbox reports a **minimum charging power of 1380 W**, and
1380 / 230 is exactly **6.0 A** — the lowest current a Type 2 charge point is
permitted to offer. A setting of 1.51 A is below the device's own floor, so
0.01 cannot be right. And 0.1 is corroborated twice over: the rated current
comes out at 32.0 A, which is the 32 A in `AC22E-01`'s 22 kW, and the maximum
charging power of 22080 W is 32 A across three phases at 230 V.

evcc's driver agrees in its code and not in its comment: the comment says
0.01 A, the code writes ten times the current in amperes, starting from 60
for 6 A.

So the scale here stays 0.1, and the disagreement is recorded rather than
averaged. On 2026-11-14 a car settled it by behaviour: it followed the
setting one step behind as the inverter ramped it, 7.3 A offered and 6.1-6.5 A
drawn, 12.4 A and 10.5-11.1 A, until its own 16 A. It may still be right for the AC011E-01, which is a different
model.

### Input 21308 and 21310: signed or unsigned?

Discussion #571 declares `ActivePower (21307)` and `ChargedEnergy (21309)` as
**signed** 32-bit. This project declares both unsigned, and **the reading
cannot tell**: they held 0 W and 105 Wh, which decode identically either way.

Left unsigned for now, with the reasoning stated rather than hidden. An
AC22E-01 does not discharge a vehicle, so a negative charging power has no
physical meaning on this model — but that is an argument from the datasheet
and not from a register, and a wallbox that does support V2G would break it.
What would settle it is a reading above 2^31, which needs 2.1 GW or 2.1 GWh
and will therefore never arrive, or a manufacturer document.

### What it confirms, which matters as much

Three things this project had held loosely are now held by a fourth source
that measured the same model:

- **The 1–9 charging status table**, end to end, idle through faulted. It was
  already the strongest thing in this file and is now the strongest thing by
  a wider margin.
- **The 0.1 scales on inputs 21302–21307**, the six phase voltages and
  currents.
- **Unit 248 for a direct connection**, measured here at the wallbox's own
  LAN address over TLS ([Two ways in](#two-ways-in)). [evcc discussion
  #20739](https://github.com/evcc-io/evcc/discussions/20739) describes the
  same unit as **Modbus RTU at 9600 8N1** over RS485, which is not measured
  here, and says the wallbox must be in **EMS mode**.

### What evcc adds

Compared on 2026-11-05 at evcc commit `bcea759cd9`; every register its
driver reads is in the tables above with the same meaning
(`.wiki/raw/cross-reference-evcc.md`). What it adds is behaviour, reported
by its users and not measured here:

- **Sixty seconds without Modbus traffic and the wallbox drops the
  connection** and falls back to its default current. evcc reads the
  charging status every 30 s to prevent it
  ([evcc#27388](https://github.com/evcc-io/evcc/pull/27388)).
- **Phase switching is done with charging disabled**
  ([evcc#23716](https://github.com/evcc-io/evcc/pull/23716)).
- **An iHomeManager holds port 516.** It talks to the wallbox there over
  TLS, so a wallbox with an iHomeManager is not free for another client at
  its own address ([evcc discussion
  #20739](https://github.com/evcc-io/evcc/discussions/20739)).
- **Sungrow's own document exists**, as
  `AC011E-01_Modbus_Protocol_V1.0.16_EN_Confidential.pdf`, given to evcc's
  maintainer ([evcc discussion
  #7104](https://github.com/evcc-io/evcc/discussions/7104)). It is
  confidential, and nothing here comes from it.

## What is still open

- Register **21313**: measured behaviour, and no name in any of the three
  sources. Only a charging session can say more, and the signedness of
  21308/21310 with it -- now readable both ways.
- Register 21263 *input* reads 320, where the AC011E project reads that
  address as a work mode. It held 320 while the phase mode and start mode both
  changed, so the work-mode reading looks wrong for this model; a manufacturer
  document would settle it.
- Input 21215 changed from 123 to 251 between the readings, and nothing names
  it.
- Holding 21316-21329, in the scattered region above 21248, reads the same
  words in both readings but **shifted by one address**. A record that moves
  is not a set of registers, and nothing here should be decoded from it.
- Holding **21250-21313 answers at the wallbox's own address**, where no
  read through the dongle reached it; only 21298, 21299 and 21313 are
  decoded. The holding
  21316-21329 shift above may be the dongle's own block reads landing off a
  data point's start -- the direct path's map of starts is the place to
  check it.
- Input **21211-21214** holds `AP001021`, which only the direct path answers.
  It is the same on three AC22E-01 on one firmware, so it is published. An
  AC011E-01 or another firmware read there would say what it names.
- What only the direct path shows -- the second version string, 21267,
  21332-21336, 21360, 21363-21365 and the upper holding registers other than
  21298, 21299 and 21313 -- is undecoded.
- Everything here is one unit, one firmware, read through a dongle and at
  its own address. A second AC22E would settle most of the remaining marks.
