---
type: source
title: nicklas-la-sg15rt-recording-2026-12-03.md
source_path: raw/nicklas-la-sg15rt-recording-2026-12-03.md
ingested: '2026-12-03'
created: '2026-12-03'
tags: [recording, string-inverter, sg15rt, beryl-s, nicklas-la]
---

# nicklas-la's SG15RT, recorded across a sunny day

The first SG recorded in daylight: 06:44 to 14:59 UTC on 2026-12-03, from the recording in the
diagnostics download behind [the second reading](sg15rt-3p-nicklas-la-anon-40465845536-2-summary.md),
posted to #786. Source: `raw/nicklas-la-sg15rt-recording-2026-12-03.md`.

- **Two trackers produce, MPPT3 to MPPT12 read 0 all day**: MPPT1 up to 338.6 V, 1.3 A; MPPT2 up to
  577.1 V, 2.7 A. That measures the SG15RT's count of 2 in `MPPT_COUNTS`
  (`src/sungrow_modbus/string_inverter/registers.py`), unmeasured until now.
- **Peak 1058 W at 11:53 UTC**, 7 % of 15 kW, so the extended test never ran: it waited for output
  over 20 % of the rating. The floor is now an absolute one, judged against half the output
  (`EFFECT_FLOOR_W`, `src/sungrow_modbus/string_inverter/capability_test.py`), because of this day.
  The power limitation, 5008 at 110.0 %, is still unwatched on any SG.
- **Work state under load**: standby, a few minutes of starting and standby alternating, then run
  from 07:39 to 14:01 UTC, and standby again with one sample `uninitialized` at 14:26.
- **Grid side under load**: three phases at 1.4 A each, power factor 1.0, AC 1058 W against DC 1090 W.
- **The meter block read 0 throughout**, exported energy included, while the inverter fed in, so no
  meter is read here ([zero means absent](../concepts/zero-means-absent.md)).
- **Per-string currents (input 7013-7032)**: three words move, 7013, 7015 and 7016; 7014 and
  7017-7032 stay 0. The owner reports four strings on two MPPTs (see
  [the installation](../entities/installation-nicklas-la.md)); which string each word is, and its
  scale, are open.
