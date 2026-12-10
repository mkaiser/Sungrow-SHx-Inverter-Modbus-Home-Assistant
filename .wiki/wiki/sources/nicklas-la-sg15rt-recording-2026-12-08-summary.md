---
type: source
title: nicklas-la-sg15rt-recording-2026-12-08.md
source_path: raw/nicklas-la-sg15rt-recording-2026-12-08.md
ingested: '2026-12-10'
created: '2026-12-10'
tags: [recording, string-inverter, sg15rt, beryl-s, nicklas-la, capability-test]
---

# nicklas-la's SG15RT, recorded across a third day

All of 2026-12-08 on 0.1.67 and the morning of 2026-12-09 on 0.1.68, from the recordings in the downloads behind
[the fourth](sg15rt-3p-nicklas-la-anon-40465845536-4-summary.md) and
[fifth readings](sg15rt-3p-nicklas-la-anon-40465845536-5-summary.md), posted to #786. Source:
`raw/nicklas-la-sg15rt-recording-2026-12-08.md`.

- **The limitation's effect check had its output and was not completed.** Output was 600 W or more from 11:13 to
  12:48 UTC, peak 957 W at 11:54, which is what the check needs here (`_producing`,
  `src/sungrow_modbus/string_inverter/capability_test.py`). The samples have no gap outside the dumps, and the
  recording skips a sample while a run holds the link, so no run lasted longer than about a minute. A check that
  watches the output takes at least that (30 s under the limit, 30 s after it).
- **A short run right after sunrise did take place, by the owner's account**, on both mornings, at about 100 W. That
  fits the readback check, which needs only a running inverter, and not the effect check, which waits for output.
- **What that run found is not in the download**: the download of an SG's entry leaves the kept runs out
  (`_async_string_inverter_diagnostics`, `custom_components/sungrow_modbus/diagnostics.py`), where the document of
  *Diagnosis: start* carries them. So a missing result says nothing about whether a test ran, on this day or on
  [2026-12-04](nicklas-la-sg15rt-recording-2026-12-04-summary.md). The runs are kept for 30 days and would come
  with a download from a corrected version.
- **The limitation read back unchanged**: 5007 `0xAA`, 5008 110.0 % in every sample of both days.
- **Two trackers again**, MPPT3 to MPPT12 at 0; the same three per-string words move (7013, 7015, 7016).
