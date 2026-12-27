---
id: T-276
title: Export limit map scale
status: Decision
assignee: []
created_date: '2026-12-27T11:42:36Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 132000
workflow_history:
  - at: '2026-12-27T11:42:37Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the map's fixed divide-by-ten on 13074 (registers.AsymmetricNumberField, write_units_per_count=10) stays as the capability test's unknown-scale write.

The integration writes 13074 as a raw word through export_scale.word_for; the field's encode is reached only by the capability test where the probe did not determine the scale (capability_test/base.py, the export branch of the write; readback._guessed says so) and by write_owner.py for word bookkeeping. It is right on SH-RT B001 alone, and AGENTS.md says of 13074 'never a guess'; T-162 (Undetermined export readback) already keeps such a readback out of the findings. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Keep it; say in the class docstring that this is the capability test's unknown-scale path only, and fix the docstrings in tests/test_capability_test_effects.py and tests/conftest.py that call the field the compensation.
(b) The capability test uses export_scale.fallback (the firmware's measured factor, else as handed while limitation is off) or leaves 13074 out, and export_power_limit becomes a plain field, so nothing can write it at a fixed factor.
<!-- SECTION:DESCRIPTION:END -->
