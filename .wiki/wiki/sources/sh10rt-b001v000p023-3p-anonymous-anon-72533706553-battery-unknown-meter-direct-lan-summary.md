---
type: source
title: sh10rt-b001v000p023-3p-anonymous-anon-72533706553-battery-unknown-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-b001v000p023-3p-anonymous-anon-72533706553-battery-unknown-meter-direct-lan.json
ingested: '2026-12-06'
created: '2026-12-06'
tags:
  - diagnosis
  - sh10rt
  - sapphire-h-b001-v000-p023
  - anonymous
  - direct_lan
  - capability-test
  - export-scale
  - plausibility
---

# SH10RT, B001.V000.P023, anonymous, the inverter's own LAN port, with capability test

Read 2026-12-06 at 11:13 UTC from Home Assistant diagnostics (schema 31), with a register dump,
block read test, `export_scale` probe, schema-3 capability test, and plausibility block, issue
#786. Published as `anonymous` with the address hidden. Source:
`device-diagnosis/results/inverter/sh10rt-b001v000p023-3p-anonymous-anon-72533706553-battery-unknown-meter-direct-lan.json`.

| | |
| --- | --- |
| Model | [SH10RT](../entities/device-sh-rt.md), type code `0x0E03`, three phase 3P4L |
| Stand-in serial | `anon-72533706553` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), version 1 `SAPPHIRE-H_01011.95.14`, version 2 `SAPPHIRE-H_03011.95.14`, version 3 `SUBCTL-S_04011.01.01`, ARM `ARM_SAPPHIRE-H_V11_V01_B`, DSP `MDSP_SAPPHIRE-H_V11_V01_B` |
| Communication module | `WINET-SV200.001.00.P038` fitted (not in the path; mDNS answered as `WiNet-WebServer`, stand-in `anon-37591575119`) |
| Battery firmware | none (`null`); non-Sungrow / unknown pack reporting `4420` (44.2 kWh) on register 5639 (`0xFFFF` on 5638) |
| Transport (owner) | the inverter's own LAN port (`direct_lan`), no Modbus proxy, no other pollers, no other inverter |
| Transport (measured) | direct to the inverter's LAN port; register 6100 answered; all 39 blocks answered across all 3 rounds with 0 reconnects, 0 intermittent, 0 never-answered |

## What did not answer

- Capability probes returning `0xFFFF` (unavailable): MPPT3 voltage, MPPT4 voltage, PV power
  limitation (`13018`).
- Raw register dump `no_answer`: `input 2611-2659` (the [padded frames](../concepts/padded-frames.md)
  firmware strings answered in the block read test).

## Export scale probe

`export_scale` (schema 1): register [13074](../entities/register-13074.md) held `10000` (10000 W,
with feed-in limitation 13087 on at `0xAA` and 13088 at `1000` / 100.0 %). Writing `10000` back was
refused three times (`exception 0x04, 0x04, 0x04`), confirming **times ten** (`write_units_per_count:
10`), `mode_lifted: false`, `left_changed: false`.

In `user_inputs.comment`, the owner reports that immediately before upgrading this inverter to
`01011.95.14` / `P023`, it ran `SAPPHIRE-H_01011.95.07` and accepted 1:1 writes on 13074 (a report
rather than a diagnosis dump from `.95.07`).

The owner's comment on #802 (2026-12-06) adds detail, still a report with no document: on 95.07
**13250 answered exception 0x02**, and a patched integration's export-scale probe accepted the held
word and stored `1` with the firmware `["SAPPHIRE-H_01011.95.07", null]`. After the upgrade the
integration discarded that factor on the changed firmware, measured again (the held word refused
0x04 three times) and stored `10`, and later writes landed at times ten. 95.07 is not in
`ABSENT_ON_FIRMWARE`: that takes a diagnosis, and this inverter no longer runs it.

## Capability test (schema 3, outcome 0)

Single run (`2026-12-06T13:17:06` inverter clock; PV `0 W`, SoC `91.6 %`, battery ceiling
`10000 W`, site import limit [32998](../entities/register-32998.md) set to `1000` / 10.00 kW,
forced startup `13017` at factory `0`, PV cut `31211` at `0x55`). Outcome `0`: every planned check
ran, every readback matched, 0 contradictions, nothing left to restore.

- **Readback (leg B, 9/9 matched):** `battery_min_soc` (3.0 % → 30), `battery_max_soc` (99 % →
  990), `battery_reserved_soc_for_backup` (7.0 % → 7), `battery_max_charge_power` (900 W → 90),
  `battery_max_discharge_power` (800 W → 80), `export_power_limit` (600.0 W → 600),
  `battery_forced_charge_discharge_power` (700 W → 700), `battery_charging_start_power` (40 W → 4),
  `battery_discharging_start_power` (30 W → 3).
- **Watched effects (leg C):**
  - `forced discharge`: 2445.0 → 1246.0 → 2426.0 W for 1250 W commanded (ratio `0.9968`).
  - `export power limit`: manufactured discharge 4990 W; export 2502.5 → 1243.5 → 2209.5 W for
    1250 W commanded (ratio `0.9948`); register 13088 (`feed_in_ratio`) moved from `100.0 %` to
    `12.5 %` (1250 / 10000 W).
  - `discharge windows away from now`: battery discharge 2683.5 → 0.0 → 2659.5 W.
- **Write paths:** `backup_mode` (`13075` took `170`), `load_control` (`13011` took `85`, `13002`
  took `3`), `weekend_discharge_enable` (`33179` took `170`), `forced-charging window 2 encoding`
  (6 registers read back as written, schedule off; `forced_charging_days` word `1` taken by
  function `0x06`), `EMS mode options` (`0` held, `2`, `3` and `4` taken).
- **Upper bounds:**
  - `13059` (`battery_min_soc`, protocol `13058`) refused `51 %` (`0x04`).
  - `13058` (`battery_max_soc`, protocol `13057`) refused `101 %` (`0x04`).
  - **[13052](../entities/register-13052.md) (`battery_forced_charge_discharge_power`, protocol
    `13051`) refused `10100 W` with `0x04`** above the 10000 W maximum — direct hardware
    confirmation on an SH10RT on P023 that 13052 enforces the inverter's 10000 W rated power.
  - [33047 and 33048](../entities/register-33047-and-33048.md) took and stored `10100 W` (bound not
    enforced even above 10000 W); `33149` and `33150` took and stored `1010 W` (above 1000 W).
- **Not established in this run:** forced charge, charge ceiling, forced-charging window, charging
  and discharging start thresholds, site import limit (battery at 91.6 % / discharging), PV cut
  (PV 0 W), restart (opted out).

## Plausibility

295 observations (`2026-12-06T08:12` to `13:13` +02:00): 12 checks matched (`power balance` 0.831,
`battery voltage times current` 0.994, `phase voltage times current` 1.000, `meter phases add up`
1.000, `meter against export power` 1.000, `daily_imported_energy` 0.981, `daily_battery_charge`
0.972, `total_imported_energy` 1.000, `total_battery_charge` 1.000, `history year contains its
month`, `lifetime battery counters contain each other`, `battery level follows its power`); 1
inconclusive (`tracker voltage times current`, 0.896); remaining checks awaiting PV, midnight, or
24 hours.

## What it adds

- **First diagnosis and capability test of an original `SH10RT` (`0x0E03`) on
  `SAPPHIRE-H_B001.V000.P023`**, completing the `SH10RT, direct_lan` `P020` vs `P023` firmware
  pair.
- Confirms on hardware that [register 13052](../entities/register-13052.md) refuses `10100 W`
  (`0x04`) on a 10 kW SH10RT on P023, while [33047 and 33048](../entities/register-33047-and-33048.md)
  still accept `10100 W`.
- Confirms times-ten write scaling on [register 13074](../entities/register-13074.md), watched
  export capping, `13088` ratio tracking (`100.0 %` → `12.5 %`), and discharge window control on an
  original `SH10RT` on P023.
