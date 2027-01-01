---
id: T-127
title: Code review round
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2027-01-01T05:53:50Z'
field_updated_at:
  assignee: '2026-12-27T13:43:42.945Z'
  content: '2027-01-01T05:53:50.082Z'
due_date: '2027-01-10'
labels:
  - tooling
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Review the code unit with the oldest Last executed in `backlog/recurring/review-code.md`, every 2 weeks (skill copier-agent-workflow-review-code).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 CET: unit Hybrid inverter map reviewed (all 12 files). Fixed: resolve() carried a dead absence filter (the family table could only remove what a probe found, which resolve keeps), so it and the unused device_type_code parameter are gone, and the docstrings no longer claim the model decides anything; MG dropped from MPPT3's absence (MG7.5RL and up have three), which doc/compatibility.md published wrongly, and its intro no longer says the family 'rules out' features. Stale comments fixed: 13074's write scale by firmware (export_scale, registers), the discharge schedule 'read only' and its house count, mode 162's source, PV power limitation's diagnosis count. No ONE-SHOT markers, no literal addresses, every cited diagnosis file exists. Tests: targeted 241 passed; full make check pending. Uncommitted: the commit was refused by the auto-mode classifier, left for the maintainer.

2026-11-30 21:21 CET: committed as 4426710 after the maintainer's go; make check green (10568 passed). Also found test_pv_generation_cut.py calling the old resolve() signature, fixed in that commit. Next round: the oldest unit left, Capability test: running it.

2026-11-30 23:35 CET: unit Capability test: running it reviewed (all 8 files). Fixed: the upper-bound and window 2 checks read a lost readback as a finding (NO_EFFECT, which the ledger keeps as established), now INCONCLUSIVE; the restart's settings_survived compared every component but fast_holding from its pre-stop cache, now re-reads each snapshotted component; preflight's own-word write to an out-of-bounds control now goes through _touch like every other write (13074 counts as moved); writepath._word no longer duplicates base._write_word. Comments: DISCHARGE_SOC_FLOOR named 13058 for the min SoC (13059), restore_order's docstring described the SoC pair it does not order, a misplaced attribute docstring and a broken comment in base.py, a reference to a nonexistent T-032. Filed T-134 (Restore order: SoC pair). No ONE-SHOT markers, no dead code found. Tests: 3 new, 440 capability tests passed; make check running. Next round: Capability test: judging it.

2026-12-01 06:41 CET: unit Capability test: judging it reviewed (all 8 files). Fixed: the forced startup check read a lost 0xAA write, or a wake watched through lost reads, as NO_EFFECT (established), now INCONCLUSIVE (or REFUSED over a cable); the documented engine's start/stop read a stop watched through lost samples as NO_EFFECT, and its writes and the import limit's probe words took a busy answer (0x06) for a refusal. Revisions raised so houses measure again: forced startup 2, window 2 encoding 2, upper bounds 3 (the last two for the previous round's fix too). plausibility's history years now come from registers.HISTORY_FIRST_YEAR/HISTORY_YEARS instead of a second literal range, and SocDirection uses MAX_FAILURES; _import_limit_words writes through _write_word. Filed T-135 (One restore shield); the ledger wipe on an unknown transport is T-110 (Unknown-transport runs), already open. Tests: 6 new, 631 capability tests passed; make check next. Next round: Other devices.

2026-12-01 07:24 CET: units Other devices, Library core, Integration: setup and flows, Integration: entities reviewed (read by reviewer agents, each finding checked against the code here). Fixed: the managed wallbox test skipped its restore when the first write landed and lost its answer (gated on answered writes; now on touched, driver too); busy (0x06) no refusal in the standalone wallbox test and the SG coordinator; iHomeManager sample's unavailable markers now None; 3P3L legacy-id claim follows serves(); options flow keeps add-devices through the other-inverter question; device removal on an unloaded entry refuses; WiFi module via_device_id; unknown EV charging word writes the mode alone; window-end hour outside 0-24 unknown; dead TEXT_FIELDS, SungrowBattery.capacity_kwh, async_browse deleted; duplicated capability-test-block lookup, NEVER_PUBLISH literal, SG work-state sets, stale comments. Filed T-136 (Wallbox stop as decade), T-137 (Pack probe evidence), T-138 (Export scale key), T-139 (Owner writes and tests), T-140 (Setup checks the serial). Left for the diagnosis scripts unit: block_test's busy outcome, which shares its words with blocks.py. Next: Integration: diagnosis and capability test, Diagnosis scripts, Generators and helpers, Dev, release and CI.

2026-12-01 08:00 CET: units Integration: diagnosis and capability test, Diagnosis scripts, Generators and helpers, Dev, release and CI reviewed (reviewer agents read, each finding checked here). Every unit now has a Last executed date. Fixed: a leftover whose run moved nothing locked the capability test for good (dropped when read now); an owner's stop that left a wallbox or documented device changed raised no repair until restart; the inverter's repair restore ran with polling on; the 'not seen running' repair showed the 'registers refused' text (own text now); iHomeManager shares the SG's busy-aware nothing_answered; the CLI's --restore ignored an inverter not seen running and deleted its snapshot; Ctrl+C exited 5 with no snapshot and the diagnosis's handler read leave from args; probe units 'nothing here' on lost reads; ha_watch --restore went to :8125 whatever the note said; tag input pasted into run scripts; validate.yml without a read-only token; sync_version's script list hand-kept; make gen did not write the two review docs; the generated battery 'no' from a 0 % level alone; firmware_support missed packs on unit 2; history year range literals in four generators; stale comments and doc drift. Dead: testimony.unanswered. Filed T-141 (Release workflow order), T-142 (CI coverage and paths), T-143 (Field script restore), T-144 (Busy block outcome), T-145 (Restore without full poll), T-146 (Wallbox identify three-valued), T-147 (Generator lost reads), T-148 (Name review covers all). The managed wallbox restore fix reaches the diagnosis scripts only with a release and pin bump (they pin 0.1.61). Next round: due date, oldest unit first.

2026-12-01 15:30 CET: every task the round filed, T-134 (Restore order: SoC pair) through T-148 (Name review covers all), is done and archived. T-149 (Pack evidence follow-ups) is still open: T-137 (Pack probe evidence)'s fix raised it, and it and waits on the maintainer. The library fixes reach the diagnosis scripts only with a release and pin bump (they pin 0.1.61). Next round: due date, oldest unit first.

2026-12-02 17:45 CET: unit Hybrid inverter map reviewed (all 12 files), the first round with the extended checklist. Fixed: export_scale._ask caught ModbusError where the rest of the probe catches LOST, so a bare socket error on the probe write escaped before the read and put-back (test added, fails without the fix); faults.FaultWord carried each word's address beside registers.py's, read only by the test that held the two together, now the map alone; capabilities' four *_CODES_ONLY sets and their four copies of one branch in probe() are one table, GRANTED_ONLY_BY, and generate_firmware_support reads it (generated docs unchanged). Left as written: the schedule and history fields stay one declaration per register, because that is what makes registers.py reviewable against the specification. No ONE-SHOT markers, no literal addresses, no dead code. The 5214-only battery power sensors are T-046 (Battery power fallback), already filed. Next round: Capability test: running it.

2026-12-06 01:56 CET: unit Capability test: running it reviewed (all 8 files). Fixed: four put-backs were gated on the write's answer, not on what was sent -- the readback walk's _put_back (on base._written, filled only on success), the 13087 lift for 13074's probe, window 2 and the upper bounds -- so a write whose answer was lost, which may have landed, stayed in the house through the following checks until the final restore; _put_back now gates on Snapshot.moved and base._written is gone. Three tests, each failing without the fix. Deleted: 40 re-exports in capability_test/__init__.py nothing imports. Comment: START_WORD_PROBE named a writes.WRITABLE_FIELDS that no longer exists. No ONE-SHOT markers, no literal addresses. No decision needed, no task filed. Next round: Capability test: judging it.

2026-12-12 20:00 CET: unit Integration: setup and flows reviewed (all 12 files). Fixed: the tier-coordinator loop, copied three times in __init__.py (hybrid, SG, iHomeManager), is one _async_poll_tiers plus _refuse_nothing_to_poll; the interval merge (four copies) is _intervals, the TCP params (three) _tcp_params; wallbox and Site setup forward _platforms(entry) like unload does; config_flow's MINOR_VERSION comment named 2 and 3 of 4, and a test now holds it equal to entry_migration.MINOR_VERSION; a shadowed comprehension variable in _async_add_unit_247; _scan_schema's docstring said a sweep tries the two SCAN_PORTS (it tries SWEEP_PORTS). No dead code, no REMOVE-WHEN markers, no literal addresses. Filed T-178 (Address tail default: publish_address defaults on in a collapsed section) and T-179 (SG options page: hybrid tier texts and sections on an SG). Tests: 448 targeted passed; make check before the commit. Next round: due date, oldest unit first.

2026-12-12 CET: unit Generators and helpers reviewed (scripts/generate, scripts/helpers, tables). Fixed: the compatibility table's Sungrow battery column now reads a pack decoded on unit 2 through a dongle (78 rows), with tests/test_compatibility_table.py; the Site's diagnosis entities were missing from the name and id sheets (site_diagnosis.SITE_DIAGNOSIS_ENTITIES, tested); one opening helper in descriptions.py; the row label helper in generate_firmware_support; stale comments (read-only discharge schedules, phase numbers in writes.py, wallbox models list). Unit table: site_diagnosis, id_changes and frontend added to the diagnosis unit, cluster, site and energy_sums to the entities unit. No task filed.

2026-12-12 CET: unit Integration: diagnosis and capability test reviewed. Fixed: Download diagnostics left out the wallbox's kept runs and readings' checks that a run's document carries (one DiagnosisRunner.attach_kept for both, tested); an expired link's notice called a stopped run finished (tested); the documented-test methods shared by the inverter's and the device's runner in documented_runs.DocumentedRuns; one recording.utc_stamp for the four read_at; the doc links' branch in const.DOCS_URL, so the merge into main moves them at once; stale docstrings (who may start part B, an SG's sensors, the probe count). Filed: T-180 (Download view audience), T-181 (SG auto repeat status).

2026-12-12 CET: unit Integration: entities reviewed (entity, the platforms, write_owner, continuous, external, cluster, site, energy_sums). PARALLEL_UPDATES as the rule says. Fixed: stale docstrings and comments (the switch codes, which 13017 breaks; button.py's forced startup button, now a switch; continuous.py's auto repeat switch, retired, and its log lines; a missing `corrects`; the wallbox's four blocks; `DiagnosisRunner.OBSERVE_EVERY`). Filed T-182 (Cluster busy by Site).

2026-12-13 CET: Other devices reviewed. Fixed: the wallbox ledger waited for ever for enable and below minimum, which a run only records as never done (auto repeat found enable due on every pass); now NEVER_RUN, not awaited, reported as never run; test. Plausibility's schema from SCHEMA, not a literal. Docstrings: leg A described as a library decode, the managed test's refusal paragraph splitting its list, four reads for five components, reflows.

2026-12-13 CET: Library core reviewed. No defect found; comments brought in line with the tree: the iHomeManager and SG described as never measured (two iHomeManagers and three SG models are), an unknown unit-247 code called most likely a Logger (Logger codes are named now), the one connection discovery opens (two), features.STATES called strongest first (_strongest ranks a finding first), the SG map's package and model list, model.py's module docstring.

2026-12-13 CET: Capability test: judging it reviewed: documented.py's restore, the ledgers, coverage revisions against the discharge change (0b53525) (forced discharge raised, export limit's change only gates), the effects bracket and forced paths. Fixed plausibility's docstring missing OFF_BY; filed T-183 (Wallbox never-run rows). Diagnosis scripts reviewed: snapshot handling of the three writing scripts as the restore rule asks; docstrings that said no SG and no iHomeManager was measured, the wallbox documents' folder, and reference.md's schema number (31, now 32) dropped for the constant's name.

2026-12-13 CET: Dev, release and CI reviewed: workflows, Makefile, release and dev scripts; testpypi.yml now checks with --strict as the release does; ha_http_port's and check_line_endings' docstrings; filed T-184 (Pin the publishing actions). Hybrid inverter map: the diff since 2d02e7c reviewed (SBH grant by family, FORCED_CHARGING_CONTROL, refusal memory, 13080, the forced-charging schedule's derived values); nothing to fix. Every unit of the code has now been reviewed in this round.

2026-12-13 06:42 CET: Capability test: running it. Fixed: a stop a WiNet-S refused got no start (the inverter could stay stopped); a failed restore read as a setting the restart lost; 13074's write scale went unasked when its readback was futile. Each with a test that fails without it. Filed T-185 (Dongle refusals settle checks). Every unit now reviewed.

2026-12-19 11:21 CET: on the maintainer's request a sweep of the code changed since the reviews of 2026-12-12 and 13 (library, integration, diagnosis scripts), not a unit round, so no Last executed moved. Fixed: features.feature_report dropped a check the inverter refused over a cable (icefest's second charge window on P066); generate_firmware_support dropped the capability tests of documents without a register dump, hid refused and clamped checks, gave no W to a write a behaviour check confirmed, and showed a gated control as supported. The page has a Settings table with registers. Open: it pools a Logger with a WiNet-S as dongle, which makes its six splits.

2026-12-19 11:23 CET (save): the sweep is uncommitted; make check runs since 11:22 (log .testdata/gate-sweep.log, its last line is the exit code). A red in tests/test_one_rule_one_home.py can be this note, written meanwhile: run that file again. On exit 0 commit with .agents/tools/commit.py, not push: src/sungrow_modbus/features.py, scripts/generate/generate_firmware_support.py, tests/test_features.py, tests/test_firmware_support.py, doc/firmware_support.md, capability_tests.md, architecture.md, development.md, the wiki pages firmware-gating and do-models-on-one-firmware-answer-alike, T-127 (Code review round) and T-200 (Writable EMS heartbeat). .wiki/wiki/log.md also holds another session's entry: commit HEAD's copy plus .testdata/wikilog.txt with --blob. Everything else dirty is another session's.

2026-12-19 11:25 CET: the Logger has its own column (Column.logger), the maintainer's go; no split is left. make check started again after it, same log and same commit list as above.

2026-12-19 11:46 CET: the gate: 12463 passed, one red (tests/test_wiki.py, another session's source page not yet tracked, committed since as 1123294 and green now); mypy and gen-check passed after it. Committed with this note, not pushed. Next, on the maintainer's go: the docs units, the rest of the sweep, the file splits; not the heartbeat tests, another session has them.

2026-12-19 11:55 CET: the rest of the sweep read (frontend, descriptions, setup.sh, the SG map): nothing to fix. effects.py and config_flow.py cut along what each piece decides; every function moved unchanged (AST compared), but for the sweep's wallbox row, now config_flow_probes.async_wallbox_row. procedure.py, __init__.py and options_flow.py not cut.

2026-12-19 11:55 CET (save): 0a160ba holds the firmware page, not pushed. Uncommitted: the splits of effects.py and config_flow.py, and the docs round of T-128 (Doc review round). make check runs on both since 11:54 (log .testdata/gate-split.log, its last line is the exit code); a red in tests/test_one_rule_one_home.py can be this note: run that file again. On exit 0 run bash .testdata/commit-both.sh from the root: two commits, messages .testdata/msg-split.txt and msg-docs.txt. No push without the maintainer. Other sessions' dirty files: T-130 (Method and tool updates), T-200 (Writable EMS heartbeat).

2026-12-19 12:15 CET: the gate on both batches: 12505 passed, one red, of the split itself: tests/test_firmware_support.py read effects.py alone. It globs effects*.py now, and tests/test_strings_complete.py, which the split had silently narrowed, every config_flow*.py; both files pass. Committed with this note, not pushed. Next, the maintainer's word: procedure.py, __init__.py and options_flow.py.

2026-12-19 12:40 CET: on the maintainer's word the other three too. procedure.py is gone: probes.py, thresholds.py, states.py, verdicts.py, choosing.py, records.py, and the restore's order in restore.py. __init__.py keeps a hybrid's setup; entry_setup.py, entry_kinds.py, entry_subdevices.py take the rest, every unit opened through entry_setup.async_open_unit. options_flow.py with options_flow_page.py, options_flow_devices.py, options_flow_ids.py. Functions compared by AST: unchanged but for names and async_open_unit. make check runs on it (log .testdata/gate-split3.log, message .testdata/msg-split3.txt); on exit 0 commit, no push. T-130 (Method and tool updates) and T-200 (Writable EMS heartbeat) in the tree are another session's.

2026-12-19 12:53 CET: make check: exit 0, 12543 passed, 3 skipped. Committed with this note, not pushed.

2026-12-19 12:53 CET (save): all five splits are committed, not pushed: 2e0eede (effects.py, config_flow.py), 1d98a1a (procedure.py, __init__.py, options_flow.py); the docs round of T-128 (Doc review round) is f55a68b. Nothing runs, nothing of this session is uncommitted but this note. Next: the maintainer's word on a push; diagnosis_document.py and plausibility.py are the largest files left that are not tables, not looked at for a split.

2026-12-19 15:10 CET: six more files split: capability_test/plausibility.py, diagnosis_document.py, generate_firmware_support.py, probe.py, sungrow_diagnosis.py and tests/test_capability_test.py (206 tests before and after). Syntax trees equal but for the intended renames; the four simulator diagnoses (SH, SG, iHomeManager, Logger) match the committed scripts' documents but for read_at. The diagnosis scripts now import library modules the pinned wheel lacks, so they need the next release. Left whole: diagnosis.py, coordinator.py, ledger.py.

2026-12-19 15:27 CET (save): the six splits are committed as d350da5, gate green (12567 passed), not pushed. Nothing is open here.

2026-12-19 (save, evening): the six splits are released with 0.1.76 (d350da5, 543d70c). 0.1.77 is out as well: the network search waits 2.5 s, a dongle is no longer called a proxy; the maintainer confirmed both at bar12. Nothing runs. Uncommitted: this note and the wiki pages of that confirmation (bar12-search-0-1-77-2026-12-19: raw, source, index, log, installation-bar12, why-did-the-search-miss-mkaisers-inverter).

2026-12-19 18:35 CET (close): 0.1.76 and 0.1.77 are released, the preview repository has 0.1.77, and the wiki pages of the search at bar12 are committed with this note. Nothing of this session runs. Open, asked and not answered: a read-only look at bar12's Home Assistant (which entities have no value, whether the entry uses the LAN port, the integration's log); read access was tested and works. Next round due 2026-12-26.

2026-12-19 CET, unit Capability test: running it (with the effects that write, and the maintainer's go): snapshot and restore reviewed in full. Fixed, each with a test that failed before: a control left out of the snapshot was still written by a helper (13087, 13050); a lost read counted as held; 13074 written back without a known factor through a dongle, 500 W to 5000 W unseen (the factor is in the snapshot now, and without one 13074 is not written off a cable, but for a held 0 W); one field's exception ended the restore; the component's own value was not compared. Filed T-212 (Unchecked dongle snapshot). Unit list: documented_runs.py and energybridge/ added, a unit for tests/. Next unit: the oldest, Integration: setup and flows.

2026-12-19 18:50 CET (save): the unit is committed as a56362e, gate green (12664 passed, 1 skipped), not pushed; the maintainer was asked about the push (with 8bb6646 and 128048e) and about T-212 (Unchecked dongle snapshot), no answer yet. Nothing runs. The fixes reach users and the diagnosis scripts with the next release; not seen on hardware.

2026-12-19 19:52 CET (close): nothing of the review session runs or is uncommitted. Open: the push, and the maintainer's answer on T-212 (Unchecked dongle snapshot).

2026-12-19 19:40 CET (close): the PV power limitation on/off sensor was created on models without the function, where it stays unknown; it now needs the capability its raw code needs (6019f0b, gate green, 12679 passed). An installation that has it already keeps it as unavailable until its owner deletes it. Not pushed: it, 128048e and three commits of other sessions; the maintainer was asked. Nothing of this session runs.

2026-12-19 22:57 CET: T-212 (Unchecked dongle snapshot) answered by the maintainer: option B, a control whose block never answered is left out (UNCHECKED in capability_test/verdicts.py).

2026-12-19 23:14 CET (close): T-212 (Unchecked dongle snapshot) done and archived, committed with this note, not pushed; reaches users with the next release, not seen on hardware. For the unit tests/: tests/test_one_rule_one_home.py reads every .md git lists, so it fails with FileNotFoundError while an archived task is moved but not staged; stage the move before the gate.

2026-12-19 23:35 CET: units Integration: setup and flows (dbf7898) and Integration: entities reviewed. Entities, fixed: a value kept while a diagnosis pauses polling, or through a lost link, was counted as a new reading by the trackers' energy, the moving averages and the delayed flags; an undelayed flag went unknown on a busy dongle; one lost sample ended a tracker's energy run; a source reading nan or inf counted as reporting; a test that failed to begin its hold kept the writes. Plausibility stores were written every minute instead of every ten and could come back after being cleared (lazy_save.py). A capability test that is cancelled or fails raises its repair at once. Each fix but the not-answering check has a test that failed before. make check: exit 0, 12704 passed, 1 skipped. Not pushed, not seen on hardware. Next: Integration: diagnosis and capability test, under way.

2026-12-19 23:45 CET: unit Integration: diagnosis and capability test reviewed. Fixed: a wallbox test that failed or was cancelled said nothing; a wallbox entry declared standalone was tested although an inverter entry manages it; the start and stop services could interrupt a cluster's test and were not recorded as the owner's write; a recording took samples while nothing answered; an entity-id move whose recorder query got no answer was taken as settled and never asked again; the diagnostics download compressed on the event loop; the settings card lost what was being typed when the previous field's save returned (checked in a headless browser, no test in the repository). make check: exit 0, 12712 passed, 1 skipped. Not pushed, not seen on hardware. Next: Generators and helpers, under way.

2026-12-19 23:55 CET: unit Generators and helpers reviewed. Fixed: the InfluxDB helper left out numbers, switches, selects and the history, mixed up two entities that share an id across domains, and followed only one step of a chain of renames; the review sheets of names and ids lacked the EnergyBridge and the two wallbox window times (17 entities); a contributor's free text could break the compatibility table; an iHomeManager document without its version ended the wanted list's generator. The helper has not run against a real InfluxDB: T-177 (Influx guide tested). make check: exit 0. Not pushed.

2026-12-19 23:56 CET: unit Library core reviewed, one fault: the block read test called a block refused once and timed out once "2/2 refused", which counts as evidence for layout.py; the weaker outcome decides now. Next: Hybrid inverter map and Capability test: judging it, both read, their fixes in the gate.

2026-12-19, unit Hybrid inverter map: the sentinels nobody documented (13089/13090, 5741-5746, 5723-5725) read as
"no reading"; before, about 18 diagnosed inverters showed an active power limit of 6553.5 % and those without a
meter -0.1 V and 327.67 A. The export scale question says when the feed-in limitation mode could not be put back.

2026-12-19, unit Capability test: judging it: without a battery the battery checks are skipped, and a note about the
battery no longer marks every check as missing, which had auto repeat start runs without end on an inverter with no battery.

2026-12-20, unit Other devices: an iHomeManager's 8052 = 0x7FFF is no reading (three units showed 3276.7 %), and its
feed-in check no longer takes a passing cloud or a draw from the grid for a confirmed limit; 13 SG fields know the protocol's
"unavailable"; a wallbox write refused with 0x04 is asked three times; a car unplugged during the managed test is not exit 5.
Filed: T-214 (Missed sub-device at setup).

2026-12-20, unit Diagnosis scripts: a typo at the unit id question ended the run; a device that failed is in the exit code;
zeros from a WiNet-S no longer count as a Sungrow pack; a restore has no dry run (through a dongle it claimed everything back);
the wallbox tests name their snapshot when interrupted and keep their result when the document cannot take it.

2026-12-20, second pass over Capability test: running it and Integration: setup and flows, read in full again. Fixed, each
with a test that fails on the old code: a WiNet-S answering the second probe value with the first one's word was a scale
error, a clamp and exit 4; a repair stayed up with an empty list after the owner set the last changed control; a move to
the YAML package's ids broke off where an entity without a unique id holds one; a sum restarted by a later switch to those
ids, or by an entry deleted and added, was not reported. Not seen on hardware or a real installation.

2026-12-20, unit Dev, release and CI: the pinned-wheel check follows functions called through a module and the keywords of
classes named through one (0.1.77 has them all); ha_watch no longer overwrites the note of a watch that died.
Seen, not changed: develop.sh --forget edits .storage under a running instance; the stale-issue workflow has no exemption
for the pinned diagnosis issue #786; validate.yml does not run on a push of backlog files alone.

2026-12-20, unit Tests, first review: six tests could not fail (a condition never true, an either/or, nothing written, the
source text read instead of the behaviour); the forced discharge's release and the export made by discharging are now run.
Method: a scan for such patterns, coverage of the tests' own lines, and mutants of document_privacy.py (7, all caught).

2026-12-20 01:35 CET, second pass, the capability test engines:
- A save that fails right before a write stopped the write but left its mark: the restore then wrote a register nobody had
  changed, and a stop that was never sent was reported as "left stopped" (exit 5, or a repair). All four engines fixed.
- Standalone wallbox: a stop or an offer over the rating whose answer was lost is undone at once, not at the end.
- `readback.py`, `restore.py`: each line broken on purpose, and tests added where none noticed (a minimum state of charge
  judged unsafe and written anyway was the worst). What still survives has no effect a run could show, or only its exit code.
- Filed: T-215 (Car back at standalone).
- `coordinator.py`: a group of one block (`realtime_input`) lost its entities at one busy answer (0x04, 0x06), where the rule
  keeps the last value for three polls. Fixed; the new test fails on the old code.
- `preflight.py`: every refusal before a run now has a test with the reading missing (`test_capability_test_guards.py`).
- Read again without a finding: `ledger.py`, `effects_bracket.py`, `write_owner.py`, `managed_test.py`.
- Managed wallbox controls: a mode change up to a minute after a stop wrote the stale "on" back and started the car again; the
  switch went back to on after 20 s until the next poll; a window end went out with the other end as polled, undoing the
  app's. The block is read right before such a write now, and a held off counts as off. Six new tests fail on the old code.
- Read again without a finding: `number.py` (the rest), `switch.py`, `select.py`, `time.py`, `entity.py`.

- 2026-12-20, second pass: an error's text named the host in both downloads and in
  kept runs (`without_targets`, `tests/test_document_targets.py`); one busy answer took an
  iHomeManager's whole poll group away; deleting an entry left its repairs up until a
  restart. Mutation run over `capability_test/base.py`: 20 of 111 survive, all time
  budgets, duplicates or defensive checks. Read again without a finding: `sensor.py`,
  `button.py`, `energy_integral.py`, `daily_cycle.py`, `smoothing.py`, HA's
  `wallbox_capability_test.py`, `export_scale.py`, `derived.py`, `model.py`,
  `entry_subdevices.py`, `entry_setup.py`, `device.py`, `services.py`, `external.py`,
  `binary_sensor.py`, `capabilities.py`, `diagnosis_entities.py`, `config_flow_search.py`,
  `probes.py`, library `diagnosis.py`, `dump.py`, `block_test.py`, `discovery.py`,
  `network_names.py`, `wallbox_diagnosis.py`, HA's `diagnosis_document.py`, the SG's and the
  iHomeManager's maps and documents.

- 2026-12-20: New Year, before it comes: the yearly energy sensors were only created at a
  reload, "this month" could show last January's total, and the year check could keep a false
  failure for good. All three fixed and tested; when an inverter clears its months is unmeasured
  (wiki: energy-history). Read again without a finding: the readings checks
  (`plausibility*.py`), the wallbox's too.

- 2026-12-20, the diagnosis scripts and the Site's sequence: the scripts' snapshot and results are replaced whole, where a
  full disk or a power cut in the middle of a rewrite lost the only record of the house's settings; a refused merge into a
  diagnosis no longer ends the process with exit 1 over an exit 5, nor the diagnosis before its other devices; the summary
  says whether the document holds the test; a Site's sequence asks for each member's runner on its turn; the wake time is
  kept when the start's write fails. Gate: 12926 passed, 1 skipped (wiki: capability-test-restore).
- Read again without a finding: the Site (`cluster.py`, `site.py`, its options and card), `effects*.py`, `records.py`,
  `features.py`, `faults.py`, `verdicts.py`, `results.py`, `websocket.py`, `route.py`, `config_flow.py`, all
  `device-diagnosis/scripts/`, library `device.py`, `model.py`, `addresses.py`, `battery/power.py`,
  `battery/discovery.py`, the wallbox's `discovery.py`, `device.py`, `management.py`, `plausibility.py`,
  `ev_charger.py`, `document_label.py`, `document_sections.py`, `document_transport.py`.

- 2026-12-20: the million kWh ceiling on the energy counters was a house's, and also held the SG's (to the SG350HX) and the
  Logger's, whose lifetime yield passes it and would have read unavailable for good. Own ceilings now; two new tests
  (wiki: a-million-kwh-is-not-a-reading). No reading past a million was ever seen; it follows from the ratings.
- Read again without a finding: `raw_client.py`, `shield.py`, `identity.py`, `documented.py`, the Logger's map and
  document, the hybrid's, battery's and wallbox's register maps, the cards' `tests.js`, `run.js`, `settings.js`, `tabs.js`,
  `history.js`, `update.js`, `energy-setup.js`, `shared.js`, `sync_version.py`, `fetch_cards.py`.

- 2026-12-20, 06:00 CET, the round's end. Every unit read once, and most files twice. The whole suite also passes with the
  clock set to January 2027 (12928 passed, 1 skipped), so the year's turn breaks no test. Mutation run over
  `write_owner.py`: 5 of 111 survive, all defensive. `effects_grid.py` and `preflight.py` had none.
- Read again without a finding: `labels.py`, the generators of the firmware page, the wanted list, the contributors and the
  simulator's registers, `simulator*.py`, `develop.sh`, `hacs_testbed.sh`, `managed_wallbox_field.py`, `ha_http_port.py`, the
  hand-written description modules. Once only: the rest of `scripts/dev/` and `scripts/helpers/`,
  `check_pinned_library.py`, `generate/descriptions.py`, `generate_compatibility.py`.
- Larger ones filed: T-214 (Missed sub-device at setup), T-215 (Car back at standalone).

2026-12-20 07:52 CET: session closed on the maintainer's word; the review's fixes go out with 0.1.78. Nothing uncommitted. Not seen on hardware.

2026-12-27 12:45 CET: on the maintainer's request a complete review of every unit, then the doc round of T-128 (Doc review round) and the audit of T-132 (Backlog audit). Unit tables brought up to the tree first (unlock.py, micro_inverter/, the integration's new modules, blueprints, services.yaml, .githooks/, .devcontainer/; docs: installing.md, master_slave.md, skills/). Four batches, one gate each, one commit per unit: A Hybrid inverter map, Library core, Other devices; B the two capability test units, Diagnosis scripts; C the three integration units; D Generators and helpers, Dev release and CI, Tests. Running: batch A's three read-only reviewer agents; their findings are checked here before a fix. Uncommitted: backlog/recurring/review-code.md, review-docs.md, this note.

2026-12-27 12:55 CET: batch A read by three reviewer agents, every finding checked here. Hybrid inverter map: export_scale.async_probe raised a link error past the restore's verdict when the lift of 13087 lost its answer and could not be put back, so no left_changed and no exit 5; it returns a Result now (two tests). grid_day.restore leaves out a kept counter with a wrong value. One async_link_back in sungrow_modbus/device.py for the prober and the inverter; capabilities.OUTPUT_TYPES gone for document_sections'; diagnostics passes the firmware to known_absent. About 15 stale comments (33539 'refuses a write', registers.py 'held to the YAML record', layout's field counts). Other devices: managed wallbox test believed three busy answers (0x06) as a refusal, so the floor read CONFIRMED for good (test); the standalone test's lost-wallbox branch judged by answered writes, now by touched (no test: no path in the fakes reaches it); its restore goes on past an unexpected error in one register (test). Deleted: wallbox ledger.markdown, Management.load, Sample.power_w and its read, ENABLED_WORD, the 'disable' alias, snapshot taken_at, three re-exports; the SG map label's 'unmeasured'; lazy imports of document_privacy. Library core: Recording counts records, as replay and document do; local_time and measured_connection's claimed_key deleted; four stale texts. Filed: T-276 (Export limit map scale), T-277 (Managed restore by touched), T-278 (Wallbox fallback step), T-279 (Device package duplication), T-280 (Meter label on zero), T-281 (Serial stand-in strength), T-282 (One-shot serial word mask), T-283 (Block test timeout evidence), T-284 (mDNS browse blocks loop), T-285 (Schema history comment). Running: make check since 12:52 (log .testdata/gate-review-A.log, last line EXIT <code>), and batch B's three reviewers. Uncommitted: all of batch A; on EXIT 0 one commit per unit with .agents/tools/commit.py, no push.

2026-12-27 13:04 CET: correction to the note before: the Recording count change is reverted (tests/test_recording_entry.py pins that an unchanged sample after a resume counts), so recording.py is untouched. The first gate was red on my own slip (a fake still used the removed wct.CHARGING_POWER, fixed) and on tests/test_recording_entry.py::test_a_recording_resumes_after_a_restart, which passes alone with and without the changes: a collision between parallel workers on the recording file, for the Tests unit. make check runs again since 13:04, same log.

2026-12-27 13:22 CET: batch A committed, gate green (14602 passed, 1 skipped): 263748f Hybrid inverter map, c2a6e5c Other devices, 3fcfa21 Library core; not pushed. Batch B read by three reviewers, findings checked here. Capability test, fixed with tests: a forced charge the inverter ignored read as a decade or sign finding where the battery had not moved (effects_bracket._verdict; forced charge revision 5, forced discharge 6); the feed-in ratio check read a lost refresh or a dongle's cache as NO_EFFECT (INCONCLUSIVE now, revision 2, which also covers the 100 % change of 3950135 that never raised it) and did not put back a lift whose answer was lost; the documented engine: a stop cancelled before it was sent left stopped_at set (false code 5), one control's unexpected error ended the restore, a link lost after a check ran was code 1; restore.py clears stopped_at when the stop's write raises before it goes out; ENUMERATIONS held forced_charging_days_raw twice, so preflight read it twice. Dead: two deadlines and budgets nothing consults, _count_steps. Comments, and the restore page's NEVER_SNAPSHOTTED line. Filed: T-286 (Lost reads as samples), T-287 (Restart after failed run), T-288 (Documented engine and dongles), T-289 (Documented ledger revisions), T-290 (Running guard everywhere), T-291 (Capability test leftovers), T-292 (Second Ctrl+C in restore), T-293 (Diagnosis script exits). Running: a fork fixes the diagnosis scripts' findings (EOF counted as leave, --restore with nothing touched, the address tail in command_line without consent, stray-516 tails in the summary, lost reads as 'no wallbox'); its diff is reviewed here before the gate. Uncommitted: src/sungrow_modbus/capability_test/, their tests, coverage.py, the restore wiki page, device-diagnosis/scripts/, review-code.md, the eight new tasks. Next: gate, three commits, then batch C (the three integration units), D, the doc round of T-128 (Doc review round), the audit of T-132 (Backlog audit).

2026-12-27 13:40 CET: batch B committed, gate green (14644 passed, 1 skipped): 5708d0b Capability test: running it, 5ae5f51 Capability test: judging it, 31def45 Diagnosis scripts; not pushed. The diagnosis scripts' fixes reach contributors with the tree, they pin the released wheel 1.0.9 and need nothing newer. Running: six read-only reviewers, batch C (Integration: setup and flows, entities, diagnosis and capability test) and batch D (Generators and helpers, Dev release and CI, Tests). Nothing uncommitted but this note. Next: check each batch's findings, fix, gate, one commit per unit; then T-128 (Doc review round) and T-132 (Backlog audit). For the doc round, found on the way: doc/preview-mirror/sync.yml and the release plan doc link doc/installing_a_preview.md, which is gone; device-diagnosis/README.md says Enter at the capability-test question is no (it is yes at a terminal); reference.md documents read_at where the export scale block is stamped read_on; the capability-test wiki page still describes a notification rewritten after each run.

2026-12-27 13:59 CET: batch C and two units of batch D read, findings checked, fixes in the tree, not yet gated or committed. Integration: diagnosis and capability test: a failed setup's reason is downloaded without the host; a microinverter address has its label; the kept diagnosis state goes with a removed entry. Filed: T-294 (Restore under closed link), T-295 (Simulator runs from HA), T-296 (Capability test drivers). Setup and flows: a moved microinverter entry reloads (it had no update listener); an unused progress string, duplicate constants and ten stale comments gone. Filed: T-297 (Recorder silence at claim), T-298 (Lost reads at setup), T-299 (Cluster store before refusal), T-300 (Options flow double work). Entities: the blueprints find the second inverter's legacy ids and read the YAML package's state text. Filed: T-301 (Site totals membership step), T-302 (Half-applied entity writes), T-303 (Entity platform repetition). Dev, release and CI: the verified build is handed on before hassfest and HACS run; card download retries; sync_version --check holds the version's form; no expression in a run line; forget refuses a running instance; the tagger address is checked. Filed: T-304 (Release publishing guards), T-305 (Dev tooling pins). Generators and helpers: fixes in work; filed T-306 (Measured transport first), T-307 (InfluxDB helper recipes), T-308 (Shipped names check). The Tests reviewer still reads.

2026-12-27 14:20 CET: all twelve units read. Generators and helpers fixed in the tree (seen firmware written escaped; influx_migration leaves out legacy-only entities; the capability-test count of the wanted list by firmware_readings.tested, 26 of 53; an unread SG block is no; chunk-days 0 refused; dead code and stale comments), gen-check green. Tests: the reviewer found the cause of the test_recording_entry collision (a shared testing_config folder removed at teardown), wrong exception types in the wallbox fakes and two restore tests that pass without a restore; a fork is fixing these. Filed: T-309 (Privacy guards reach), T-310 (Test suite duplicates). Batches C and D not yet gated or committed.

2026-12-27 14:43 CET: batches C and D gated green together (make check exit 0, 14707 passed, 1 skipped) and committed, one commit per unit, not pushed. Tests: test_recording_entry records into its own folder (the xdist collision of batch A's first gate); the wallbox fakes raise the real exception types; the two restore tests fail without a restore; 132 coded exceptions built properly; maps, pinned scripts and skills found by glob. Not covered: a wallbox answering 0x04 once to a stop or start has no test (the run ends with code 0 and no refused step). The complete review is done; next due two weeks on. The doc round follows under T-128 (Doc review round).

2026-12-27 15:23 CET: pushed on the maintainer's word (main at f7c8cfa). What the review left open is collected in T-313 (Fable review follow-up), whose parts are the 37 tasks it filed; session closed.

2027-01-01 02:48 CET (save): batch 1 on the maintainer's word (4 units in parallel subagents; make check serialised by flock /tmp/review-gate.lock): Integration: frontend done (383d38c, gate green, T-365 (Dashboard refusals translated) filed); Library core, Integration: setup and flows, Integration: diagnosis and capability test running (gate logs /tmp/review-{core,setup,diag}-gate.log). After all four: set their Last executed in backlog/recurring/review-code.md to 2027-01-01 and move due_date. Batches 2-4 as proposed: generators, dev/CI, other devices, hybrid map; CT judging, entities, scripts, CT running; tests. Uncommitted: this note.

2027-01-01 03:03 CET: batch 1 done, all four gates green (make check exit 0, 16340-16344 passed, 1 skipped), nothing pushed. Integration: frontend 383d38c, T-365 (Dashboard refusals translated) filed. Integration: setup and flows a05bb26 (+ a T-361 (Setup reset on LAN) note, c964e22). Integration: diagnosis and capability test 0dfb566, T-367 (Stop asks every test) filed. Library core bb0ed81 (ARP read off the event loop), T-366 (Busy answer in sweep) filed; its T-361 (Setup reset on LAN) note sits uncommitted in that task file beside another session's edits. For the Tests unit: tests/test_discovery.py::test_services_nobody_answers_for_cost_one_wait_together asserts under 1.0 s wall-clock and failed twice under load. Partly read: the unchanged parts of coordinator.py, migration.py, config_flow_search.py, config_flow_entry.py (grepped). Next: batch 2 (generators and helpers, dev/release/CI, other devices, hybrid inverter map), then 3 and 4; due_date kept at 2027-01-10.

2027-01-01 04:09 CET: the maintainer asked for all remaining batches one after another, autonomously. Batch 2 running (subagents: generators and helpers, dev/release/CI, other devices, hybrid inverter map; gate logs /tmp/review-{gen,devci,devices,hybrid}-gate.log). Then batch 3 (CT judging, integration entities, diagnosis scripts, CT running), then batch 4: the Tests unit split into four slices of tests/ by file name. After each batch: Last executed dates in review-code.md, a note here, one commit. Uncommitted: this note.

2027-01-01 04:47 CET: batch 2 done, nothing pushed. Generators and helpers fcc966c (influx_copy false MISMATCH, shorten_stand_ins half-edit). Dev, release and CI cf83e49 (pushed tag messages privacy-checked, ha_venv offline, full-release-off-main test), T-368 (Pin GitHub's actions) filed. Hybrid inverter map 0d28eb8 (three measured 13074 factors into WRITE_SCALE_ON_FIRMWARE from committed probe answers, MG single-phase in ABSENT_IN, tests/test_layout.py). Other devices 2ad50e0 (21203 one-step move, busy wallbox probe raises, pack model by firmware family), T-369 (Battery word family) filed; partly closes T-366 (Busy answer in sweep). Gates: hybrid and other devices green (16350, 16377 passed); generators and dev/CI red only from the other-devices reviewer's then-uncommitted document_label edit, since reverted. For batch 3's CT running review: probes.py MODE_ON = 0xAA and a literal 4 in EMS_CONTROLLED copy const.MODE_ENABLED and derived.VPP. Next: batch 3.

2027-01-01 04:48 CET (save): batch 3 running (subagents: CT judging, integration entities, diagnosis scripts, CT running; gate logs /tmp/review-{ctjudge,entities,scripts,ctrun}-gate.log). Then batch 4, the tests split in four slices. Uncommitted: this note.

2027-01-01 06:19 CET (save): batch 3's four reviewers stopped at about 05:00 CET on the account's 5-hour usage limit, their edits uncommitted in the worktree (capability_test/*, continuous.py, write_owner.py, diagnosis scripts, tests, capability-test-restore.md; new T-370 (Cap decade revisions) and T-371 (Discharge need at rating) not yet committed); resumed 06:18 CET after the reset. Then batch 4. Uncommitted: this note.

2027-01-01 06:48 CET (save): batch 3: diagnosis scripts 369501f, T-372 (Ctrl+C at a prompt) filed; CT judging 2cce5fb, T-370 (Cap decade revisions) and T-371 (Discharge need at rating) filed; CT running b7f9bab + e7ec61a (restore kept a stop marked through a cancellation). Integration entities still running. To file at batch close: a snapshot store OSError is reported as a lost link (exit 1, 'no restart: the run ended on a lost link'); the restore still runs. Then dates, commit, batch 4. Uncommitted: this note.

2027-01-01 06:53 CET: batch 3 done, nothing pushed. CT judging 2cce5fb (two readings checks to revision 2, lost 13088 read), T-370 (Cap decade revisions), T-371 (Discharge need at rating). Integration entities 378ad89 (owner writes locked per entry, documented auto repeat capped, stale channel 2 unknown), T-373 (Legacy rows test). Diagnosis scripts 369501f (damaged snapshot exits 5, managed test snapshot first), T-372 (Ctrl+C at a prompt). CT running b7f9bab + e7ec61a (a stop stays marked through a cancellation; a failed touch save still reports), T-374 (Store failure label) filed from its note. Tests green in each (16394-16400 passed); make check red only on others' uncommitted files at the time. Next: batch 4, the Tests unit in four slices.
<!-- SECTION:NOTES:END -->
