---
type: source
title: bar12-search-misses-2026-12-19.md
source_path: raw/bar12-search-misses-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags:
  - discovery
  - winet-s
  - bar12
---

# A network search that missed devices which were there, bar12, 2026-12-19

[bar12](../entities/installation-bar12.md)'s inverter answers on its LAN port and on its
[WiNet-S](../entities/device-winet-s.md). Source: `raw/bar12-search-misses-2026-12-19.md`.

- **The setup flow found the WiNet-S and not the LAN port**, over WiFi; its log was not read.
- **A sweep with a 1.0 s limit found neither address in 3 of 42 runs**, and one single connect of 80 took 1017 ms where
  the others took 6 to 16: TCP sends a lost first packet again after one second. At 2.5 s none of 74 sweeps missed, but
  the losses come in bursts, so the counts do not compare the settings.
- **The WiNet-S's WiFi prefix is B0:B2:1C**, Espressif's, and the search called it a relay, wrongly.
