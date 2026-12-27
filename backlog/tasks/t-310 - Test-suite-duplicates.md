---
id: T-310
title: Test suite duplicates
status: Ready
assignee: []
created_date: '2026-12-27T13:05:19Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 166000
workflow_history:
  - at: '2026-12-27T13:05:20Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Repetition and loose ends in tests/. Found in the code review of 2026-12-27, T-127 (Code review round).
- 28 fakes raise a bare TimeoutError where the client raises ModbusTimeoutError (wallbox_fakes.py, test_wallbox_capability_test.py, test_diagnosis_api.py, test_dump_reads.py, test_export_scale.py and others); the result is the same today because the library catches both, but only the builtin arm is proven.
- One identical test (test_gui_diagnosis_document.py and test_one_setup_path.py); identical fake classes (_Log, _Unit, _TemporaryUnit, _Inverter, AsyncZeroconf) and 39 groups of identical helpers; ENTRY_DATA defined in 47 files, the async_get_unit patch block 148 times: one setup_inverter_entry helper and the fakes into flow_helpers.
- tests/test_logger.py's corpus test is parametrized over an empty set until a first Logger document lands; the results folder list is hand-kept in corpus.py, test_wiki.py and test_no_real_serials.py.
- test_quality_scale.py decides runtime-data by the literal 'hass.data[DOMAIN]' being absent, while per-entry state is kept in hass.data under other keys (site_diagnosis.py, diagnosis.py, subdevice_retry.py): whether those count against the rule is the maintainer's call.
- AGENTS.md's legacy-id row cites tests/test_recorder_migration.py, which pins Home Assistant's recorder and imports nothing from the integration; the claim itself is proven in tests/test_migration.py. Cite it beside.
- sys.path.insert with a relative path in 9 test files works only from the repository root. test_dashboard_strategy.py skips the whole file without Node, and the workflows have no setup-node. test_no_real_serials.py contributes 2 x 1,699 parametrized tests, ids by basename.
<!-- SECTION:DESCRIPTION:END -->
