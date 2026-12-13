---
id: T-182
title: Cluster busy by Site
status: Done
assignee: []
created_date: '2026-12-12T22:38:22Z'
updated_date: '2026-12-13T07:48:45Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 64000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Hold a capability test to one cluster at a time by the owner's answer, not by every cluster member on the instance.

Found in the code review of Integration: entities. `write_owner.cluster_busy` takes every entry with `Capability.CLUSTER_MEMBER` on one Home Assistant for one cluster, because no register says which cluster an inverter is in, so a house with two clusters tests them one after the other. The owner's answer now exists: a Site entry's `CONF_CLUSTER` record (`cluster.members`, `cluster.site_entries`) names each cluster's master and slaves by serial.

Done when `cluster_busy` returns only a member of the same recorded cluster where a Site names this entry's serial, and falls back to today's rule (any member) where no Site does, with a test of two recorded clusters running at once and of the fallback.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 CET: write_owner.cluster_busy takes only the recorded cluster's members where a Site names this inverter, every member where none does; tests/test_cluster_busy.py test_the_sites_answer_says_which_cluster; doc/architecture.md.
<!-- SECTION:NOTES:END -->
