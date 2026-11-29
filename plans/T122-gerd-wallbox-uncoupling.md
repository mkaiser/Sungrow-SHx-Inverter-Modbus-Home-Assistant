# T122. Uncouple gerd's wallbox from the inverter, and test it standalone

On site at [gerd](../.wiki/wiki/entities/installation-gerd.md)'s, 2026-11-29. Take his AC22E-01 out of the SH8.0RT's
energy management, measure what changes, and run the standalone tests that T020, T003 and T004 wait on
([the wallbox plan](T003-T004-T020-T039-T040-T059-wallbox.md), sections 1, 11 item 3, 12). At the end, gerd
decides whether it stays standalone or is coupled again (step 9).

Rules for the day: the [wallbox plan's section 2](T003-T004-T020-T039-T040-T059-wallbox.md#2-rules-for-any-wallbox-write)
(never 21211 = 0, never under 6 A, snapshot first, one client per path), and every finding goes into
`.wiki/raw/gerd-wallbox-uncoupling-2026-11-29.md` before the next step. The addresses go in
`$SUNGROW_INVERTER` / `$SUNGROW_WALLBOX`, never in the repository; no serial in the note.

## What the sources say

Sungrow documents how to couple the wallbox, and nothing on uncoupling it.

- **The coupling is a wire.** The SH-RT manual (§6.10) and Sungrow's AC011E-01 installation deck put the charger's RS485
  A/B on the inverter's COM terminal **A1/B1**, and say an SH-RT supports a charger "only with wired communication via
  RS485". On the AC22E-01 that is **RS485 port 1**; port 2 is for an energy meter of its own. Once wired, the EV charger
  page appears in iSolarCloud by itself, with no "add device" step. One line in the same deck mentions "EMS mode with Modbus
  TCP connection to SHRT", so a coupling over the network can't be ruled out.
- **The work mode stays EMS.** The modes are Network (OCPP, set in iEnergyCharge), Plug&Play (a fixed charge, no control) and
  EMS (the default). evcc wants EMS too, so EMS means "a Modbus master drives it", not "the inverter drives it". Network
  mode reportedly turns RS485 off and loses phase switching. The mode is changed only in the wallbox's local web UI (its WLAN
  hotspot, unlocked with the RFID card's PIN). No register writes it.
- **What users did** (evcc discussions #7104, #15079, #22336; Photovoltaikforum threads 243677 and 224209): unplugged the
  RS485 link to the inverter, kept EMS, and drove the wallbox from evcc at unit 248. While the link was in, the inverter and
  evcc overrode each other. Afterwards the inverter's charging modes (PV surplus, fast, scheduled, user defined) are gone.
  None of these reports needed an installer.
- **Not found anywhere**:
  - whether deleting the charger in iSolarCloud is enough with the wire still in (probably not, since it reappears by itself);
  - any report for an AC22E-01, its firmware 901.25, or control over TLS on port 516;
  - what the wallbox does when its EMS master goes quiet;
  - whether coupling again brings the charger back by itself.

evcc writes protocol addresses: its 21202 is our 21203.

## Bring and prepare

- **gerd**: the RFID card with its PIN; the iSolarCloud app with both accounts (one may have installer rights); the
  iEnergyCharge app installed; the car plugged in, below about 80 %, able to charge for several hours.
- **The car charging is needed** for steps 6 and 7. An idle wallbox can't tell the current's scale and doesn't show the
  management inference.
- **The laptop on gerd's LAN**, not the tunnel: his LAN overlaps the home LAN. Set `SUNGROW_INVERTER` (the cable address)
  and `SUNGROW_WALLBOX`, and work in a new `tmp/gerd-wallbox-2026-11-29/`.
- **The tools**: `scripts/dev/managed_wallbox_field.py` (read only, except `charge`),
  `tmp/gerd-wallbox-2026-11-14/settings_diff.py` (read only, snapshots the wallbox whole and the inverter's 33501-33600),
  `device-diagnosis/scripts/python/wallbox_direct.py`, and `sungrow_wallbox_capability_test.py`.
- **One client per path**: in gerd's Home Assistant, disable the wallbox entry while a terminal tool reads port 516, and
  the inverter entry while one reads the cable. Re-enable both at the end.
- **Something to open the wallbox cover with**, and the wallbox's breaker found in the distribution board.

## Step by step

### 1. As found (read only, ~20 min)

1. Write the raw note's header: time, firmware (inverter P022 or later, wallbox 901.25), weather, the battery's SoC, the car's SoC.
2. `managed_wallbox_field.py block` and `energy`, then `scan before`, then `settings_diff.py before`. Then a whole wallbox
   document with `wallbox_direct.py` (TLS) and one through the dongle (the diagnosis at the WiNet-S, unit 3). These are the
   *as found* that step 9 restores, and the baseline for step 4's diff.
3. Photograph iSolarCloud's EV charger page (mode, Plug&Play, grid purchase, user current, the window) and the system parameters:
   - offline current (21299; 32 A when last read);
   - power limit (21313; 22 kW);
   - Plug&Play (21298).

### 2. Find the link (~15 min)

1. Find the cable from the wallbox's RS485 port 1. Look at the inverter's COM plug for a pair on **A1/B1**. Photograph both
   ends **before touching anything**.
2. **If there is an RS485 pair**: uncouple at the **wallbox end** (step 3a). The inverter's COM plug also carries the energy
   meter (and maybe more), and a mistake there blinds the inverter.
3. **If there is none** (the wallbox only on the LAN): the coupling goes over the network. Use step 3b instead.

### 3a. Uncouple: the wire (~15 min)

1. Make sure no charge is running (charging off in the app), then switch the wallbox's breaker **off**.
2. Open the wallbox, take RS485 port 1's plug out (or lift A/B), and insulate and label the ends. Close it up.
3. Before switching on, decide the **offline current** with gerd. If the wallbox falls back to 21299 without its master, that
   is 32 A on three phases, 22 kW. If that is more than the house supply should take beside its other loads, set 16 A in the
   app first, and note it for step 9.
4. Breaker **on**. Note the time; the wallbox boots in about a minute.

**Found on the day: no RS485.** The wallbox's only cable besides its supply is LAN. So the coupling runs over the
network, and the WiNet-S is the likely bridge: the wallbox answers at unit 3 through it and never through the inverter's
LAN port. Step 3a does not apply; go to 3b.

**Done on the day (12:2x CET): the coupling is one inverter setting.** iSolarCloud, installer account, the inverter's
Settings, *Energy management parameters*, **Charger access port**: RS485-1 changed to Off. That is register 33539,
161 -> 85; nothing else moved. The wallbox stopped answering at unit 3 through the WiNet-S, and its own registers didn't
change. Coupling again (step 9) is setting it back to RS485-1. The charger stays in the plant's device list (attached to the
WiNet-S) and shows Offline; nothing was removed, so 3b.1-3b.2 and 3b.4 don't apply.

### 3b. Uncouple: the network (only if 2.3)

Removing the charger in iSolarCloud may not be undone by plugging something back in, as the wire would be. Before
removing anything:

1. Find out how the charger got into the plant. Was it found by itself, or added by the installer, and with which account?
   Photograph the plant's device list in both accounts (installer view too) and the charger's details page.
2. Look for an "add device" path for a charger in the app, so you know coupling again is possible without the installer.
   If there is none and gerd doesn't want to risk needing the installer, stop. Go to step 9 as *coupled*, and note it.
3. Decide the offline current with gerd, as 3a.3 does: without its master the wallbox may fall back to 21299, which is 32 A.
4. Remove the charger in the plant's device list. Photograph every screen on the way, and note the time.
5. Within 2 minutes, read unit 3 through the WiNet-S once (`wallbox_direct.py` through the dongle, or the field tool's
   `block`). Does it still answer? If it doesn't, removing the charger stopped the dongle from bridging to the wallbox.
6. If it can't be removed, or comes back within 10 minutes, stop. Note what the app showed and go to step 9 as *coupled*.
   Uncoupling then needs Sungrow or the installer.

Don't try to cut the dongle off from the wallbox on the network instead (a guest port, a firewall rule) unless gerd
asks for it. Home Assistant and the laptop would lose the wallbox too, and nothing in the plan has been tried that way.

### 4. What changed (read only, ~20 min)

This is T020's evidence: which readings tell a managed wallbox from a standalone one.

1. Repeat step 1.2 with the label `after`: `block`, `scan after`, `settings_diff.py after before`, `wallbox_direct.py`, the dongle diagnosis.
2. In the note, record:
   - **Does the wallbox still answer at unit 3 through the WiNet-S?** No would mean the dongle bridges only to a
     charger in its plant, so "answers at unit 3" is itself the sign of a managed wallbox.
   - **The inverter's block, 33540-33550**: does it drop to its factory state (161, 16.0 A) or keep gerd's values?
   - **The start mode (input 21314)**: does it leave 1, *start with EMS*?
   - **Input and holding 21263**: other projects name one of them the work mode (0 Network, 2 Plug&Play, 6 EMS); ours reads
     input 21263 as the rated current, 320.
   - **Status (21317)**, **enable (21211)**, **the setting (21203)** with no master.
3. iSolarCloud: does the EV charger page go, or show the charger offline? Any fault on the inverter?
4. Wait 75 s and read 21203 again: does a fallback current appear by itself?

### 5. A plug-in with nothing in charge (~10 min)

1. Unplug the car and plug it in again.
2. Note what follows:
   - Does it charge by itself (Plug&Play on), at what current, on how many phases?
   - Does it want the RFID card? (One integrator manual says EMS needs RFID authorisation.)
   - Does it wait in standby?
3. Let it charge or wait, and run `managed_wallbox_field.py watch 24` (2 min).
4. **Watch the house battery**: the inverter now sees the car as ordinary house load, and its battery may discharge into
   the car. Read `energy` twice, a minute apart, with the car drawing.

### 6. The standalone capability test from the terminal (~45 min, the car charging)

gerd's Home Assistant wallbox entry disabled (one client on 516). Run in this order; each step stops if the one before
didn't end with the car charging.

1. A dry run: `sungrow_wallbox_capability_test.py $SUNGROW_WALLBOX --standalone`.
2. The scale and follow, with leave:
   `... --standalone --leave --max-amps 16 --follow --start-stop`
   This gives the output current at 6, 8 and 10 A and its scale, follow from 6 to 16 A, the available current (21322)
   against the setting, and stop/start at 21212.
3. Phases, with leave: `... --standalone --leave --max-amps 16 --phase --phase-charging`
   This switches 21204 idle and while charging (stop, switch, start). Check it on the car's side and in 21225/21270.
4. The fallback: `... --standalone --leave --max-amps 16 --fallback`
   75 s of silence, then what the wallbox does. `--max-amps` must not exceed the offline current set in step 3a.3.
5. Leave out `--above-rating` unless gerd and the maintainer agree on it on the day. It offers the rating plus 1 A.
6. After each: does the restore leave the car charging? Copy the run's log into the folder and its findings into the note.
   Exit 5 means the house is left changed: run `--restore` with the run's snapshot, and nothing else, until it holds.

### 7. From Home Assistant (~30 min, the car charging)

1. gerd's wallbox entry, **Configure**:
   - clear *Which inverter manages this wallbox?*;
   - switch on *No inverter manages this wallbox*;
   - set *Highest charging current in the test* to the cap from step 6.

   Enable the entry. The inverter's four EV charger controls should go from the inverter device. Note whether they did.
2. With the car charging for 30 minutes with nothing written: what does *Diagnosis: test summary*'s `management` attribute say?
   It should say "standalone" once 21203 has held still; that is T020's step 5.
3. Run the wallbox entry's *Extended test* once, with *May it write to the wallbox* on and gerd watching. Compare with step 6.
4. Let the charge run another 30 minutes with the iSolarCloud cloud link up. evcc #30193 reports sessions stopping after
   minutes on firmware 901.23; gerd's is 901.25.

### 8. The wallbox's settings (T004, read only unless agreed)

With the wallbox standalone, look in iEnergyCharge's local access (hotspot, RFID PIN):

- Is the work mode shown, and what does it say?
- Are Plug&Play, the offline current and the power limit there, and are they the same registers the app wrote (21298, 21299, 21313)?

Use `settings_diff.py` before and after any change gerd makes. Change nothing yourself.

### 9. Before leaving: gerd decides

- **Stays standalone**:
  - The wallbox entry stays declared standalone.
  - Note what now keeps the battery from feeding the car (nothing, until evcc or a discharge limit does; [T060](T060-evcc-integration.md)).
  - Note that the inverter's surplus charging is gone, and what charges the car tonight: Plug&Play at what current?
  - Write the house's new state into the note.
- **Coupled again** (the default if anything in steps 3-7 went wrong):
  1. In the installer's account, set the inverter's *Charger access port* back to RS485-1 (33539 back to 161).
  2. Within 10 minutes: does iSolarCloud's EV charger page come back? Does the wallbox answer at unit 3 again?
     If not, note every screen and leave it for the installer; don't improvise.
  3. Put the inverter's block back to step 1's *as found* through the app, or the field tool's `block` and the app.
  4. Set the offline current back if step 3b.3 changed it.
  5. In Home Assistant, switch *No inverter manages this wallbox* off and name the inverter again. Check the four controls are back.
  6. A plug-in charges as before.
- Either way: re-enable gerd's Home Assistant entries, and write how the house was left as the last section of the note.

## After the day

- Ingest the raw note into the wiki:
  - a source page;
  - the [wallbox](../.wiki/wiki/entities/device-wallbox.md) page's section on telling the two kinds apart;
  - [gerd](../.wiki/wiki/entities/installation-gerd.md);
  - the index and `log.md`;
  - a query page for what is still open about uncoupling.
- Close T020's step 5, and section 11 item 3 of the wallbox plan, with what was measured. Decide T004 from step 8.
- If unit 3 vanished when the charger was removed, `has_wallbox` and the inference can use it: the inverter entry behind a WiNet-S already
  sees it.
