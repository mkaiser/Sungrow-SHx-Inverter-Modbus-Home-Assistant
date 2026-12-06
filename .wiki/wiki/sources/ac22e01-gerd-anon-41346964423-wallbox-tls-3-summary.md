---
type: source
title: ac22e01-gerd-anon-41346964423-wallbox-tls-3.json
source_path: ../device-diagnosis/results/wallbox/ac22e01-gerd-anon-41346964423-wallbox-tls-3.json
ingested: '2026-12-06'
created: '2026-12-06'
tags:
  - diagnosis
  - wallbox
  - ac22e-01
  - gerd
  - tls
---

# AC22E-01 wallbox, gerd, at its own address over TLS, idle, first on schema 32

Wallbox document, read 2026-12-06 at 08:20 UTC by the maintainer over a VPN (the container's
own WireGuard tunnel), no car plugged in, on this tree's library before a release carried
schema 32. Source: `device-diagnosis/results/wallbox/ac22e01-gerd-anon-41346964423-wallbox-tls-3.json`.

| | |
| --- | --- |
| Installation | [gerd](../entities/installation-gerd.md) |
| Device | [wallbox](../entities/device-wallbox.md) |
| Stand-in serial | `anon-41346964423`, as in the two readings before |
| Path | Modbus TCP inside TLS, port 516, unit 248; 279 raw addresses answered, 2 dropped connections re-opened |
| Masked-block stand-ins | input 21211-21214 `anon-94432615`, holding 21250-21259 `anon-60057114` |

**The first document with `wallbox.masked_stand_ins`** ([serial anonymization](../concepts/serial-anonymization.md)):
both blocks answered, neither all 0, and their words are `null` in the dump. A second
wallbox read the same way says whether either block identifies the unit
(T-040 (Wallbox unit identity)).

| Reading | Register | Value |
| --- | --- | --- |
| `charging_status` | 21317 | 1, idle |
| `control_pilot_voltage` | 21312 | 11.9 V, no vehicle |
| `charging_power`, phase currents and voltages | 21302-21308 | 0 |
| `lifetime_energy` | 21300 | 1121957 Wh |
| `session_energy` | 21310 | 0 Wh |
| `charging_started`, `charging_ended` | 21318, 21320 | 0, 0 |
| `start_mode` | 21314 | 0, stopped |
| `output_current_setting` | 21203 | 0.0 A |
| `available_current` | 21322 | 16.1 A |

Idle with no car, the setting at 21203 reads 0.0 A, as it did idle on 2026-11-29
(`.wiki/raw/gerd-wallbox-uncoupling-2026-11-29.md`). Both session times read 0, where the
[reading while charging](ac22e01-gerd-anon-41346964423-wallbox-tls-2-summary.md) had them set;
when they are cleared is not established.

The closing line said "The inverter dropped the connection 2 time(s)" of this wallbox-only run:
`device-diagnosis/scripts/python/probe.py` (`link_drops_sentence`) names the inverter whatever
the run read.
