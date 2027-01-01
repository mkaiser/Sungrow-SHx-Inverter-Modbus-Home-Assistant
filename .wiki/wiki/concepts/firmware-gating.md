---
type: concept
title: Firmware gating
tags: [firmware, capabilities, writes]
created: '2026-10-29'
---

# Firmware gating

The firmware decides what is read at all and what may be written, so it is
**read before anything decides on it**. Setup reads 2582 and then 13250
(`async_update_firmware`) before the first poll.

- `ABSENT_ON_FIRMWARE` comes from what the device **refused**, hung up on or never answered, in a committed diagnosis:
  13200 and 13250-13280 on the SH-RT's 95.03, 95.01, 51.05, 51.04 and 71.21, and on the SH-T's [PEARL-H 01.30](../entities/firmware-pearl-h-01011-01-30.md); those and 5720 for
  27 on the [SH5K-30](../entities/device-sh-k.md)'s `LCD_SH5K-30_V01_V01_U`. A timeout counts once a second reading
  repeats it with no other client on the link ([the SH5K-30's](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)).
- A component is read whole, so a block that never answers would empty the rest: 5720 to 5746 is a component of its
  own (`backup_and_meter_phases`), and an entity on a skipped component is not created (`skipped_on_firmware`,
  `src/sungrow_modbus/hybrid_inverter/device.py`).
- A firmware not measured yet learns the same while polling: a block that never answered and got nothing (timeout or
  a lost connection) three polls in a row, the inverter answering right after each, is not asked again until the entry
  reloads (`RefusalMemory.silent_components`), and a Repairs issue asks the owner for a diagnosis
  (`custom_components/sungrow_modbus/silent_blocks.py`), but not over the battery's settings where there is no battery. The table stays the fast path: a gated block costs nothing
  even once. Four firmwares were each found by a user first (95.01, 51.05, 71.21, 51.04).
- `CONFIRMED_ON_FIRMWARE` comes from a [capability test](capability-test.md) that
  **watched a write work**, never from a register merely answering.
  `test_nothing_is_confirmed_without_a_document_that_shows_it` refuses an
  entry without such a document.
  A control this device would get but for its firmware's missing entry
  (`awaiting_test`: the read answered, nothing withholds it) is named on the
  dashboard's *Results*, which asks for the extended test and links #786
  (`ws_results`, `custom_components/sungrow_modbus/websocket.py`). The clock's is named only while its check, off by default,
  is switched on (`DiagnosisRunner.awaiting_test`).
- **A device's own capability test unlocks a control on that device alone**
  (`src/sungrow_modbus/capability_test/unlock.py`): a behavioural check whose
  newest settling run is CONFIRMED, in a run that put everything back and was
  not simulated. Granted through the same `CONTROL_REQUIRES` and
  `WITHHELD_FROM` as the table; dropped with the kept runs at a firmware
  update. Only a committed diagnosis puts a firmware into
  `CONFIRMED_ON_FIRMWARE` for everyone (`doc/architecture.md`, *Decisions*).
- Both match either string exactly. **13250 can stay the same over an update**: P023 is `.95.14` and `.95.15`
  ([the reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26-summary.md)), P067 of the SH-T and of the SH-RS several builds
  (`doc/firmware_support.md`, *Columns*). An entry under 13250's name covers every build of it.
- **The ARM and DSP strings (4954, 4969) tell no SH firmware apart**: one pair per family over every committed diagnosis.
  So the kept test runs and the readings' checks go by 2582 and 13250, and the battery's and module's strings beside them (`firmware_of`, `custom_components/sungrow_modbus/capability_test.py`).
  An SG has only the ARM and DSP strings so far, so an update of one goes unnoticed; its diagnosis asks for 2582 and 13250 (`SG_BANDS`, `src/sungrow_modbus/dump.py`) to find out whether it has them.
- `doc/firmware_support.md`, *Settings*, shows the result per firmware with each control's register: ✓ W where
  the write is confirmed, *read* where the gate keeps the control a reading.
- A string that changes while polling reloads the entry. One that appears
  after reading empty does not.
- The firmware moves under an entry, so a per-device measurement such as
  [13074's write scale](../entities/register-13074.md) is stored together
  with both firmware strings it was measured on; a change in either measures
  again, and while either is unread the export limit refuses a write
  (`custom_components/sungrow_modbus/number.py`) -- except 13250 on firmware
  whose `ABSENT_ON_FIRMWARE` entry skips it (95.03, 95.01, 51.05, 51.04, 71.21, PEARL-H 01.30, the SH5K-30's): there 2582 alone is the
  identity, and the factor is stored with 13250 as None. A 13250 that only
  refused a read is not that measurement and still refuses the write.

**An SG is matched by type code, ARM and DSP together**, its table being `POWER_LIMITATION_CONFIRMED`
(`src/sungrow_modbus/string_inverter/firmware.py`): it reports no inverter firmware string, and an SG10RT and an
SG15RT read the same two ([SG-RT](../entities/device-sg-rt.md)).

Example: [register 31211](../entities/register-31211.md), where a read gives
the binary sensor and only a confirmed firmware gives the switch. The
forced-charging schedule is gated the same way: read-only sensors wherever
it answers, its controls only where a window was watched
([33209](../entities/register-33209.md)).
