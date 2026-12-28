---
type: source
title: sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh10rt
  - sapphire-h-b001-v000-p019
  - st
  - direct_lan
  - sbr096
---

# SH10RT, B001.V000.P019, ST, the inverter's own LAN port

Home Assistant's diagnostics download, read 2026-12-28, issue #835, reads only: no capability test. The first
diagnosis of P019. Source: `device-diagnosis/results/inverter/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan.json`.

| | |
| --- | --- |
| Installation | [ST](../entities/installation-st.md) |
| Model | [SH10RT](../entities/device-sh-rt.md), type code `0x0E03` |
| Stand-in serial | `anon-824353` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P019`](../entities/firmware-sapphire-h-b001-v000-p019.md) |
| Battery firmware | `SBRBCU-S_22011.01.11` |
| Communication module firmware | `WINET-SV200.001.00.P038` |
| Transport (owner) | the inverter's own LAN port, behind a Modbus proxy that evcc shares |
| Transport (measured) | direct to the inverter's LAN port, with a communication module fitted but not in the path; register 6100 answered |
| Battery (owner) | [SBR096](../entities/device-sbr-battery.md), 9.6 kWh |

## What did not answer

Nothing: 40 of 40 blocks in all three rounds, no reconnects. [31211](../entities/register-31211.md) reads its
unavailable value, so no PV cut; so do 13018, MPPT3, MPPT4 and the meter's second channel. The global MPP scan
([30230](../entities/register-30230.md), Off), the site import limit ([32998](../entities/register-32998.md),
20.00 kW), [13017](../entities/register-13017.md) (0), forced charging and the discharge schedule answer.

## The battery counters

- `total_battery_charge_from_pv` reads 9227.3 kWh and `total_battery_charge`, which should contain it, 7884.8: 17.0 %
  over. **No word is broken**: PV generation 68818.5 less direct consumption 10718.3, export from PV 48872.9 and
  charge from PV 9227.3 leaves 0.0, and the discharge, 7622.1, is 96.7 % of the charge. The difference is no wrap
  (6553.6 kWh) either. Why the two counters differ is unknown
  ([a million kWh is not a reading](../concepts/a-million-kwh-is-not-a-reading.md)).
- The document's own check reported it as off by something else; the check's margin was 10 % then.
- Battery voltage times current matched its power, median ratio 0.970 over 45 observations.

## The history block

The years of PV generation and of export each stand 52934.0 kWh above their lifetime counters; direct consumption's
add up exactly. See [energy history](../concepts/energy-history.md).

## The charger block without a Sungrow wallbox

The owner names an Elli wallbox and a Nibe heat pump. [33539](../entities/register-33539.md) reads 161 (RS485-1) and
the charger mode 161 (PV surplus), nothing charging. So a set port is no proof of a Sungrow wallbox.
