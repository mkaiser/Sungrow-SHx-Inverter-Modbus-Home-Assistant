# T124 - A restore the SH10T on P041 refuses, and a repair that never clears

Omar's SH10T (`PEARL-H_B001.V001.P041`, through `WINET-SV300.001.03.P033`, evcc polling too) ran two capability
tests on 2026-11-29, both ending in exit 5
(`device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan.json`, #786).

- **Run 1 (08:55 UTC)** wrote `battery_max_charge_power` and `battery_max_discharge_power` back to the house's
  15000 W and 5000 W, and the inverter refused all five attempts with 0x04: it takes nothing above the battery's live
  ceiling (1450-1482 W at 13.8 %). The diagnosis read at 12:22 still shows 15000 and 5000, so they are most likely
  unchanged, but through a WiNet-S that is not proof. Run 2 already leaves such a value unwritten ("the house's own
  value is one the device does not take back now").
- **Run 2 (12:24 UTC)**: [register 33209](../../.wiki/wiki/entities/register-33209.md), the forced-charging days,
  refused the test's own write of 1 with 0x04, and then the restore's five writes of the original 1 the same way.
  Every write there was refused, so most likely nothing changed; the third firmware where 33209 refuses writes.
- **The owner reports** that the repair *Reset these settings* fails however often it is pressed, and that tests ran
  for up to two days without changing.

To do:

1. Make a restore whose every write to a register was refused, the test's own included, report that register as
   untouched rather than unrestored, within the rules of
   [the restore](../../.wiki/wiki/concepts/capability-test-restore.md) (hard constraint).
2. Decide what the repair says and does for a field whose original the device refuses now: today it asks for a write
   that cannot succeed. *Needs*: the maintainer's review, as T101.
3. Find why auto repeat made no progress for two days at this house.

## Status

- 2026-11-29: written at ingest; nothing started.
