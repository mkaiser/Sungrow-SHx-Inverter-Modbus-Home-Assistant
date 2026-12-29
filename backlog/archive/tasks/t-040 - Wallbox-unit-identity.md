---
id: T-040
title: Wallbox unit identity
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-21T11:12:52Z'
field_updated_at:
  content: '2026-12-21T11:12:52.842Z'
labels:
  - wallbox
  - agent
  - privacy
milestone: m-4
dependencies: []
priority: low
ordinal: 22000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Settle whether 21211-21214 identify the unit, from a second wallbox's diagnosis.

*Unblocked by*: a second wallbox read at its own address on schema 32; gerd's is read (ac22e01-gerd-anon-413469-wallbox-tls-3, 2026-12-06). The documents before 32 carry no stand-ins.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
The plan is shared: [Wallbox plan](../docs/doc-001%20-%20Wallbox-plan.md), section 6.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 02:58 CET: the masking need, repo work, is now T-161 (Masked block stand-ins) and a dependency (42f5d68); only the second wallbox's terminal diagnosis stays a requires: entry. Next: T-161 (Masked block stand-ins).

2026-12-06 09:21 CET: gerd's wallbox read on schema 32 (tls-3): input 21211-21214 anon-944326, holding 21250-21259 anon-600571. T-161 (Masked block stand-ins) is done. Next: a second wallbox at its own address on schema 32, which contributors can run once a release carries it; then compare the two stand-ins per block. When released, devices-wanted row 5 can ask for it.

2026-12-06 11:03 CET: schema 32 released in 0.1.67 (PyPI and the preview mirror); devices-wanted row 5 asks for a second AC22E-01 at its own address. Next: wait for that reading, then compare its two stand-ins with gerd's (tls-3).

2026-12-21 CET: the second wallbox is read (Omar's, ac22e01-omar-anon-811635-wallbox-tls-2): input 21211-21214 has gerd's stand-in (anon-944326), so it does not identify the unit; holding 21250-21259 differs (anon-471605 against anon-600571). Answered; devices-wanted row 5 no longer asks for it. Left: whether the short code may be published in the clear.

2026-12-29 00:26 CET: asked the maintainer: may diagnoses publish the short code of 21211-21214 unmasked, since two wallboxes share it (recommended: yes)? Next: their answer.

2026-12-29 00:46 CET: the maintainer said yes to publishing the short code. gerd's read raw (.wiki/raw/gerd-wallbox-masked-blocks-2026-12-29.md): `AP001021`, the same on three wallboxes; unmasked in dump.py. The twenty digits at holding 21250-21259 differ on each and stay masked: perhaps the OCPP charger code. Settled; the open guess needs somebody to compare the digits with the app's charger page or the label.
<!-- SECTION:NOTES:END -->
