---
type: source
title: gerd-wallbox-masked-blocks-2026-12-29.md
source_path: raw/gerd-wallbox-masked-blocks-2026-12-29.md
ingested: '2026-12-29'
created: '2026-12-29'
tags: [wallbox, ac22e-01, gerd, privacy, tls]
---

# gerd's wallbox: the two masked blocks, 2026-12-29

Read raw over TLS at [gerd](../entities/installation-gerd.md)'s [AC22E-01](../entities/device-wallbox.md), and compared
with two other wallboxes by stand-in.

| Finding | Evidence |
| --- | --- |
| Input 21211-21214 is the text `AP001021`, the same on three AC22E-01 on one firmware | gerd's words; one stand-in in three documents |
| Holding 21250-21259, twenty digits, differs on each of the three and is unrelated to the serial | three stand-ins; no shared run longer than two digits |
| The digits may be the *Charger Code*, sent as the OCPP `idTag` for Plug & Play | the user manual names such a code; not on the wallbox's two labels, QR code and barcode decoded; not compared with the app |
| Holding 21282-21285, `20240115`, is not the unit's date of manufacture | the type plate's is later |

So the first is published ([serial anonymization](../concepts/serial-anonymization.md)) and the second stays masked: a
tag of that kind can start a charge.
