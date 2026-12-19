---
type: source
title: bar12-tls-516-capability-test-2026-12-19.md
source_path: raw/bar12-tls-516-capability-test-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags:
  - capability-test
  - restore
  - winet-s
  - tls
  - bar12
---

# The full capability test over TLS 516 at bar12, 2026-12-19

[bar12](../entities/installation-bar12.md)'s SH10RT-20 on [P023](../entities/firmware-sapphire-h-b001-v000-p023.md),
through its [WiNet-S](../entities/device-winet-s.md) on 516, every holding word compared over the cable. Source:
`raw/bar12-tls-516-capability-test-2026-12-19.md`.

- **The whole test runs inside TLS**: forced charge (1249 W for 1250 W), PV cut, charge window, discharge windows and
  import limit (2667 W under 2740 W) did as told, and the restart was followed to running in 188.5 s. At 2.3 % battery
  the discharge, charge ceiling, export and threshold checks did not run.
- **The [restore](../concepts/capability-test-restore.md) left 33210-33214 changed and reported them back**: the
  snapshot read through the dongle had 0 where the cable held 13:25-13:50, 59 %. The schedule was off; the words were
  put back over the cable.
- **The dongle's answer depends on the read's first register**, on 516 and 502 alike: a read starting at 33207 or
  below returned the real window, one starting at 33208 to 33211 the old zeros, 80 s after a cable write too.
- Not tried: other blocks, another dongle, a WiNet-S2.
