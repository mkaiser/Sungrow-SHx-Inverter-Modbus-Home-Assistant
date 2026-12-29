---
type: source
title: sites-beta-install-2026-12-29.md
source_path: raw/sites-beta-install-2026-12-29.md
ingested: '2026-12-29'
created: '2026-12-29'
tags: [bar12, gerd, pre-release, update]
---

# The first beta installed at bar12 and gerd, 2026-12-29

Raw note: `.wiki/raw/sites-beta-install-2026-12-29.md`.

- [bar12](../entities/installation-bar12.md) (v1.0.8) and [gerd](../entities/installation-gerd.md) (v1.0.11) went to
  1.0.13b1 through the Marketplace: its *Pre-release* switch enabled and turned on, then the update entity.
- **With the switch on, the update entity still offered v1.0.12**, also after a reload of the Marketplace entry;
  `update.install` with `version: v1.0.13b1` installed the beta. A tester may have to pick the version by hand or wait
  for the Marketplace's next refresh (tester steps: `doc/installing.md`).
- After the restart every entry loaded, no unique id gone, no entity id changed, nothing unavailable. bar12's
  `extended_auto_repeat` became mode `extended` with the continuous switch on; both got the clock sensors.
