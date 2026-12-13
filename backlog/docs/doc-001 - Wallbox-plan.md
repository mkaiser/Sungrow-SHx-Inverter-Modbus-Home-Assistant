---
id: doc-001
title: Wallbox plan
type: other
created_date: '2026-11-30T15:30:00Z'
---

# The Sungrow wallbox: one plan

Everything planned for a Sungrow wallbox: the facts measured so far, the rules for any write,
which checks the capability tests run on their own and which need a person on site, and what is
left for each item. The one wallbox measured is gerd's AC22E-01 on an SH8.0RT (P022); he allows
every test while a car charges.

| Item | What it asks | Here |
| --- | --- | --- |
| **T-003 (Finish wallbox control)** | Controlling the wallbox | section 11 |
| **T-004 (Writable wallbox settings)** | The wallbox's settings as entities | section 12 |
| **T-020 (Standalone wallbox inference)** | Whether the standalone inference is right | section 1 |
| **T-039 (Wallbox signed registers)** | A wallbox charging negative, or past 32.7 kW | section 7 |
| **T-040 (Wallbox unit identity)** | Which blocks identify a unit | section 6 |
| **T-059** | The direct connection first | section 5 |

Device facts are on the wiki's [wallbox](../../.wiki/wiki/entities/device-wallbox.md) page (section
*Under an inverter's energy management*) and in `doc/wallbox_registers.md`. Every write and
reading, with times, is in the raw notes:

- `.wiki/raw/gerd-wallbox-capability-test-2026-11-13.md`: the standalone test on the managed
  wallbox, which left it disabled (no wiki source page yet);
- `.wiki/raw/gerd-wallbox-inverter-control-2026-11-14.md`: control through the inverter;
- `.wiki/raw/gerd-wallbox-night-2026-11-16.md`: the VPN night, the managed test's first run;
- `.wiki/raw/cross-reference-wallbox-control-2026-11-13.md`: what evcc, ioBroker and others say.

evcc is a separate piece of work, because it covers the meters and the battery too:
T-060 (evcc drives Sungrow).

Register numbers below are register numbers; the protocol address is one lower.

## 1. Two kinds of wallbox, and telling them apart (T-020 (Standalone wallbox inference))

A wallbox on a hybrid inverter's bus, set up as the inverter's EV charger in iSolarCloud, is
**managed**: the inverter drives it, and writes to the wallbox's own registers are overwritten
within seconds (gerd's). A **standalone** wallbox (no inverter manages it; working mode EMS in its
own interface, as evcc needs) is controlled at its own registers. Nothing has been measured on a
standalone one yet.

Signs of a managed wallbox: the inverter's block (33540-33550) reads non-zero; the wallbox's start
mode (input 21314) reads 1, *start with EMS*; it answers through the dongle at unit 3; its 21203
moves with nothing written.

No register says which it is: input 21314 reads 1 idle and 3 charging on every wallbox read, and
the inverter's EV charger block reads its factory state on houses with no wallbox at all
([the wallbox](../../.wiki/wiki/entities/device-wallbox.md)). Only behaviour does, and two things link
the two ends: `managing_entry`, where the dongle probe saw both entries, and
`SungrowRuntimeData.has_wallbox` on the inverter's side, which says whether one answers on its bus
(commit `0bcda31`) -- the same question asked from the other end.

**The division is the point: an inference decides what is shown and what auto repeat waits for;
the owner decides what is written.** A wrong yes writes registers an inverter overwrites.

Built (2026-11-19): the inference is `src/sungrow_modbus/wallbox/management.py`, fed the readings
observer's own polls at no extra read (`DiagnosisRunner._async_observe_wallbox`): 21203 moving
twice during a charge says managed, 30 charging polls without a move suggest standalone, an idle
wallbox says nothing. It is shown as *Diagnosis: test summary*'s `management` attribute with its
counts, and the owner is asked in **Configure** -- *No inverter manages this wallbox*,
`CONF_WALLBOX_STANDALONE`, off by default -- which is what `declared_standalone` reads.
`tests/test_wallbox_management.py` holds the inference, the option, the wiring and that no
inference can declare a wallbox standalone by itself. Kept in memory only: a restart loses a few
minutes of the next charge, and the answer that must survive is the owner's.

**What is left**: a run against a standalone wallbox, which nobody has offered (section 11,
item 3).

## 2. Rules for any wallbox write

1. **Never write a managed wallbox's own registers.** The capability test refuses unless the
   wallbox is declared standalone (`--standalone`; Home Assistant never declares it yet), and
   refuses when 21203 moves between two reads with nothing written. Do not give `--standalone` at
   gerd's.
2. **Never write 21211 = 0, never offer under 6 A, never 0.**
3. **Snapshot first, restore after**, and restore the house, not just the register: after a mode
   change, write charging on if the car was charging before; then watch the car charge again.
4. **One client per path.** Home Assistant's polling is held off during a run; ask the owner and
   the maintainer whether anything else polls before testing.
5. **Write every finding into the day's raw note as soon as it is found**, before the next test.
6. The owner consents per phase of testing; the maintainer is asked before any push.

## 3. What is known

### 3.1 A managed wallbox (gerd's, 2026-11-14)

| What | Where | Measured |
| --- | --- | --- |
| Charging on/off | inverter holding 33540, 0xAA / 0x55 | off stops the car in < 1 s; on starts it in 7-15 s with no replug, unless the car has fallen asleep (a 7-minute stop needed a replug) |
| Charging mode | inverter holding 33541: 160 fast, 161 PV surplus, 162 scheduled (*Terminiertes Laden*), 163 user defined | written and followed; 162 set from the app 2026-11-20 |
| Scheduled charging (162) | inverter holding 33542 target, 0.1 kWh; 33543/33544 departure, u32 low word first, local time written as if UTC | the app's save writes the mode, both and charging on; 33542 takes a Modbus write. Charges at the 6 A minimum or at full power, not a computed rate; a target or departure changed mid-session changed nothing; **ends the session at its target** (1913 Wh of 1.9 kWh) (2026-11-20) |
| User current | inverter holding 33545, 0.1 A | **only in mode 163** (0x04 otherwise); 5 A refused, 6 A to 33 A taken on a 32 A unit |
| Mode side effects | — | to 163 **from off** turns charging on (the car starts at 6 A, ramps 1.4 A / 5 s); **160 → 163 while charging, 163 → 160 and 160 → 161 end the session** (the inverter's word goes off within 1-16 s); charging on starts it again (about 6 s, full power in about 40 s); writing the mode already set, or charging on while on, changes nothing (2026-11-17) |
| User-defined window | inverter 33546-33549, start and end, two u32, low word first, local time written as if UTC | **a daily window** (2026-11-20 evening): the app's save of *Benutzerdefiniertes Laden* writes it with 163, the current and charging on; its end ends the session and moves it a day on, **its start switches charging on by itself** (18:30); a save that changes the mode switches charging on at once, inside the window or not. **Writable only in 163, and only as one four-word write (FC 16)**; each mode's words are refused (0x04) in any other mode. Midnight to midnight is a whole day. The app's dial: 10-minute steps, end at least an hour after the start |
| Grid surplus | inverter holding 33550, 0x55 / 0xAA | **the app's energy purchase (*Netzbezug*)**: followed the app both ways (2026-11-14 19:34); written, no effect seen at 1.7 kW PV and an empty battery |
| The wallbox's own current | wallbox holding 21203, 0.1 A | **driven by the inverter**: writes overwritten in seconds; the car follows the inverter's ramp (about 1.4 A every 5 s). **In user-defined mode it is the user current exactly** (16.0, 10.0 A; the car draws ~0.7 A less); **in fast mode it is the inverter's offer**, 24-28 A on a car that takes 16 A, not the car's current (2026-11-17) |
| The app's enable / Start | wallbox holding 21211 / 21212 | 21211 1 = enabled, 0 = disabled (status 21317 then reads **8**, *disabled*); 21212 0 = start |
| The app's other system parameters | wallbox holding 21298 Plug&Play (1/0), 21299 offline current (0.1 A), 21313 power limit (0.1 kW, shown only while disabled) | each changed in the app and back, 2026-11-14 19:36-19:58, seen in the registers within a minute; the offline current does not follow the limit |
| Mileage per kWh | wallbox holding 21232, 0.1 km/kWh | read **55552 = the app's 5555.2** after the capability test of 2026-11-13 (50 before; its restore of 21232 failed); set back to 5.0 in the app at 20:16, read 50 |

- The same writes work through the WiNet-S, judged by the car (its readback is not evidence).
- **Status 8 is *disabled***: it reads 8 whenever 21211 is 0, and 1 (idle) again on enable.
- **A disable (21211 = 0) stops the charge, and writing 1 back does not restart it.** The owner had
  to enable it in the app and press Start.
- **The wallbox pauses on its own** when the home battery is at its minimum SoC (the app's *Grund*
  screen). The inverter's 13023 then reads the charge within the min-max window, near 0.
- **A charging off reads back on for about 10 s** (2026-11-20, three stops in four, the owner's
  integration disabled for the last): 3-4 s after 33540 = 0x55 with a car charging, the word reads 0xAA
  until about +13 s, then 0x55; the car stays at 0 A. A read in that window is not the state, and a
  switch entity that reads it shows *on* for a poll.
- **Read-back after a write is not evidence** on this wallbox: it answered one read twice, and
  21203 reads 0 whenever no car charges. Judge by the car: status (input 21317), the phase currents
  (21303/21305/21307).
- **Two clients on the inverter's cable give timeouts**, and the TLS port (516) refuses connections
  opened in quick succession.

### 3.2 Open questions

- ~~The 8 seen after the disable~~: answered on 2026-11-14, the charging status (input 21317) reads
  8, *disabled*, whenever 21211 is 0; input 21268 reads 0 then.
- **How 21232 became 55552 on 2026-11-13.** The snapshot at 10:00 held 50, and every recorded
  write of 21232 that day (run 1's no-op and restore, run 2, three terminal restores) wrote 50;
  none carried 55552. Yet a probe at 11:47 read 55552 (0xD900), and the app showed 5555.2 until it
  was set back on 2026-11-14 20:16, so the wallbox had really stored it. The same day 21211 read 8
  (only 0 and 1 are documented) after a write of 1, and the wallbox answered duplicate frames.
  Every read-back that day was 0, so the restore's check could not see either value. No
  transcript of the day is left. The capability test no longer writes 21232: its mileage check is
  removed.
- **Why the inverter switches charging off by itself.** Twice on 2026-11-14 a fast-charge session
  ended with the car at 43 %: at about 14:55 (10.2 kWh) and at 16:31 (3.5 kWh, after a restart
  from the app). On 2026-11-16/17 a fast charge ran for hours with the battery at 0.2-0.5 % and
  was not stopped, so the battery's minimum does not end one. Of that night's endings, the mode
  changes were the inverter's (163 ↔ 160 ends a session), and from 02:19 the **car** suspended its
  own charge for hours (`suspended by the vehicle`, the inverter's word on, offering current); the
  inverter's word then went off at 03:50, and one charging on did not wake the car. The car still
  reached 100 % by the morning, and says its Internet connection is not established, so the app
  could not tell why. Next: the reason for the suspension (from the car itself, or the app once the
  car is back online), and whether the inverter's 03:50 off is a timeout. The wiki
  keeps the table: `.wiki/wiki/queries/why-does-a-managed-wallbox-stop-charging.md`.
- ~~**What 162 writes**~~: answered 2026-11-20 (section 3.1). Open: when scheduled charging picks the minimum
  and when full power (three readings, all without sun). 33546-33549 are the user-defined window (section 3.1).

### 3.3 What others report on phase switching (web, 2026-11-14)

Register numbers here; evcc's code uses protocol addresses, one lower.

- **Sungrow switches automatically, by power.** Datasheets and dealers: automatic 1/3-phase
  switching with a Sungrow hybrid, charging from 1.38 kW of PV surplus. The iHomeManager's manual:
  when the charging power falls within **1.38-4.14 kW** the iHomeManager tells the charger to switch
  to single phase. No source names a setting, in iSolarCloud or elsewhere, to choose the phases by
  hand.
- **evcc on a standalone wallbox** (`charger/sungrow.go`, PR #23716 for issue #23715): writes
  holding **21204** (0 three, 1 single) only with the charge stopped: holding 21212 = 1 (stop),
  then 21204, then 21211 = 1, 21212 = 0 and the current; reads the phases in use at input 21270.
  Issue #23715: on an AC011E (firmware 1.7.186) a switch without a stop was ignored by some cars;
  evcc's maintainer calls a switch that does not interrupt the charge a firmware fault.
- **A fork's fix** (BastiSch/evcc, branch `fix_sungrow_phase_switching`, 2026-09-07) waits **5 s
  after the stop** before writing 21204. Its comment: the wallbox sets the phases back to three once
  it reaches *completed*, 2-3 s after a stop; and *the SH10RT does not stop the charger when it
  switches phases*: so the inverter switches phases on a managed wallbox, under load.
- **Cars differ**: a Toyota bZ4X needed a pause; a CUPRA Tavascan stopped at the three-phase
  minimum and did not resume on one phase (evcc discussions #23715, #28643).
- **Inverter and evcc on one wallbox fight** (evcc discussion #20739): users decouple the wallbox
  from the inverter for evcc to switch phases; one switched the wallbox to EMS mode for it.

So on gerd's managed wallbox the phases are the inverter's to switch, most likely in PV surplus
when the power wanted is 1.38-4.14 kW; section 9, test 5 watches for that.

Sungrow's own manuals, ha-modbus-manager and the 873-post Photovoltaikforum thread, read on
2026-11-14, agree: no setting anywhere, automatic only, and owners see one phase in **PV surplus
with energy purchase (33550) off**, three phase with it on. The wiki keeps it:
`.wiki/wiki/concepts/managed-wallbox-phases.md`.

## 4. What the capability tests cover

Three runners:

- **The managed test** (`src/sungrow_modbus/wallbox/managed_test.py`): writes the inverter's block,
  reads the wallbox, puts the house back. From a terminal,
  `device-diagnosis/scripts/python/sungrow_managed_wallbox_test.py INVERTER --wallbox WALLBOX`
  (a dry run; `--leave` writes, `--start-stop` adds the stop and start). In Home Assistant from the
  wallbox's own entry, in *Extended test* or *auto repeat*, when an inverter entry there manages it.
  Needs this tree's library until the release after 0.1.0a38.
- **The standalone test** (`src/sungrow_modbus/wallbox/capability_test.py`): writes the wallbox's
  own registers. Terminal only (`sungrow_wallbox_capability_test.py --standalone`); Home Assistant
  has its whole machinery but no option that declares a wallbox standalone.
- **The plausibility checks** (`src/sungrow_modbus/wallbox/plausibility.py`): read only, fed by
  auto repeat's tick on any wallbox entry.

| Question | Covered by | Status |
| --- | --- | --- |
| User current 6, 8, 10 A followed by the car (managed) | managed test, *user current* | built; **passed at gerd's from a terminal, 2026-11-16 and 2026-11-17** |
| 5 A refused, 6 A taken (managed) | managed test, *floor* | built; matches gerd's by hand |
| Charging off and on, timed, no replug (managed) | managed test, *start/stop* (15 s pause) | built; passed at gerd's 2026-11-16 (stop 4 s, start 10 s) and 2026-11-17 (4 s, 7 s) |
| The house back after the run (managed) | managed test, the restore | fixed (settle 20 s, then the car watched 60 s); **held at gerd's 2026-11-17**, from a terminal. It was wrong on 2026-11-16: it read the house back at once and the inverter ended the session 28 s later |
| Output current 6, 8, 10 A, its scale (standalone) | standalone test, *output current* | built; no standalone wallbox yet |
| Current follow across the range, with timings | standalone test, *current follow* | built; no standalone wallbox yet |
| Available current (21322) against the setting | standalone test, *available current* | built; no standalone wallbox yet |
| Above the rating: refused or clamped | standalone test, *above rating* | built; needs the owner's cap set explicitly |
| Start/stop at 21212, timed | standalone test, *start/stop* | built; no standalone wallbox yet |
| Phase switch, idle and while charging (stop seen before 21204) | standalone test, *phase*, *phase while charging* | built; no standalone wallbox yet |
| Fallback after 75 s of silence | standalone test, *fallback* | built; no standalone wallbox yet |
| Mileage per kWh no-op write (21232) | — | **removed** 2026-11-14: its one run at gerd's left 55552 behind |
| Enable (21211) | — | **never written**, by rule 2; the check only skips |
| Below the minimum on the wallbox (5 A, 0) | — | **never written**, by rule 2; the check only skips |
| A write through the dongle (unit 3) | — | not built |
| Power, energy, pilot voltage, counters, the inverter's load against the wallbox | plausibility | built, read only; no committed document carries a block yet |
| 21313, unnamed | plausibility log | logged for a person to read |
| Quantity and time mode (162) | — | on site: the owner sets it in the app |
| Writing what is already set (charging on while on, the same mode) | — | measured by hand 2026-11-17: harmless; not built into the managed test |
| Starting a car asleep (stopped over 10 min) by charging on | — | measured 2026-11-20 by hand: after 15 min stopped, charging on had the car drawing in 19 s, no replug; not built into the managed test, whose pause is 15 s |
| A mode change from the app: does it end the session too | — | on site |
| One/three phase on a managed wallbox | — | read only on a sunny day (the field tool's `phase`), and the app's setting on site; 21204 did nothing at gerd's |
| PV surplus in sun, grid surplus off and on | — | on site, read only beside the app |
| Unplug and replug: the block and the wallbox at a session's ends | — | on site |
| The block polled every 10 s for an hour through the WiNet-S | — | read only, can run remotely |
| Does the inverter stop the charge at the battery's minimum SoC | — | read only, can run remotely (`session_watch.py` beside `energy.py`); the app's reason on site |

A check whose need was met and still did not settle runs again in the next auto-repeat slot that
meets it, up to three times; then it is reported as not settled. Charging checks need status 3 and
a draw of 5 A or more.

## 5. One entry per address: the direct connection (T-059)

A wallbox with an address of its own is an entry of its own and the only one that writes to it; an
inverter entry leaves it out by its serial (decided and built 2026-11-12: `doc/architecture.md`,
wiki `device-wallbox.md`). Left:

1. ~~**The search's result says it.**~~: built 2026-11-24, a note under the list when a WiNet-S inverter and a wallbox on
   516 were both found (`search_wallbox_own_entry`); not seen on a real network yet.
2. ~~**On hardware at gerd's**~~: done 2026-11-20 evening (wiki: `gerd-wallbox-2026-11-20-pairing`):
   through the WiNet-S the inverter entry gave the wallbox up to its own entry, took it back when that
   was deleted, and gave it up again when it was added.
3. ~~**The options screenshot**~~: retaken 2026-11-20 (`HA-settings-configure-capability-test.png`, the
   six switches, no wallbox fields).

Open, unchanged: Modbus over TLS on a **WiNet-S's** own 516 for the inverter. Worth building only
if 516 is a *separate* session pool from 502: hold 502 until it refuses, then try 516. The
certificate is settled (wiki: `device-winet-s.md`): one certificate is built into the firmware, its
key is on every unit, and verifying it gains nothing.

## 6. Which blocks identify a unit (T-040 (Wallbox unit identity))

**A second wallbox's diagnosis.** Settles whether 21211-21214 identify the unit. Three registers
wait on it: input 21201-21206 (the serial as Sungrow's portal shows it -- gerd's hashes to his
published stand-in, so this block is that serial; use it as the device identity?), input
21211-21214 (a short code, masked) and holding 21250-21259 (twenty constant ASCII digits, masked).
Whichever differ between two wallboxes identify a unit and stay masked; whichever match are a model
constant and can be unmasked.

A second AC22E-01 arrived 2026-11-10 (anonymous, #786), but both documents publish these blocks as
`null` with no stand-in per block, so they cannot be compared. From schema 32 a document carries
a short stand-in per masked block (`wallbox.masked_stand_ins`, T-161 (Masked block stand-ins)),
which compares without revealing; the words of the documents before it are gone, so it takes two
readings on schema 32: gerd's wallbox again and a second one.
The AC011E-01 at unit 4 arrived on 2026-11-16 (#786) and is ingested, but as a Home Assistant
diagnostics download, whose wallbox section carries none of the three blocks: 21211 and 21212
appear in it as the charger's enable and start/stop, not as the short code. A reading at that
wallbox's own address would carry them; through a dongle they read 0, which gets no stand-in.

## 7. Signed values and the 32.7 kW ceiling (T-039 (Wallbox signed registers))

Whether 21308/21310 are signed is settled by **a wallbox charging negative, or past 32.7 kW**.
Input 21313 and input 21365 are still unnamed, and a wallbox restart would show whether 21267 falls
to near zero. gerd's cannot answer the first: his car draws at most 16 A on three phases (about
11 kW), well under the ceiling. *Unblocked by*: a wallbox seen charging under those conditions.

## 8. gerd's: how it was left

### 2026-11-20, 18:40

- At 18:40 put back as found at 13:55, over Modbus: charging **on**, mode **fast**, user current 16.0 A, a
  whole-day window (2026-11-20 00:00 .. 11-21 00:00), grid purchase off. 33542-33544 still hold mode 162's
  1.9 kWh and 16:15 (read only in 162). The car **unplugged** since about 18:28.
- **The owner's Home Assistant integration is disabled** (the maintainer, about 14:58); it was
  polling during the first tests. Enable it again only when told.
- The tunnel ran from the devcontainer (`doc/development.md`, *Pitfalls*). Notes:
  `.wiki/raw/gerd-wallbox-2026-11-20.md`; logs in `tmp/gerd-wallbox-2026-11-20/`.

### 2026-11-17, 06:05

- The inverter: charging **on**, mode **fast**, user current 16.0 A, grid purchase off; the time pair
  33546-33549 at 2026-11-17 / 2026-11-18 00:00 UTC. Nothing of ours to put back.
- The car at about 89 %, `suspended by the vehicle` since 02:19 (the inverter's word went off by
  itself at 03:50, one charging on written at 03:51 was taken, the car still declined). Later that
  morning it reached **100 %**; it says its Internet connection is not established
  (`.wiki/raw/gerd-car-morning-2026-11-17.md`).
- The night's notes and test logs: `.wiki/raw/gerd-wallbox-night-2026-11-16.md`.

### 2026-11-14, 20:16

- The inverter in mode **PV surplus** (set in the app by the maintainer at 19:32), *Netzbezug*
  (33550) **off**, charging **off**, user current 16.0 A. The wallbox: enabled (21211 = 1), start
  (21212 = 0), Plug&Play on, offline current 32 A, power limit 22 kW, three phase, idle. Everything
  the app's system parameters touched read as it did at 19:36.
- Mileage per kWh (21232) set back to 5.0 in the app at 20:16 (it read 5555.2, left by the
  capability test of 2026-11-13). The charger's own page (Plug&Play, Netzbezug) writes the same
  words as the system parameters and the charging mode screen.
- The owner's Home Assistant was stopped for the session.
- The car at about 44 %. In PV surplus without Netzbezug it charges only with surplus: the
  one-phase test (section 9, test 5) needs a sunny day and the battery above its minimum.
- `tmp/gerd-wallbox-2026-11-14/settings_diff.py LABEL [BASE]` (read only) snapshots the wallbox
  whole and the inverter's 33501-33600 and prints what changed: the way the app's settings were
  mapped.

### The field tool

`scripts/dev/managed_wallbox_field.py` (this tree's library; the addresses as `--inverter` /
`--wallbox` or `$SUNGROW_INVERTER` / `$SUNGROW_WALLBOX`, never in the repository). Run it from
`tmp/`: its logs and scans go to the current directory.

| Command | Does |
| --- | --- |
| `block` | read only: the inverter's block with the two words below it (33538-33550) |
| `energy` | read only: PV, grid, load, battery level (13023) and power |
| `watch N` | read only: the wallbox's status, setting, phase currents and power, N samples |
| `log MINUTES` | read only: the block beside the wallbox every 5 s, to a log |
| `session MINUTES` | read only: the wallbox, the session's energy and the block every 2 min, until the charge stops |
| `phase MINUTES` | read only: the block, PV, battery and the wallbox's 21204/21225/21270/21272 every 5 s; a changed row is marked |
| `scan LABEL` | read only: the inverter's holding 33501-33600 and the wallbox's phases, to `scan_LABEL.json` |

Every command reads only. To switch a charge, set the user current or the mode, use the managed test (section 4,
`device-diagnosis/scripts/python/sungrow_managed_wallbox_test.py`), which restores the house.
2026-11-14's one-off scripts stay in the maintainer's `tmp/gerd-wallbox-2026-11-14/`.

## 9. Next at gerd's (on site, a car plugged in)

In order; 1 to 4 need the owner at the app.

1. ~~**Quantity and time**~~: done 2026-11-20 (section 3.1). The select can offer 162 only with a target
   (number, 0.1 kWh) and a departure (time) written **before** the session starts; mid-session the inverter
   keeps its plan. Whether to build it is an open decision.
2. ~~**Writing what is already set**~~: done 2026-11-17 by script, harmless. Still to see from
   Home Assistant's select, which writes charging on right after the mode.
3. ~~**Starting a car asleep**~~: done 2026-11-20 by script. Stopped 15 minutes, charging on over
   Modbus had the car drawing in 19 s with no replug (3 minutes: 5 s). The owner's view of the car
   (asleep or not) was not asked.
4. **The same mode change from the app**: does user defined → fast end the session there too? Tried
   2026-11-20 18:20; the car was unplugged at 18:28, so not run.
5. **Phase switching.** On a managed wallbox the inverter switches phases itself: gerd's charged on
   one phase on 2026-09-08 (21204 = 1, written by nobody here) and 2026-10-30 (the portal: 6.1 A on
   phase A only), and Sungrow's datasheet promises automatic 1/3-phase switching from 1.38 kW of
   PV surplus. Our own 21204 write did nothing. The inverter's charger block has no phase word;
   registers 33538 (85) and 33539 (161), just below it, are candidates (baseline in the raw note,
   2026-11-14, there in protocol addresses). With charging off both refused a write (0x04: 33539 =
   160, 33538 = 0xAA) in fast mode and again in PV surplus mode (19:22); 33539 reads 161 in both
   modes. Whether either moves during a one-phase session is open. Neither
   app account shows a phase setting.
   - **Remotely, read only**: on a day with 1.5-4 kW of sun, the battery above its minimum, the
     car plugged in and *PV surplus* set, run the field tool's `phase MINUTES`. Then
     `scan single-phase` during the one-phase session, to compare with `scan` at three phase.
   - **On site**: look for a phase setting in the app (iSolarCloud, its local access, the installer
     view) and switch it with the car stopped while `phase` runs.
   - **Decides**: a phase select on the inverter entry (if an inverter word switches it, written
     stop → switch → start), or only a sensor for the phase in use (21270, 21225) with *PV surplus*
     as the way to one phase.
6. **PV surplus on a sunny day**, battery well above its minimum, grid surplus off then on: how the
   inverter modulates the current and what 33550 does.
7. **Unplug and replug**: the block and the wallbox at a session's end and start.
8. **The managed test end to end**: from the terminal, done twice (2026-11-16, 2026-11-17). From the dev
   Home Assistant it cannot run at gerd's until a TLS wallbox entry can be paired with an inverter entry on
   the cable (section 10); then watched live before auto repeat is left alone.
9. ~~**An hour of the block polled every 10 s through the WiNet-S**~~: done 2026-11-20 16:43-17:43 beside a
   watch on the cable: 360 reads, none lost, median 350 ms, slowest 2.7 s, changes seen at the same second as
   on the cable. Stable enough for entities.

## 10. In the repository, still to do

- ~~Entities on the inverter's entry~~: built 2026-11-14 (T-003 (Finish wallbox control)), on P022
  only. Tests 1-3 above may still change the select: writing what is already set, a sleeping car,
  the same mode change from the app.
- ~~A repair for a run that left the house changed~~: built 2026-11-14. A wallbox run (managed or
  standalone) that cannot put everything back, or a snapshot found at setup, raises a Repairs issue
  naming each setting, its value and where the app sets it (an error where the wallbox may be
  disabled or the charge switched); the fix writes it back and checks the house, not only the
  word (status not 8 after an enable) (`custom_components/sungrow_modbus/repairs.py`,
  `tests/test_wallbox_repairs.py`).
- **The standalone test before it meets a standalone wallbox**:
  - refuse to start while the battery is at or near its minimum SoC (the SBR's 10744 against 13059;
    13023 near 0 if the SBR cannot be read), recorded in the snapshot;
  - the inverter's block and EMS mode in its snapshot, read only;
  - an option, or a measured signal, that declares a wallbox standalone in Home Assistant.
- **The standalone test's phase switch** writes 21204 as soon as the stop is seen; by the fork
  above, the wallbox then resets the phases to three when it reaches *completed*. Wait for a
  settled status and 5 s more before writing 21204.
- **A write through the dongle** (unit 3), leg C only, if a standalone wallbox behind a dongle turns
  up.
- ~~The managed test's restore after a mode change~~: built 2026-11-17 (settle, then watch the car a
  minute), held at gerd's that afternoon.
- **A standalone run's leftover on a managed wallbox** goes back through the wallbox's own registers;
  refuse it and raise the repair instead (a 2026-11-13 snapshot was found in the dev Home Assistant and
  discarded by hand, 2026-11-17).
- **The mode select** (`ev_charger.mode_writes`, `EvChargerModeSelect`): its writes replayed at
  gerd's on 2026-11-20 with a car charging. With the owner's integration still polling, 160 → 163
  ended the session and the inverter switched it on again by itself within 7 s; with one client per
  path, 160 → 163 and 163 → 160 + on left the session alone (108 reads, word on, the car at 14.8 A or
  more). With 2026-11-17's afternoon that is two clean runs against the night of 11-16: keep
  `mode_writes` as it is, and drop the docstring's "not yet matched". Decide whether the endings of
  11-16 and 14:54 were a second client's.
- ~~The charging switch's read-back~~: built 2026-11-20. After an off the word reads on for about 10 s
  (section 3.1); the switch holds the off it wrote for 20 s against a read of on (`hold_off_seconds` in
  `scripts/generate/tables/writes.py`, `SungrowSwitch` in `switch.py`), ended early by a read of off or a
  turn-on, and not at all by a write that failed (`tests/test_ev_charger_entities.py`).
- **The user-defined window** (33546-33549): writing mode 163 and a current from Home Assistant leaves the
  app's window, and a window short of a day ends the session at its end. **Read: built 2026-11-20** as the
  mode select's `window_start` / `window_end` attributes, wall-clock times, a whole day as 00:00-24:00
  (`ev_charger.window_times`, `tests/test_ev_charger_control.py`). **Decided 2026-12-13: the window is a
  control of its own**, *Wallbox window start* and *end* (`time.py`, `EvChargerWindowTime`), one four-word
  write, only in 163, only the app's dial; the mode select leaves it alone. Behind
  `EV_CHARGER_WINDOW_CONTROL`, empty in `CONFIRMED_ON_FIRMWARE` until the integration's own write is read
  back at gerd's over the VPN, no car needed (`tests/test_ev_charger_window.py`).
- **Pairing a TLS wallbox entry with its inverter: built and tested 2026-11-20** (`tests/test_wallbox_pairing.py`;
  the tests found that a changed answer reloaded nothing, fixed by the wallbox entry's own options listener). The wallbox's
  **Configure** asks *Which inverter manages this wallbox?* (`CONF_WALLBOX_MANAGED_BY`, the inverter
  entry's serial); the named inverter entry then sets `wallbox_elsewhere` to the wallbox's serial at
  setup (`_wallbox_managed_by` in `__init__.py`), so `managing_entry`, `has_wallbox` (the EV charger
  controls on a cable entry), write_owner and the current's rating follow; changing the answer
  reloads both inverters. Declared standalone and named as managed at once is refused. **On hardware
  2026-11-20 evening**: the cable entry got the four controls within 32 s of the answer, kept them over a
  restart, and an extended run on the wallbox entry asks for the inverter's diagnosis answers. Left: the
  managed test from Home Assistant at gerd's, with leave and a car charging (without leave an extended run
  is the read-only diagnosis only).
- **The managed test's open checks**: writing what is already set (by hand: harmless), and a longer
  stop for a sleeping car.

## 11. Controlling the wallbox (T-003 (Finish wallbox control))

gerd's wallbox is **managed by the
inverter**, which drives 21203 and overwrites any write to it, so the
charge is controlled at the inverter (unit 1): charging on/off, mode, and
the user-defined current in user-defined mode, 6 A up
(`hybrid_inverter/ev_charger.py`; wiki:
`gerd-wallbox-inverter-control-2026-11-14-summary.md`). Holding 21203
scales 0.1 A, settled by the car. A standalone wallbox is the only one
whose own registers may be written (`--standalone` from a terminal; from
Home Assistant never, it cannot tell), never under 6 A.

What exists: the wallbox's capability test
(`src/sungrow_modbus/wallbox/capability_test.py`, terminal driver
`sungrow_wallbox_capability_test.py`, TLS 516 unit 248), the managed
wallbox's (`wallbox/managed_test.py`, `sungrow_managed_wallbox_test.py`,
which writes the inverter's block and judges by the car), both also from
Home Assistant on the wallbox's own entry in *Extended test (auto
repeat)*, with the plausibility checks (`wallbox/plausibility.py`), a
ledger per wallbox firmware (`wallbox/ledger.py`), the options *May it
write to the wallbox* (off until switched on) and the highest charging
current (`wallbox_max_amps`), and the EV charger controls on the
inverter's entry: *Wallbox charge* (33540), *Wallbox charge mode*
(33541), *Wallbox user-defined current* (33545) and *Wallbox grid
purchase* (33550), behind `EV_CHARGER` and `EV_CHARGER_CONTROL` (watched
on P022, gerd's, alone). Sections 2 to 10 are the procedure; section 13 is where the last session stopped.

### What is left, in order

1. **The mode select's timing.** The four controls ran from Home Assistant
at gerd's with a car charging on 2026-11-17 and each did what it says
(wiki: `gerd-wallbox-2026-11-17-afternoon-summary.md`); the number
refuses outside user-defined mode before writing. Left: a mode change
to or from user defined ended the session on the night of 2026-11-16
(battery at its minimum, no PV) but not that afternoon (battery 2.8 %,
some PV), so whether the select's charging-on, written straight after
the mode, survives the inverter's delayed off is still unprovoked.
Decide when a session that ends on a mode change is seen from Home
Assistant. Firmware beyond P022 is added only from a watched write.
Discussion #571 (rudolf992: a current set over Modbus went back to
iSolarCloud's within seconds) is the same thing seen from the wallbox
side.
2. **The managed capability test from Home Assistant: link the entries.**
From the terminal it passed twice (2026-11-16, 2026-11-17), and the
restore that waits for the inverter and watches the car held on
2026-11-17. From Home Assistant it cannot run at gerd's: the wallbox
entry's `managing_entry` comes only from the inverter entry's dongle
probe (`wallbox_elsewhere`), and an inverter entry on the LAN cable
never sees the wallbox, so the run took the standalone path and wrote
nothing. Needs another way to pair a TLS wallbox entry with the
inverter that manages it (an inverter entry with `EV_CHARGER` at the
same site, or the owner choosing it), then the write-owner refusal
(`write_owner.py`) on hardware. Also: a leftover snapshot from a
standalone run is put back through the wallbox's own registers even
when an inverter now manages it; refuse that and say so instead. Open
for both: what ends a session with nothing written (wiki:
`why-does-a-managed-wallbox-stop-charging.md`; on 2026-11-17 the car
was also cut to 6-8 A four times after house load spikes, within one
session).
3. **A standalone wallbox** (evcc's case): none measured. Idle and with
no car, gerd's setting reads 0 (160 and 151 while charging), so an
idle wallbox cannot separate the two scales and the meaning of 0 is
unknown (wiki: `gerd-wallbox-dry-run-2026-11-06-summary.md`). Input
21322 is not the setting's echo. This is also T-020 (Standalone wallbox inference)'s step 5 (section 1)
and T-004 (Writable wallbox settings)'s blocker (section 12).
4. **The wallbox entry's first writing run**, which needs a car charging,
watched live. With no car it refuses while the wallbox is idle, as it
should (gerd's; auto repeat ran an hour on 2026-11-10 and started no
run, the right outcome).
5. **The next session at gerd's**: sections 9 and 10 above
(quantity-and-time mode, writes that repeat what is set, waking a
sleeping car, phase switching, PV surplus in sun), with the field tool
`scripts/dev/managed_wallbox_field.py` (read only) and the managed
wallbox test for a switched charge.
Inverter work there waits for his own Home Assistant to be stopped,
on the current release, over the cable if it reaches one, the battery
above 20 %, a car charging. Readback verdicts through a dongle are
not evidence.

## 12. The wallbox's settings as entities (T-004 (Writable wallbox settings))

Read only: *Start charging on
plug-in* (21298; not "Plug and Charge", which is ISO 15118's certificate
login), *Offline charging current* (21299, 0.1 A) and *Power limit*
(21313, 0.1 kW), with enable 21211 (status 8 while disabled); only the
wallbox's own address answers them (wiki:
`gerd-wallbox-app-settings-2026-11-14-summary.md`). Left: whether any of
them may be written, which needs the standalone wallbox of section 11, item 3.

The mileage check (21232) is **removed**: it proved only a display value,
and its one run left gerd's at 5555.2 (set back to 5.0). How a day whose
every recorded write was 50 came to hold 55552 is open
(section 3.2). A run that leaves a house
changed raises a Repairs issue naming each setting and where the app sets
it (`repairs.py`).

## 13. Where the last session stopped (2026-11-20)

- **Done at gerd's** (raw notes `.wiki/raw/gerd-wallbox-2026-11-20*.md`, ingested): tests 1, 3 and 9; the
  user-defined window mapped; the mode select's writes ended no session with one client per path; the
  charging off reads back on for ~10 s; each mode's words take a write only in that mode.
- **Built, and on hardware the same evening with no car**: the pairing of a TLS wallbox entry with its
  inverter (section 10); T-059's step 2 (section 5). Built and tested: the charging switch's hold through
  the ~10 s read-back, the user-defined window as the mode select's attributes.
- **The dev instance for gerd's** is `tmp/config-gerd/` (gitignored), stopped: the inverter entry on the
  cable, the wallbox entry naming it, *May it write to the wallbox* off, every inverter capability-test
  permission off. Start it with `SUNGROW_DEV_CONFIG=tmp/config-gerd scripts/dev/develop.sh`.
- **Next** (section 10): the managed test from Home Assistant at gerd's (leave on, a car charging);
  the mode select writing a whole day's window with 163, as one FC 16 write after the mode; then the
  decisions below.
- **Decisions for the maintainer**: whether the select offers scheduled charging (162) with a target and a
  departure, written before a session starts; what the select does with a window short of a day.
- **gerd's house**: as found (section 8, 18:40). His Home Assistant integration is **disabled** until the
  maintainer re-enables it. On the evening of 2026-11-20 the site was routed through the maintainer's host,
  not a tunnel in the devcontainer; `doc/development.md`, *Pitfalls*, says never both.
- **Open at gerd's**: test 4 (a car must be plugged in), 5 and 6 (sun), 7 (someone at the car); who switched
  charging on at 14:07 and off at 14:58; when scheduled charging picks the minimum or full power.

## Verification

- `make check`: `tests/test_wallbox_capability_test.py` (`_cli.py`, `_ha.py`),
  `tests/test_wallbox_managed_test.py` (`_cli.py`), `tests/test_wallbox_managed_ha.py`,
  `tests/test_wallbox_management.py`, `tests/test_wallbox_repairs.py`,
  `tests/test_ev_charger_control.py`.
- The simulator for the plumbing only: it produces no finding.

## Status log

| When | Status |
| --- | --- |
| 2026-11-29 (T-123) | T-020 (Standalone wallbox inference)'s sign built: the EV charger block reads 33539 (`ev_charger_access_port_raw`); a port grants `Capability.EV_CHARGER_PORT`, which `has_wallbox` counts, so a LAN-cable inverter gets the EV controls without a named wallbox entry. The inverter entry's diagnosis says *managed* from the port or from unit 3 answering behind its WiNet-S, ahead of the 21203 inference; the managed test refuses on Off (read once in its pre-check; the restore reads nothing new). A wallbox entry not paired with an inverter still has only the inference: an inverter's port says a wallbox is coupled, not which. |
| 2026-11-29 (evening) | gerd's Home Assistant upgraded to 0.1.59 (preview mirror 5fa50bb) and restarted: both entries loaded, the car charging again under the inverter (fast). The wallbox entry stays *read only* with auto repeat off. Its standalone snapshot from 14:26 (21203 = 320, 21204 = 0) is still in `.storage` and raises a Repairs notice; a run with leave would put it back first. Clear it, or let one managed run put it back, before the next run there. |
| 2026-11-29 | T-122 at gerd's ([the source](../../.wiki/wiki/sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)): the coupling is register 33539 (*Charger access port*, 161 RS485-1 / 162 RS485-2 / 85 Off, installer's iSolarCloud only); **T-020 (Standalone wallbox inference)'s sign**: 33539 other than 85, or the wallbox answering at unit 3 through a WiNet-S (only on RS485-1), tells a managed wallbox, so `has_wallbox` and the inference can use it. Standalone, five capability-test runs (terminal and Home Assistant) wrote 21203 and 21204 over TLS without the car following, all exit 5: sections 1, 11 item 3 and 12 still have no answer for scale, follow, start/stop, phases or fallback. Left coupled; gerd's wallbox entry read only. |
| 2026-11-28 (later) | gerd's wallbox is to be uncoupled on site on 2026-11-29 and tested standalone: T-122, done; see the 2026-11-29 row. That would make it the standalone wallbox sections 1, 11 and 12 wait on. |
| 2026-11-28 | First candidate for a standalone wallbox's capability test (T-040 (Wallbox unit identity), T-020 (Standalone wallbox inference), T-003 (Finish wallbox control), T-004 (Writable wallbox settings)): a maintainer's colleague runs a standalone AC22E-01 under evcc, phases switching (said 2026-11-26); usable if it is on the LAN and evcc is stopped for the run. |
| 2026-11-24 | At gerd's, 0.1.0a54, from his own Home Assistant with the car ([the source](../../.wiki/wiki/sources/gerd-wallbox-2026-11-24-summary.md)): section 9's tests 4, 5, 6, 7 and 8 are done, and section 11's items 1 and 2. Released in 0.1.0a55: the load check fed by the managing inverter, the inference on new reads only (12, an hour) and overridden by a known manager, the wallbox's summary counted again when its inverter loads, auto repeat's wait after an EV control 10 min instead of an hour (maintainer). Two hours in PV surplus that afternoon at up to 1.6 kW over: one attempt, 20 s; put back as found at 14:51. Open: why one-phase surplus charges end after 10-30 s, at more sun; whether a plug-in charges in PV surplus mode. |
| 2026-11-21 | gerd's own Home Assistant runs 0.1.0a46 with the inverter entry on the cable through a modbus proxy and the wallbox entry over TLS, paired and managed by that inverter (ids adopted from the YAML package); the managed test from Home Assistant still waits for a car charging and his leave. Findings ingested ([the source](../../.wiki/wiki/sources/gerd-ha-migration-2026-11-21-summary.md)); his dashboards and Energy setup are local, not in the repository. Nothing of this plan uncommitted. |
| 2026-11-20 (session end) | Everything of this plan committed (846611d, a1f1b40). Next: section 10 in order -- the charging switch's read-back, then the managed test from Home Assistant at gerd's with his inverter named, then the user-defined window and scheduled charging in the controls (decisions for the maintainer). gerd's integration stays disabled until the maintainer re-enables it. |
| 2026-11-20 (evening) | The pairing tested (`tests/test_wallbox_pairing.py`); the tests found a changed answer reloaded no inverter -- the wallbox entry had no options listener -- now fixed. |
| 2026-11-20 (close) | Session closed: findings ingested (three wiki sources), section 13 rewritten for the next session, the tunnel taken down. Committed with the pairing code; nothing of this plan uncommitted. |
| 2026-11-20 (afternoon) | At gerd's over a tunnel from the devcontainer, the car charging: tests 1 and 3 done (162 is scheduled charging, its words mapped; a car stopped 15 min starts on charging on, 19 s); the mode select's writes ended no session with one client per path; a charging off reads back on for ~10 s. Evening: 33546-33549 are the user-defined daily window (its end ends a session); test 9 passed (an hour through the WiNet-S, none lost); the window's start switches charging on, the window takes a write only in 163 as FC 16; test 4 not run (car unplugged); the block put back as found. Ingested: wiki `gerd-wallbox-2026-11-20-summary.md`, `gerd-wallbox-2026-11-20-user-window-summary.md`. The pairing option built, untested. |
| 2026-11-20 | The four wallbox plans (T-003 (Finish wallbox control)/T004, T-020 (Standalone wallbox inference), T-040 (Wallbox unit identity), T-059) are one file, with an item map; T-039 (Wallbox signed registers) gained section 7, having had no plan at all. T-060 (evcc drives Sungrow) (evcc) stays its own, covering the meters and the battery too. `Todo.md`'s *Next steps* now says to run the gerd session as soon as the tunnel is up and a car is plugged in, and names what that is gated on. Nothing was read from hardware: the WireGuard tunnel was down all session, and it cannot be restarted from the devcontainer (`doc/development.md`, *Pitfalls*). |
| 2026-11-19 | T-020 (Standalone wallbox inference)'s steps 1-4 built (section 1); step 5 waits on a standalone wallbox. |
| 2026-11-17 | The managed test's restore fixed and held at gerd's; the EV charger controls ran from Home Assistant with a car charging. |
| 2026-11-16 | The managed capability test's first run on hardware, from a terminal, passed. |
| 2026-11-14 | Control through the inverter measured on site; the EV charger entities and the repair built. |
