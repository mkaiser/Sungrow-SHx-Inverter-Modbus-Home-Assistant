---
id: T-391
title: Sample battery fallback
status: Ready
assignee: []
created_date: '2027-01-02T14:08:13Z'
updated_date: '2027-01-02T14:08:33Z'
field_updated_at:
  labels: '2027-01-02T14:08:33.994Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 227000
workflow_history:
  - at: '2027-01-02T14:08:13Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the capability test's sample take the battery power from 13022 signed by 13001 where the link refuses 5214, as the integration's own battery power does.

Anderas00001's SH8.0RT-20 through a WiNet-S (#846, 1.2.0b2, sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan.json): the dongle refuses 5214, so Sample.battery (CapabilityTest._sample, src/sungrow_modbus/capability_test/base.py, _now("battery_power")) is None and every battery check of all six runs said 'nothing answered before the write' (forced charge, forced-charging window, EMS heartbeat). Derived._battery_discharge_w (src/sungrow_modbus/hybrid_inverter/derived.py) already falls back to 13022 signed by 13001's bits, both read in SAMPLE_COMPONENTS' refresh. Plan: a _battery_now in the sample that takes 5214 where answered, else the fallback only where 13022's and 13001's components answered this refresh; a test on that house's refusals; a check revision where the judging changes.
<!-- SECTION:DESCRIPTION:END -->
