---
id: T-314
title: Transport probe order
status: Ready
assignee: []
created_date: '2026-12-27T22:14:05Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 169000
workflow_history:
  - at: '2026-12-27T22:14:05Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ask register 6100 where a silent firmware block cannot cost it its answer, so the diagnosis's transport verdict does not read *not determined* behind a Modbus proxy.

The diagnosis probes 13250 and then 6100 (`PROBES` in `src/sungrow_modbus/document_probes.py`, lines 78-79). On firmware that never answers 13250, a retrying proxy still holds the link for its second attempt when 6100 is asked, so 6100 reads *no answer* and `connection.verdict` says the route could not be told. Measured in JP's SH10RT-V112 on SAPPHIRE-H 01011.51.04 (#786, wiki source `sh10rt-v112-3p-jp-anon-03502042584-battery-sbr128-meter-winet-lan-summary`): the probes read 6100 *no answer* and 5000 *no answer* (the first probe, which follows the block read test and its silent reads), while the capability test in the same document read 6100 by itself and was answered (`direct_connection: true`, `_detect_transport` in `src/sungrow_modbus/capability_test/base.py`). A firmware in `ABSENT_ON_FIRMWARE` skips the 13250 probe (`probes_without`), which now covers 51.04; a firmware not measured yet still loses the verdict.

Options: move the 6100 probe ahead of 13250; or ask a probe again once when the one before it got no answer (a timeout or a lost connection, never a refusal); the first probe after the block read test needs the same. The labels are part of the document format (`doc/compatibility.md` is keyed on them): keep them, change only the order or the retry. Test with a fake that raises the real timeout type.
<!-- SECTION:DESCRIPTION:END -->
