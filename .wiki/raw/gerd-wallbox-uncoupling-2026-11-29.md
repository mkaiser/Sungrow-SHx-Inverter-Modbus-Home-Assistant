# gerd's wallbox, 2026-11-29: uncoupling it from the inverter, on site

The maintainer on site at gerd's, the session's container reaching gerd's LAN directly (no tunnel; the
inverter's cable port, the WiNet-S and the wallbox's port 516 all accept TCP at 11:59 CET). Plan:
`plans/T122-gerd-wallbox-uncoupling.md`. No serial and no address in this note.

## 11:55 CET, step 2: the link

- **The wallbox has one cable besides its supply: LAN.** Nothing is in its RS485 ports, so there is no RS485 pair
  between the wallbox and the inverter (seen by the maintainer).
- So the inverter's management of the wallbox runs over the network. The repository already holds that the wallbox
  answers at unit 3 through the WiNet-S (on WLAN) and never through the inverter's own LAN port (every unit swept),
  so the WiNet-S is the likely bridge: the inverter's EMS reaches the wallbox through the dongle, over the LAN.
  This is the one line in Sungrow's AC011E-01 deck, "EMS mode with Modbus TCP connection to SHRT", seen on hardware.
- Step 3a (pulling the wire) does not apply. Next: step 3b, through iSolarCloud.

## 12:04 CET, step 1.1: as found (from gerd's Home Assistant, read before disabling its entries)

- Inverter SH8.0RT-V112, `SAPPHIRE-H_B001.V000.P022`; WiNet-S `WINET-SV200.001.00.P043`; battery
  `SBRBCU-S_22011.01.30`. Wallbox AC22E-01, `LE-01.1E1.001.901.25`.
- Weather: cloudy, 100 % cloud cover, 2.2 °C. MPPT1 592 W.
- House battery **2.4 %** (nominal 12.2 %), battery power -744 W, load 311 W, import 35 W. Running.
- **No car connected** (car connected off, status idle, CP 11.91 V). Session energy 37.5 kWh (the last session).
- The wallbox as Home Assistant saw it: charger enabled on, start on plug-in on, offered current 16.4 A, setpoint 0.0 A,
  three phase, maximum 32 A / 22080 W, offline current 32.0 A, power limit 22.0 kW.
- The inverter's EV charger controls: charge mode **fast**, wallbox charge **off**, grid purchase on, user-defined
  current 16 A. Import limit 20000 W, min SoC 10 %, max SoC 100 %.
- No evcc on gerd's Home Assistant host (no add-on, no config entry). The modbus-proxy add-on is running.
- 12:04 both `sungrow_modbus` entries (inverter, wallbox) disabled through the websocket API, so the terminal tools are
  the only clients on the cable and on port 516.
- The maintainer is in iSolarCloud with the **installer's** account.

## 12:06-12:19 CET, step 1.2: as found, by Modbus

Files in the gitignored `tmp/gerd-wallbox-2026-11-29/` (`step1_asfound.log`, `scan_before.json`, `snap_before.json`,
`before_wallbox_tls.json`, `before_dongle.json`). Tools run with the system `python3`. (`uv run` uses a `.venv` that
lacks `serialx`, so `modbus_connection.tmodbus` can't import there.)

- 12:06 `block`: charging off, mode **fast**, user 16.0 A, grid word 170. Raw 33538-33550:
  `[85, 161, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`.
- `energy` over the cable **timed out** (input 5016, 8 s) at 12:06. `scan` and `settings_diff` worked right after it.
  Retried once at 12:19: PV 1659 W, export -28 W, load 1260 W, battery 5.1 % (13023), battery -301 W.
- `scan before`: of holding 33501-33600, 83 words read 65535. The rest: 33501:160 33502:2 33504:150 33509:160
  33538:85 33539:161 33540:85 33541:160 33542:19 33543:29188 33544:27392 33545:160 33546:9472 33547:27398
  33548:30336 33549:27399 33550:170.
- 12:07 `settings_diff.py before`: wallbox holding 21202-21211 `[0, 0, 0, 0, 0, 0, 0, 0, 1, 1]`, 21231-21233
  `[50, 6, 18002]`. Input 21262-21272 `[320, 60, 0, 0, 15944, 1, 0, 0, 0, 4140, 22080]` (the tool's word offsets).
- The wallbox document over TLS (unit 248) and the inverter document through the WiNet-S, with its wallbox section at
  unit 3: **the wallbox answers at unit 3 through the WiNet-S**, and the two paths agree on every reading:
  - setting 21203 = 0.0 A; phase setpoint 21204 = 0 (three phase); enable 21211 = 1; start/stop 21212 = 1 (stop);
  - status 21317 = 1 (idle); available current 21322 = 16.4 A; CP 11.9 V;
  - **start mode 21314 = 3**, a code we don't know (the plan expected 1, *start with EMS*);
  - power request 21315 = 0; power control allowed 21316 = 0;
  - Plug&Play 21298 = 1 (on); offline current 21299 = 32.0 A; power limit 21313 = 22.0 kW;
  - rated current 21263 = 32.0 A; three phases; min 4140 W, max 22080 W.
  - The last session ran 2026-11-27 13:12 to 16:47 (wallbox clock), 37.5 kWh.
- The wallbox diagnosis reported 2 dropped connections, re-opened. Nothing else was polling.

## ~12:28 CET, step 3b: uncoupled in iSolarCloud, by a setting on the inverter

- The maintainer, in iSolarCloud with the **installer's** account: the inverter's Settings tab, section *Energy
  management parameters*, field **Charger access port**. It read **RS485-1**, although no RS485 cable is in the
  wallbox. Changed to **Off** and saved. So the coupling is a setting on the inverter, not a device in the plant's list.
- The same section, as the screenshot shows it: *Whether connected to the grid* = "Generator or weak grid"; charging
  activation threshold 0.11 kW; discharging activation threshold 0.11 kW; *Battery first* off; EnWG 14a power purchase
  limit 4.20 kW. Further up: max. discharging power 3.80 kW, battery capacity 9.60 kWh.
- Not yet known: which register the field writes. Step 4's scan of 33501-33600 and the wallbox snapshot look for it.
- To couple again (step 9): set Charger access port back to RS485-1 in the installer's account.

## 12:28-12:39 CET, step 4: what changed (read only)

Files: `step4_after.log`, `scan_after.json`, `snap_after.json`, `after_dongle.json`, `after_wallbox_tls.json`.

- **The Charger access port field is register 33539** (protocol address 33538). `settings_diff.py after before`: of the
  inverter's holding 33501-33600 and the whole wallbox, the one word that changed is **33539: 161 -> 85**
  (0xA1 -> 0x55). It is the word below the EV charger block that never moved in any earlier session and refused writes
  over Modbus (0x04, 2026-11-14). So 161 = RS485-1 and 85 = Off; writable from iSolarCloud's installer settings only.
  12:28 `block`: `[85, 85, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`. Everything else, gerd's
  block included (fast, 16.0 A, grid 170, 33538 = 85), kept its value; nothing dropped to a factory state.
- **The wallbox no longer answers at unit 3 through the WiNet-S** (12:30 diagnosis at the dongle: "unit 3 wallbox
  serial: no answer"; the document has no wallbox section and loses `wallbox` from its name). Before the change it
  answered there with every reading equal to the TLS path. So the WiNet-S bridges to the wallbox over the LAN only
  while 33539 names a charger port: **answering at unit 3 through the dongle is the sign of a managed wallbox.**
- **The wallbox itself did not change.** Its TLS document at 12:37 equals the 12:10 one word for word, except its clock
  (21228/21229) and the live counters 21266 and 21364: setting 21203 = 0.0 A, enable 21211 = 1, start/stop 21212 = 1,
  status 21317 = 1 (idle), **start mode 21314 = 3** still, 21315 = 0, 21316 = 0, Plug&Play 21298 = 1, offline current
  21299 = 32.0 A, power limit 21313 = 22.0 kW, available current 21322 = 16.4 A.
- 21203 read 0.0 A at 12:29 and 12:37, more than 75 s after the change: no fallback current appears by itself with no
  car connected.
- The TLS diagnosis again reported 2 dropped connections, re-opened.
- Open: what iSolarCloud's EV charger page shows now, and whether the inverter reports a fault.

## 12:41 CET, step 4.3: iSolarCloud after the change (the app, the plant's device list)

- The plant lists 5 devices. **"EV Charger1" is still listed, status Offline**; charging power and energy charged
  so far show "--". Its *Zugehöriges Gerät* (associated device) is the **communication module, the WiNet-S**, not
  the inverter. The WiNet-S itself is "Normal".
- So the charger *is* a device in the plant's list, attached to the dongle, and the setting on the inverter (33539)
  is what turns the dongle's link to it on and off. It was not removed, and it doesn't need re-adding to couple again.
- The screenshot carries the plant name and real serials; it stays out of the repository.

## ~12:45 CET, step 5: a plug-in with nothing in charge

- gerd plugged the car in (33539 = 85, no master; Home Assistant entries still disabled; nothing written by us).
- **It charged by itself**, no RFID asked for as far as we know: 12:46:03 status charging, **setting 21203 = 32.0 A**
  (the offline current 21299; it was 0.0 A before the plug-in), phase currents 15.1/15.5/16.1 A, **10.6 kW on three
  phases**, steady for 2 minutes (`step5_watch.log`). The car draws about 16 A of the 32 A offered: its own limit.
- **The house battery feeds the car**: 12:47:26 PV 1579 W, grid import 5949 W, load 11109 W, battery **+3800 W
  discharging** (the max. discharging power set in iSolarCloud, 3.80 kW), SoC 6.1 %; 12:48:17 import 6162 W, load
  11309 W, battery 3800 W, SoC 5.3 %. The inverter now treats the car as house load.

## 12:50-13:11 CET, step 6.2: the standalone capability test from the terminal, run 1 -- exit 5

`sungrow_wallbox_capability_test.py <wallbox> --standalone --leave --yes --max-amps 16 --follow --start-stop`, the car
charging at about 10.6 kW on three phases, setting 21203 = 320 (32.0 A, the offline current after the plug-in).
Dry run first (12:49, exit 0). Files: `ct_dryrun.json`, `ct_run1.log`, `ct_run1.json`, `ct_run1_snapshot.json`.

- **Output current**: wrote 60 (6 A); the same session read back 320, a fresh one 320. *The word read back is not
  the word written.* Scale before writing: the car's 16.1 A rules out 0.01 A per count.
- **Follow**: 6 -> 16 -> 6 A in 2 A steps; *could not tell*, the draw did not follow at any step (the car stayed at
  about 15-16 A throughout).
- **Start/stop**: skipped. 21212 reads 1 while the car charges, so the test can't tell its polarity and wrote nothing.
- **Restore: 21203 NOT put back**: wanted 320, read 160 after 5 attempts. **Exit 5.**
- 13:06-13:10 `--restore ct_run1_snapshot.json`, alone: again `holding 21203: NOT put back (320)`, exit 5.
- 13:10:46 the car still charges: setting 16.0 A, 14.9/15.3/15.8 A, 10.4 kW.
- 13:11:40 `settings_diff.py after_run1 after` (tool's protocol addresses, register = +1): register **21203 = 160**;
  offline current 21299 not changed (still 32 A); available current 21322 16.4 -> 16.0 A; power request 21315 0 -> 1;
  power control allowed 21316 1 -> 3 (input words, the car charging); 33539 still 85; gerd's inverter block unchanged.
- Reading: with no master, the wallbox didn't take 6 A, and now holds 16 A against a write of 32 A. 16 A is the run's
  cap and its highest offer; when it took effect is not known. The car draws the same either way (its own limit is about
  16 A), so the charge today is unaffected. Whether 21203 survives a new plug-in (where 32 A appeared by itself at
  12:46) is open.

## 13:33-13:34 CET, step 9: the maintainer leaves; the house stays standalone, Home Assistant tests with leave

- **The maintainer's decision**, on leaving gerd's at about 13:15: the wallbox stays uncoupled (33539 = 85, Off), and
  gerd's Home Assistant runs the standalone tests by itself with leave, **knowing run 1 ended in exit 5** (an explicit
  exception to the rule that nothing writes until the restore holds).
- 13:33 both `sungrow_modbus` entries enabled again; both loaded.
- The wallbox entry's options, set through the options flow: *capability test* on, **No inverter manages this wallbox
  on**, *Which inverter manages it* cleared, **cap 16 A** (the form suggested 32 A). Read back from a new flow: as set.
- The inverter entry reloaded by itself. Its four EV charger controls (charge, charge mode, grid purchase, user-defined
  current) show **unavailable**, not removed.
- **21203 reads 32.0 A again** in Home Assistant at 13:34 (`charging_current_setpoint`), where the terminal read 16.0 A at
  13:10 and 13:11 after two restores reported failure. So the restore's write of 320 seems to have taken effect late,
  or the wallbox moved it back by itself. Which of the two isn't known.
- *Diagnosis: test summary* before the run: "6/15 established · 2 runs · waiting for: wallbox above rating, available
  current, below minimum, current follow, enable, fallback, output current, phase, phase while charging";
  `management`: unknown (1 of 12 polls of a charge, 0 with the setting moved). Mode *extended_auto_repeat*, *skip
  completed tests* on. *Above rating* can't run under a 16 A cap (it needs a cap at least the 32 A rating).
- 13:34 *Diagnosis: start* pressed. The car still charging.
- Watched from the session through gerd's Home Assistant: 13:35-13:40 the run offered 8 and 10 A (the current step), then
  6, 8, 10, 12, 14 A up (follow). **The setpoint read 32.0 A throughout**, the car charging; the summary unchanged
  (6/15 established). The last state seen was 13:40:50, offer 14 A up. No events between 13:41 and 14:34 (the session's
  machine probably asleep or moving), and at 14:34 gerd's Home Assistant was unreachable (the maintainer's laptop off
  his LAN). The watch was stopped there. The run's result is still to be read from gerd's Home Assistant.

## 14:36 CET, read back over the VPN: Home Assistant's four standalone runs

The maintainer at home; gerd's WireGuard tunnel brought up from the container (`vpn.sh up gerd`), gerd's Home Assistant
confirmed by its SSH host key before the token was sent. Files: `ha_states_evening.json`, `ha_history_run.json`,
`ha_wallbox_capability_ledger.json`, `ha_wallbox_capability_snapshot.json` (copies of the entry's `.storage` files).
Times CET. (Home Assistant holds its polling during a run, so a state's change time can be late by up to a run.)

- **Four runs**, auto repeat every 15 minutes while a car charged: started 13:35, 13:50, 14:05, 14:20; ended 13:47,
  14:02, 14:17, 14:28. Options in every run: leave, standalone, cap 16 A explicit, every check allowed.
  `fresh_session` false: the readback is not independent, so only what the car does counts.
- **Runs 1-3 alike**, the car charging at about 16 A (10.6 kW) throughout:
  - output current 6, 8, 10 A: *could not tell* ("the car draws 16.2/15.9 A: it may limit itself");
  - follow 6 -> 16 -> 6 A: *could not tell*, the draw stayed 15.7-15.9 A at every step, available current 16.0 A;
  - available current: *could not tell* (neither the setting, the setting + 1 A nor the draw);
  - start/stop: skipped (21212 reads 1 while the car charges, polarity unknown); phase: skipped (status charging);
    phase while charging: skipped (21212 doesn't read as running); fallback: skipped (the output current could not be
    put back first); enable, below minimum: skipped by design; above rating: skipped (cap 16 A under the 32 A rating);
  - **exit 5 each time: 21203 read 160 (16 A), wanted 320.** Home Assistant's setpoint showed 16.0 A from 14:03.
- **Run 4 (14:20-14:28)**: output current as before. Follow 6-12 A up, the draw 15.8 A; **at the 14 A offer the draw
  was 0.0 A, stopped** (available current 16.4 A). The run concluded *"the car stopped: the setting is read a decade too
  low"*. **That verdict doesn't hold**: the car was disconnected by 14:28 (car connected off at 14:28:18, session
  17.88 kWh, status idle), so the stop was more likely the car finishing or being unplugged than a scale.
  - **Phase, idle, run**: 21204 written 0 -> 1 (one phase); the actual mode (21270) stayed 0: *could not tell*
    ("a single-phase unit, or it needs longer"). 21204 put back to 0, read back, restored.
  - exit 5: 21203 read 0, wanted 320. With no car the wallbox holds 21203 at 0 (as found at 12:10, idle), so this
    "not restored" is the wallbox's idle state.
- After the runs: setpoint 0.0 A, idle, no car; offline current 32.0 A; three phases. Home Assistant's snapshot file
  (taken 14:26 by run 4, protocol addresses 21202 = 320 and 21203 = 0) is still on disk, so the next run puts
  21203 = 320 back first. Auto repeat waits for a car charging. The four runs are in the ledger with 2 failed and 3
  inconclusive, the false "decade too low" among the failures.
- **House battery 0.5 %** at 14:36 (it discharged into the car while it charged).

## 14:39 CET, the tests stopped (the maintainer's decision)

- The wallbox entry's *Diagnosis: mode* set to **read only**; *Diagnosis: tests, clear history* pressed (the ledger
  copied first to `ha_wallbox_capability_ledger.json`): summary "5/15 established · 0 runs".
- Setting the mode didn't end auto repeat (the step still read "auto repeat: waiting"); **Diagnosis: stop** did:
  step "finished", no auto repeat. Nothing writes to the wallbox from Home Assistant now. Its snapshot file from run 4
  stays on disk until a run with leave puts it back.

## 14:41-14:44 CET, step 9: coupled again

- The maintainer, from home, in iSolarCloud with the installer's account: *Charger access port* back to **RS485-1**.
  The app's EV Charger page came back **online**, showing the charger unplugged (no car since 14:28).
- 14:42, read through the modbus-proxy on gerd's Home Assistant host (so as not to compete with the inverter entry):
  inverter holding 33539-33550 = `[161, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`: **33539
  back to 161**, and the block as found at 12:06. **The wallbox answers at unit 3 through the WiNet-S again**:
  21203-21204 = [0, 0], status 21317 = 1 (idle). It came back within minutes, with no re-adding.
- The wallbox entry's options: *No inverter manages this wallbox* off, the SH8.0RT named as its managing inverter
  again, capability test on, the cap cleared (the form had suggested 32 A before the day). Both entries reloaded and
  loaded. The inverter's four EV charger controls are back, as found: charge off, mode fast, user-defined current
  16.0 A, grid purchase on. The wallbox entry's summary: "6/9 established · 0 runs · waiting for: wallbox floor,
  start/stop, user current managed". Mode stays *read only*; auto repeat off.
- **How the house is left**: coupled as before the day; Home Assistant reads only from the wallbox. Home Assistant's
  standalone snapshot file from run 4 (21203 = 320, 21204 = 0) is still in `.storage`; a run with leave would put it
  back first, which on a managed wallbox the inverter overwrites.

## The setting's path in iSolarCloud (web, installer's account), as the maintainer gives it

Plant -> click the plant -> **Settings** -> **Device Parameters** -> the column *Action* (right side): the settings
icon -> scroll to the bottom -> **Energy management parameters** -> **Charger access port**: RS485-1, RS485-2 or Off.

## 14:46 CET, Charger access port = RS485-2

- The maintainer set *Charger access port* to **RS485-2** at about 14:45. 14:46:22 through the proxy: **33539 = 162**
  (0xA2); the rest of 33540-33550 as before. So 161 = RS485-1, 162 = RS485-2, 85 = Off.
- Unit 3 through the WiNet-S: **timeout** (10 s) on holding 21203 at 14:46. A timeout is not a refusal; read again below.
- 14:48:17, after 90 s of quiet: 33539 = 162 still; **unit 3 through the WiNet-S timed out again**. So with RS485-2
  the dongle doesn't reach the wallbox, as with Off; only RS485-1 brought unit 3 back (within minutes, 14:42).
- ~14:50 iSolarCloud: **EV Charger1 offline** with RS485-2, as with Off. Confirms the unit-3 timeouts: RS485-2 uncouples.
- 14:50:02, *Charger access port* back to **RS485-1**: 33539 = 161, the block as found; **unit 3 answers again at once**
  (21203-21204 = [0, 0], status 1, idle). The house is left coupled, as before the day.
