---
type: source
title: bar12-preview-switch-2026-12-26.md
source_path: raw/bar12-preview-switch-2026-12-26.md
ingested: '2026-12-26'
created: '2026-12-26'
tags: [bar12, fwitten, preview, update, legacy-ids, marketplace]
---

# bar12: from the preview channel to the release, 2026-12-26

Raw note: `.wiki/raw/bar12-preview-switch-2026-12-26.md`.

- The five steps of `doc/installing.md` (*Coming from the preview channel*) run over the API on
  [bar12](../entities/installation-bar12.md): delete the entry, uninstall and forget the preview, add and install the
  release (1.0.7), restart, add the entry again.
- 285 of 286 entity ids came back by unique id, the devices' areas too; the one missing was an entity 1.0.7 does not
  create on that firmware. Statistics carried on without a step
  ([adopting the legacy entity ids](../concepts/legacy-id-adoption.md)).
- Traps: the diagnostics download redacts the address (the reconfigure form holds it); the options form wants every
  section; the diagnosis mode comes back, its test history does not.
- [fwitten](../entities/installation-fwitten.md) was left as it was: its entries had been disabled by a user.
