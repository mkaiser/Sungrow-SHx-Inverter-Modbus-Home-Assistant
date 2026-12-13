# gerd's inverter, 2026-12-13: the user-defined window written by the integration's own code

Raw note, written during the session. A WireGuard tunnel to the owner's site from the devcontainer
(split routing, the site's /24 only), through the modbus-proxy on the owner's Home Assistant host
(the inverter's cable at unit 1, the WiNet-S with the wallbox at unit 3), beside his own entries. The
owner allows any test (the site's standing leave); the maintainer started this session. No car
(the site has no car charges for now). Register numbers; the protocol address is one lower. Times are
CET. No address or serial is in this note.

Purpose: T-003 (Finish wallbox control). Write the user-defined window (33546-33549) with
`ev_charger.window_words` and one four-word write (FC 16), as `EvChargerWindowTime` does, read it
back, and put everything back, so `EV_CHARGER_WINDOW_CONTROL` can be confirmed on this firmware.

## 17:35 as found

- The host proven by its SSH key; the inverter proven by its stand-in, `anon-00267885816` (gerd's
  SH8.0RT-V112).
- Block 33538-33550: `[85, 161, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`:
  access port 161 (RS485-1, coupled), charging **off** (85), mode **160 fast**, user current 16.0 A,
  window **00:00..24:00** (a whole day), grid purchase on (170).
- The wallbox (unit 3 through the WiNet-S): status 21317 = 1, idle. No car.

## 17:36 the write, from the integration's own pieces

- Firmware read first: `SAPPHIRE-H_B001.V000.P022`; the stand-in checked again.
- `ev.mode_writes(163, charge=False)`: 33541 = 163, then 33540 = 85, at 17:36:15. At 17:36:17 the block
  read `[85, 161, 85, 163, 19, 29188, 27392, 160, 51200, 27400, 6528, 27402, 170]`: **the window words
  changed with the mode, nothing written to them**: 2026-11-27..11-28 (a whole day) where mode 160 had
  shown 2026-11-25..11-26. So 33546-33549 show the window of the mode that is set, each mode keeping
  its own. Charging stayed off (85).
- `ev.window_words(21:00, 22:00, now)` = `[1872, 27423, 5472, 27423]` (2026-12-13 21:00..22:00, local as
  UTC), written as **one FC 16 write of four words at 33546, taken** at 17:36:17. **Read back at 17:36:19
  word for word**; `window_times` gives 21:00..22:00.

## 17:36-17:37 put back

- The window written back as mode 160 had shown it (`[9472, 27398, 30336, 27399]`) while still in 163,
  then 33541 = 160 (`ev.mode_writes(160, charge=False)`: the mode alone). Read every 10 s for a minute:
  the block **as found** every time, charging off, window 00:00..24:00 (11-25..11-26).

## 17:37-17:40 what the window does with a date that has passed

- 17:37:44, to restore what 163 had shown: 33541 = 163 and 33540 = 85; at 17:37:47 the window read
  2026-11-27..11-28 **again**, though 11-25..11-26 had been written in 163 a minute before. 11-27..11-28
  (`[51200, 27400, 6528, 27402]`) written at 17:37:47; **at 17:37:49 it did not read back as written**;
  33541 = 160; from 17:37:59 the window read **2026-11-29..11-30** (`[27392, 27403, 48256, 27404]`),
  charging off, the rest as found.
- So the window is one, not one per mode (the guess above is wrong), and **in mode 163 the inverter moves a
  window whose end has passed on by itself, within seconds** (11-25 to 11-27 on entering 163, 11-27 to
  11-29 two seconds after it was written). In mode 160 it stays as written. The first put-back came out
  exact only because 160 followed the write within milliseconds.
- 17:39:21, once more, the first put-back's way: 33541 = 163, 33540 = 85, the window as found, 33541 = 160,
  in one go. Read every 10 s to 17:40:21: **the block as found**, word for word:
  `[85, 161, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`.
- 17:40: the block as found again, the wallbox idle (status 1); the tunnel down.

## What it means

- **On `SAPPHIRE-H_B001.V000.P022` the integration's own window write works**: `ev.window_words` and one
  four-word FC 16 write in mode 163, read back word for word, with a window ahead (today 21:00..22:00).
- A window whose end has passed is moved on by the inverter in 163; `window_words` writes the next day's
  once today's end has passed, so what it writes is never one the inverter moves at once.
- Entering 163 with charging off and no car left charging off (85) here.
