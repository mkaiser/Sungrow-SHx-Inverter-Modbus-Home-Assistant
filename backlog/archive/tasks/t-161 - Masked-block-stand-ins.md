---
id: T-161
title: Masked block stand-ins
status: Done
assignee: []
created_date: '2026-12-06T01:46:20Z'
updated_date: '2026-12-06T08:22:50Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-4
dependencies: []
ordinal: 21900
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Publish a stand-in (a hash, as the serial's) for each wallbox block `WALLBOX_MASKED` blanks (`src/sungrow_modbus/dump.py`: input 21201-21206, input 21211-21214, holding 21250-21259), so two documents can tell whether a block differs between units without revealing it. Today both AC22E-01 documents carry these blocks as `null`. Both writers: `diagnosis_document.py` and `device-diagnosis/scripts/python/wallbox_direct.py` (which runs on the pinned wheel: `device-diagnosis/reference.md`); a schema bump. Unblocks T-040 (Wallbox unit identity); plan: `backlog/docs/doc-001 - Wallbox-plan.md`, section 6.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 02:58 CET: filed from T-040 (Wallbox unit identity) (42f5d68). Not started. Start at dump.WALLBOX_MASKED and the two writers named above; the stand-in should be the same hash the serial gets, so two documents compare.

2026-12-06 CET: built. wallbox.block_stand_ins (src/sungrow_modbus/wallbox/document.py) gives input 21211-21214 and holding 21250-21259 an eight-digit stand-in each, keyed like the dump, none for a block with a missing word or all 0; wallbox_section publishes them as wallbox.masked_stand_ins, from wallbox_from_dump (the integration's dump path) and wallbox_direct.py; document schema 32. Eight digits, not a full hash: a short code with few values could be searched back from a full one. Tests in tests/test_wallbox_readings.py (the section test fails with the wiring reverted). Docs: device-diagnosis/reference.md, the wallbox plan's section 6, wiki serial-anonymization. Live check: the first schema-32 reading at a wallbox's own address (needs a release, the diagnosis runs on the pinned wheel), which T-040 (Wallbox unit identity) asks for anyway.

2026-12-06 09:21 CET: verified on hardware. gerd's AC22E-01 read at its own address over the container's WireGuard tunnel on this tree's library: schema 32, wallbox.masked_stand_ins carries input 21211 (key 21210) anon-94432615 and holding 21250 (key 21249) anon-60057114, the words null in the dump, the serial stand-in unchanged (source: ac22e01-gerd-anon-41346964423-wallbox-tls-3). Done.
<!-- SECTION:NOTES:END -->
