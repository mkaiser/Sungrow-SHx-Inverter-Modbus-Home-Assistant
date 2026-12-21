---
id: T-226
title: iHomeManager over mDNS
status: Ready
assignee: []
created_date: '2026-12-21T07:20:42Z'
updated_date: '2026-12-21T07:20:57Z'
field_updated_at:
  content: '2026-12-21T07:20:57.603Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 91000
workflow_history:
  - at: '2026-12-21T07:20:43Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer an iHomeManager that announces itself over mDNS, as a WiNet-S and a wallbox are offered.

Evidence: `iHomeManager-WebServer`, _http._tcp, port 502, `board=SUNGROW;8;iHomeManager;<serial>;` heard at three houses (.wiki/wiki/entities/device-ihomemanager.md). manifest.json matches only winet-webserver* and sungrow*, network_names.Advert.kind says unknown, and async_step_zeroconf (custom_components/sungrow_modbus/config_flow.py) aborts it.

Plan: a matcher ihomemanager-webserver*, kind ihomemanager from the board's model, and on confirm the unit 247 probe on 502-504 (_async_probe_unit_247). The unique id stays kind, host and port, so an entry already set up is matched by host. PowerCore-instance is the same box: never a second offer. Tests beside tests/test_config_flow_zeroconf.py and tests/test_network_names.py.
<!-- SECTION:DESCRIPTION:END -->
