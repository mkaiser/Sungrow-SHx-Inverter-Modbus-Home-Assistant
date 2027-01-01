---
type: concept
title: The capability test's restore
tags: [capability-test, restore, safety]
created: '2026-10-29'
---

# The capability test's restore

What the [capability test](capability-test.md) changes, it puts back. These rules
exist so that a house is never left changed without anyone knowing.

- **The restore is never budgeted, never deadlined and never skipped.** Every
  early exit goes through it, and **no number of cancellations cuts it short**:
  one shield absorbs every one until the restore is done, then passes the
  cancellation on, so a run cancelled in its restore does not go on into a
  restart (`src/sungrow_modbus/shield.py`, which the inverter's engine, the
  documented-device engine and both wallbox tests await their restores through). **In Home Assistant
  the run holds the connection itself.** The restore writes through the
  entry's shared Modbus connection, which core closes for good when its last
  holder lets go, and an entry lets go first thing when it unloads or reloads
  (an options change included), before the run's task is even cancelled. So
  every writing run and every repair takes a hold of its own that is tied to
  no entry, for as long as it holds the controls
  (`write_owner.async_test_owns_writes`); the setup that follows an unload
  waits until it is let go (`write_owner.run_holds`), because entities set up
  meanwhile could write into the restore. A reload ten writes into part B
  puts every word back (`tests/test_capability_test_closed_link.py`; on the
  code before, one stayed changed). **That hold must name the link exactly as setup did**: core refuses a second holder
  whose settings differ, and a wallbox entry stores no TLS setting, so a run that worked the link out by itself asked for
  plain TCP on 516 and every wallbox test and repair was refused before its first write (1.0.10; seen at
  [gerd](../entities/installation-gerd.md)). Both now ask `links.link_of`
  (`tests/test_wallbox_entry.py`; not yet watched on a real wallbox). **Home Assistant's stop is the limit**:
  core closes every connection then, whoever holds it. A shutdown job asks
  **every** writing run to end and waits for it, and core gives shutdown jobs 20 s together
  (`STOPPING_STAGE_SHUTDOWN_TIMEOUT`): the inverter's run and the documented engine's (SG, iHomeManager)
  end at once (`request_stop` in `capability_test/base.py` and `capability_test/documented.py`),
  the check under way ending its watch without a verdict and going back first; each wallbox run is cancelled, its own task, so its
  shielded restore runs on the link still open (`_cancel_this_run` in
  `custom_components/sungrow_modbus/wallbox_capability_test.py`). A stopped inverter's start is sent in a
  job of its own (`_arm_shutdown_guard`). What had not gone back by then -- a wallbox's charge watched for
  a minute or two, a link that drops in those seconds -- stays in the snapshot and becomes the repair at the next
  setup (`custom_components/sungrow_modbus/capability_test.py`, `tests/test_sg_capability_test.py`,
  `tests/test_wallbox_capability_test_ha.py`, `tests/test_wallbox_managed_ha.py`). **Watched on hardware**
  ([two stops](../sources/mkaiser-ha-stop-mid-run-2027-01-01-summary.md)): while the check's watch still ran on after
  the stop, the 20 s passed with nothing put back and the battery stayed on a 1250 W forced charge until the
  repair, which the next start raised and which took 4.6 s; with the watch ending on the stop, Home Assistant
  was gone after 2.8 s with everything back. A failed snapshot
  save during the restore is logged and the restore goes on. **Seen on hardware**: *Diagnosis: stop* pressed
  60 s into part B, after six settings had been written and during the forced
  charge probe, put all seventeen back with zero mismatches in about 50 s,
  dropped the snapshot store, released the owner's controls and started no
  restart ([the run](../sources/mkaiser-stop-mid-run-2026-11-17-summary.md)).
  Before that only the simulator had seen a stop.
- **The snapshot is flushed before the first write**: beside the script from
  the CLI, and in Home Assistant's own store from the integration. Both
  drivers remove it only once everything is back **and read back**. A dry run
  writes none, and `--restore` removes the file it restored. A leftover
  snapshot on the next setup becomes a repair. **No snapshot file for a day
  means no writes that day.**
- **The scripts replace a snapshot whole, never rewrite it in place** (`save_file` in
  `device-diagnosis/scripts/python/probe.py`): it is saved again before each write, and a full disk or a power cut in the
  middle of a rewrite would lose the only record of the house's settings (`tests/test_capability_test_cli.py`).
- **A result that cannot be merged into a diagnosis never hides exit 5**: the run says it was not merged, and the restore
  command and the exit code stand.
- **A save that fails stops the write, and takes its mark back.** The register or the stop it was to precede is not
  sent, so it is not listed as changed and no stopped device is reported (`_touch` in `capability_test/base.py` and
  `documented.py`, `_write` in `wallbox/managed_test.py`; `tests/test_documented_capability_test.py`).
- **A lost answer to a wallbox's stop, or to an offer over its rating, is undone at once**, not at the end of the run:
  it may have landed, and a car left stopped falls asleep (`wallbox/capability_test.py`).
- **A standalone wallbox's output current (21203) can go back minutes after the write**, so a word written and not yet read
  back is watched for up to ten minutes before it is exit 5, and is back once two looks in a row, 30 s apart, read it. With
  the car unplugged the wallbox holds 0 whatever is written, and that counts as back (`_current_back_late` in
  `wallbox/capability_test.py`; [the runs that raised the alarm](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)).
- **A standalone run's snapshot on a wallbox an inverter manages now leaves 21203 to the inverter**: one uncoupled for the
  run and coupled again since has its output current written by the inverter every few seconds, so the snapshot's word
  never read back and the repair could not come down (gerd's, open from 2026-11-29 to 2026-12-25). The rest of the
  snapshot goes back as before (`async_put_back` in `custom_components/sungrow_modbus/wallbox_capability_test.py`,
  `tests/test_wallbox_repairs.py`; [the repair that failed](../sources/sites-preview-update-2026-12-25-summary.md)).
- **A wallbox's start/stop register that read 1 (stop) while a car charged is left at 0 (start)**: it holds the last command,
  the car had started by itself, and the 1 written back would stop it. It goes back once the car is unplugged
  (`_restore_start_stop` in `wallbox/capability_test.py`; [21212 at 1 while charging](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)).
- **Where a wallbox's charge was stopped, the register back is not the house back.** Both wallbox tests then watch the car
  that was charging: charging again within a minute and for a minute more, the start written once more if not
  (`async_charge_is_back` in `wallbox/capability_test.py`). A car that stays off is exit 5 and the repair, with the snapshot
  kept; one unplugged meanwhile, by the control pilot, is no alarm. Seen on hardware for the managed test only
  ([gerd](../entities/installation-gerd.md)); the standalone one is proven with synthetic tests.
- **The clock goes back by its offset, not its words.** The snapshot keeps [5000-5005](../entities/register-5000-to-5005.md)
  as `system_clock_offset`, seconds from UTC, because the time it held has passed when the restore runs; a repair hours later
  writes what that offset gives then (`src/sungrow_modbus/capability_test/clock_steps.py`, `tests/test_inverter_clock.py`).
- **A restore writes the snapshot's raw word, and checks it by raw read.**
  Writing the *value* back goes through the scale under test, which can leave
  a register a decade off. The scaled write is only the fallback, for
  firmware that multiplies the raw word too ([register 13074](../entities/register-13074.md)).
- **No check writes what the snapshot does not hold.** A control left out of it, because its reads did not agree or
  it did not answer, is written by nothing: `_write` and `_write_word` refuse it, and a check that needs it as a
  helper (EMS mode and the command for a forced charge, 13087 for the export limit) is left out with a note. Only the
  start word, the heartbeat 13080 and the global MPP scan are exempt (`NEVER_SNAPSHOTTED` in `capability_test/probes.py`). The restore itself
  is never held off (`_withheld` in `capability_test/base.py`, `tests/test_capability_test_snapshot.py`).
- **One field's error does not end the restore.** An exception nobody expected is logged with its traceback, that field
  is reported as not restored, and the rest still go back (`_restore_field` in `capability_test/restore.py`).
- **One word goes back as its equivalent.** [Register 13017](../entities/register-13017.md)
  holds 0 from the factory on every SH-RT, refuses 0 with exception 0x04, and treats 0 as off;
  the restore writes `0x55` (off), checks it by raw read, and says so in its row. The pair is
  `RESTORE_EQUIVALENT` in `capability_test/probes.py`, and nothing else is restored as
  anything but the snapshot's word.
- **A control the owner sets after a run replaces that register's entry in the
  leftover snapshot.** The owner's value is the one the house should keep, so
  the inverter's snapshot drops the field and a managed wallbox's takes the
  owner's word, with the charge left off where the owner switched it off. A
  write whose answer was lost counts too, since it may have landed; a refusal
  does not. While a run writes, the owner's controls refuse, before anything is sent and again right before
  each write (`WritingEntity._async_send`, `tests/test_half_applied_writes.py`), a cluster member's
  while another member's run writes too, so this happens only between a run
  that did not finish and its repair (`custom_components/sungrow_modbus/write_owner.py`,
  `tests/test_write_owner.py`; the maintainer's decision of 2026-11-15, in
  `doc/architecture.md`).
- **The leftover is a change log, and the repair works only from what is left in it.** It holds only
  what the run may still have changed (`Snapshot.narrowed`: the fields in `moved`), and a field leaves
  it once a restore put it back and checked it, both at the end of a run and in each repair
  (`async_keep_unrestored` in `custom_components/sungrow_modbus/capability_test.py`). Pressing the
  repair again tries only the rest, in the restore's own safe order. What the device still refuses is
  offered as *Try again* or *Keep the current value*; keeping is the owner's decision, as setting the
  control is, and takes the field out of the leftover. A possibly stopped inverter keeps the issue up.
  A snapshot saved before `moved` was kept is offered whole. A leftover whose run moved nothing -- saved
  before the first write, or only ever sent its own words -- is no leftover: it is dropped when read
  (`async_leftover`), where it used to raise an empty repair and hold every later run off for good.
- **A restore is a statement about where the register is**, not about
  whether a write succeeded. **Over a confirmed cable** it reads before it
  writes, so a register that held its value throughout is never reported
  unrestored. Only a read that answered counts: after a lost one the component still holds an older value, which says
  nothing about the register.
- **Through a dongle it always writes**, because the read is the
  [WiNet-S](../entities/device-winet-s.md)'s stale cache: a write that had
  landed read as "already holding its original value" and was never undone.
  That left a forced-charging window at [gerd](../entities/installation-gerd.md)
  between the [2026-11-01 dongle run](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-2-summary.md)
  and the [next cable snapshot](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-3-summary.md).
  There an accepted write is the evidence, but for a word taken from the dongle's block (below), and 13074 goes out at its measured
  factor alone (`src/sungrow_modbus/capability_test/restore.py`,
  `tests/test_capability_test_restore.py`). The same holds where the transport is unknown: that is not a cable.
- **The managed wallbox's restore writes back every word the run wrote**, whatever the inverter's block reads, for
  the same reason: a user current that landed and lost its answer would read as still original through a stale
  readback and stay in the house. The mode the user current needs is set, not read. A word the run never wrote
  goes back only where it reads changed (a mode change ends the session, so charging can be off untouched). Whether
  a dongle caches this block is unmeasured (`_restore_once` in `src/sungrow_modbus/wallbox/managed_test.py`,
  `tests/test_wallbox_managed_test.py`).
- **13074's factor is saved in the snapshot** (`Snapshot.export_write_scale`) before the first limit goes out at it, so
  a repair or `--restore` knows it. **Where no factor is known, no check writes 13074 at all**: 500 W written
  back on a multiplying firmware stores 5000 W without an exception, and a dongle's readback cannot show it
  (`_export_limit_unsafe` in `capability_test/readback.py`). The restore is the one writer that may try both words, the
  snapshot's and its tenth, because it knows where the register has to end (`_write_back` in
  `capability_test/restore.py`).
- **It puts back only what the run touched, and names what someone else changed.** Over a cable, a field the run never wrote
  that reads something other than the snapshot is left as it is; its row carries `changed_elsewhere` and the report a note
  (`_untouched` in `capability_test/restore.py`; the maintainer's decision of 2026-12-21). Before, an automation's change during a
  run was undone and called restored, as most likely at peter-sm
  ([the run](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23-summary.md)). The registers do not say who changed it: an inverter moving
  one of these settings as a side effect of another write would be left changed and named too. None is known to.
- **Through a dongle that rule keeps an old figure out as well.** The snapshot
  there is the same cache, and the dongle snapshot of 2026-11-01 held a window
  the cable had already put back, so writing every snapshot word would put an
  older figure over the real one. The snapshot records each field the run
  writes, refused writes included, and flushes that **before** the write
  (`Snapshot.touched`). A register the run did write goes back to the word the
  dongle reported, which is wrong only if it was changed over another path
  since the dongle last read it.
- **Through a dongle a control is snapshotted only where its reads agree**: the register alone, inside the dump's
  block, and inside the control's own component, each starting on another register. The block held the cable's word
  everywhere at two houses ([the comparison](../sources/dongle-read-framing-2026-12-19-summary.md)). One that differs
  is left out and named (`_agreed_word` in `src/sungrow_modbus/capability_test/preflight.py`). A block lost or busy is
  asked again; where it never answers, the control is left out too, with a reason of its own (`UNCHECKED`): the other
  two reads can both start on registers the dongle answers itself and agree on one wrong word, which is not always 0.
  **One disagreement is settled**: through a link the transport check named a dongle, a lone read of 0 against a block
  and a neighbours' read agreeing on another word. The block's word is the snapshot's, the run lists it in
  `conditions.words_from_block` (each with its lone and its block word) and the snapshot in `from_block`, and the restore
  writes it and counts it back only once the component's block and the dump's block both read it again, never by the
  write taken and never alone, which is the dongle's copy (`_block_holds` in `capability_test/restore.py`); a repair
  reads `from_block` from the saved snapshot. A lone read that is not 0, block and neighbours apart, or a transport not
  known to be a dongle stays two answers (the maintainer's decision of 2027-01-01, on the cable holding the block's word
  wherever the two differed at gerd and bar12, and an MG6RL's WiNet-S2 reading 33208 as 85 in a block and 0 alone;
  `tests/test_capability_test_block_word.py`). Whether a block read straight after a write through a dongle gives the
  new word is not measured: if it does not, such a field ends in exit 5 and a repair, not in a silent restore.
  Before that, at
  [bar12](../entities/installation-bar12.md) the snapshot read 33210-33214 as 0 while the cable held 13:25-13:50,
  59 %; the charge window check wrote them, the restore wrote 0, and the report said every setting was back. The same
  dongle gave the real words to a read starting below 33208
  ([the run](../sources/bar12-tls-516-capability-test-2026-12-19-summary.md)).
- **Seen whole on hardware**: at bar12, with that comparison in place, a run through the WiNet-S alone wrote 26 settings
  back and left 20 alone, and over the cable all 487 holding words were as before but the clock
  ([the run](../sources/bar12-restore-through-dongle-2026-12-19-summary.md)). Not seen: a WiNet-S2.
- **Through a dongle it leaves alone what was only ever sent its own word.** A refusal there proves nothing,
  but a register given back the word the snapshot found is unchanged whether the write landed or not. The
  snapshot records, before each write, every field sent any other word (`Snapshot.moved`); an unknown word and
  every write to [13074](../entities/register-13074.md), whose firmware may multiply even its own word, count as
  other. At [Omar's](../entities/installation-omar.md) SH10T on P041, [33209](../entities/register-33209.md)
  refused the run's write of 1, the word it held, then five restores of 1: an exit 5 and a repair that could not
  clear, for a register the run could not have moved.
- **The documented-device engine sends only a word that changes the device** (an SG, an iHomeManager, a
  Logger: `capability_test/documented.py`). A write of the word the snapshot found is not sent and the check
  goes on without it, so every control it touched was moved and it needs no `moved` of its own.
- **A leftover is never written at setup, a possibly stopped device included.** The start goes out the moment
  the restore begins and again every 60 s; if Home Assistant stops before the device is seen running, the
  leftover keeps `stopped_at` and the next setup raises the repair as an error, "may still be stopped", whose
  press sends the start again (`custom_components/sungrow_modbus/repairs.py`).
- **An inverter not seen running again is left changed, with every setting back.** Home Assistant keeps the
  leftover, raises that repair at the end of the run and ends auto repeat, as for a setting that did not go back.
  The repair goes by itself, or keeps only its settings, once a poll reads a running state: after dark with an
  empty pack an inverter may wait in Standby for the sun. Only a poll that read the state counts, not a value kept
  through a lost read or a paused poll (`async_watch_stopped` in
  `custom_components/sungrow_modbus/capability_test.py`, `tests/test_capability_test_repairs.py`).
- **A snapshot field this version does not know is not restored, and says so.** A leftover saved under a
  name the code no longer has gets a not-restored row and exit 5, since there is no register to write it to;
  one the snapshot's change log shows was never written is only named in the report (`_async_restore` in
  `src/sungrow_modbus/capability_test/restore.py`, `tests/test_capability_test_restore.py`).
- **Every documented control is restored by readback.** The documented engine has no control it writes
  without reading it back: a restore is read twice on the one connection, the second answer kept, and
  counts only when that is the snapshot value (`_held` in `src/sungrow_modbus/capability_test/documented.py`).
- **A control left out as unrestorable is written by no check.** At Omar's the upper-bound check still offered
  1550 W to 33047 and 33048, which preflight had left out for holding 15000 W and 5000 W above a 1450 W live
  ceiling; the refused write made them touched, and the restore failed five times each to put back a value the
  device does not take.
- **A stop whose answer was lost still gets its start.** A lost answer is not a
  "no" ([a failed read is not a refusal](failed-read-is-not-refusal.md)): the
  start goes out and the inverter has to be seen running, or it is exit 5
  (`capability_test/restore.py`, `_restart`). Only a stop refused over a cable
  is taken as nothing stopped: through a WiNet-S a 0x04 settles nothing
  ([busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md); gerd's
  dongle refused a stop it had carried out two days before), so there the start
  goes out as well (`tests/test_capability_test_restart.py`,
  `test_a_stop_a_dongle_refused_still_gets_its_start`). **A cancellation while the stop waits for its answer is a
  lost answer too**: `stopped_at` stays set, so Home Assistant keeps the repair that starts it and the terminal exits
  5; only the saves before the stop, when nothing has gone out, clear it. The inverter's engine cleared it there
  before, so a reload at that moment could leave an inverter stopped with no repair; it now does as the documented
  engine's `_start_stop` did (`test_a_cancellation_while_the_stop_is_on_the_wire_keeps_it_marked`). The documented engine (SG,
  iHomeManager) does not know its transport, so there every refused stop gets its start, which is one harmless
  write on a device that never stopped, and the control leaves the snapshot only once the device was seen running;
  a 0x04 on a write counts as a lost answer, not a refusal, but on an iHomeManager, which answers for itself
  and refuses that way (`Table.own_failure_answer` in `capability_test/documented.py`,
  `tests/test_documented_capability_test.py`). Whether a WiNet-S caches an SG's 5006 to 5008 is unmeasured: that
  engine's readbacks are trusted as read.
- **A snapshot that cannot be saved is reported as itself, not as a lost link.** Every save goes through a
  wrapper that turns whatever the caller's store raised into `SnapshotNotSaved` (`capability_test/base.py`),
  so a full disk is told from a dropped link by where it came from, not by its type: both raise `OSError`, and
  a full disk read as "the run ended on a lost link". The checks stop, the restore runs, the run exits 1 with
  `snapshot_not_saved` in its conditions and no restart; the block names the error without its path, the log
  with it. A save that fails before the first write means no write
  (`tests/test_capability_test_store_failure.py`). Core's `Store` raises
  nothing on a full disk: it logs a `WriteError` and returns, and while Home Assistant stops it only schedules the
  write. So every driver reads the snapshot back from the disk after saving it and raises where it is not there
  (`custom_components/sungrow_modbus/snapshot_save.py`, `tests/test_snapshot_save.py`).
- **A run that ended on a lost link is not followed by the restart check.** The stop word would go out over the
  link that has just failed the run, and an inverter stopped over a link that drops again stays stopped until it
  returns (`src/sungrow_modbus/capability_test/engine.py`, `tests/test_capability_test_restart.py`).
- **The restart is not blamed for a failed restore.** Whether the settings
  survived the restart is judged only on the fields the restore put back: one it
  could not was already changed before the stop (`_restart`, from
  `last_restores`).
- **A check puts back what it sent, not what answered.** The readback walk, the
  lift of 13087 for 13074's probe, window 2 and the upper bounds each put the
  snapshot's word back straight after their own write, whether or not the
  write answered: one whose answer was lost may have landed, and would
  otherwise sit in the house through every check before the final restore
  (`capability_test/readback.py`, `_put_back` gated on `Snapshot.moved`;
  `capability_test/writepath.py`; `tests/test_capability_test_writepath.py`).
- **13074's scale probe puts 13087 back on every path**: the lift of feed-in
  limitation sits inside the `try` whose `finally` restores it, and its put-back
  tries on past a lost read (`hybrid_inverter/export_scale.py`).
- **13087 goes back after 13074.** On B001 firmware 13074 ignores every write
  while feed-in limitation is off ([register 13074](../entities/register-13074.md)),
  so a run that lifted the mode puts the limit back while the mode is still on
  (`RESTORE_AFTER_EXPORT_LIMIT` in `capability_test/restore.py`). The order
  is the forced-charge command, EMS mode, PV cut and the forced-charging enable
  first, then the rest, then 13087, then the state-of-charge pair in whichever
  order never crosses (`capability_test/restore.py`).
- **A restore on its own measures the transport first.** `--restore` and
  Home Assistant's repair run with no preflight, and the default is a cable.
- **A restore that depends on a credential which can expire mid-run is not a
  restore.** The shipped test is immune: it writes over its own Modbus
  connection and holds nothing that expires. A one-off watch driving Home
  Assistant is not -- a token held from the start expired 29 minutes in, every
  restore attempt came back HTTP 401, and
  [register 13017](../entities/register-13017.md) stayed on for 50 minutes
  past the watch's end until a person put it back
  ([the watch](../sources/mkaiser-forced-startup-left-on-2026-11-17-summary.md)).
  Such a watch presses through `scripts/dev/ha_watch.py`, which mints its
  credential at the moment of restoring and never holds one.
- **Exit 5 is the one code meaning a house is left changed.** It can also be a value held by something else: at
  [swo14](../entities/installation-swo14.md) a cluster slave's 13050 read 2 through five restore writes while the
  host's run was under way, and 0 six minutes later ([the run](../sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-2-summary.md),
  a slave's 13050 [follows the master's](../queries/does-a-cluster-slave-mirror-the-masters-ems-mode.md)). Home Assistant refuses a second
  run in a cluster, and the other members' controls while one runs (`custom_components/sungrow_modbus/write_owner.py`); the Site's
  one Start runs the members' extended tests one after another (`custom_components/sungrow_modbus/site_diagnosis.py`); from a terminal, test one inverter at a time.
- **A run the owner stops raises its repair at once** when its restore left something changed, for the
  wallbox's, the managed wallbox's and the documented devices' runs alike, and the documented driver saves
  the restore's own result first, so the repair lists only what is still out. A CLI interrupt exits 5 only
  while a snapshot is on disk, and a `--restore` whose inverter is not seen running keeps its snapshot and
  exits 5.
- **From a terminal, Ctrl+C cannot cut a restore short.** `asyncio.run` raises `KeyboardInterrupt` inside the
  loop on the second Ctrl+C, which no shield absorbs. The scripts' runner (`run` in
  `device-diagnosis/scripts/python/probe.py`) installs its own handler: the first Ctrl+C cancels the run once,
  every later one only prints "restoring, please wait". The finished restore, not the cancellation, then decides
  (`interrupted`, same file): where everything went back the snapshot is removed and the interrupt ends without
  exit 5; a `--restore` is shielded the same way. A kill from outside (SIGTERM, a closed terminal) is not caught:
  the snapshot stays on disk for `--restore` (`tests/test_probe_interrupt.py`,
  `tests/test_wallbox_capability_test_cli.py`). At a question the runner's handler is swapped out: every
  prompt goes through `prompt` in `device-diagnosis/scripts/python/probe_asking.py`, which puts Python's own
  handler in for the `input()`, so a Ctrl+C there raises at once (under the runner's it waited for Enter) and
  the run ends cancelled, nothing written. Safe because no prompt comes while a restore is owed: each comes
  before its run's first write, or, for a second device in the diagnosis, after the first device's test has
  returned with its restore done.
- **A repair lists what is still changed, in all three Home Assistant drivers.** The inverter's narrows its stored
  snapshot after each restore. The documented one (SG, iHomeManager) keeps what a restore of a leftover could not put
  back in place of the leftover (`async_put_back` in `custom_components/sungrow_modbus/documented_capability_test.py`).
  The wallbox's keeps every touched register, because its restore's order depends on which were written together (a
  phase is never switched under load), and records beside them which a restore has put back (`back`); the repair lists
  the rest (`still_changed` in `custom_components/sungrow_modbus/wallbox_capability_test.py`,
  `tests/test_wallbox_repairs.py`, `tests/test_sg_capability_test.py`).
- **`--export-scale` keeps no snapshot, so its write is remembered instead.** The probe tells its caller just
  before the first write what 13074 and 13087 held (`on_write` in
  `src/sungrow_modbus/hybrid_inverter/export_scale.py`). An interrupt or a lost link after that is exit 5 with
  both values to check by hand; a probe that returned has read both back, and its `left_changed` decides. A
  simulator's answer is refused a merge (`tests/test_capability_test_cli.py`).
- **A snapshot that cannot be read is exit 5 too**: `--restore` given a damaged file writes nothing, keeps the
  file and says so, since the file's existence is what says a house may be changed. The same for both wallbox
  tests, whose restore ended in a traceback there (`probe.unreadable_snapshot` in
  `device-diagnosis/scripts/python/probe.py`, `tests/test_wallbox_capability_test_cli.py`,
  `tests/test_wallbox_managed_test_cli.py`).
- **A snapshot that cannot be saved before the restart's stop costs the restart, not the report**: no stop is
  sent, the run says why, and what it measured and restored is still reported
  (`_restart` in `src/sungrow_modbus/capability_test/restore.py`, `tests/test_capability_test_restart.py`).
- **A failed restore is logged with its traceback** (`_LOGGER.exception` in
  `repairs.py`). It is the only record of why somebody's inverter still
  carries a test's values.
- `--restore <snapshot>` is the way out of a run that died halfway. It reads
  identity and the battery settings only (`fast_holding`, where the min/max SoC pair is ordered
  from), never the full poll and its minutes of back-off; one that cannot reach the device exits 5,
  keeps the snapshot and prints the command to repeat
  (`device-diagnosis/scripts/python/sungrow_capability_test.py`, `_restore_run`).
