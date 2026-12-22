---
id: T-156
title: Upstream description and topics
status: Dependency
assignee: []
created_date: '2026-12-02T11:26:53Z'
updated_date: '2026-12-22T12:50:34Z'
field_updated_at:
  content: '2026-12-22T12:50:34.556Z'
labels:
  - release
  - person
milestone: m-3
dependencies:
  - T-047
priority: low
ordinal: 42000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
At the release, set the upstream repository's GitHub description and topics to lead with local control, as README.md's opening sentence does.

Drafted in T-152 (Store description), reviewed with the maintainer. Settings → General (description) and
the gear beside *About* (topics):

- Description: 'Home Assistant integration for Sungrow inverters, batteries and wallboxes: local control over Modbus on LAN or WiFi, no cloud required. SH-RT, SH-RS, SH-T and more.'
- Topics: home-assistant, community-store, sungrow, modbus, modbus-tcp, solar, inverter, battery, wallbox, local-control, no-cloud. Remove homeassistant-integration, hacs and yaml-configuration.

At the release, because the description names the integration, which reaches the default branch only then.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 CET: the maintainer set the description and their own topics.
<!-- SECTION:NOTES:END -->
