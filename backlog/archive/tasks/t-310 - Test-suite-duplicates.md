---
id: T-310
title: Test suite duplicates
status: Done
assignee: []
created_date: '2026-12-27T13:05:19Z'
updated_date: '2026-12-28T06:44:20Z'
field_updated_at:
  status: '2026-12-28T06:44:20.366Z'
  content: '2026-12-28T06:44:20.366Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 166000
workflow_history:
  - at: '2026-12-27T13:05:20Z'
    status: Ready
  - at: '2026-12-28T06:44:20Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Repetition and loose ends in tests/. Found in the code review of 2026-12-27, T-127 (Code review round).
- 28 fakes raise a bare TimeoutError where the client raises ModbusTimeoutError (wallbox_fakes.py, test_wallbox_capability_test.py, test_diagnosis_api.py, test_dump_reads.py, test_export_scale.py and others); the result is the same today because the library catches both, but only the builtin arm is proven.
- One identical test (test_gui_diagnosis_document.py and test_one_setup_path.py); identical fake classes (_Log, _Unit, _TemporaryUnit, _Inverter, AsyncZeroconf) and 39 groups of identical helpers; ENTRY_DATA defined in 47 files, the async_get_unit patch block 148 times: one setup_inverter_entry helper and the fakes into flow_helpers.
- tests/test_logger.py's corpus test is parametrized over an empty set until a first Logger document lands; the results folder list is hand-kept in corpus.py, test_wiki.py and test_no_real_serials.py.
- test_quality_scale.py decides runtime-data by the literal 'hass.data[DOMAIN]' being absent, while per-entry state is kept in hass.data under other keys (site_diagnosis.py, diagnosis.py, subdevice_retry.py): whether those count against the rule is the maintainer's call.
- AGENTS.md's legacy-id row cites tests/test_recorder_migration.py, which pins Home Assistant's recorder and imports nothing from the integration; the claim itself is proven in tests/test_migration.py. Cite it beside: doc/development.md does now, AGENTS.md's row is left.
- sys.path.insert with a relative path in 9 test files works only from the repository root. test_dashboard_strategy.py skips the whole file without Node, and the workflows have no setup-node. test_no_real_serials.py contributes 2 x 1,699 parametrized tests, ids by basename.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 07:44 CET: done but one question. Gate exit 0, 15150 passed, 1 skipped. Fakes of the client raise ModbusTimeoutError (28 raises and 2 listed instances in 12 files; nothing in the library failed on it; the fake of asyncio.wait_for keeps the builtin). ENTRY_DATA once in flow_helpers; setup_inverter_entry behind 28 _setup helpers; TemporaryUnit, FieldsInverter and preflighted_run shared. Result folders listed from the tree; sys.path entries anchored at the file; whole-path test ids in test_no_real_serials; the dashboard tests fail without Node.js in CI and skip elsewhere; AGENTS.md cites tests/test_migration.py. The identical test named in the description was already gone. Not done: the entry fixtures that keep the patch open and setups inside single tests keep their blocks; the recorder fixtures and five small helpers stay per file; test_logger's corpus test stays empty until a Logger document lands. Open, the maintainer's call: whether per-entry state kept in hass.data under other keys counts against the runtime-data rule that test_quality_scale.py checks by one literal; carried in T-313 (Fable review follow-up).
<!-- SECTION:NOTES:END -->
