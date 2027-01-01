---
id: T-357
title: WiNet-S2 forced-charging read
status: Ready
assignee: []
created_date: '2026-12-31T13:41:52Z'
updated_date: '2027-01-01T11:24:20Z'
field_updated_at:
  content: '2027-01-01T11:24:20.652Z'
labels:
  - diagnosis
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: medium
type: task
ordinal: 208000
workflow_history:
  - at: '2026-12-31T13:41:53Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out why forced_charging_raw reads 0 alone and 85 in a block through an MG6RL's WiNet-S2 (#786, anon-985102, both extended runs), so the forced-charging schedule was never written; put the finding on the WiNet-S page and decide which read the map trusts. The test refusing to write on two answers was right.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 16:05 CET: analysed. Both MG6RL runs: 33208 read 0 alone, 85 with its neighbours, 85 in the dump's block (preflight._answers_agree, TWO_ANSWERS), so the forced-charging schedule was never written. This is the framing on the WiNet-S page: a read starting on 33208 gets the dongle's copy; at bar12 and gerd the dump's block held the cable's word at all 487 holding addresses where single reads were wrong at 18 and 8. The integration already polls the window block from 33207, so its entities read 85. The wiki row and wanted item 17 now carry it (first WiNet-S2 with two answers). Open decision for the maintainer: let the test take the block's word when block and neighbours agree and only the lone read differs (the restore would then write the block's word), or keep skipping. The restore is a hard constraint, so no change without that answer.

2026-12-31 22:35 CET: from bar12 (T-360 (Read framing section)): through a WiNet-S the single reads of 33210-33214, stale on 2026-12-19, agree with the block now, whose words never changed. So where the two differ, a later run may find them agreeing, and the check then runs by itself; and the block's word was again the steady one. A WiNet-S2 is still unmeasured, the maintainer's decision still open.

2027-01-01 02:22 CET: at gerd the block's word was the cable's at every differing register (2027-01-01, WiNet-S), as on 2026-12-19. A WiNet-S2 is still unmeasured.

2027-01-01 09:12 CET: the first WiNet-S2 readings with the comparison (#786, 2027-01-01, 1.2.0b1, AndreSteynPersonal's two MG6RL, a dongle each, 487 of 487): 33208 reads 85 in a block and 0 alone on both; eight more differ on both (31216, 31227, 33031, 33032, 33146, 33541, 33542, 33545), 31221 and 33050 on the slave alone, every one 0 alone. So an S2 behaves as the WiNet-S, where the cable held the block's word at every difference (gerd, 2027-01-01). No cable exists on an MG. The maintainer's decision is ripe: may the test take the block's word, when block and neighbours agree, as the value to restore? Documents to ingest (T-061 (Ingest new diagnoses)).

2027-01-01 12:24 CET: maintainer's decision: take the block's word in the measured case only. Where the connection is a dongle (WiNet-S or S2, by transport detection), the block's word and the neighbours' read agree and the lone read is 0, preflight takes the block's word as the value to restore; the restore writes it and confirms it by a block read-back; the run records which read it took. Any other disagreement (a non-zero lone read, block and neighbours apart, a cable) keeps TWO_ANSWERS and skips, as now. Evidence: the cable held the block's word at every difference at gerd and bar12 (WiNet-S); the S2 pattern matches (#786, 2027-01-01). The restore is a hard constraint: tests must show a restore writes the block's word, and that every other disagreement still skips. To build later.
<!-- SECTION:NOTES:END -->
