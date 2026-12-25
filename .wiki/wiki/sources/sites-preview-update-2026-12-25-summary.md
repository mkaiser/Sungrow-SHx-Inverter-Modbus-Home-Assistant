---
type: source
title: sites-preview-update-2026-12-25.md
source_path: raw/sites-preview-update-2026-12-25.md
ingested: '2026-12-25'
created: '2026-12-25'
tags: [bar12, fwitten, gerd, preview, update, legacy-ids, influxdb]
---

# Three sites updated within the preview channel, 2026-12-25

Raw note: `.wiki/raw/sites-preview-update-2026-12-25.md`.

- [bar12](../entities/installation-bar12.md), [fwitten](../entities/installation-fwitten.md) and
  [gerd](../entities/installation-gerd.md) all still installed from the archived preview repository (0.1.79, 0.1.69,
  0.1.59), so the Marketplace offered them no release from main.
- Each was updated in place to the preview's last commit (0.1.88) and restarted: every entry loaded, no unique id
  changed, no entity left the registry. The release's own id changes are listed in its `ids_changed` repair.
- gerd's wallbox entry has carried an unfinished capability-test repair since 2026-11-29 (snapshot: 21203 at 32 A,
  21204 three-phase). Run at the maintainer's request, it aborted (`restore_failed`): the inverter manages this
  wallbox and writes 21203 itself (0 A idle), so the read-back of 32 A never matches; 21204 already did. Repair and
  snapshot stay ([wallbox](../entities/device-wallbox.md)).
- gerd's diagnostics download lists 40 id changes, none from his switch of 2026-11-25, which predates the list
  ([adopting the legacy entity ids](../concepts/legacy-id-adoption.md)).
- Not done: the switch to main (five steps, never run yet) and the InfluxDB copy.
