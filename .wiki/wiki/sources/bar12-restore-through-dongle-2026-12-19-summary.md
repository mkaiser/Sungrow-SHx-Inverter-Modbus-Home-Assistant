---
type: source
title: bar12-restore-through-dongle-2026-12-19.md
source_path: raw/bar12-restore-through-dongle-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags:
  - capability-test
  - restore
  - winet-s
  - bar12
---

# The restore through a WiNet-S, checked over the cable at bar12, 2026-12-19

[bar12](../entities/installation-bar12.md)'s SH10RT-20 on [P023](../entities/firmware-sapphire-h-b001-v000-p023.md): the
[capability test](../concepts/capability-test.md) through the [WiNet-S](../entities/device-winet-s.md) alone, with the
battery at 35 %, and every holding word read over the cable before and after. Source:
`raw/bar12-restore-through-dongle-2026-12-19.md`.

- **The [restore](../concepts/capability-test-restore.md) put everything back**: of 46 settings 26 were written, each
  taken at the first attempt, and 20 left alone as unchanged. All 487 holding words then matched over the cable but
  the clock.
- **The charge window went back too** (33210-33214), which the run of the same morning had zeroed, while the dongle
  still showed the test's window.
- **Six behaviour checks did as told through the dongle**: forced charge and discharge at 1250 W, the charge window, the
  discharge windows, the import limit (3586.5 W under 3670 W) and the [heartbeat](../entities/register-13080.md) (over
  after 40 to 42 s).
- **A charge over the cable under a heartbeat written again every 30 s** ran 43 minutes at 4100 W.
- Not measured: a WiNet-S2, a restart through the dongle in this run, a restore after an interrupted run.
