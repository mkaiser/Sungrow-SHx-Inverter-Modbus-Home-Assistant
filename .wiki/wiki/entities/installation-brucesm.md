---
type: entity
title: Installation brucesm
tags: [installation, brucesm]
created: '2026-12-28'
---

# Installation brucesm

An [SH15T](device-sh-t.md) on [PEARL-H 01011.01.31](firmware-pearl-h-01011-01-31.md) with an
[SBH400](device-sbh-battery.md) (40.55 kWh) and two strings, read through a [WiNet-S](device-winet-s.md) over WLAN,
polled by one Home Assistant. Posted in #786 by StepsInTime as a diagnostics download.

- 37 capability-test runs in two days: the heartbeat, the global MPP scan, forced charge and discharge and the export
  limit under a discharge confirmed; the site import limit capped more than asked three times; one PV cut in weak
  light did nothing ([the diagnosis](../sources/sh15t-3p-brucesm-anon-30767206110-battery-sbh400-winet-wlan-summary.md)).

## Diagnoses

- [SH15T on PEARL-H 01011.01.31, brucesm, an SBH400 through a WiNet-S](../sources/sh15t-3p-brucesm-anon-30767206110-battery-sbh400-winet-wlan-summary.md)
