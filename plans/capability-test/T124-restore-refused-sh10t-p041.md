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
- 2026-11-30: item 1 built, uncommitted, awaiting the maintainer's review. Not "every write refused means
  untouched" -- through a WiNet-S a refused write has landed (gerd) -- but the narrower, transport-proof
  rule: a field the run sent only its own snapshot word is left alone by a dongle restore
  (`Snapshot.moved`, `base._touch`, `restore.async_restore`). That covers run 2 (33209 was sent 1, held 1).
  Run 1's cause was a separate defect: `writepath._word` and `_ready` ignored `unrestorable`, so the
  upper-bound check wrote 33047/33048 after preflight had left them out; both now refuse.
  Item 3, from the code: the kept snapshot blocks every later start (`UnfinishedRestoreError`, auto repeat
  switches off), the repair cannot clear it, and without that block forced charge and the window end
  "could not tell" (refused with 0x04, not settled, not needing leave), so they are due on every tick at
  5-14 % with no attempt cap; plausibility checks then keep it watching with no time limit; and the
  discharge window counts as due from 200 W while its check needs 500 W.
  Item 2 and the item 3 fixes wait on the maintainer.
- 2026-11-30: the maintainer approved two item 3 fixes, both built: `ledger.MAX_ATTEMPTS` (3 runs in
  which a check ran and could not tell, or dropped, and it is no longer awaited), and the discharge
  windows due only from `STOP_BRACKET_W`. Item 2 is being redesigned as a change log: the leftover holds
  only what is still changed.
- 2026-11-30: item 2 built as the maintainer chose: the leftover is a change log (`Snapshot.narrowed`,
  `async_keep_unrestored`), cut down after the run's restore and after each repair; what is refused gets
  *Try again* or *Keep the current value*. The 13074 scale probe now marks 13074 and 13087 touched and
  moved before it writes. Omar's stored snapshot predates `moved`, so his repair lists it whole; *Keep
  the current value* on 33209 closes it.
- 2026-11-30: item 3's last two, as the maintainer decided: a behavioural write refused with an exception over a
  confirmed cable is REFUSED, an answer (`effects._bracket`); through a dongle it stays "could not tell". Auto
  repeat watching only the readings' checks switches itself off after three days (`continuous.OBSERVE_LIMIT`),
  naming what they still need. The replies to Omar are T125's.
