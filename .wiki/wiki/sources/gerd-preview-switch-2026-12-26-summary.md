---
type: source
title: gerd-preview-switch-2026-12-26.md
source_path: raw/gerd-preview-switch-2026-12-26.md
ingested: '2026-12-26'
created: '2026-12-26'
tags: [gerd, preview, wallbox, legacy-ids]
---

# gerd's switch from the preview to 1.0.8

Raw note: `.wiki/raw/gerd-preview-switch-2026-12-26.md`.

- Done through the API as in `skills/sungrow-install/SKILL.md`: 337 of 344
  entity ids came back by unique id, the 7 missing were unavailable before;
  the wallbox device's area came back.
- A store file copied in under a new entry id is seen only after a restart,
  not after a reload of the entry.
- On a managed AC22E-01 the phase setpoint 21204 does not hold a word written
  from outside, like the output current 21203: the wallbox repair's restore
  is refused on it even with the output current left to the inverter. Fits
  [managed wallbox phases](../concepts/managed-wallbox-phases.md) and
  [the wallbox](../entities/device-wallbox.md).
