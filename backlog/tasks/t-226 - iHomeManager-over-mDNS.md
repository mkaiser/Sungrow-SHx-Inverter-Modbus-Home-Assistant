---
id: T-226
title: iHomeManager over mDNS
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-21T07:20:42Z'
updated_date: '2026-12-21T08:15:50Z'
field_updated_at:
  status: '2026-12-21T08:15:50.462Z'
  assignee: '2026-12-21T07:54:52.252Z'
  content: '2026-12-21T08:15:50.462Z'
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
  - at: '2026-12-21T07:54:52Z'
    from: Ready
    status: WIP
  - at: '2026-12-21T08:15:50Z'
    from: WIP
    status: Verify
requires:
  - "event: Home Assistant offers a real iHomeManager by itself on a released version"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer an iHomeManager that announces itself over mDNS, as a WiNet-S and a wallbox are offered.

Evidence: `iHomeManager-WebServer`, _http._tcp, port 502, `board=SUNGROW;8;iHomeManager;<serial>;` heard at three houses (.wiki/wiki/entities/device-ihomemanager.md). manifest.json matches only winet-webserver* and sungrow*, network_names.Advert.kind says unknown, and async_step_zeroconf (custom_components/sungrow_modbus/config_flow.py) aborts it.

Plan: a matcher ihomemanager-webserver*, kind ihomemanager from the board's model, and on confirm the unit 247 probe on 502-504 (_async_probe_unit_247). The unique id stays kind, host and port, so an entry already set up is matched by host. PowerCore-instance is the same box: never a second offer. Tests beside tests/test_config_flow_zeroconf.py and tests/test_network_names.py.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 09:17 CET: built. A record iHomeManager-WebServer is offered as a Discovered card; confirming asks unit 247 on 502 to 505 and adds the first iHomeManager that answers, else says where to open a port (ihomemanager_not_reached). PowerCore-instance, the same box, is left alone. Limit: an iHomeManager whose address changed is offered as a new one, since its entry holds no serial; Reconfigure moves the old entry. Tests: tests/test_config_flow_zeroconf.py, tests/test_network_names.py. Full gate green. Committed, not pushed.
<!-- SECTION:NOTES:END -->
