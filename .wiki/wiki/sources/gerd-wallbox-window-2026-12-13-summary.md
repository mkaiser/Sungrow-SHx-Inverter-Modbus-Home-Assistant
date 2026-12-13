---
type: source
title: gerd-wallbox-window-2026-12-13.md
source_path: raw/gerd-wallbox-window-2026-12-13.md
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - wallbox
  - gerd
  - ems
---

# gerd's inverter, 2026-12-13: the user-defined window written by the integration's own code

Over VPN, through the modbus-proxy on [gerd](../entities/installation-gerd.md)'s Home Assistant host, no
car, the wallbox coupled and idle. For T-003 (Finish wallbox control): the window (33546-33549) written
the way the *Wallbox window* entities write it. Source: `raw/gerd-wallbox-window-2026-12-13.md`.

| Fact | Evidence |
| --- | --- |
| **The integration's window write works on `SAPPHIRE-H_B001.V000.P022`**: `ev_charger.window_words` for 21:00..22:00 today, one four-word FC 16 write at 33546 in mode 163, read back word for word | 17:36:17-19 |
| **In mode 163 the inverter moves a window whose end has passed on by itself, within seconds**: 11-25 became 11-27 on entering 163, and 11-27, written, read 11-29 two seconds later. In mode 160 the window stays as written | 17:36-17:38 |
| The four words are one window, whatever the mode is: no window per mode | 17:37:47 |
| Entering 163 with charging off and no car left charging off | 17:36:17 |
| Put back word for word (the found window written in 163 and 160 set at once), held for a minute, the wallbox idle | 17:39-17:40 |

## What it means

- `EV_CHARGER_WINDOW_CONTROL` is confirmed on P022.
- A window written for a day already ended would be moved at once; `window_words` writes tomorrow's once
  today's end has passed, so what it writes stays as written.
- A restore of an old window into 163 is undone by the inverter unless the mode leaves 163 at once.
