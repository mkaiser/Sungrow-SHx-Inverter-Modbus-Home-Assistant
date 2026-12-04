---
type: source
title: nicklas-la-sg15rt-recording-2026-12-04.md
source_path: raw/nicklas-la-sg15rt-recording-2026-12-04.md
ingested: '2026-12-04'
created: '2026-12-04'
tags: [recording, string-inverter, sg15rt, beryl-s, nicklas-la]
---

# nicklas-la's SG15RT, recorded across a second day

07:06 to 14:36 UTC on 2026-12-04 on 0.1.65, from the recording in the diagnostics download behind
[the third reading](sg15rt-3p-nicklas-la-anon-40465845536-3-summary.md), posted to #786. Source:
`raw/nicklas-la-sg15rt-recording-2026-12-04.md`. It repeats
[the first recorded day](nicklas-la-sg15rt-recording-2026-12-03-summary.md).

- **Two trackers again**: MPPT1 up to 348.0 V, 1.4 A; MPPT2 up to 551.8 V, 3.1 A; MPPT3 to MPPT12
  read 0 in every sample.
- **Peak 1273 W at 09:32 UTC**, 8.5 % of 15 kW, so 0.1.65's limitation check, which waits for 20 %
  of the rating, never ran: 5008 stayed at 110.0 % all day. Output was 600 W or more from 09:11 to
  13:13 UTC, which the check in the code now (half the output, from 400 W and 4 % of the rating:
  `EFFECT_FLOOR_W`, `src/sungrow_modbus/string_inverter/capability_test.py`) would have used; that
  change is not released yet. The power limitation is still unwatched on any SG.
- **The meter block read 0 throughout** while the inverter fed in, as the day before
  ([zero means absent](../concepts/zero-means-absent.md)).
- **Per-string currents**: the same three words move, 7013, 7015 and 7016 (highest 126, 115, 188);
  their mapping to the four strings and their scale stay open.
