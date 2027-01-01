---
id: T-225
title: S1600S microinverter support
status: Hands
assignee: []
created_date: '2026-12-20T19:21:34Z'
updated_date: '2027-01-01T17:29:55Z'
field_updated_at:
  status: '2027-01-01T13:39:40.706Z'
  assignee: '2027-01-01T13:39:40.706Z'
  content: '2027-01-01T17:29:55.537Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 90000
workflow_history:
  - at: '2026-12-20T19:21:34Z'
    status: Ready
  - at: '2027-01-01T12:58:08Z'
    from: Hands
    status: WIP
  - at: '2027-01-01T13:39:40Z'
    from: WIP
    status: Hands
requires:
  - "hands: an S1600S owner's look at the readings on 1.2.0b2 or later, then an extended test in daylight"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Support Sungrow's S1600S microinverter as a device of its own: sensors, the diagnosis and the extended test, as for the other devices.

Asked for in discussion #773 by an owner of two, who published a register list found by scanning. Sungrow documents none.

Done when:
1. an S1600S is found by the search and by its address, and set up as an entry of its own;
2. the diagnosis runs on it, read-only, from Home Assistant and from the scripts, with no real serial in the document;
3. its sensors exist, each register confirmed by a diagnosis;
4. the extended test writes the power limitation with leave, judges its effect and puts it back, or the wiki says why it cannot be written;
5. an owner has run both, and the wiki has a page for the device that names the source of the map.

*Unblocked by*: the owner's leave to use their list (the question is in the maintainer's reply to #773), and their diagnosis.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The S1600S, a device kind of its own: entities, diagnosis, extended test**

## What is known

- Sungrow has no public register document for it: none of the protocol documents at hand names it, nor did a web search on 2026-12-20.
- One owner with two units published the registers they found by scanning and by comparing with iSolarCloud:
  https://github.com/Elric4773/SunGrow-Steuerung/issues/3#issuecomment-6386052363 (2026-10-24, no licence stated). 38 input registers over
  Modbus TCP, port 502, unit 1; numbers here are register numbers, the file's addresses are one lower:
  total yield 5228 (U32, 0.1 kWh), status 5221, AC power 5232, reactive 5234, DC power 5236, apparent 5238, power factor 5241,
  frequency 5242 (0.01 Hz), internal temperature 5245, insulation 5246, AC voltage 5247, AC current 5250, PV1-PV4 voltage and current
  5333-5340, power per MPPT 5644-5650 (U32), yield per MPPT 6008-6014 (U32, 0.01 kWh), limitation status 5506 and value 5509 (W),
  serial 5378, model 2516, firmware 2582 and 2597, rated power 5623 (0.01 kW).
- Sungrow's manual (Ver15-202511, 3.6) documents Modbus TCP on port 502 for third-party systems, **disabled by default**, without saying
  where it is enabled, and calls it normal that the unit is offline at night. Datasheet V10: one MPP input on the S450S, two on the S800S
  and S1000S, four on the S1600S. Wiki: device-s1600s.
- Nothing here was read by us. The SG map (5003-5148) is a different one; 5242, 2582 and 2597 mean the same as on the SH.

## Open questions

1. How it is recognised: whether 5000 (type code) and 4990 (serial) answer, or only 2516 and 5378. The search asks for 4990 and 5000 alone.
2. How many connections it takes, and its MAC prefix, host name and mDNS record (for Home Assistant's discovery). Port 502 is a switch in the
   app's local access, by owners' posts; units in the mesh may not answer Modbus. Offline every night, it must not
   read as a fault, and setup has to say "try in daylight".
3. The codes of 5221 and 5506.
4. Whether the power limitation can be written: which holding registers, scale, range, and what they do after a restart.
5. Whether the S450S, S800S and S1000S use the same map: S800S owners read the same 5333-5336, 5644 and 5646.
6. What else the holding registers hold: 32214 (AC power, probably apparent), 32230 (temperature), 32223 (insulation, disputed) on the S800S.

## Steps

1. **Diagnosis first**, read-only: search and prober recognise the unit (where 4990 gives nothing: model text 2516 and serial 5378 at unit 1,
   named only for a microinverter's model text), a document of its own (`src/sungrow_modbus/micro_inverter/`, built like
   `string_inverter/document.py`) with the raw sweep of 2500-2650, 5000-5900 and 6000-6050 as input and holding registers, 32200-32250 as holding, the serial
   shielded (5378 and every repeat of it, 2505 until it is known not to be one), and the recording. In Home Assistant as a diagnostics-only
   entry, and in the scripts. It goes out alone, so an owner's document can answer the questions above.
2. **The map** from the owner's list, with their leave and their name beside it (`doc/attribution.md`), each register confirmed by that
   document; then sensors, device page and dashboard, counted in a Site's PV power once.
3. **The extended test**, on the engine the SG's test uses (`string_inverter/capability_test.py`), with leave, restore first: the power
   limitation's readback, and its effect on the output in daylight (at about half, only above a minimum output). It is built only once the
   holding registers are known from a document or step 1; none is written to find out. A number for the limit only after a watched write.
4. Auto repeat, options page, texts in English and German, simulator, compatibility table, a row in devices-wanted.

## Not in this task

The owner's SG8.0RT: supported already, a diagnosis of it is wanted.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 20:44 CET: register search finished. No official list; S800S owners' posts and openWB are in the wiki (device-s1600s, where-are-sungrows-documents). Three commits are local, the push is not approved yet. The #773 reply draft (tmp/replies.md) now asks what 4990 and 5000 answer. Next: the maintainer posts it, then the owner's answer.

2026-12-20 21:20 CET: built step 1 without the owner's answer: the search recognises a micro by model text 2516 (exact S450S/S800S/S1000S/S1600S) and serial 5378 where 4990 names nothing (discovery.async_identify_micro_on, config_flow_probes.async_probe); entry kind micro_inverter, diagnosis only, raw bands dump.MICRO_INVERTER_BANDS, serial masked plus the text guard; scripts read it through ihomemanager_direct. Tests: tests/test_micro_inverter.py. Unconfirmed on hardware: needs an owner's diagnosis. Release 0.1.82 asked by the maintainer.

2026-12-20 21:22 CET: search fallback and diagnosis built, docs and wiki updated, uncommitted; make check running, then release 0.1.82 (note drafted in tmp/release-0.1.82.txt).

2026-12-20 21:46 CET: first gate had 3 failures (tests pinning the unit order; the micro question on unit 1 adds a step), expectations updated; second gate running, then release 0.1.82.

2026-12-20 22:16 CET: released in 0.1.82 (gate 13218 passed, release workflow, PyPI pin and preview mirror verified). Waits for an owner's diagnosis; the #773 draft should now ask for one on 0.1.82.

2026-12-20 23:06 CET: Session closed. Released in 0.1.82: the search finds a microinverter and its diagnosis reads it raw. Nothing in it is confirmed on hardware yet. Next: an owner's diagnosis from #773 (the reply is drafted for the maintainer), then the map from 2516 and 5378 once the list's author grants leave.

2026-12-30 20:35 CET: first two S1600S readings ingested (9367027): PVSonnenfreund's anon-067133 and anon-335471, PEARL-S_03001.02.04, terminal diagnosis 1.0.13b1, unit 1 on 502 (device-diagnosis/results/micro_inverter/). Model text at 2516 and firmware at 2582 answer; serial at 5378, and 2505 holds the same text; input 4949-5214 and holding 4999-5158 silent (no SG or hybrid block, as the search assumes). 2597 and 5800 hold the same text on both units, so not a unit's serial. 5333-5338 read in pairs (37/435, 8/326 ...), 5506 read 5 and 5509 0 on both, holding 32214 0, 32230 and 32223 0xFFFF: meanings unknown. Done-when 2 holds for the terminal diagnosis. Next for 4: what 5506/5509 hold. A guided step would answer it without a write: the owner sets a power limit in the app, types it, presses Done, and the step watches 5506-5509 (kind micro_inverter in sungrow_modbus.interactive_diagnosis; a micro entry sets up neither guided steps nor a recording today, entry_kinds.async_setup_micro_inverter). Until then two terminal diagnoses, the limit changed in the app between them, give the same evidence. Leave for the register list (#773) still open.

2026-12-30 20:59 CET: the guided step built: micro_inverter_power_limit (src/sungrow_modbus/micro_inverter/interactive_diagnosis.py) watches input 5506/5509, asks the limit in W, judges 5509's unit; the micro entry sets it up over its unit with the firmware read at setup. devices-wanted item 19 asks for it. It uses 5506/5509 from the owner's list, so the leave asked in #773 now covers them too; the reply draft asks again. Next: a run on a unit, then a control only after a watched write.

2026-12-30 22:37 CET: the owner's register overview from #773 ingested (raw/s1600s-register-overview-pvsonnenfreund-2026-12-30.md, its source page, device-s1600s), with their leave to use the list and the overview, credited as PVSonnenfreund (doc/architecture.md, Register sources). It answers open questions 1 (4990 and 5000 answer neither as input nor as holding; 2505 is the serial), 3 (the codes of 5221; 5506 0 off, 2 on) and part of 4 (holding 31204 the switch, 0xAA/0x55, followed when switched in the app; 31206 the limit in 0.1 W, one value). The diagnosis dumps are keyed by protocol address: 5506 and 5509 hold 0 and 800, not 5 and 0 (wiki and the two docstrings in src/sungrow_modbus/micro_inverter/ corrected). Follow-ups: (a) micro_inverter_power_limit watches only the input readback 5506/5509; add holding 31204 and 31206, the registers a write would go to, before 1.1.0b1 is pushed, or in the next beta; (b) the standalone diagnosis reads neither: add holding 31200-31226 to dump.MICRO_INVERTER_BANDS, so an owner who will not run Home Assistant (this one) can settle the limit with two read-only runs, one with a limit set in the app (the #773 reply in tmp/replies.md promises this); (c) the owner's scans got exception responses in input 4950-5215 and holding 5000-5159 where the dumps say no_answer: check whether the dump records a refusal as no_answer there (failed-read-is-not-refusal); (d) a block read across input 30339 came back shifted by one address on both units: keep a band from spanning it, as with padded frames. Uncommitted: the files of this ingest, committed next.

2026-12-30 22:43 CET: follow-ups (a) and (b) done, uncommitted: the library's Step reads once per register space (spans, watching; decode takes one read per span, a refused one leaves its fields out; Sample.refused, the run's refused_fields, section schema 2), the HA runner's tick reads each span (a refused space keeps the other's values, a timeout in either is a gap); micro_inverter_power_limit watches holding 31204/31206 (MicroInverterPowerLimitSetting) beside input 5506/5509 and judges 31206's unit (setting_changed, switch_changed, setting_counts_per_w, setting_unit); dump.MICRO_INVERTER_BANDS reads holding 31200-31229. The script pins 1.1.0b1, so it reads the band from the next release after it. Tests: test_interactive_diagnosis.py, test_interactive_diagnosis_entry.py (171 passed with the micro tests). Docs: architecture (Interactive diagnosis), reference (Microinverter documents), devices-wanted item 19, wiki interactive-diagnosis and device-s1600s, log. Running: make check (/tmp/micro-step-check.log). Next: on green, commit. Open: (c) rejections vs no_answer, (d) the 30339 shift.

2026-12-30 22:52 CET: make check green (exit 0, 16086 passed); committed. The script reads holding 31200-31229 from the release after 1.1.0b1 (its pin). Open: (c) rejections vs no_answer, (d) the 30339 shift; the #773 reply (tmp/replies.md) waits for that release.

2026-12-30 23:12 CET: 1.1.0b1's release run (52840741285) finished, conclusion cancelled, pre-release release not found. It is built from 61e1558, so its power-limit step watches only input 5506/5509 and its diagnosis reads no holding 31200-31229; 199e3fa (pushed) brings both with the next beta, which the script's pin then follows. Next: that beta, then the #773 reply in tmp/replies.md. Open: (c) rejections vs no_answer, (d) the 30339 shift. Nothing uncommitted for this task.

2026-12-31 18:00 CET (backlog revision): the event it waited on happened (the owner's register overview with leave, ingested 2026-12-30 22:37), so it is dropped from requires. #841 (PVSonnenfreund) brings three read-only runs on 1.1.0b1 with the limit changed in the app: holding 31206 the limit in 0.1 W, input 5509 in W, and a new holding 31205 at 0.1 % of the rated 1600 W; for T-061 (Ingest new diagnoses) to ingest, then this task's step 2.

2027-01-01 13:15 CET: #841's three runs ingested (anon-067133, -2 to -4): holding 31206 is the limit in 0.1 W and input 5509 in W, each at two values; 31205 is new, the limit in 0.1 % of 1600 W, a setting or a mirror unknown. Step 2 (the map and the sensors) has what it needs: the owner's list with leave, and documents from two units. Step 3 waits on a watched write.

2027-01-01 13:58 CET: step 2 started on the maintainer's word: map, sensors, device page, dashboard; read-only.

2027-01-01 14:28 CET: step 2 built, read only, uncommitted while the gate runs. Library: the owner's map in micro_inverter/registers.py and SungrowMicroInverter (fast: output, inputs, input_power; medium: total, input_yield, power_limit; slowest: identity, rating); the model decides the PV inputs. Integration: own_device.py (the iHomeManager's coordinator and sensor, now shared; ihomemanager.py gone), micro_inverter_descriptions.py, names in English and German, a dashboard tab Microinverter (layout revision 25), the firmware on the device page; its diagnosis decodes the map beside the raw words, its recording samples the polled values. Tests on the five documents' own words: tests/test_micro_inverter_entities.py. In a Site's or a hybrid's PV power it counts only where its owner names its Active power as another generation source (doc/integration_help.md); unavailable at night, and the corrected sensors with it. Not proven: no entry has polled a real unit. Open: step 3 (the limit's write test, with leave), (c) rejections vs no_answer, (d) the 30339 shift; the #841 draft asks the owner to try 1.2.0b2.

2027-01-01 14:30 CET: running: make check, log /tmp/t316/gate2.log (read its own last line, 'make check exit N'). Uncommitted, this task's: src/sungrow_modbus/micro_inverter/, custom_components/sungrow_modbus/ (own_device.py and micro_inverter_descriptions.py new, ihomemanager.py deleted), scripts/generate/, scripts/helpers/review_names.py, tests/, README.md, doc/, device-diagnosis/*.md, .wiki/ (device-s1600s, index, log). Uncommitted, of T-316 (Stop during a run): tests/test_pv_generation_cut.py, which asks how long the PV cut's check waited instead of how often the clock slept; it goes in first, with the commit of that task. T-316 (Stop during a run), T-332 (Discharge at full PV) and T-344 (SG iHM allowed tests) are archived, uncommitted. t-353 is another session's: leave it out. Next: on green commit both, then make build and make hassfest, then ask the maintainer about 1.2.0b2: no tag and no push before that.

2027-01-01 14:39 CET: step 2 committed; make check (17004 passed), make build and make hassfest all exit 0. Waits on hands: an owner runs 1.2.0b2 on a real unit (values against the app, the return in the morning), then step 3 with their leave.

2027-01-01 14:42 CET: nothing running. 1.2.0b2 is ready and waits on the maintainer's go, asked at 14:40: no tag, no push before it (commits ahead, note in tmp/note-1.2.0b2.txt, reply drafts in tmp/replies.md). After the go: the release skill. Left from T-316 (Stop during a run): the dev instance's continuous mode (config-real) was on and is off since the test, the maintainer told; the host route to the SH10RT is removed. Uncommitted: this note and backlog/SUMMARY.md; t-353 is another session's.

2027-01-01 17:12 CET (save): 1.2.0b2, which carries the readings, is pushed; its release run waits for the build and the approval, see T-368 (Pin GitHub's actions). The reply for #841 in tmp/replies.md is to post once it is out. Uncommitted: this note.

2027-01-01 17:46 CET: the first 1.2.0b2 run was cancelled unpublished for T-379 (Sparse WiNet-S live values); 1.2.0b2 is tagged again after it.

2027-01-01 18:29 CET: 1.2.0b2 is published as a pre-release; the owners can try it.
<!-- SECTION:NOTES:END -->
