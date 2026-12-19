---
id: T-201
title: Diagnosis over TLS 516
status: Done
assignee:
  - '@claude'
created_date: '2026-12-18T14:47:42Z'
updated_date: '2026-12-19T10:11:34Z'
field_updated_at:
  status: '2026-12-19T10:11:34.218Z'
  assignee: '2026-12-19T09:49:49.052Z'
  content: '2026-12-19T10:11:34.218Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 82000
workflow_history:
  - at: '2026-12-19T09:49:49Z'
    from: Ready
    status: WIP
  - at: '2026-12-19T10:11:34Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the standalone diagnosis read an inverter inside TLS on 516 where 502 found nothing, as the integration now does (T-189 (Inverter over TLS 516)): every connection it opens to an inverter is plain Modbus TCP today (probe.py, blocks.py, sungrow_capability_test.py, string_inverter_direct.py, sungrow_diagnosis.py's transport check), so a tls flag has to reach each, the capability test's restore path included. Until then it tells the owner to switch 502 on.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 20:28 CET (save): no code yet. Running, read-only: bar12's WiNet-S (.23, unit 1) over TLS 516, then 502, poll blocks and dump compared (.testdata/tls516/compare.py 192.168.178.23 anon-81257679535 with src/ on Python's path; log run.log, results 516.json and 502.json beside it, all untracked). So far: the inverter answers unit 1 on 516, 34 of 39 poll blocks ok, 5 refused; whether 502 refuses the same five is not yet known. The bar12 tunnel is up in the container (wireguard-tools installed by hand: the rebuilt container lacked it): take it down when the run ends (sudo ~/.claude/sungrow/vpn.sh down). Next: the comparison into .wiki/raw and the WiNet-S page, T-189 (Inverter over TLS 516) noted; then the tls flag through the diagnosis with simulator tests (a drop mid-restore included), a read-only diagnosis over 516 at bar12 and gerd; the capability test over 516 at bar12 only after the maintainer's go.

2026-12-18 20:31 CET: measured at bar12, read only: the inverter answers unit 1 inside TLS on 516 exactly as on 502 (34 of 39 poll blocks, the same five refused, the same 1070 dump addresses, no first-register rule; .wiki/raw/bar12-tls-516-inverter-2026-12-18.md). So the inverter's dump bands and block plan serve 516 as they are; only the link changes. Tunnel down. Next: the tls flag through the diagnosis with simulator tests (a drop mid-restore included), then a read-only diagnosis over 516 at bar12 and gerd; the capability test over 516 only after the maintainer's go.

2026-12-18 21:15 CET: built. The port decides the link (probe.link_params: 516 is TLS), so the restore command's --port carries it; the search reads an inverter on 516 where 502 found none, an interrupt's restore hint names port and unit; tests/test_diagnosis_over_tls.py restores over a real TLS server that drops the session at a write. Measured over 516: whole read-only diagnoses at bar12 and gerd (exit 0, the five refusals of 502), and at bar12 the forced startup capability test: 13017 written and restored, the cable confirming all settings back. Open: the full capability test over 516 (restart, forced charge, PV cut) needs a running inverter, so daylight or a charged battery: ./diagnosis.sh tests <bar12's WiNet-S> --port 516 --unit 1 --restart --enable-export-limit --cut-pv --charge-window --discharge-window --import-limit --yes, a holding dump over the cable before and after; and the automatic fallback at a house with 502 off.

2026-12-18 21:30 CET (save): committed as 9de13a2 (code, tests, docs) and 45f0f69 (both diagnoses, wiki), not pushed. The full gate had one failure, a made-up serial in the new test; fixed, the affected tests and make's other steps green, the whole gate not run again. No tunnel up, nothing running. The maintainer was asked whether the full capability test over 516 may run at bar12 in daylight; no answer yet. Helpers, untracked: .testdata/tls516/who.py (proves the house by stand-in) and holding.py (the settings over the cable, before and after); never start the test through setsid without --wait, it returns at once. Uncommitted: this note.

2026-12-19 CET: the maintainer's go for the full capability test over 516 at bar12, through the VPN.

2026-12-19 10:51 CET: full capability test over 516 started at bar12 (SoC 2.2 %, PV 640 W; tunnel up, house proven, holding words saved over the cable in .testdata/tls516/day/cable-before.json). Log .testdata/tls516/day/full.log; the cable comparison follows it by itself. If it died halfway: the snapshot in device-diagnosis/ goes back with ./diagnosis.sh tests 192.168.178.23 --port 516 --unit 1 --restore <snapshot>. Tunnel down only after the restore.

2026-12-19 10:57 CET (save): the run at bar12 goes on, at the forced-charging window check (13 steps logged, forced charge and PV cut done, results not yet printed). Snapshot: device-diagnosis/20261219-095149-snapshot.json, the one to --restore if the run dies. Next: read full.log's exit code and the cable comparison that follows it, tunnel down, findings into .wiki/raw, the bar12, WiNet-S and source pages and log.md, then make check with T-188 (Issue templates from diagnoses) and the commits. Uncommitted: this note.

2026-12-19 11:10 CET: done. The full capability test ran over 516 at bar12 (exit 3: every check possible at 2.3 % battery did as told, restart included). The cable comparison found 33210-33214 left at 0, the dongle's stale words in the snapshot; put back over the cable, all 487 words compared, tunnel down. The fault is not TLS's: the task Stale dongle snapshot. A house with 502 off is T-189 (Inverter over TLS 516)'s.
<!-- SECTION:NOTES:END -->
