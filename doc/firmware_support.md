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
can create: the inverter's [settings](#settings), what the capability test
measured, the inverter's readings, then an SBR or SBH battery pack. An SG
string inverter has [one setting](#sg-string-inverters). The wallbox's own
registers are not in this page.

**Register** is the number in Sungrow's documents, one above the protocol
address; `h` marks a holding register, the rest are input registers.
**Integration**, in a column key, is the releases its diagnoses came from:
the version a document names (from 1.1.0b1), or else the releases that wrote
its schema, so an older finding reads as older.

## Reading the tables

| Mark | Means |
| --- | --- |
| ✓ | Answered with a value. |
| ✓ W | A setting, and a write was confirmed on this firmware: read back or taken over a cable by the [capability test](../.wiki/wiki/concepts/capability-test.md), or its effect watched over any link. |
| W | The same, where no diagnosis of this column has a register dump. |
| ✓ on a setting | Offered as a setting; no write confirmed on this firmware yet. |
| read | The register answers, but the integration offers no setting: it waits for a write watched on this firmware (`CONFIRMED_ON_FIRMWARE`). What it holds is shown as a reading. |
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

A **dongle** column was read through a WiNet-S, which refuses some blocks
and answers 0 where the inverter answers "unavailable"; a **Logger** column
through a Logger, which forwards fewer registers still. Compare a column
only with one of the same link.

## Inverters

Each diagnosis's raw register dump is replayed through the integration's
own decoding and capability probe, so a cell is what the inverter
answered for the registers that entity reads.

**Version 1** (register 2582) names the builds a firmware was seen in: an
update can change it and keep the firmware's name, and such builds share a
column.

### What the diagnoses say so far

**No cell is split.** Wherever two models on one firmware were both
diagnosed, they answered every entity's registers alike, once what a
house has fitted is set aside. The assumption holds on this evidence;
it is tested only where a column pools more than one of the models.

What moves between firmware versions of one platform, over one kind of link:

- **LCD, direct** (SH5K-30_V01_V01_O, SH5K-30_V01_V01_U, SH5K-V13_V40): 5 differ.
  - BDC rated power: SH5K-30_V01_V01_O ✗, SH5K-30_V01_V01_U ✗, SH5K-V13_V40 ✓
  - BMS max charging current: SH5K-30_V01_V01_O ✗, SH5K-30_V01_V01_U ✗, SH5K-V13_V40 ✓
  - BMS max discharging current: SH5K-30_V01_V01_O ✗, SH5K-30_V01_V01_U ✗, SH5K-V13_V40 ✓
  - Feed-in limit maximum: SH5K-30_V01_V01_O ✗, SH5K-30_V01_V01_U ✗, SH5K-V13_V40 ✓
  - Feed-in limit minimum: SH5K-30_V01_V01_O ✗, SH5K-30_V01_V01_U ✗, SH5K-V13_V40 ✓
- **PEARL-H, direct** (01011.01.30, B000.V000.P071, B000.V000.P073): 8 differ.
  - Any alarm *(binary_sensor)*: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Fault reported *(binary_sensor)*: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Active BMS alarms: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Active BMS alarms 2: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Active BMS faults 1: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Active BMS faults 2: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Active BMS protections: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
  - Total direct energy consumption: 01011.01.30 ✗, B000.V000.P071 ✓, B000.V000.P073 ✓
- **PEARL-H, dongle** (01011.01.31, B000.V000.P067, B000.V000.P069, B000.V000.P071, B000.V000.P073, B001.V001.P038, B001.V001.P041): nothing differs.
- **SAPPHIRE-H, direct** (01011.51.04, 01011.51.05, 01011.51.08, 01011.71.21, 01011.95.01, 01011.95.03, B001.V000.P020, B001.V000.P022, B001.V000.P023): 13 differ.
  - Backup frequency: 01011.51.04 ✗, 01011.51.05 ✗, 01011.51.08 ✗, 01011.71.21 ✗, 01011.95.01 ✗, 01011.95.03 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase A voltage: 01011.51.04 ✗, 01011.51.05 ✗, 01011.51.08 ✓, 01011.71.21 ✗, 01011.95.01 ✓, 01011.95.03 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase B voltage: 01011.51.04 ✗, 01011.51.05 ✗, 01011.51.08 ✓, 01011.71.21 ✗, 01011.95.01 ✓, 01011.95.03 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase C voltage: 01011.51.04 ✗, 01011.51.05 ✗, 01011.51.08 ✓, 01011.71.21 ✗, 01011.95.01 ✓, 01011.95.03 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation *(binary_sensor)*: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation code: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation ratio: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Feed-in limit ratio: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Cut PV generation *(switch)*: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Low-SoC standby *(switch)*: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Wallbox grid purchase *(switch)*: 01011.51.08 ✓, 01011.71.21 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut *(binary_sensor)*: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut code: 01011.51.08 ✗, 01011.71.21 ✗, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
- **SAPPHIRE-H, dongle** (01011.51.04, 01011.51.05, 01011.95.01, 01011.95.03, 01011.95.14, B001.V000.P020, B001.V000.P022, B001.V000.P023): 28 differ.
  - Backup frequency: 01011.51.04 ✗, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase A current: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase A power: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase A voltage: 01011.51.04 ✗, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase B current: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase B power: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase B voltage: 01011.51.04 ✗, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase C current: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase C power: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Backup phase C voltage: 01011.51.04 ✗, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Total backup power: 01011.51.04 ✓, 01011.95.01 ✓, 01011.95.03 ✓, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation *(binary_sensor)*: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation code: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Active power limitation ratio: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Feed-in limit ratio: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Communication module firmware version: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Firmware version: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Cut PV generation *(switch)*: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Low-SoC standby *(switch)*: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut *(binary_sensor)*: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - PV generation cut code: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✓, B001.V000.P020 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery charging power: 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery discharging power: 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery firmware version: 01011.95.01 ✗, 01011.95.03 ✗, 01011.95.14 ✗, B001.V000.P020 ✓, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery power: 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery power (charging positive): 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Battery power (discharging positive): 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
  - Grid frequency: 01011.95.01 ✓, 01011.95.14 ✗, B001.V000.P022 ✓, B001.V000.P023 ✓
- **SUNSTONE-H, dongle** (B000.V001.P066, B000.V001.P068, B000.V001.P070, B000.V002.P057, B000.V002.P059, B000.V002.P065, B000.V002.P067, B000.V002.P073): nothing differs.

### Columns

| Column | Platform | Firmware | Version 1 | Link | Models | Diagnoses | Integration |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | BARITE-H | 01011.01.21 | 01011.01.21 | dongle | MG6RL | 6 | 1.0.12 to 1.2.0b3 |
| 2 | LCD | SH5K-30_V01_V01_O | O | direct | SH5K-30 | 1 | 1.0.12 to 1.1.0 |
| 3 | LCD | SH5K-30_V01_V01_U | U | direct | SH5K-30 | 2 | 0.1.87 to 1.0.11 |
| 4 | LCD | SH5K-V13_V40 | V40 | direct | SH5K-V13 | 1 | 1.0.12 to 1.1.0 |
| 5 | PEARL-H | 01011.01.30 | 01011.01.30 | direct | SH15T | 1 | 0.1.87 to 1.0.11 |
| 6 | PEARL-H | 01011.01.31 | 01011.01.31 | dongle | SH15T | 1 | 0.1.87 to 1.0.11 |
| 7 | PEARL-H | B000.V000.P067 | 01011.01.41 | dongle | SH15T | 6 | 0.1.0a52 to 0.1.72 |
| 8 | PEARL-H | B000.V000.P067 | 01011.94.41, 01011.95.41 | Logger | SH15T, SH25T | 2 | 0.1.0a25 to 0.1.0a27 |
| 9 | PEARL-H | B000.V000.P069 | 01011.01.43 | dongle | SH15T | 2 | 0.1.87 to 1.0.11 |
| 10 | PEARL-H | B000.V000.P071 | 01011.01.45 | direct | SH25T | 3 | 0.1.73 to 1.0.11 |
| 11 | PEARL-H | B000.V000.P071 | 01011.01.45 | dongle | SH15T, SH20T, SH25T | 11 | 0.1.0a3 to 1.2.0b2 |
| 12 | PEARL-H | B000.V000.P073 | 01011.01.47 | direct | SH15T | 2 | 0.1.87 to 1.1.0 |
| 13 | PEARL-H | B000.V000.P073 | 01011.01.47 | dongle | SH15T, SH25T | 3 | 0.1.87 to 1.0.11 |
| 14 | PEARL-H | B001.V001.P038 | 01011.01.42 | dongle | SH10T | 2 | 0.1.0a29 to 0.1.66 |
| 15 | PEARL-H | B001.V001.P041 | 01011.01.45 | dongle | SH10T | 3 | 0.1.0a52 to 0.1.86 |
| 16 | SAPPHIRE-H | 01011.51.04 | 01011.51.04 | direct | SH10RT-V112 | 1 | 1.1.0 |
| 17 | SAPPHIRE-H | 01011.51.04 | 01011.51.04 | dongle | SH10RT-V112 | 1 | 0.1.87 to 1.0.11 |
| 18 | SAPPHIRE-H | 01011.51.05 | 01011.51.05 | direct | SH10RT-V112 | 1 | 0.1.87 to 1.0.11 |
| 19 | SAPPHIRE-H | 01011.51.05 | 01011.51.05 | dongle | SH10RT-20 | 1 | 1.1.0b1 |
| 20 | SAPPHIRE-H | 01011.51.08 | 01011.51.08 | direct | SH6.0RT-V112 | 4 | 1.0.12 to 1.1.0 |
| 21 | SAPPHIRE-H | 01011.71.21 | 01011.71.21 | direct | SH10RT-V112 | 1 | 0.1.87 to 1.0.11 |
| 22 | SAPPHIRE-H | 01011.95.01 | 01011.95.01 | direct | SH8.0RT | 1 | 0.1.87 to 1.0.11 |
| 23 | SAPPHIRE-H | 01011.95.01 | 01011.95.01 | dongle | SH10RT-V112 | 1 | 1.0.12 to 1.1.0 |
| 24 | SAPPHIRE-H | 01011.95.03 | 01011.95.03 | direct | SH10RT-20, SH10RT-V112, SH8.0RT-V112 | 10 | 0.1.0a15 to 1.1.0 |
| 25 | SAPPHIRE-H | 01011.95.03 | 01011.95.03 | dongle | SH10RT-V112 | 2 | 0.1.0a11 to 0.1.0a12 |
| 26 | SAPPHIRE-H | 01011.95.14 | 01011.95.14 | dongle | SH8.0RT-20 | 3 | 1.0.12 to 1.2.0b2 |
| 27 | SAPPHIRE-H | B001.V000.P020 | 01011.95.11, 01011.95.12 | direct | SH10RT, SH10RT-V112 | 9 | 0.1.0a15 to 0.1.0a51 |
| 28 | SAPPHIRE-H | B001.V000.P020 | 01011.95.12 | dongle | SH10RT-20 | 2 |  |
| 29 | SAPPHIRE-H | B001.V000.P022 | 01011.95.13 | direct | SH6.0RT-20, SH8.0RT-V112 | 6 | 0.1.0a11 to 1.1.0b1 |
| 30 | SAPPHIRE-H | B001.V000.P022 | 01011.95.13 | dongle | SH8.0RT-V112 | 4 | 0.1.0a13 to 0.1.86 |
| 31 | SAPPHIRE-H | B001.V000.P023 | 01011.95.14, 01011.95.15 | direct | SH10RT, SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112 | 46 | 0.1.0a11 to 1.1.0b1 |
| 32 | SAPPHIRE-H | B001.V000.P023 | 01011.95.14 | dongle | SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112 | 9 | 0.1.0a11 to 1.1.0 |
| 33 | SUNSTONE-H | B000.V001.P066 | 01011.03.66 | direct | SH6.0RS | 2 | 0.1.0a25 to 0.1.0a51 |
| 34 | SUNSTONE-H | B000.V001.P066 | 01011.03.66 | dongle | SH6.0RS | 1 | 0.1.0a25 to 0.1.0a27 |
| 35 | SUNSTONE-H | B000.V001.P068 | 01011.03.68 | dongle | SH6.0RS | 1 | 0.1.0a15 to 0.1.0a24 |
| 36 | SUNSTONE-H | B000.V001.P070 | 01011.03.70 | dongle | SH6.0RS | 2 | 0.1.73 to 0.1.86 |
| 37 | SUNSTONE-H | B000.V002.P057 | 01011.02.57 | dongle | SH10RS | 1 | 0.1.0a15 to 0.1.0a24 |
| 38 | SUNSTONE-H | B000.V002.P059 | 01011.02.61 | dongle | SH10RS | 1 | 0.1.0a15 to 0.1.0a24 |
| 39 | SUNSTONE-H | B000.V002.P065 | 01011.02.65 | dongle | SH10RS | 1 | 0.1.0a15 to 0.1.0a24 |
| 40 | SUNSTONE-H | B000.V002.P067 | 01011.02.67, 01011.02.69 | dongle | SH10RS | 2 | 0.1.0a25 to 0.1.0a51 |
| 41 | SUNSTONE-H | B000.V002.P073 | 01011.02.73 | dongle | SH10RS | 3 | 0.1.73 to 1.1.0 |

Left out, with neither a register dump nor a capability test, no firmware or no way to tell the link:

- `sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2`
- `sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-meter-direct-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-lan`
- `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-wlan`
- `sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan`
- `sh10rt-b001v000p020-3p-anonymous-anon-373233-battery-unknown-meter`
- `sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet`
- `sh10rt-v112-b001v000p023-3p-anonymous-anon-376457-battery-sbr128-meter-direct-lan`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-7`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-8`
- `sh15t-b000v000p069-3p-anonymous-anon-820508-battery-sbh150-winet-lan`
- `sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-2`
- `sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module`
- `sh20t-b000v000p073-3p-maximo101-anon-502300-battery-sungrow-winet-lan-2`
- `sh20t-b000v000p073-3p-maximo101-anon-502300-battery-sungrow-winet-lan`
- `sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2`
- `sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3`
- `sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-2`
- `sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan`
- `unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan`

### Settings

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Backup mode *(switch)* | 13075 h | read + watched | ✓ | W | W |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charging start power *(number)* | 33149 h | read + written + watched | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Battery discharging start power *(number)* | 33150 h | read + written + watched | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Battery forced charge/discharge *(select)* | 13051 h | read + watched | ✓ W |  |  |  | W | W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | W | W |  | – | ✓ | ✓ |  | ✓ W | W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | W | W | ✓ | ✓ W |  | ✓ | ✓ | ✓ W | ✓ |
| Battery forced charge/discharge power *(number)* | 13052 h | read + written + watched | ✓ W |  |  |  | W | W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | W | W |  | – | ✓ | ✓ |  | ✓ W | W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | W | W | ✓ | ✓ W |  | ✓ | ✓ | ✓ W | ✓ |
| Battery max SoC *(number)* | 13058 h | read + written + watched | ✓ W |  |  |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | W |  |  | – | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery max charging power *(number)* | 33047 h | read + written + watched | ✓ |  |  |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | – | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery max discharging power *(number)* | 33048 h | read + written + watched | ✓ |  |  |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | – | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery min SoC *(number)* | 13059 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | – | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery reserved SoC for backup *(number)* | 13100 h | read + written | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | – | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Cut PV generation *(switch)* | 31211 h | read + watched | ✗ |  |  |  |  |  | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | read |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | read | ✗ | ✗ | ✓ W | ✓ W | ✓ W | ✓ W | W | W | read | ✓ W |  | read | ✓ W | ✓ W | ✓ W |
| EMS mode *(select)* | 13050 h | read + watched | ✓ W | W | W |  | W | W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ | W | W |  | ? | ✓ | ✓ |  | ✓ W | W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | W | W | ✓ | ✓ W |  | ✓ | ✓ | ✓ W | ✓ |
| External EMS heartbeat *(number)* | 13080 h | read + watched | ✓ W |  |  |  | W | W | read | read | read | read | read | ✓ W | ✓ W | read | read | W | W |  | – | read | read | W | ✓ W | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | ✓ W |  | read | read | read | read |
| Feed-in limit *(number)* | 13074 h | read + written + watched | ✓ W |  |  |  | W | W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ W | ✓ W | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit mode *(switch)* | 13087 h | read + watched | ✓ W |  |  |  |  | W | ✓ W | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ W | ✓ W | ✓ W | ✓ | ✓ W | ✓ W | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging days *(select)* | 33209 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging end 1 *(time)* | 33212-33213 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging end 2 *(time)* | 33217-33218 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging schedule *(switch)* | 33208 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging start 1 *(time)* | 33210-33211 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging start 2 *(time)* | 33215-33216 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging target SoC 1 *(number)* | 33214 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Forced charging target SoC 2 *(number)* | 33219 h | read + watched | read |  |  |  |  |  | read | read | read | read | read | read | read | read | read | W | W |  | ? | read | read |  | read | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Grid import limit *(number)* | 32998 h | read + watched | read |  |  |  | W |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read | W | ✓ W | W | W | read | ✓ W | W | ✓ W | ✓ W | ✓ W | ✓ W | W | W | read | ✓ W |  | read | read | read | read |
| Load control *(switch)* | 13011 h | read + watched | ✓ | W | W |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load control mode *(select)* | 13002 h | read + watched | ✓ | W | W |  | W |  | ✓ | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ | ✓ | W |  |  | ? | ✓ | ✓ |  | ✓ | W | ✓ | ✓ | ✓ W | ✓ | ✓ W | ✓ | ✓ W | ✓ | W |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Low-SoC standby *(switch)* | 13017 h | read + watched | ✗ |  |  |  |  |  | read | read | read | read | read | read | read | ✓ W | read |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Wallbox charge *(switch)* | 33540 h | read | read |  |  |  |  |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ |  | ✗ |  |  |  | ? | read | read |  | read |  |  | read |  |  | ✓ W | ✓ W | ✓ W | ✓ W |  |  |  | read |  |  |  | read | read |
| Wallbox charge mode *(select)* | 33541 h | read | read |  |  |  |  |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ |  | ✗ |  |  |  | ? | read | read |  | read |  |  | read |  |  | ✓ W | ✓ W | ✓ W | ✓ W |  |  |  | read |  |  |  | read | read |
| Wallbox grid purchase *(switch)* | 33550 h | read | read |  |  |  |  |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ |  | ✗ |  |  |  | ? | read | ✗ |  | read |  |  | read |  |  | ✓ W | ✓ W | ✓ W | ✓ W |  |  |  | read |  |  |  | read | read |
| Wallbox user-defined current *(number)* | 33545 h | read | read |  |  |  |  |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ |  | ✗ |  |  |  | ? | read | read |  | read |  |  | read |  |  | ✓ W | ✓ W | ✓ W | ✓ W |  |  |  | read |  |  |  | read | read |
| Weekday discharge end 1 *(time)* | 33153-33154 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekday discharge end 1 all day *(switch)* | 33153-33154 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekday discharge end 2 *(time)* | 33157-33158 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekday discharge end 2 all day *(switch)* | 33157-33158 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekday discharge start 1 *(time)* | 33151-33152 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekday discharge start 2 *(time)* | 33155-33156 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge end 1 *(time)* | 33182-33183 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge end 1 all day *(switch)* | 33182-33183 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge end 2 *(time)* | 33186-33187 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge end 2 all day *(switch)* | 33186-33187 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge schedule *(switch)* | 33179 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge start 1 *(time)* | 33180-33181 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |
| Weekend discharge start 2 *(time)* | 33184-33185 h | read + watched | read |  |  |  |  |  | ✓ W | ✓ W | read | read | read | ✓ W | ✓ W | ✓ W | read | W | W |  | ? | read | read |  | read | W | ✓ W | read | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W | ✓ W |  |  | read | read |  | read | read | read | read |

### What the capability test measured

Findings about the firmware rather than about one entity, from every
diagnosis whose run had the capability test, in the columns above. The
13074 write scale is asked by a write the device refuses or accepts,
so it holds through a dongle too; a readback counts over a cable only,
because a WiNet-S answers a written register stale. A behaviour cell
counts that check's runs, each once however many diagnoses carry it:

- ✓ the inverter did as it was told; in a *write path* row, the register took the write; in an *upper bound* row, it refused a value above the maximum;
- ×10 it acted on a value off by a decade, ± right magnitude, wrong direction;
- ✗ nothing measurable happened; in an *upper bound* row, it stored the value above the maximum;
- *refused*: the inverter answered the write with an exception, over a cable; *clamped*: it stored the maximum instead;
- ? could not tell, or the link dropped.

An empty cell is a column no diagnosis measured. A write watched outside a
diagnosis is recorded in the wiki and shows only as the W in *Settings*.

| Measurement | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Export power limit write scale (13074) | 1:1 |  |  |  | 1:1 |  | 1:1 |  | 1:1 | 1:1 | 1:1 | 1:1 | 1:1 |  | 1:1 | 1:1 | 1:1 |  |  |  |  |  |  | 1:1 | 1:1 |  | ×10 |  | ×10 | ×10 | ×10 | ×10 | 1:1 | 1:1 |  | 1:1 | 1:1 |  | 1:1 |  |  |
| Settings read back as written, over a cable |  |  |  |  | 5/5 |  |  |  |  | 14/14 |  | 12/12 |  |  |  | 9/9 |  |  |  |  |  |  |  | 43/43 |  |  | 102/102 |  | 43/43 |  | 310/310 |  | 12/12 |  |  |  |  |  |  |  |  |
| Restart: running again after |  | 104 s | 182 s |  | 127 s | 145 s | 141–167 s |  | 153 s |  | 145–181 s | 129–172 s | 129–145 s | 157 s | 143 s | 201 s | 377 s |  |  | 364 s |  |  | 273 s | 170–197 s |  | 183–368 s | 186–367 s |  | 181–185 s | 181 s | 168–530 s | 186–339 s | 151–162 s | 163 s |  |  | 291 s |  |  |  |  |
| Behaviour: forced charge | ✓ 2 |  |  |  | ✓ 1 | ✓ 2 | ✓ 6, ? 2 |  |  | ✓ 1, ✗ 1 | ✓ 3, ? 1 | ✓ 3, ? 1 | ? 2 | ✓ 2 | ? 2 |  | ✓ 1 |  |  |  |  |  | ✓ 1, ? 2 | ✓ 2 |  | ? 3 | ✓ 13 | ✓ 1 | ✓ 5 | ✓ 2 | ✓ 16, ✗ 3 | ✓ 3 | ✓ 1, ? 3 | ✓ 1 |  | ✓ 3 | ? 1 |  |  | ✓ 1 | ? 1 |
| Behaviour: forced discharge | ✓ 1, ? 1 |  |  |  |  | ✓ 2 | ✓ 2, ✗ 2, ? 2 |  | ×10 1, ? 1 | ✓ 1 | ✓ 3, ✗ 1, ? 3 | ✓ 1, ? 1 |  | ± 1, ✗ 2 |  | ✓ 1 | ✓ 1 |  |  |  |  |  |  | ✓ 2 |  |  | ✓ 4 | ✓ 1 | ✓ 3 | ✓ 1 | ✓ 16, ✗ 2, ? 10 | ✓ 1, ? 1 | ✓ 2 |  |  |  | ? 1 |  |  | ✓ 1 | ×10 1 |
| Behaviour: charge ceiling | ✓ 1, ? 2 |  |  |  |  | ? 3 | ? 3 |  |  | ? 1 | ✓ 1 |  | ? 1 | ✗ 1, ? 1 |  |  |  |  |  |  |  |  |  |  |  |  | ✓ 3 | ✓ 1 |  |  | ✓ 2, ? 1 |  |  |  |  |  |  |  |  |  |  |
| Behaviour: export power limit | ✓ 1, ? 1 |  |  |  |  | ✗ 1 | ✓ 1 |  |  | ? 1 | ×10 1 |  |  |  |  |  |  |  |  |  |  |  |  | ✗ 1, ? 1 |  |  | ✓ 1 |  |  |  |  |  |  |  |  |  |  |  | ? 1 |  |  |
| Behaviour: export power limit under a discharge |  |  |  |  |  | ✓ 2 | ✓ 1 |  |  |  | ✓ 1, ? 1 | ✓ 1 |  |  |  | ? 1 | ? 1 |  |  |  |  |  |  | ? 1 |  |  | ✓ 1 | ✓ 1 | ✓ 1 | ? 1 | ✓ 16, ✗ 1, ? 6 | ✓ 1 | ✓ 2 |  |  |  |  |  |  |  |  |
| Behaviour: PV generation cut |  |  |  |  |  | ✗ 1 | ✓ 2 |  | ✓ 1 | ✓ 2 | ✓ 4 |  | ✓ 2 | ✓ 1 |  |  |  |  |  |  |  |  |  |  |  | ? 1 |  |  | ✓ 3 | ✓ 2 | ✓ 4 | ✓ 1 | ✓ 1 |  |  | ✓ 1 |  |  | ✓ 1 | ✓ 1 | ✓ 1 |
| Behaviour: global MPP scan | ✓ 2 |  |  |  | ✓ 1 | ✓ 1 |  |  | ? 1 | ✓ 1 | ✓ 2 | ✓ 1 | ✓ 2 |  |  | ✓ 1 |  |  |  |  |  |  | ✓ 1 |  |  | ✓ 1, ? 1 |  |  | ✓ 1 |  | ✓ 1 |  |  |  |  |  |  |  |  |  | ? 1 |
| Behaviour: forced-charging window | ? 3 |  |  |  |  |  | ? 25 |  |  |  | ? 3 | refused 1 |  | ? 27 | ? 1 | ✓ 1 | ✓ 1 |  |  |  |  |  |  | ✓ 2, ✗ 1, ? 3 |  | ? 3 | ✓ 9, ✗ 1, ? 1 |  | ✓ 3, ? 1 | ✓ 1, ? 1 | ✓ 4, ✗ 1, ? 17 | ✓ 1, ? 1 | ? 4 | ? 1 |  |  |  |  |  |  |  |
| Behaviour: discharge windows away from now | ? 1 |  |  |  |  | ? 3 | ✓ 1, ? 2 |  |  |  | ? 1 | ✓ 1, ? 1 |  | ✓ 1 |  | ? 1 | ✓ 1 |  |  |  |  |  | ? 1 | ✓ 2, ✗ 1, ? 1 |  |  | ✓ 1, ? 3 |  | ✓ 2 |  | ✓ 3, ? 11 |  |  |  |  |  |  |  |  |  |  |
| Behaviour: site import limit |  |  |  |  | ✓ 1, ? 1 | ? 3 | ✓ 1, ✗ 2, ? 1 |  |  |  |  | ✓ 2, ? 1 | ? 1 | ✓ 1 |  |  | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 1, ✗ 1 |  |  | ✓ 9 |  | ✓ 2 |  | ✓ 8, ✗ 1 | ? 1 | ✓ 1 |  |  | ✓ 2 |  |  |  |  |  |
| Behaviour: EMS heartbeat | ✓ 1 |  |  |  | ✓ 1 | ✓ 1 |  |  |  |  |  | ✓ 2 | ✓ 1, ✗ 1 |  |  |  | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 1 |  | ? 3 |  |  | ✓ 1 |  | ✓ 3, ? 1 | ✓ 1 |  |  |  | ✓ 2 |  |  |  |  |  |
| Behaviour: inverter clock |  |  |  |  |  |  |  |  |  |  | ✓ 1 |  |  |  |  | ✓ 1 |  |  |  |  |  |  |  | ✓ 1 |  | ✓ 2 |  |  | ✓ 1 |  | ✓ 1 |  |  |  |  |  |  |  |  |  |  |
| Behaviour: forced startup under low SoC |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ 1 |  |  |  |  |  |  |  |  |  |  |  | ✓ 2 | ✓ 1 |  |  |  |  | ✓ 1 |  |  |  |  |  |  |  |  |  |
| Behaviour: charging start threshold |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✗ 1 |  |  | ✓ 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Behaviour: discharging start threshold |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ 1 |  |  |  |  |  |  |  |  |  |  | ✓ 1, ? 1 |  | ✓ 1 |  | ✓ 2 |  |  |  |  |  |  |  |  |  |  |
| Behaviour: backup mode write path | ✓ 2 | ✓ 1 | ✓ 1 |  | ✓ 1 | ✓ 1 | ✓ 4 |  | ✓ 1 | ✓ 2 | ✓ 4 | ✓ 2 | ✓ 2 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 5 |  | ✓ 3 | ✓ 2 |  | ✓ 2 |  | ✓ 21 | ✓ 1 | ✓ 1 |  |  | ✓ 2 |  |  |  | ✓ 1 | ✓ 1 |
| Behaviour: load control write path | ✓ 2 | ✓ 1 | ✓ 1 |  | ✓ 1 | ✓ 1 | ✓ 4 |  | ✓ 1 | ✓ 2 | ✓ 4 | ✓ 2 | ✓ 2 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 5 |  | ✓ 3 | ✓ 2 |  | ✓ 2 |  | ✓ 21 | ✓ 1 | ✓ 1 |  |  | ✓ 2 |  |  |  | ✓ 1 | ✓ 1 |
| Behaviour: weekend discharge enable write path | ✓ 2 |  |  |  | ✓ 1 | ✓ 1 | ✓ 4 |  | ✓ 1 | ✓ 2 | ✓ 4 | ✓ 2 | ✓ 2 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 5 |  | ✓ 3 | ✓ 2 |  | ✓ 2 |  | ✓ 20 | ✓ 1 | ✓ 1 |  |  | ✓ 2 |  |  |  |  |  |
| Behaviour: forced-charging window 2 encoding |  |  |  |  | refused 1 |  |  |  |  | refused 2 |  | refused 2 |  |  |  | ✓ 1 | ✓ 1 |  |  |  |  |  |  | ✓ 5 |  |  | ✓ 2 |  | ✓ 2 |  | ✓ 14 |  | refused 1 |  |  |  |  |  |  |  |  |
| Behaviour: EMS mode options | ✓ 2 | ✓ 1 | ✓ 1 |  | ✓ 1 | ✓ 1 | ✓ 4 |  | ✓ 1 | ✓ 2 | ✓ 4 | ✓ 2 | ✓ 2 | ✓ 1 | ? 1 | ✓ 1 | ✓ 1 |  |  |  |  |  | ✓ 1 | ✓ 5 |  | ✓ 3 | ✓ 2 |  | ✓ 2 |  | ✓ 12, ? 9 | ✓ 1 | ✓ 1 |  |  | ✓ 2 |  |  |  | ✓ 1 | ✓ 1 |
| Behaviour: feed-in ratio write |  |  |  |  |  |  |  |  | ✓ 1 | ✓ 1 |  | ✓ 2 | ✓ 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ 1 |  | ✓ 2, ✗ 1 | ✓ 1 |  |  |  |  |  |  |  |  |  |
| Behaviour: upper bound of battery_min_soc | ? 5 |  |  |  |  | ? 3 | ✓ 2 |  | ? 2 | ✓ 1 | ✓ 1, ? 2 |  | ? 1 | ✓ 1 |  | ✓ 1 | ✓ 1 |  |  |  |  |  |  | ✓ 1 |  |  | ✓ 1 |  |  |  | ✓ 10 |  | ✓ 1 |  |  |  |  |  |  |  |  |
| Behaviour: upper bound of battery_max_soc | ? 5 |  |  |  | ✓ 1 | ? 3 | ✓ 4 |  | ? 2 | ✓ 2 | ✓ 2, ? 2 | ✓ 2 | ? 2 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |  |  |  |  |  | ? 3 | ✓ 3 |  | ? 3 | ✓ 2 |  | ✓ 2 |  | ✓ 21 | ? 1 | ✓ 1 |  |  | ? 3 |  |  |  | ✓ 1 | ? 1 |
| Behaviour: upper bound of battery_max_charge_power | ? 2 |  |  |  | ✗ 1 | ? 3 | ? 16 |  |  | ✗ 2 | ? 3 | ✗ 2 | ? 2 | ✓ 1, ? 1 | ✓ 1 | ✗ 1 | ✗ 1 |  |  |  |  |  | ? 1 | ✗ 3 |  |  | ✗ 2 |  | ✗ 2 |  | ✗ 17, ? 4 | ? 1 | ✓ 1 |  |  | ? 2 |  |  |  | ✓ 1 | ? 1 |
| Behaviour: upper bound of battery_max_discharge_power | ? 1 |  |  |  | ✗ 1 | ? 3 | ? 1 |  |  | ✓ 2 | ✓ 1, ? 2 | ✗ 2 | ? 1 | ✓ 1, ? 1 | ✓ 1 | ✗ 1 | ✗ 1 |  |  |  |  |  |  | ✗ 3 |  |  | ✗ 2 |  | ✗ 2 |  | ✗ 21 | ? 1 | ✓ 1 |  |  |  |  |  |  | ✓ 1 | ? 1 |
| Behaviour: upper bound of battery_forced_charge_discharge_power | ? 2 |  |  |  | ✗ 1 | ? 1 | ? 28 |  | ? 1 | ✗ 2 | ? 4 | ✗ 2 | ? 2 | ✓ 1, ? 18 | ✓ 1 | ✗ 1 | ✗ 1 |  |  |  |  |  | ? 1 | ✗ 3 |  | ? 1 | ✗ 1, clamped 1 |  | ✗ 2 |  | ✓ 1, ✗ 20 | ? 1 |  |  |  | ? 2 |  |  |  | ✓ 1 | ? 1 |
| Behaviour: upper bound of battery_charging_start_power |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✗ 1 | ✗ 1 |  |  |  |  |  | ? 1 | ✗ 5 |  | ? 3 | ✗ 2 |  | ✗ 2 |  | ✗ 21 | ? 1 |  |  |  |  |  |  |  |  |  |
| Behaviour: upper bound of battery_discharging_start_power |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✗ 1 | ✗ 1 |  |  |  |  |  | ? 1 | ✗ 5 |  | ? 3 | ✗ 2 |  | ✗ 2 |  | ✗ 21 | ? 1 |  |  |  |  |  |  |  |  |  |

### Backup power

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Backup frequency | 5734 | read | ✓ | ? | ? | ? | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup mode code | 13075 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase A current | 5720 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase A power | 5723 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase A voltage | 5731 | read | ✓ | ? | ? | ? | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ? | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase B current | 5721 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase B power | 5724 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase B voltage | 5732 | read | ✓ | ? | ? | ? | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ? | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase C current | 5722 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase C power | 5725 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Backup phase C voltage | 5733 | read | ✓ | ? | ? | ? | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ? | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total backup power | 5726-5727 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### Control

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active power limitation *(binary_sensor)* | 13089 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Active power limitation code | 13089 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Active power limitation ratio | 13090 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| EMS mode selection code | 13050 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| External EMS heartbeat | 13080 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit ratio | 13088 h | read + watched | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Forced charging enabled *(binary_sensor)* | 33208 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging every day *(binary_sensor)* | 33209 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 1 | 33210-33213 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 1 target | 33214 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 2 | 33215-33218 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Forced charging window 2 target | 33219 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge window 1 | 33151-33154 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Weekday discharge window 2 | 33155-33158 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge *(binary_sensor)* | 33179 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge window 1 | 33180-33183 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Weekend discharge window 2 | 33184-33187 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### Everything else

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Power factor | 5035 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Power flow bitmask | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Running state | 13000 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Running state code | 13000 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Shutdown inverter when limited to 0 % power *(binary_sensor)* | 31213 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Shutdown inverter when limited to 0 % power code | 31213 h | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Start global MPP scan *(button)* | 30230 h | watched |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

### Faults and alarms

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active BDC-side faults | 13062-13063 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active BDC-side permanent faults | 13064-13065 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active DC-side faults | 13058-13059 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active alarms | 13050-13051 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active permanent faults | 13060-13061 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active system faults 1 | 13054-13055 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active system faults 2 | 13056-13057 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Any alarm *(binary_sensor)* | 13050-13051, 13068-13071, 13078-13079 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Fault reported *(binary_sensor)* | 13000, 13052-13067, 13072-13077 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### Identity and firmware

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ARM software version | 4954-4968 | read | ✓ | ✗ | ✗ | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Communication module firmware version | 13265-13279 | read | ✗ |  |  |  | – |  | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ? | – | ? | – | – | – | ✗ | – | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| DSP software version | 4969-4983 | read | ✓ | ✗ | ✗ | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Device type | 5000 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Device type code | 5000 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Firmware version | 13250-13264 | read | ✗ |  |  |  | ? |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ? | ? | ? | ? | ? | ? | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 1 | 2582-2592 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 2 | 2597-2607 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 3 | 2613-2627 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Protocol version | 4952-4953 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Serial number | 4990-4999 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

### Per phase

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Phase A current | 13031 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Phase A power | 5019, 13031 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Phase A voltage | 5019 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Phase B current | 13032 | read | ✗ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Phase B power | 5020, 13032 | read | ✗ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Phase B voltage | 5020 | read | ✗ | ✗ | ✗ | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Phase C current | 13033 | read | ✗ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Phase C power | 5021, 13033 | read | ✗ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Phase C voltage | 5021 | read | ✗ | ✗ | ✗ | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |

### Power

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BDC rated power | 5628 | read | ✓ | ✗ | ✗ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Rated output power | 5001 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Reactive power | 5033-5034 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total PV input power | 5017-5018 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total active power | 13034-13035 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### Temperatures

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Device temperature | 5008 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### The PV trackers

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Daily PV generation | 13002 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily exported energy from PV | 13005 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Export from PV 2015 | 6608-6609 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2016 | 6610-6611 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2017 | 6612-6613 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2018 | 6614-6615 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2019 | 6616-6617 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2020 | 6618-6619 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2021 | 6620-6621 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2022 | 6622-6623 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2023 | 6624-6625 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2024 | 6626-6627 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2025 | 6628-6629 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2026 | 6630-6631 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2027 | 6632-6633 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2028 | 6634-6635 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV 2029 | 6636-6637 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV April | 6599 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV August | 6603 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV December | 6607 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV February | 6597 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV January | 6596 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV July | 6602 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV June | 6601 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV March | 6598 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV May | 6600 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV November | 6606 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV October | 6605 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV September | 6604 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV this month | 5000-5001 h, 6596-6637 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Export from PV this year | 5000-5001 h, 6596-6637 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| MPPT1 current | 5012 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT1 energy | 5011-5012 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT1 power | 5011-5012 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT1 voltage | 5011 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT2 current | 5014 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT2 energy | 5013-5014 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT2 power | 5013-5014 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT2 voltage | 5013 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| MPPT3 current | 5016 | read | 0? | 0? | 0? | 0? | 0? |  | 0? | ✓ | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT3 energy | 5015-5016 | read | 0? | 0? | 0? | 0? | 0? |  | 0? | ✓ | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT3 power | 5015-5016 | read | 0? | 0? | 0? | 0? | 0? |  | 0? | ✓ | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT3 voltage | 5015 | read | 0? | 0? | 0? | 0? | 0? |  | 0? | ✓ | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | 0? | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT4 current | 5116 | read | 0? | ✗ | ✗ | 0? | ✗ |  | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | ✗ | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT4 energy | 5115-5116 | read | 0? | ✗ | ✗ | 0? | ✗ |  | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | ✗ | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT4 power | 5115-5116 | read | 0? | ✗ | ✗ | 0? | ✗ |  | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | ✗ | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| MPPT4 voltage | 5115 | read | 0? | ✗ | ✗ | 0? | ✗ |  | 0? | 0? | 0? | ✗ | 0? | ✗ | 0? | 0? | 0? | ✗ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | 0? | ✗ | 0? | ✗ | ✗ | 0? | ✗ | 0? | ✗ | 0? |  |  | 0? | 0? |  | 0? | ✓ | ✓ | ✓ |
| PV generating (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| PV generating *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| PV generation 2015 | 6250-6251 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2016 | 6252-6253 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2017 | 6254-6255 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2018 | 6256-6257 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2019 | 6258-6259 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2020 | 6260-6261 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2021 | 6262-6263 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2022 | 6264-6265 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2023 | 6266-6267 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2024 | 6268-6269 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2025 | 6270-6271 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2026 | 6272-6273 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2027 | 6274-6275 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2028 | 6276-6277 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation 2029 | 6278-6279 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation April | 6230 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation August | 6234 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation December | 6238 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation February | 6228 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation January | 6227 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation July | 6233 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation June | 6232 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation March | 6229 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation May | 6231 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation November | 6237 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation October | 6236 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation September | 6235 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation cut *(binary_sensor)* | 31211 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| PV generation cut code | 31211 h | read + watched | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| PV generation this month | 5000-5001 h, 6227-6238, 6250-6279 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV generation this year | 5000-5001 h, 6227-6238, 6250-6279 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV power limitation *(binary_sensor)* | 13018 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| PV power limitation code | 13018 h | read | ✗ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✗ | ✗ |  | ✗ |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Total PV generation | 13003-13004 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total exported energy from PV | 13006-13007 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total site PV power | 5017-5018 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### The battery

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active BMS alarms | 13070-13071 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active BMS alarms 2 | 13078-13079 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active BMS faults 1 | 13074-13075 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active BMS faults 2 | 13076-13077 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active BMS protections | 13072-13073 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active battery alarms | 13068-13069 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Active battery faults | 13066-13067 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| BMS max charging current | 5635 | read | ✓ | ✗ | ✗ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| BMS max discharging current | 5636 | read | ✓ | ✗ | ✗ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery capacity high precision | 5639 | read | ✓ | – | – | – | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | 0? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charge | 13058-13059 h, 5639, 13023 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | 0? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charge (health-rated) | 13058-13059 h, 5639, 13023-13024 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | 0? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charge (nominal) | 13058-13059 h, 5639, 13023 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | 0? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charging (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charging *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charging power | 5214-5215 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery charging start power | 33149 h | read + written + watched | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Battery current | 5631 | read | ✓ | – | – | – | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery discharging (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery discharging *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery discharging power | 5214-5215 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery discharging start power | 33150 h | read + written + watched | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Battery firmware version | 13280-13294 | read | – |  |  |  | ? |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ? | ? | – | ? | ? | ? | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge command code | 13051 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery forced charge/discharge power | 13052 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery level | 13023 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery level (nominal) | 13058-13059 h, 13023 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery max SoC | 13058 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery max charging power | 33047 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery max discharging power | 33048 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery min SoC | 13059 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery power | 5214-5215 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery power (charging positive) | 5214-5215 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery power (discharging positive) | 5214-5215 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery reserved SoC for backup | 13100 h | read + written | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | – | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery state of health | 13024 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery temperature | 13025 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Battery voltage | 13020 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily PV generation & battery discharge | 5003 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily battery charge energy | 13040 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily battery charge energy from PV | 13012 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily battery discharge energy | 13026 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Firmware version part 4 (Sungrow battery) | 2629-2643 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Total PV generation & battery discharge | 5004-5005 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total battery charge energy | 13041-13042 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total battery charge energy from PV | 13013-13014 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total battery discharge energy | 13027-13028 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### The grid

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Active grid-side faults | 13052-13053 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily exported energy | 13045 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily imported energy | 13036 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Export power | 13010-13011 | read | ✓ |  |  |  | ✓ |  | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Exporting power (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Exporting power *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit | 13074 h | read + written + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit maximum | 5623 | read | ✓ | ✗ | ✗ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit minimum | 5622 | read | ✓ | ✗ | ✗ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Feed-in limit mode code | 13087 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Grid frequency | 5242 | read | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✗ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Grid import limit | 32998 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Grid power (export positive) | 13010-13011 | read | ✓ |  |  |  | ✓ |  | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Import power | 13010-13011 | read | ✓ |  |  |  | ✓ |  | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Importing power (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Importing power *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total exported energy | 13046-13047 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total imported energy | 13037-13038 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### The house

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Daily consumed energy | 13002, 13026, 13036, and 2 more | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily consumed energy (smoothed) | 13002, 13026, 13036, and 2 more | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Daily direct energy consumption | 13017 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Direct consumption 2015 | 6429-6430 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2016 | 6431-6432 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2017 | 6433-6434 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2018 | 6435-6436 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2019 | 6437-6438 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2020 | 6439-6440 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2021 | 6441-6442 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2022 | 6443-6444 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2023 | 6445-6446 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2024 | 6447-6448 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2025 | 6449-6450 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2026 | 6451-6452 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2027 | 6453-6454 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2028 | 6455-6456 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption 2029 | 6457-6458 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption April | 6420 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption August | 6424 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption December | 6428 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption February | 6418 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption January | 6417 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption July | 6423 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption June | 6422 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption March | 6419 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption May | 6421 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption November | 6427 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption October | 6426 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption September | 6425 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption this month | 5000-5001 h, 6417-6458 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Direct consumption this year | 5000-5001 h, 6417-6458 | read | ✗ |  |  |  |  |  | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |  |  |  | ? | ✓ | ✓ |  | ✗ |  |  | ✗ | ✓ |  | ✓ | ✗ | ✓ | ✗ |  |  | ✗ | ✗ |  | ✗ | ✗ | ✗ | ✗ |
| Inverter self consumption (estimated) | 5017-5018, 13001, 13022, 13034-13035 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Inverter self consumption energy (estimated) | 5017-5018, 13001, 13022, 13034-13035 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load control mode enable code | 13011 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load control mode selection code | 13002 h | read + watched | ✓ |  |  |  |  |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  |  | ? | ✓ | ✓ |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power | 13008-13009 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power (corrected) | 13008-13009 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power negative (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power negative *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power positive (delayed) *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Load power positive *(binary_sensor)* | 13001 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Self-consumption of today | 13029 | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total consumed energy | 13003-13004, 13027-13028, 13037-13038, and 2 more | read | ✓ |  |  |  | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Total direct energy consumption | 13018-13019 | read | ✓ |  |  |  | ✗ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |

### The meter

| Entity | Register | Diagnosis | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 | 39 | 40 | 41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Meter active power | 5601-5602 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Meter channel 2 phase A active power | 13202-13203 | read | – |  |  |  | – |  | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |  |  | – | – |  | – | – | – | ✓ |
| Meter channel 2 phase B active power | 13204-13205 | read | – |  |  |  | – |  | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |  |  | – | – |  | – | – | – | ✓ |
| Meter channel 2 phase C active power | 13206-13207 | read | – |  |  |  | – |  | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |  |  | – | – |  | – | – | – | ✓ |
| Meter channel 2 total active power | 13200-13201 | read | – |  |  |  | – |  | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |  |  | – | – |  | – | – | – | ✓ |
| Meter phase A active power | 5603-5604 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Meter phase A current | 5744 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |
| Meter phase A voltage | 5741 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |
| Meter phase B active power | 5605-5606 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Meter phase B current | 5745 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |
| Meter phase B voltage | 5742 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |
| Meter phase C active power | 5607-5608 | read | ✓ | ✓ | ✓ | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |  |  | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ |
| Meter phase C current | 5746 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |
| Meter phase C voltage | 5743 | read | 0? | ? | ? | ? | ✓ |  | 0? | 0? | 0? | ✓ | 0? | ✓ | 0? | 0? | 0? | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | 0? | ✓ | 0? | 0? | ✓ | 0? | ✓ | 0? | ✓ | 0? |  |  | 0? | 0? |  | 0? | 0? | 0? | 0? |

## SG string inverters

An SG has one setting, *Power limit* (registers 5007 h and 5008 h), offered
only where a write was watched limiting the output. Everywhere else it is a
reading. An SG reports no firmware string of its own, so the type code counts
with the ARM and DSP versions.

| Model | Type code | ARM | DSP |
| --- | --- | --- | --- |
| SG15RT | `0x2435` | `LCD_BERYL-S_V11_V01_A` | `MDSP_BERYL-S_V11_V01_A` |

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

- **SBHBCU-S, dongle** (22011.04.07, 22011.04.08+32, 22011.04.09, 22011.04.10, 22011.04.11): nothing differs.
- **SBRBCU-S, direct** (22011.01.21, 22011.01.27, 22011.01.30): nothing differs.
- **SBRBCU-S, dongle** (22011.01.21, 22011.01.27, 22011.01.27+24, 22011.01.30, 22011.01.30+44): nothing differs.

### Columns

| Column | Platform | Firmware | Link | Models | Diagnoses | Integration |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | SBHBCU-S | 22011.04.07 | unit 2 (dongle) | SBH250 | 1 | 0.1.0a15 to 0.1.0a24 |
| B2 | SBHBCU-S | 22011.04.08+32 | unit 2 (dongle) | SBH300 | 1 | 0.1.0a15 to 0.1.0a24 |
| B3 | SBHBCU-S | 22011.04.09 | unit 2 (dongle) | SBH100, SBH200 | 8 | 0.1.0a29 to 0.1.72 |
| B4 | SBHBCU-S | 22011.04.10 | unit 2 (dongle) | SBH150 | 1 | 0.1.87 to 1.0.11 |
| B5 | SBHBCU-S | 22011.04.11 | unit 200 (cable) | SBH100, SBH400 | 5 | 0.1.73 to 1.1.0 |
| B6 | SBHBCU-S | 22011.04.11 | unit 2 (dongle) | SBH100, SBH150, SBH200, SBH250, SBH300, SBH400 | 15 | 0.1.0a3 to 1.0.11 |
| B7 | SBRBCU-S | 22011.01.21 | unit 200 (cable) | SBR096 | 2 | 0.1.0a25 to 1.0.11 |
| B8 | SBRBCU-S | 22011.01.21 | unit 2 (dongle) | SBR096 | 1 | 0.1.0a25 to 0.1.0a27 |
| B9 | SBRBCU-S | 22011.01.27 | unit 200 (cable) | SBR096, SBR128, SBR256 | 5 | 0.1.0a11 to 1.1.0b1 |
| B10 | SBRBCU-S | 22011.01.27 | unit 2 (dongle) | SBR096 | 3 | 0.1.0a11 to 0.1.86 |
| B11 | SBRBCU-S | 22011.01.27+24 | unit 2 (dongle) | 32 kWh, no single model | 1 | 0.1.0a15 to 0.1.0a24 |
| B12 | SBRBCU-S | 22011.01.30 | unit 200 (cable) | SBR064, SBR096, SBR128, SBR160, SBR192, SBR224, SBR256 | 51 | 0.1.0a11 to 1.1.0b1 |
| B13 | SBRBCU-S | 22011.01.30 | unit 2 (dongle) | 38.4 kWh, no single model, 38.6 kWh, no single model, 44.8 kWh, no single model, SBR096, SBR128, SBR192, SBR224 | 25 | 0.1.0a13 to 1.2.0b2 |
| B14 | SBRBCU-S | 22011.01.30+44 | unit 2 (dongle) | SBR192 | 1 | 0.1.0a15 to 0.1.0a24 |
| B15 | SBSBCU-S | 22011.05.03 | unit 2 (dongle) | 15.36 kWh, no single model | 2 | 0.1.73 to 0.1.86 |

Left out, with a battery firmware but no pack reading, or no battery firmware:

- `sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-lan`
- `sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-wlan`
- `sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan`
- `sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan`
- `sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan`
- `sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan`
- `sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-winet`
- `sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2`
- `sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan`
- `sh10rt-v112-3p-thesimplez-anon-558035-battery-sbr128-meter-direct-lan`
- `sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet`
- `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-thirdparty-meter-direct-lan`
- `sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan`
- `sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan`
- `sh15t-b000v000p067-3p-code-imstillalive-anon-072415-battery-unknown-meter-logger`
- `sh15t-b000v000p071-3p-fullhd23-anon-084843-battery-unknown-winet-lan`
- `sh25t-b000v000p067-3p-code-imstillalive-anon-928537-battery-unknown-meter-logger`
- `sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan`
- `sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan`
- `sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan`
- `sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2`
- `sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan`
- `sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan`
- `sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan`
- `unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan`

### Entities

| Entity | Register | Diagnosis | B1 | B2 | B3 | B4 | B5 | B6 | B7 | B8 | B9 | B10 | B11 | B12 | B13 | B14 | B15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pack voltage | 10741 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack current | 10742 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack temperature | 10743 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack level | 10744 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pack state of health | 10745 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total pack charge energy | 10746-10747 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Total pack discharge energy | 10748-10749 | read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Highest cell voltage | 10757 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Lowest cell voltage | 10759 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Cell voltage spread |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Warmest module temperature | 10761 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Coolest module temperature | 10763 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module with highest cell |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Highest cell number |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module with lowest cell |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Lowest cell number |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Warmest module |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Coolest module |  | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 1 highest cell voltage | 10765 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 1 lowest cell voltage | 10773 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 2 highest cell voltage | 10766 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 2 lowest cell voltage | 10774 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 3 highest cell voltage | 10767 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 3 lowest cell voltage | 10775 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 4 highest cell voltage | 10768 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 4 lowest cell voltage | 10776 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 5 highest cell voltage | 10769 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 5 lowest cell voltage | 10777 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 6 highest cell voltage | 10770 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 6 lowest cell voltage | 10778 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 7 highest cell voltage | 10771 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 7 lowest cell voltage | 10779 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 8 highest cell voltage | 10772 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| Module 8 lowest cell voltage | 10780 | read | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | – | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
