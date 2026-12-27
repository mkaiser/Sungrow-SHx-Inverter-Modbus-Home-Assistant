---
id: T-276
title: Export limit map scale
status: Done
assignee: []
created_date: '2026-12-27T11:42:36Z'
updated_date: '2026-12-28T01:30:34Z'
field_updated_at:
  content: '2026-12-28T01:30:34.777Z'
  status: '2026-12-28T01:30:34.777Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 132000
workflow_history:
  - at: '2026-12-27T11:42:37Z'
    status: Ready
  - at: '2026-12-28T01:30:34Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the map's fixed divide-by-ten on 13074 (registers.AsymmetricNumberField, write_units_per_count=10) stays as the capability test's unknown-scale write.

The integration writes 13074 as a raw word through export_scale.word_for; the field's encode is reached only by the capability test where the probe did not determine the scale (capability_test/base.py, the export branch of the write; readback._guessed says so) and by write_owner.py for word bookkeeping. It is right on SH-RT B001 alone, and AGENTS.md says of 13074 'never a guess'; T-162 (Undetermined export readback) already keeps such a readback out of the findings. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Keep it; say in the class docstring that this is the capability test's unknown-scale path only, and fix the docstrings in tests/test_capability_test_effects.py and tests/conftest.py that call the field the compensation.
(b) The capability test uses export_scale.fallback (the firmware's measured factor, else as handed while limitation is off) or leaves 13074 out, and export_power_limit becomes a plain field, so nothing can write it at a fixed factor.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27: (b).
1. The capability test writes 13074 only at a known factor: the probe's, else export_scale.fallback (the factor measured on the exact firmware, else as handed while feed-in limitation is off), else no write, listed under what the run could not establish. The divide-by-ten path (capability_test/base.py's export branch, readback._guessed 'so it was written divided by ten') goes. A house holding 0 W is no exception any more for the test value; its restore of 0 stays factor-free.
2. registers.export_power_limit becomes a plain field (AsymmetricNumberField and write_units_per_count go if nothing else uses them; write_owner.py's word bookkeeping follows); the docstrings in tests/test_capability_test_effects.py and tests/conftest.py that call the field the compensation are corrected; the wiki page register-13074 ('How the code carries it').
3. A proven result that has not landed: PEARL-H_01011.01.30 has a probe answer in a committed diagnosis (15000 written, accepted: as handed) and no line in WRITE_SCALE_ON_FIRMWARE. Check its wiki pages for a reason, then add the line with its citation (tests/test_export_scale.py holds each key to register-13074).
4. device-diagnosis/devices-wanted.md, Most wanted: 13074's factor on SH-T B001.V001.P038 (the one firmware in the data where the changed path applies: 0 W held, limitation on; a limit above a tenth of the maximum set through the entity gives the probe a word) and on SH-RS B000.V002.P067 (probe declined, limitation off; by report 1:1).
Measured on 2026-12-27 over the 143 committed inverter diagnoses, either firmware string matched: 129 covered by the table, 14 not, in 10 firmwares (also SH-RS P059, P073, B000.V001.P068 and SH-RT 01011.51.05, 71.21, 95.01: read-only diagnoses, no probe run).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:30 CET: done as decided, with four things narrower or different than the plan's wording. (1) 'As handed while feed-in limitation is off' is used for 13074's own readback alone, where the limitation is off and the run leaves it off; no later check writes at it, because the export and ratio checks switch the limitation on, where that word is no longer safe. (2) The restore keeps two words for a snapshot without a factor, the snapshot's and its tenth, each checked by readback on a cable: it is the one writer that knows where the register has to end, and old leftovers written by the divide-by-ten need it. (3) The run block's schema number stays 2: 3 is the folded ledger's, which is told from a run's block by it. A run that never guessed is marked by conditions.export_write_scale.written_at instead. (4) write_owner.py needed no change: its bookkeeping reads the field's encode, which is now the word as handed. PEARL-H_01011.01.30 added from the committed probe answer (no reason against on its pages). Most wanted item 21 asks for P038 and the SH-RS B000.V002.P067. make check exit 0, 15000 passed.
<!-- SECTION:NOTES:END -->
