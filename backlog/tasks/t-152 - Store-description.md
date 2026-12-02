---
id: T-152
title: Store description
status: Done
assignee: []
created_date: '2026-12-01T13:14:00Z'
updated_date: '2026-12-02T11:26:57Z'
labels:
  - release
  - person
milestone: m-3
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give both repositories a description that leads with local control: Modbus over LAN or WiFi, no cloud required.

HACS's store list shows the GitHub repository description. Upstream's lists models and
carries the topic `yaml-configuration`; the preview repository has none. An agent drafts
the line for each repository, their topics, and `README.md`'s opening sentence to match;
the maintainer sets the description and topics in the repository settings.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: taken in with the maintainer: the agent drafts, the maintainer sets them on GitHub.

2026-12-02: README.md opens with 'Local control of Sungrow inverters, batteries and wallboxes from Home Assistant: Modbus over your LAN or WiFi, no cloud required.' Drafts for the maintainer to set on GitHub -- upstream description: 'Home Assistant integration for Sungrow inverters, batteries and wallboxes: local control over Modbus on LAN or WiFi, no cloud required. SH-RT, SH-RS, SH-T and more.' Preview: 'Preview channel of the Sungrow Modbus Home Assistant integration: local control over Modbus on LAN or WiFi, no cloud required. Install through the Marketplace; issues go upstream.' Topics (both): home-assistant, community-store, sungrow, modbus, modbus-tcp, solar, inverter, battery, wallbox, local-control, no-cloud; preview adds preview; upstream drops homeassistant-integration, hacs, yaml-configuration.

2026-12-02: the GitHub settings moved to two release tasks, T-156 (Upstream description and topics) and T-157 (Preview description and topics).
<!-- SECTION:NOTES:END -->
