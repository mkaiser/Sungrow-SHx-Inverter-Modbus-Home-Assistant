---
id: T-155
title: Forced-charging schedule gate
status: Verify
assignee: []
created_date: '2026-12-02T11:18:25Z'
updated_date: '2026-12-06T00:13:04Z'
labels:
  - capability-test
  - agent
  - firmware
milestone: m-1
dependencies: []
ordinal: 41000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the forced-charging schedule's writes are offered only on firmware where a write was watched, since every SH-T and an SH-RS refuse them.

Sungrow's protocol (V1.1.11 to V1.1.17) lists 33208-33219 for the SH-T: only MG5-12RL, SH3-10RL,
MG10-25TL and the CX are excluded, and the table allows function codes 0x03, 0x06 and 0x10.
The hardware disagrees. The capability test's forced-charging window check, across every diagnosis:

- **works** on SH-RT P020, P022 and P023 (the inverter did as it was told, cable and WiNet-S);
- **33209 refused with 0x04, every time**, on SH-T P067 (Mike Grant, 31 of 31 runs, #786), P071
  (GalKar, ra1k-0) and P041 (Omar), and on SH-RS P066 (icefest, over RS485 too).

The enable (33208) was 0x55 before every run at every house, so the refusal follows the firmware
family, not the house's state. Today the schedule's entities require only `Capability.FORCED_CHARGING`
(a read of 33208), so an SH-T owner gets a days select and window times that cannot be written.

Options: a `FORCED_CHARGING_CONTROL` entry in `CONFIRMED_ON_FIRMWARE` (P020, P022, P023) gating
the writes, as the discharge windows are; or the refusal recorded per firmware. Either way the
reads stay.

The app does set it there: a window set in iSolarCloud on Mike Grant's P067 read back in
33208-33214, in the layout the integration reads, *every day* as 1 (#786, the `-lan-2` reading).
Still unmeasured: whether a 0x10 block write of 33208-33214 is taken where 0x06 is refused, and
what *weekdays* reads. 33539 is a precedent for a register the app sets and Modbus may not write.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02 13:40 CET: the maintainer answered Mike Grant on #786, asking for the schedule set in iSolarCloud and read back by a diagnosis. Waits on that diagnosis (skill ingest-diagnoses), then the maintainer's decision.

2026-12-03 15:20 CET: Mike Grant's two read-only readings (#786, ingested: lan-2, lan-3) answer the first half. A forced-charging window set in iSolarCloud on P067 (every day, 03:00-03:30, 20 %) reads back as 33208 0xAA, 33209 1, 33210-33213 3/0/3/30, 33214 20: the block is PEARL's schedule store, in the layout InverterForcedCharging reads, and *every day* reads 1. Only Modbus's 0x06 write is refused. Still unmeasured: a 0x10 block write of 33208-33214, and what *weekdays* reads. Next: the maintainer's decision (gate the writes on CONFIRMED_ON_FIRMWARE, or try 0x10 first).

2026-12-03 15:51 CET: done, the first two steps of the plan. (1) At the maintainer's SH10RT (P020, wired) 0x10 is taken on 33209, 33208-33219 and 33151-33158, and a refused block is stored up to the refused word (.wiki/raw/mkaiser-block-writes-2026-12-03.md; house left as found). (2) The charge window check leaves 33209 alone where it reads 1, and writes it its own word by 0x06 and, refused, by 0x10 (conditions.forced_charging_days_write); tests in tests/test_capability_test_windows.py. Next: the release, then a run at Mike Grant's with the app's forced charging off, charge window allowed and skip established off (ledger.futile skips the check under auto repeat). Then the decision: offer the schedule on PEARL with the days read-only, or gate it off.

2026-12-03 18:45 CET: the change ships in 0.1.65, not 0.1.64: 0.1.64's release run failed at mypy on Home Assistant 2026.12 and published nothing. 0.1.65 is committed and tagged (fec67b3), not pushed; the maintainer posts the reply to Mike Grant on #786 after the push, with 0.1.65 in place of 0.1.64. Next: ingest his run, then decide the PEARL gate.

2026-12-04 23:29 CET: Mike Grant's run on 0.1.65 is in (#786, ingested as `-lan-4`; .wiki/wiki/entities/register-33209.md). 33209's own word refused by 0x06 and by 0x10; the check then wrote 33210 (start hour) 22 by 0x06: refused; the restore's five writes of 33210's original 3 refused too, so outcome 5 and a repair on forced_charging_start_1_hour. No Modbus write to 33209-33214 has been taken on P067 by either function code. Code consequence for the decision: after 33209's own word is refused by both, the check should not go on to write the times, since a refused time cannot be restored through a dongle and every PEARL run would end in outcome 5. Next: the maintainer's decision (gate the schedule's writes off on PEARL, days and times).

2026-12-05 00:20 CET: decided by the maintainer and built; live verification is Mike Grant's rerun on the next release. The controls need FORCED_CHARGING_CONTROL (CONFIRMED_ON_FIRMWARE: P020, P022, P023, from watched windows); every inverter answering the schedule gets read-only sensors (forced_charging_window_1/2, their targets, forced_charging_enabled, forced_charging_every_day). The diagnosis still tests the window everywhere, and stops where 33209 refuses its own word by 0x06 and 0x10. With it, features reads a 0x04/0x06 write refusal through a dongle as inconclusive. Ships with the next release; Mike Grant's rerun on it should end without outcome 5.

2026-12-06 01:13 CET: released in 0.1.66 (3fcb098, tag v0.1.66; PyPI, GitHub release and the preview mirror all at 0.1.66). Draft reply to Mike Grant on #786 asking for a rerun on 0.1.66 is with the maintainer to post. Next: ingest that rerun (skill ingest-diagnoses); it should end without outcome 5 and with no write to 33210-33214, then this task is done.

2026-12-10 10:20 CET: done. Mike Grant's rerun is in (four runs on 0.1.68, ingested as `-lan-5`): each ended in outcome 3 with every setting back, 33209 refused its own word by 0x06 and 0x10, and no schedule time was written. 33210 still reads the owner's 3, so the refused writes of `-lan-4` had changed nothing.
<!-- SECTION:NOTES:END -->
