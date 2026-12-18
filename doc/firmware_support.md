# Entities by firmware

**Generated — do not edit.** `scripts/generate/generate_firmware_support.py`
builds this from the diagnoses in
[device-diagnosis/results/](../device-diagnosis/results/), and CI checks that it
matches. [compatibility.md](compatibility.md) has the diagnoses themselves,
one row each.

The question: **do devices on the same firmware support the same
registers?** A column is one platform and firmware, every model seen on
it pooled, so a cell marked **split** is a place where models on one
firmware disagree, and names them. A row is an entity the integration
can create: first on the inverter, then on an SBR or SBH battery pack.
The wallbox and SG string inverters are not in this page.

## Reading the tables

| Mark | Means |
| --- | --- |
| ✓ | Answered with a value. |
| ✓ W | Answered, and a write was confirmed on this firmware: read back over a cable by the [capability test](../.wiki/wiki/concepts/capability-test.md), or its effect watched (`CONFIRMED_ON_FIRMWARE`). A writable entity without the W has not had its write confirmed here. |
| ✗ | Answered "unavailable" or refused. In a diagnosis before schema 31 also a read that got no answer, which it cannot tell from a refusal: such a ✗ never counts as a firmware difference. |
| ? | Did not answer: the read timed out or the link failed (recorded from schema 31). No evidence either way. |
| 0? | Answered only zeros where the integration reads zero as absent (MPPT3 at night, a dongle's stand-in for "unavailable"): cannot tell. |
| – | Not fitted: needs a part (battery, meter, dual-channel meter, communication module, Sungrow pack, a pack module) none of these houses has. |
| *(empty)* | Untested: no diagnosis reached these registers, or none can read them (the masked serial; the padded firmware strings at 2613 and 2629). |

The **Diagnosis** column says how far a diagnosis can test the entity on any inverter, before a column says what one did:

| Diagnosis | Means |
| --- | --- |
| read | The raw register dump reaches its registers, so the columns can answer for it. |
| written | The capability test writes it and checks the raw word it reads back against the specification's scale. |
| watched | A behavioural check of the capability test writes it and watches what the inverter does. |
| *(empty)* | No part of the diagnosis reaches it: a column can only be empty there. |

A **dongle** column was read through a WiNet-S or Logger, which refuses
some blocks and answers 0 where the inverter answers "unavailable";
compare a dongle column with a dongle column.

## Inverters

Each diagnosis's raw register dump is replayed through the integration's
own decoding and capability probe, so a cell is what the inverter
answered for the registers that entity reads.

### What the diagnoses say so far

**6 cell(s) split**: models on one firmware disagree.

- Communication module firmware version, in PEARL-H B000.V000.P067 dongle
- Export power, in PEARL-H B000.V000.P067 dongle
- Grid power (export positive), in PEARL-H B000.V000.P067 dongle
- Import power, in PEARL-H B000.V000.P067 dongle
- Inverter self consumption (estimated), in PEARL-H B000.V000.P067 dongle
- Inverter self consumption energy (estimated), in PEARL-H B000.V000.P067 dongle

What moves between firmware versions of one platform, over one kind of link:

- **PEARL-H, dongle** (B000.V000.P067, B000.V000.P071, B001.V001.P038, B001.V001.P041): 6 differ.
  - Communication module firmware version: B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
  - Export power: B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
  - Grid power (export positive): B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
  - Import power: B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
  - Inverter self consumption (estimated): B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
  - Inverter self consumption energy (estimated): B000.V000.P067 **split**: ✓ SH15T; ✗ SH15T, SH25T, B000.V000.P071 ✓, B001.V001.P038 ✓, B001.V001.P041 ✓
- **SAPPHIRE-H, direct** (01011.95.03, B001.V000.P020, B001.V000.P022, B001.V000.P023): 4 differ.
  - Backup frequency: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Cut PV generation *(switch)*: B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut *(binary_sensor)*: B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut code: B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
- **SAPPHIRE-H, dongle** (01011.95.03, B001.V000.P020, B001.V000.P022, B001.V000.P023): 8 differ.
  - Feed-in limit ratio: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Low-SoC standby *(switch)*: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Communication module firmware version: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Firmware version: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Cut PV generation *(switch)*: 01011.95.03 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut *(binary_sensor)*: 01011.95.03 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut code: 01011.95.03 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery firmware version: 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
- **SUNSTONE-H, dongle** (B000.V001.P068, B000.V002.P059, B000.V002.P065, B000.V002.P067, B000.V002.P073): nothing differs.

### Columns

| Column | Platform | Firmware | Link | Models | Diagnoses |
| --- | --- | --- | --- | --- | --- |
| 1 | PEARL-H | B000.V000.P067 | dongle | SH15T, SH25T | 8 |
| 2 | PEARL-H | B000.V000.P071 | dongle | SH15T, SH20T | 7 |
| 3 | PEARL-H | B001.V001.P038 | dongle | SH10T | 1 |
| 4 | PEARL-H | B001.V001.P041 | dongle | SH10T | 2 |
| 5 | SAPPHIRE-H | 01011.95.03 | direct | SH10RT-V112 | 2 |
| 6 | SAPPHIRE-H | 01011.95.03 | dongle | SH10RT-V112 | 2 |
| 7 | SAPPHIRE-H | B001.V000.P020 | direct | SH10RT, SH10RT-V112 | 5 |
| 8 | SAPPHIRE-H | B001.V000.P020 | dongle | SH10RT-20 | 2 |
| 9 | SAPPHIRE-H | B001.V000.P022 | direct | SH6.0RT-20, SH8.0RT-V112 | 5 |
| 10 | SAPPHIRE-H | B001.V000.P022 | dongle | SH8.0RT-V112 | 4 |
| 11 | SAPPHIRE-H | B001.V000.P023 | direct | SH10RT, SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112 | 34 |
| 12 | SAPPHIRE-H | B001.V000.P023 | dongle | SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112 | 8 |
| 13 | SUNSTONE-H | B000.V001.P068 | dongle | SH6.0RS | 1 |
| 14 | SUNSTONE-H | B000.V002.P059 | dongle | SH10RS | 1 |
| 15 | SUNSTONE-H | B000.V002.P065 | dongle | SH10RS | 1 |
| 16 | SUNSTONE-H | B000.V002.P067 | dongle | SH10RS | 2 |
| 17 | SUNSTONE-H | B000.V002.P073 | dongle | SH10RS | 1 |

Left out, with no register dump, no firmware or no way to tell the link:

- `sh10rs-b000v002p057-1p-bleughb-anon-92100523190-battery-sungrow-winet-wlan`
- `sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan-2`
- `sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan`
- `sh10rt-20-3p-sw14-anon-25617150722-battery-none-direct-lan`
- `sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-2`
- `sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-3`
- `sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-4`
- `sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan`
- `sh10rt-20-3p-swo14-anon-25617150722-battery-none-direct-lan-2`
- `sh10rt-20-3p-swo14-anon-25617150722-battery-none-direct-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-20101498141-battery-sbr128-meter-direct-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-20101498141-battery-sbr128-winet-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-20101498141-battery-sbr128-winet-wlan`
- `sh10rt-b001v000p020-3p-anonymous-anon-37323352958-battery-unknown-meter`
- `sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-3`
- `sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-4`
- `sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-5`
- `sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-6`
- `sh10rt-v112-b001v000p023-3p-anonymous-anon-14076202309-battery-unknown-winet`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-7`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-8`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-thirdparty-meter-direct-lan`
- `sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2`
- `sh15t-b000v000p071-3p-galkar-anon-30195315022-battery-sbh150-winet-lan-2`
- `sh15t-b000v000p071-3p-galkar-anon-30195315022-battery-sbh150-winet-lan`
- `sh60rs-b000v001p066-1p-icefest-anon-85753181177-battery-sbr192-meter-direct-lan-2`
- `sh60rs-b000v001p066-1p-icefest-anon-85753181177-battery-sbr192-meter-direct-lan`
- `sh60rs-b000v001p066-1p-icefest-anon-85753181177-battery-sbr192-winet-lan`
- `sh60rt-20-b001v000p023-3p-anonymous-anon-43053121526-battery-sbr064-meter-direct-lan-2`
- `sh60rt-20-b001v000p023-3p-anonymous-anon-43053121526-battery-sbr064-meter-direct-lan`
- `unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan`

### What the capability test measured

Findings about the firmware rather than about one entity, from every
diagnosis whose run had the capability test, in the columns above. The
13074 write scale is asked by a write the device refuses or accepts,
so it holds through a dongle too; a readback counts over a cable only,
because a WiNet-S answers a written register stale. A behaviour cell
counts that check's runs: ✓ the inverter did as it was told, ×10 the inverter acted on a value off by a decade, ± right magnitude, wrong direction, ✗ nothing measurable happened, ? could not tell. An empty cell is a column no run measured.

| Measurement | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Export power limit write scale (13074) | 1:1 |  |  | 1:1 | 1:1 | 1:1 | ×10 |  | ×10 | ×10 | ×10 | ×10 |  |  | 1:1 |  |  |
| Settings read back as written, over a cable |  |  |  |  | 12/12 |  | 16/16 |  | 36/36 |  | 237/237 |  |  |  |  |  |  |
| Restart: running again after | 141–167 s | 148 s |  | 143 s | 170–197 s |  | 186–187 s |  | 181–185 s | 181 s | 168–363 s | 186 s |  |  |  |  |  |
| Behaviour: forced charge | ✓ 3, ? 1 | ? 1 |  | ? 1 |  |  | ✓ 1 | ✓ 1 | ✓ 4 | ✓ 2 | ✓ 13, ✗ 2 | ✓ 2 |  |  |  | ✓ 1 |  |
| Behaviour: forced discharge | ✓ 2, ✗ 2 | ✓ 2, ✗ 1 |  |  | ✓ 1 |  | ✓ 1 | ✓ 1 | ✓ 3 | ✓ 1 | ✓ 16, ✗ 2, ? 6 | ✓ 1, ? 1 |  |  |  | ✓ 1 |  |
| Behaviour: charge ceiling | ? 1 |  |  |  |  |  |  | ✓ 1 |  |  | ✓ 2, ? 1 |  |  |  |  |  |  |
| Behaviour: export power limit | ✓ 1 |  |  |  | ✗ 1 |  | ✓ 1 | ✓ 1 | ✓ 1 | ? 1 | ✓ 16, ✗ 1, ? 3 | ✓ 1 |  |  | ? 1 |  |  |
| Behaviour: PV generation cut | ✓ 2 | ✓ 1 |  |  |  |  |  |  | ✓ 3 | ✓ 2 | ✓ 5 | ✓ 1 |  |  | ✓ 1 | ✓ 1 |  |
| Behaviour: forced-charging window | ? 2 | ? 1 |  | ? 1 |  |  | ? 1 |  | ✓ 2, ? 1 | ✓ 1, ? 1 | ✓ 3, ? 15 | ? 1 |  |  |  |  |  |
| Behaviour: discharge windows away from now | ✓ 1, ? 1 | ? 1 |  |  |  |  |  |  | ✓ 2 |  | ✓ 3, ? 11 |  |  |  |  |  |  |
| Behaviour: site import limit | ✓ 1, ✗ 2, ? 1 |  |  |  |  |  |  |  | ✓ 1 |  | ✓ 6, ✗ 1 |  |  |  |  |  |  |
| Behaviour: EMS heartbeat |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Behaviour: forced startup under low SoC |  |  |  |  |  |  |  |  |  |  |  | ✓ 1 |  |  |  |  |  |
| Behaviour: charging start threshold |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Behaviour: discharging start threshold |  |  |  |  |  |  |  |  | ✓ 1 |  | ✓ 3 |  |  |  |  |  |  |
| Behaviour: backup mode write path | ✓ 4 | ✓ 1 |  | ✓ 1 |  |  |  |  | ✓ 1 |  | ✓ 12 |  |  |  |  | ✓ 1 |  |
| Behaviour: load control write path | ✓ 4 | ✓ 1 |  | ✓ 1 |  |  |  |  | ✓ 1 |  | ✓ 12 |  |  |  |  | ✓ 1 |  |
| Behaviour: weekend discharge enable write path | ✓ 4 | ✓ 1 |  | ✓ 1 |  |  |  |  | ✓ 1 |  | ✓ 11 |  |  |  |  |  |  |
| Behaviour: forced-charging window 2 encoding |  |  |  |  |  |  |  |  | ✓ 1 |  | ✓ 10 |  |  |  |  |  |  |
| Behaviour: EMS mode options | ✓ 4 | ✓ 1 |  |  |  |  |  |  | ✓ 1 |  | ✓ 10 |  |  |  |  | ✓ 1 |  |
| Behaviour: upper bound of battery_min_soc | ✓ 2 | ✓ 1 |  |  |  |  |  |  |  |  | ✓ 9 |  |  |  |  |  |  |
| Behaviour: upper bound of battery_max_soc | ✓ 4 | ✓ 1 |  | ✓ 1 |  |  |  |  | ✓ 1 |  | ✓ 12 |  |  |  |  | ✓ 1 |  |
| Behaviour: upper bound of battery_max_charge_power | ? 4 | ? 1 |  | ✓ 1 |  |  |  |  | ✗ 1 |  | ✗ 10 |  |  |  |  | ✓ 1 |  |
| Behaviour: upper bound of battery_max_discharge_power | ? 1 | ✓ 1 |  | ✓ 1 |  |  |  |  | ✗ 1 |  | ✗ 12 |  |  |  |  | ✓ 1 |  |
| Behaviour: upper bound of battery_forced_charge_discharge_power | ? 4 | ? 1 |  | ✓ 1 |  |  |  |  | ✗ 1 |  | ✓ 1, ✗ 11 |  |  |  |  | ✓ 1 |  |
| Behaviour: upper bound of battery_charging_start_power |  |  |  |  |  |  |  |  | ✗ 1 |  | ✗ 12 |  |  |  |  |  |  |
| Behaviour: upper bound of battery_discharging_start_power |  |  |  |  |  |  |  |  | ✗ 1 |  | ✗ 12 |  |  |  |  |  |  |

### Backup power

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Backup frequency | read | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup mode *(switch)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup mode code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase A current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase A power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase A voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase B current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase B power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase B voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase C current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase C power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Backup phase C voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total backup power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Control

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active power limitation *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active power limitation code | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active power limitation ratio | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| EMS mode *(select)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| EMS mode selection code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| External EMS heartbeat | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| External EMS heartbeat *(number)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit ratio | read | ✓ | ✓ | ✓ | ✓ |  | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Forced charging days *(select)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging enabled *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging end 1 *(time)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging end 2 *(time)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging every day *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging schedule *(switch)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging start 1 *(time)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging start 2 *(time)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging target SoC 1 *(number)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging target SoC 2 *(number)* | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 1 | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 1 target | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 2 | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 2 target | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge window 1 | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge window 2 | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge end 1 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge end 1 all day *(switch)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge end 2 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge end 2 all day *(switch)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge schedule *(switch)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge start 1 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge start 2 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge window 1 | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge window 2 | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Everything else

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Low-SoC standby *(switch)* | read + watched | ✓ | ✓ | ✓ W | ✓ |  | ✗ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✗ | ✗ | ✗ | ✗ | ✗ |
| Power factor | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Power flow bitmask | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Running state | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Running state code | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Shutdown inverter when limited to 0 % power *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Shutdown inverter when limited to 0 % power code | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Wallbox charge *(switch)* | read | ✗ | ✗ |  | ✗ |  |  |  |  | ✓ W | ✓ W | ✓ | ✓ |  |  |  | ✓ | ✓ |
| Wallbox charge mode *(select)* | read | ✗ | ✗ |  | ✗ |  |  |  |  | ✓ W | ✓ W | ✓ | ✓ |  |  |  | ✓ | ✓ |
| Wallbox user-defined current *(number)* | read | ✗ | ✗ |  | ✗ |  |  |  |  | ✓ W | ✓ W | ✓ | ✓ |  |  |  | ✓ | ✓ |
| Weekday discharge end 1 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge end 1 all day *(switch)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge end 2 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge end 2 all day *(switch)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge start 1 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge start 2 *(time)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |

### Faults and alarms

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active BDC-side faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active BDC-side permanent faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active DC-side faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active alarms | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active permanent faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active system faults 1 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active system faults 2 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Any alarm *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Fault reported *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Identity and firmware

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ARM software version | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Communication module firmware version | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | – | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| DSP software version | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Device type | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Device type code | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Firmware version | read | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 1 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 2 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Protocol version | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Serial number |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

### Per phase

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Phase A current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Phase A power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Phase A voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Phase B current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Phase B power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Phase B voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Phase C current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Phase C power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Phase C voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |

### Power

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BDC rated power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Rated output power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Reactive power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total PV input power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total active power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Temperatures

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Device temperature | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### The PV trackers

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cut PV generation *(switch)* | read + watched | ✓ W | ✓ W | ✓ W | ✓ |  | ✗ | ✗ | ✗ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ |
| Daily PV generation | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily exported energy from PV | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Export from PV 2015 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2016 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2017 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2018 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2019 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2020 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2021 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2022 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2023 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2024 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2025 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2026 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2027 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2028 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2029 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV April | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV August | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV December | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV February | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV January | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV July | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV June | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV March | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV May | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV November | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV October | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV September | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV this month | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Export from PV this year | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| MPPT1 current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT1 energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT1 power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT1 voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT2 current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT2 energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT2 power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT2 voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| MPPT3 current | read | ✓ | ✓ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT3 energy | read | ✓ | ✓ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT3 power | read | ✓ | ✓ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT3 voltage | read | ✓ | ✓ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT4 current | read | 0? | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT4 energy | read | 0? | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT4 power | read | 0? | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| MPPT4 voltage | read | 0? | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✓ | ✓ | 0? |
| PV generating (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| PV generating *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| PV generation 2015 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2016 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2017 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2018 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2019 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2020 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2021 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2022 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2023 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2024 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2025 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2026 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2027 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2028 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation 2029 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation April | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation August | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation December | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation February | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation January | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation July | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation June | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation March | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation May | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation November | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation October | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation September | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation cut *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| PV generation cut code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| PV generation this month | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV generation this year | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV power limitation *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| PV power limitation code | read | ✓ | ✓ | ✓ | ✓ |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Total PV generation | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total exported energy from PV | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total site PV power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### The battery

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active BMS alarms | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active BMS alarms 2 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active BMS faults 1 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active BMS faults 2 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active BMS protections | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active battery alarms | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Active battery faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| BMS max charging current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| BMS max discharging current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery capacity high precision | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charge | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charge (health-rated) | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charge (nominal) | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charging (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charging *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charging power | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery charging start power | read + written + watched | ✗ | ✗ | ✗ | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Battery charging start power *(number)* | read + written + watched | ✗ | ✗ | ✗ | ✗ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Battery current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery discharging (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery discharging *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery discharging power | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery discharging start power | read + written + watched | ✗ | ✗ | ✗ | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Battery discharging start power *(number)* | read + written + watched | ✗ | ✗ | ✗ | ✗ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Battery firmware version | read | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge *(select)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge command code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge power | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge power *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery level | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery level (nominal) | read | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max SoC | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max SoC *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max charging power | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max charging power *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max discharging power | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery max discharging power *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery min SoC | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery min SoC *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery power | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery power (charging positive) | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery power (discharging positive) | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery reserved SoC for backup | read + written | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery reserved SoC for backup *(number)* | read + written | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery state of health | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery temperature | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Battery voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily PV generation & battery discharge | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily battery charge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily battery charge energy from PV | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily battery discharge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 4 (Sungrow battery) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Total PV generation & battery discharge | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total battery charge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total battery charge energy from PV | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total battery discharge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### The grid

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active grid-side faults | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily exported energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily imported energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Export power | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Exporting power (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Exporting power *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit *(number)* | read + written + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit maximum | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit minimum | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit mode *(switch)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit mode code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Grid frequency | read | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Grid import limit | read + watched | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Grid import limit *(number)* | read + watched | ✓ W | ✓ | ✓ W | ✓ |  |  | ✓ W |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | ✓ | ✓ |
| Grid power (export positive) | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Import power | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Importing power (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Importing power *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total exported energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total imported energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Wallbox grid purchase *(switch)* | read | ✗ | ✗ |  | ✗ |  |  |  |  | ✓ W | ✓ W | ✓ | ✓ |  |  |  | ✓ | ✓ |

### The house

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Daily consumed energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily consumed energy (smoothed) | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Daily direct energy consumption | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Direct consumption 2015 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2016 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2017 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2018 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2019 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2020 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2021 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2022 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2023 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2024 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2025 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2026 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2027 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2028 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2029 | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption April | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption August | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption December | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption February | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption January | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption July | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption June | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption March | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption May | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption November | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption October | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption September | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption this month | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Direct consumption this year | read | ✗ | ✗ | ✗ | ✗ |  |  | ✓ |  | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Inverter self consumption (estimated) | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Inverter self consumption energy (estimated) | read | **split**: ✓ SH15T; ✗ SH15T, SH25T | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load control *(switch)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load control mode *(select)* | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load control mode enable code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load control mode selection code | read + watched | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power (corrected) | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power negative (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power negative *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power positive (delayed) *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Load power positive *(binary_sensor)* | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Self-consumption of today | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total consumed energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total direct energy consumption | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### The meter

| Entity | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Meter active power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Meter channel 2 phase A active power | read | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | ✓ |
| Meter channel 2 phase B active power | read | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | ✓ |
| Meter channel 2 phase C active power | read | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | ✓ |
| Meter channel 2 total active power | read | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | ✓ |
| Meter phase A active power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Meter phase A current | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |
| Meter phase A voltage | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |
| Meter phase B active power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Meter phase B current | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |
| Meter phase B voltage | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |
| Meter phase C active power | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Meter phase C current | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |
| Meter phase C voltage | read | 0? | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | 0? | 0? | 0? |

## Battery packs

A pack is a device on its own unit with firmware of its own, so a column
is its **BCU firmware**, the battery firmware string the inverter reports
at register 13280. Over the inverter's LAN port the pack answers on unit
200; through a WiNet-S, on unit 2. The model is the one the inverter's
capacity register (5639) matches. A cell is the diagnosis's own decoded
reading of the pack: a component the pack refused with an exception is
absent, one lost to the link is untested.

A firmware written `22011.01.30+44` is one whose string carries
bytes **after** its terminating NUL, which several packs do. Those bytes
are part of the reading, so such a column is not the same column as the
string without them.

### What the diagnoses say so far

**No cell is split.** Wherever two pack models on one firmware were both
diagnosed, they answered every entity's registers alike, once what a
house has fitted is set aside. The assumption holds on this evidence;
it is tested only where a column pools more than one of the pack models.

What moves between firmware versions of one platform, over one kind of link:

- **SBHBCU-S, dongle** (22011.04.07, 22011.04.08+32, 22011.04.09, 22011.04.11): nothing differs.
- **SBRBCU-S, direct** (22011.01.21, 22011.01.27, 22011.01.30): nothing differs.
- **SBRBCU-S, dongle** (22011.01.21, 22011.01.27, 22011.01.27+24, 22011.01.30, 22011.01.30+44): nothing differs.

### Columns

| Column | Platform | Firmware | Link | Models | Diagnoses |
| --- | --- | --- | --- | --- | --- |
| B1 | SBHBCU-S | 22011.04.07 | unit 2 (dongle) | 25.34 kWh, no single model | 1 |
| B2 | SBHBCU-S | 22011.04.08+32 | unit 2 (dongle) | SBH300 | 1 |
| B3 | SBHBCU-S | 22011.04.09 | unit 2 (dongle) | SBH100, SBH200 | 8 |
| B4 | SBHBCU-S | 22011.04.11 | unit 2 (dongle) | SBH100, SBH150, SBH200, SBH300, SBH400 | 11 |
| B5 | SBRBCU-S | 22011.01.21 | unit 200 (cable) | SBR096 | 1 |
| B6 | SBRBCU-S | 22011.01.21 | unit 2 (dongle) | SBR096 | 1 |
| B7 | SBRBCU-S | 22011.01.27 | unit 200 (cable) | SBR096, SBR128, SBR256 | 4 |
| B8 | SBRBCU-S | 22011.01.27 | unit 2 (dongle) | SBR096 | 3 |
| B9 | SBRBCU-S | 22011.01.27+24 | unit 2 (dongle) | 32 kWh, no single model | 1 |
| B10 | SBRBCU-S | 22011.01.30 | unit 200 (cable) | SBR064, SBR096, SBR128, SBR160, SBR192, SBR224, SBR256 | 40 |
| B11 | SBRBCU-S | 22011.01.30 | unit 2 (dongle) | 38.6 kWh, no single model, 44.8 kWh, no single model, SBR096, SBR128, SBR192 | 13 |
| B12 | SBRBCU-S | 22011.01.30+44 | unit 2 (dongle) | SBR192 | 1 |

Left out, with a battery firmware but no pack reading, or no battery firmware:

- `sh10rt-20-b001v000p020-3p-bar12-anon-81257679535-battery-sbr096-winet-lan`
- `sh10rt-20-b001v000p020-3p-bar12-anon-81257679535-battery-sbr096-winet-wlan`
- `sh10rt-v112-3p-fwitten-anon-86493117545-battery-sbr096-meter-direct-lan`
- `sh10rt-v112-3p-fwitten-anon-86493117545-battery-sbr096-winet`
- `sh10rt-v112-b001v000p023-3p-anonymous-anon-14076202309-battery-unknown-winet`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-thirdparty-meter-direct-lan`
- `sh15t-b000v000p067-3p-code-imstillalive-anon-07241574740-battery-unknown-meter-logger`
- `sh15t-b000v000p071-3p-fullhd23-anon-08484305020-battery-unknown-winet-lan`
- `sh25t-b000v000p067-3p-code-imstillalive-anon-92853701430-battery-unknown-meter-logger`
- `unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan`

### Entities

| Entity | Diagnosis | B1 | B2 | B3 | B4 | B5 | B6 | B7 | B8 | B9 | B10 | B11 | B12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pack voltage | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack current | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack temperature | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack level | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack state of health | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total pack charge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total pack discharge energy | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Cell voltage spread | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Warmest module temperature | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Coolest module temperature | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module with highest cell | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Highest cell number | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module with lowest cell | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Lowest cell number | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Warmest module | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Coolest module | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 1 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 1 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 2 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 2 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 3 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 3 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 4 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 4 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 5 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 5 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 6 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 6 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 7 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 7 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 8 highest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Module 8 lowest cell voltage | read | ✗ | ✗ | ✗ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
