---
id: T-110
title: Unknown-transport runs
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T10:41:00Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should a capability test run whose transport is unknown be kept?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Kept capability test runs whose transport is unknown**

`ledger.fold_key` keys a run with `direct_connection` None as a dongle run, so on a cable house one such run wipes
up to 30 days of kept cable runs.

Proposed: `async_ledger_add` treats an unsettled run like a dry run, kept only for its own document, at the price
of auto repeat asking again. Open for the maintainer.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-01: decided by the maintainer: fold it in, readback discounted. A run whose transport is unknown (direct_connection None) never wipes the ledger: fold_key treats an unknown transport as compatible with either, the run is kept in whatever ledger exists, its behavioural checks count, and its readback rows are read the way a dongle's are (UNCHANGED -> INCONCLUSIVE, ledger._through_dongle), so nothing it read back establishes a scale.

2026-12-01: done as decided. ledger.fold_key's transport is three-valued (True cable, False dongle, None unknown) and the new ledger.can_fold folds an unknown transport with either while a cable and a dongle never fold; fold raises only when can_fold says no, and still reads an unknown run's readback rows as a dongle's (_through_dongle). custom_components/sungrow_modbus/capability_test.py async_ledger_add checks the new run against every kept run with can_fold, so an unknown run never resets the ledger and a cable run after cable+unknown runs keeps them. The wallbox's ledger.fold_key is a different function (transport string from the entry, always known): unchanged. Wiki capability-test and device-diagnosis/reference.md updated; the terminal's --merge-into follows when its pinned wheel carries this. Tests: test_capability_ledger.py (unknown folds with cable and with dongle, behavioural check counts, readback INCONCLUSIVE; cable+unknown+dongle raises; the dongle readback test also for None), test_capability_test_ha.py test_a_run_whose_transport_is_unknown_never_wipes_the_ledger. ruff, mypy, pytest (ledger, ha, cli, features, diagnosis, wiki, wallbox ha: all passed) green.
<!-- SECTION:NOTES:END -->
