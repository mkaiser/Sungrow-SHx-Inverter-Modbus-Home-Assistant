---
type: source
title: maximo101-ac22e01-empty-download-2026-12-21.md
source_path: raw/maximo101-ac22e01-empty-download-2026-12-21.md
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - wallbox
  - ac22e-01
  - maximo101
  - mdns
  - ihomemanager
---

# Maximo101's AC22E-01: a download with nothing in it

A wallbox entry's download on 0.1.75, at [Maximo101](../entities/installation-maximo101.md), read at the
[wallbox](../entities/device-wallbox.md)'s own address over TLS. Source: `.wiki/raw/maximo101-ac22e01-empty-download-2026-12-21.md`.

- **It answered one word and then nothing**: input 21201, the serial's first, which the document masks. Every other address got
  no answer, as against a refusal. The entry's own poll had read the wallbox 45 s before.
- **Why is not known.** The house has an [iHomeManager](../entities/device-ihomemanager.md), which drives a wallbox over the same
  port 516, and the download does not hold the entry's own polling off; neither was watched doing it.
- **The code let it pass**: `dump.answered` counts words before the mask, so the one masked word kept `NoLink` from being raised
  (`custom_components/sungrow_modbus/device_diagnosis.py`), and the owner got a file that looks whole:
  T-227 (Empty wallbox diagnosis).
- **Input 21313 read 98 with status 5** (suspended by the vehicle) and 0 with status 6 two minutes later: the fall
  [gerd](../entities/installation-gerd.md)'s showed at a session's end.
- **mDNS names the iHomeManager twice**: `iHomeManager-WebServer` on port 502, and `PowerCore-instance` on port 80 with the same
  serial.
