---
type: source
title: ac22e01-omar-anon-81163592049-wallbox-tls-2.json
source_path: ../device-diagnosis/results/wallbox/ac22e01-omar-anon-81163592049-wallbox-tls-2.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - wallbox
  - ac22e-01
  - omar
  - tls
  - plausibility
---

# AC22E-01, Omar, second reading, with a week of checks

Read 2026-12-21 at 10:37 UTC from Home Assistant (schema 33), posted to issue #786. Source:
`device-diagnosis/results/wallbox/ac22e01-omar-anon-81163592049-wallbox-tls-2.json`. The same wallbox, firmware
(`LE-01.1E1.001.901.25`) and address as [the first reading](ac22e01-omar-anon-81163592049-wallbox-tls-summary.md).

| | |
| --- | --- |
| Installation | [Omar](../entities/installation-omar.md) |
| At the time | idle, start mode 0 (stopped), control pilot 11.99 V, lifetime 104.275 kWh (76.2 on 2026-11-29) |
| Masked-block stand-ins | input 21211-21214 `anon-94432615`, holding 21250-21259 `anon-47160500` |

## Plausibility, 2026-12-13 21:28 to 2026-12-21 10:37 UTC

5954 observations. **All five checks of the wallbox alone matched**: power against voltage times current (1.001), session energy
against power (0.999, 12 trails), lifetime against session energy (1.000), counters never falling, control pilot
against status (5780 events). The inverter's load including the wallbox was not reached: the SH10T measures no load here.

Register 21313 read 262-264 for the hour and a half logged on 2026-12-15, with status 5 (suspended by the vehicle) and the
session energy standing at 13363 Wh, and 0 at status 6.

## The masked blocks

[gerd's](ac22e01-gerd-anon-41346964423-wallbox-tls-3-summary.md) AC22E-01 on the same firmware has the **same** stand-in at
input 21211-21214 and **another** at holding 21250-21259 (`anon-60057114`). So the short code is not the unit's; the twenty
digits tell these two apart.

## It could be read about half the time

The check looks once a minute and counts only while the wallbox answers
(`async_observe`, `custom_components/sungrow_modbus/diagnosis.py`). 5954 in 7.5 days is **55 %** of the minutes; the
[inverter's](sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2-summary.md) in the same Home Assistant
reached 99.8 %. That agrees with the owner's "unavailable" again and again.

The owner's screenshot in the same post (24 hours to 2026-12-21 11:36 local time) shows the charging status available and unavailable in long
stretches: gone at 09:08:59, back at 09:51:14, gone at 10:33:22, back at 10:48:45, gone at 11:30:01, with Home Assistant saying the entity is no
longer provided by the integration. So the entry was not loaded, which a setup at an address that does not answer explains and a few lost polls do not.

**It announces itself at two addresses**: two mDNS records, both port 516, differing in the last field of `info`
(`16256;516;1;` and `16256;516;2;`). The address read here is the `1` one, which the owner calls the WLAN's; that `1` and
`2` are the interfaces is inferred. Every other wallbox in the corpus announces only `1`.

## Evaluated against the code

- **The entry followed every announcement**, in the version read here: it moved to whichever address was announced last and
  reloaded, even while it worked. Reproduced with a loaded entry: three announcements in turn, three moves, three
  reloads. Changed: it moves only when its own address stops answering
  (`custom_components/sungrow_modbus/wallbox_address.py`). How much of the 45 % was this and how much the WLAN is not known:
  the document holds no log. T-234 (Wallbox address flipping).
- **Typing the address in *Reconfigure* rules out any move** (`CONF_HOST_TYPED`), also where it is the present one.
