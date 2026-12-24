---
id: T-249
title: Stand-in drift
status: On-demand
assignee: []
created_date: '2026-12-22T14:51:55Z'
updated_date: '2026-12-24T12:28:14Z'
field_updated_at:
  content: '2026-12-24T12:28:14.099Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
priority: medium
ordinal: 111000
workflow_history:
  - at: '2026-12-22T14:51:56Z'
    status: Ready
requires:
  - "on-demand: another device whose stand-in changes between two readings"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find why one SH6.0RS (adelin's, P070, through a WiNet-S) got different stand-ins for its own, its dongle's and its three packs' serials in two Home Assistant diagnostics downloads a day apart, and make one device keep one stand-in.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 16:10 CET: evidence. device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan.json (read 2026-12-21 08:15 UTC) and ...-anon-71313193521-... (2026-12-22 09:21 UTC) are one device: same firmware, battery firmware, owner's answers, reverse DNS label, and the second carries the first's capability-test run (2026-12-21 08:21 UTC) as run 0, so it is the same config entry. Every stand-in differs: the inverter's (device and mDNS 'inverter' TXT), the WiNet-S board's and all three SBS050 packs' (mDNS battery1-3). The committed first file is byte-identical to its attachment (cmp). stand_in (src/sungrow_modbus/document_privacy.py) is a bare sha256 of the serial, unchanged since d350da5 (2026-12-19); network_names._stand_ins and anonymised call it. Between the readings 0.1.86-0.1.88 and 1.0.0 were released; none of the commits since 2026-12-20 on document_sections, network_names, document_privacy, model, diagnosis_document, diagnostics or device_diagnosis obviously touch the hashing. Since the mDNS TXT serials changed as well, the input strings are the suspect, not one register read. Next: ask the owner which integration version each download came from; reproduce with a fixed serial through both versions' diagnostics path.

2026-12-22 16:30 CET: consequence: make gen counts adelin's one inverter twice in device-diagnosis/devices-wanted.md (51 inverters, 46 hybrids, 15 through a proxy, 24 capability tests, each one too many) and in doc/compatibility.md. Left as generated; it corrects itself once the stand-ins agree or the generator can tell.

2026-12-22 16:07 CET: evidence committed in a95e100 (make check green), not pushed. The owner is asked for the integration version of each download in tmp/replies.md (#786, to adelinchristian), not posted yet. Next: the owner's answer, then reproduce.

2026-12-22 16:20 CET: checked, per the maintainer. The documents carry no integration or library version (only schema 33 and the device firmware), so the version cannot be read from them. The two dumps are one machine: of 1710 input and 487 holding registers only live values differ, the lifetime counters continue (5003-5004 8436 -> 8465) and no_answer is identical. stand_in has been the same sha256 since before the 2026-12-19 move (d350da5 moved it unchanged from diagnosis_document.py); nothing in diagnostics.py, download.py or device_diagnosis.py rewrites a stand-in; the capability-test runs are kept per entry_id, so both downloads are one entry. Every other owner's repeated readings keep their stand-ins (the other multi-stand-in prefixes are fwitten's second inverter and distinct anonymous devices). Five independent serials (inverter by Modbus, the WiNet-S's and three packs' by mDNS) all changing at once cannot come from one register read; the code gives one string one stand-in. So the likeliest cause is a change to one of the files outside the integration (a hand or tool anonymization, the file name renamed to match). Next: ask the owner whether either file was edited after download; if neither, reproduce with the owner's serial privately. Question drafted in tmp/replies.md (#786, to adelinchristian).

2026-12-22 16:37 CET: analysis committed in ae665b2, not pushed; the question to the owner is in tmp/replies.md, not posted. Next: the owner's answer.

2026-12-24 13:07 CET. The question to the owner (whether a file was edited before posting) is not on #786, and its draft is no longer in tmp/replies.md. Nothing left to do in the repository until it is asked and answered.

2026-12-24 13:28 CET. The maintainer: do not ask the owner, leave it. Taken up again only if a device's stand-in changes once more.
<!-- SECTION:NOTES:END -->
