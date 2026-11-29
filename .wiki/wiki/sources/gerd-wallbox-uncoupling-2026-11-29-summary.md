---
type: source
title: gerd-wallbox-uncoupling-2026-11-29.md
source_path: raw/gerd-wallbox-uncoupling-2026-11-29.md
ingested: '2026-11-29'
created: '2026-11-29'
tags:
  - wallbox
  - gerd
  - ems
  - standalone
  - home-assistant
---

# gerd's wallbox, 2026-11-29: uncoupled from the inverter, tested standalone, coupled again

The maintainer on site at [gerd](../entities/installation-gerd.md)'s, then over the VPN. The SH8.0RT-V112 on P022,
WiNet-S P043, the AC22E-01 on 901.25. Overcast, the house battery at 5 % falling to 0.5 %, a car charging at about
16 A on three phases from 12:46 to about 14:25. Home Assistant's entries were disabled for the terminal's runs. The
house was left coupled, as found. Source: `raw/gerd-wallbox-uncoupling-2026-11-29.md`.

| Fact | Evidence |
| --- | --- |
| **The wallbox has no RS485 link to the inverter**: only a LAN cable. The inverter's management reaches it through the WiNet-S | seen on site, 11:55 |
| **The coupling is one inverter setting**, *Charger access port* in iSolarCloud's installer settings (Device Parameters, *Energy management parameters*): RS485-1, RS485-2 or Off. It is **[register 33539](../entities/register-33539.md)**: 161 RS485-1, 162 RS485-2, 85 Off. Nothing else in 33501-33600 or the whole wallbox moved with it | `settings_diff` before and after, 12:07 and 12:29; 14:46 and 14:50 through the proxy |
| **The wallbox answers at unit 3 through the WiNet-S only on RS485-1.** On Off and on RS485-2 it doesn't (no answer; two timeouts 90 s apart), and the app shows *EV Charger1* offline. Back on RS485-1 it answers within a minute and the app shows it online | 12:30, 14:46-14:50 |
| The charger stays in the plant's device list, attached to the WiNet-S, not the inverter; nothing is removed or re-added either way | the app, 12:41 |
| The inverter's charger block (33540-33550: charging, mode *fast*, 16 A, grid purchase) and the wallbox's own registers keep their values across the change | before/after diffs |
| **With no master, a plug-in charges at the offline current**: 21203 went from 0 to 320 (32.0 A, 21299) by itself, Plug&Play on; the car drew its own 16 A, 10.6 kW | 12:46 |
| **The house battery feeds the car**: 3.8 kW discharge (its set maximum) at 5-6 %, the grid the rest; the inverter treats the car as house load | 12:47-12:48 |
| **Standalone, the wallbox didn't follow any offered current** over TLS: one terminal run and four Home Assistant runs offered 6-16 A; the car drew 15.7-16.2 A throughout. Writes of 60 read back 320 | `ct_run1`, the Home Assistant ledger, 12:50-14:28 |
| **Every standalone run ended in exit 5**: after the run 21203 read 160 (16 A, the run's cap and highest offer), not the 320 found. 13:33 it read 320 again with nothing written since 13:10 | five runs |
| Start/stop was skipped in every run: 21212 reads 1 while a car charges | five runs |
| **The phase switch didn't take, idle**: 21204 written 1, the actual mode (21270) stayed 0; restored. Never tried while charging (the order stop, switch, start couldn't be kept) | Home Assistant run 4, 14:26 |
| Input 21314 read **3 idle**, coupled and uncoupled alike | 12:10, 12:37 |
| Run 4 concluded "the setting is read a decade too low" when the car stopped at the 14 A offer; the car was disconnected by 14:28, so that verdict is set aside. The ledger was cleared | 14:25-14:39 |

## What it means

- **33539 tells a coupled wallbox**, on the inverter alone: 85 at three houses with no wallbox (bigz2012, peter-sm,
  firetribe diagnoses), 161 at gerd's. So `has_wallbox` and the management inference can read it, and the
  behaviour-based inference is only needed where 33539 isn't read.
- Uncoupling a LAN-only wallbox needs the installer's account and nothing else; coupling again is the same switch.
- Standalone, this wallbox is not driven by writes to 21203 at the rates tried, so the capability test learned nothing
  about its scale or phases; see [what a wallbox does without its inverter](../queries/what-does-a-wallbox-do-without-its-inverter.md).
