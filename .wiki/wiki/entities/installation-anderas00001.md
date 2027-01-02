---
type: entity
title: Installation Anderas00001
tags: [installation, anderas00001, winet-s]
created: '2027-01-02'
---

# Installation Anderas00001

An [SH8.0RT-20](device-sh-rt.md) on version 1 `SAPPHIRE-H_01011.95.14` with an [SBR096](device-sbr-battery.md), read
through a [WiNet-S](device-winet-s.md) that iSolarCloud polls too. Posted as #846.

- The dongle refuses 5214, so the capability test's battery checks have no battery power to watch and say "nothing
  answered before the write": T-391 (Sample battery fallback).
- The clock takes a write through the dongle and runs on from it; the global MPP scan works through it.
- 13074's write scale is not known on 95.14, so the export limit is not written by the test.

## Diagnoses

- [SH8.0RT-20 on 01011.95.14, through a WiNet-S: battery checks without a battery power](../sources/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan-summary.md)
