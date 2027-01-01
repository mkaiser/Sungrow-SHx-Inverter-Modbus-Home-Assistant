---
type: entity
title: Installation WS
tags: [installation, ws]
created: '2026-12-23'
---

# Installation WS

An [SH25T](device-sh-t.md) on [P073](firmware-pearl-h-b000-v000-p073.md) with an [SBH250](device-sbh-battery.md),
read through a WiNet-S2, under an [iHomeManager](device-ihomemanager.md) (13050 = 3, External EMS), with an AC22E-01
wallbox on the network. Reported by s-wolfgang in #816 and #817.

- **[Register 13074](register-13074.md) took the integration's write with feed-in limitation off, and stored the word as
  handed**: 10600 W asked, word 1060 written by the divide-by-ten fallback, 1060 held (#817).
- The holding blocks were refused in some rounds and answered in others with Home Assistant's own polling held off; the
  iHomeManager is the likely other client.
- **Eco Charging did not regulate while the wallbox had an entry of its own here**, and did again once the owner disabled it;
  the owner also has a TLS tool of their own for the wallbox ([the report](../sources/wallbox-beside-an-ihomemanager-2027-01-01-summary.md), #816).

## Diagnoses

- [SH25T, B000.V000.P073, WS, an SBH250 under an iHomeManager](../sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md)
