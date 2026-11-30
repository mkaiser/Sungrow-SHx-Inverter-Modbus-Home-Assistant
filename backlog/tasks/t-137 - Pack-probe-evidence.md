---
id: T-137
title: Pack probe evidence
status: Blocked
assignee: []
created_date: '2026-12-01T06:24:00Z'
labels:
  - diagnosis
  - agent
milestone: m-1
dependencies: []
ordinal: 43000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how a diagnosis tells a lost read at unit 200 from an absent Sungrow pack, before it names a file battery-thirdparty.

Found by T-127 (Code review round), unit Library core.
- src/sungrow_modbus/diagnosis.py async_probe_siblings (and dump.py's presence probes) retry 6 times 1.5 s apart, about 9 s, where the contention rule (wiki: contention) wants 90 s of quiet; a miss becomes State.NO_ANSWER, and diagnosis_document._battery_word reads that as no pack: with battery voltage answering, the file is named battery-thirdparty beside a real SBR. All 13 battery-thirdparty documents have unit 200 at no answer or missing, so the corpus cannot tell which they are.
- diagnosis.py:204-205 turns every ModbusError, a non-busy exception response included, into NO_ANSWER, where async_probe_words uses failure_state(error); an exception from unit 200 is an answer and would separate the two.
- diagnosis_document._transport_word (1414-1423): two branches match verdicts connection_block never writes (dead), and a measured module verdict without testimony is named winet although a Logger also refuses 6100; one committed document depends on it (…anon-14076202309-battery-unknown-winet.json).

Options:
1. failure_state for the sibling probes, the contention back-off (5/20/45/90 s) for the probes that decide a filename, and battery-unknown unless unit 200 gave a definite answer. Longer runs; generated docs and future filenames change.
2. Only failure_state (states published more truthfully), filenames as now.
3. As now.
And for the transport word: a neutral 'module' for a measured module verdict without testimony (renames one committed document's future siblings, not the committed file), and delete the dead branches.
<!-- SECTION:DESCRIPTION:END -->
