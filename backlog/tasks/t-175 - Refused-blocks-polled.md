---
id: T-175
title: Refused blocks polled
status: Decision
assignee: []
created_date: '2026-12-11T22:11:18Z'
updated_date: '2026-12-11T22:11:30Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
ordinal: 59000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop polling, and warning about, the blocks a device answers with exception 0x02 from the start, such as a WiNet-S refusing 2612, the history from 6196 and the SBR's cells and modules.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The report** (GalKar83, #786, 2026-12-11): an SH15T through a WiNet-S over LAN, SBH150, 0.1.68, logs on every
Home Assistant start "did not answer, its entities are unavailable" with exception 2 for sub_controller_firmware
(2612), pv_generation_history (6226), export_from_pv_history (6595) and the battery's cells (10756) and modules
(10764). Asked: expected, and could they be skipped instead of warned about.

**Traced.** Every one is a measured WiNet-S refusal (wiki `device-winet-s`, `transport-detection`, `device-sbr-battery`).
The warning is `TransitionLog._log_transitions` (`custom_components/sungrow_modbus/coordinator.py`), which warns for a
component that never answered as for one that stopped. Nothing skips a read by transport: `skipped_components`
(`src/sungrow_modbus/hybrid_inverter/device.py`) gates by firmware only, and `capabilities.py` keeps the capability
rules transport-free on purpose. So each refused block is asked again at its tier's interval (cells at the pack's),
spending reads on a dongle that has few sessions to give (wiki `contention`).

**Options** (the maintainer's choice):
1. A component that has never answered and is refused with 0x02 (an answer: wiki `failed-read-is-not-refusal`) is
   not asked again until the entry reloads, logged once at debug, its entities not created. Transport-free, works
   for any device that lacks a block. Recommended.
2. Gate by the measured path (6100 refused = WiNet-S): skip the listed components there. Reverses the
   transport-free rule, and the list goes stale when a firmware changes what a dongle forwards.
3. Only downgrade the log to debug for a component that never answered. Keeps the wasted reads.

Then a test with the real exception type, and the wiki pages above name what the integration does.
<!-- SECTION:PLAN:END -->
