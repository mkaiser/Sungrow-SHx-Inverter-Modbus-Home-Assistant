# Global MPP scan (holding 30230) on hardware, mkaiser's SH10RT, 2026-12-24

For #819. From the dev container straight to the inverter's own LAN port (unit 1), a second TCP session beside the
production instance's proxy; a scratch raw-socket script, function codes 3, 4 and 6, one request at a time, 1 s apart.
No Sungrow document names 30230 (hybrid protocol V1.1.2-V1.1.17, SG V1.1.53 and V1.1.58, the SH user manuals
searched); the community's account (discussion #261, photovoltaikforum thread 166134) is 0xAA starts one scan and the
inverter writes 0x55 back within about a second. Times are CET.

## Before any write

- 10:21:46 holding 30230 reads **0x0055**, four reads over 3 s. State 13000 0x0040 (Running), MPPT1 421 V 0.1 A,
  MPPT2 476 V 0.4-0.5 A, total DC power (5017) 234-244 W, total active power (13034) 113-114 W.
- The session dropped on the fifth request (no answer, connection closed): not a refusal, the script reconnects.

## First write, 10:22:30

- Write single register (function 6) 30230 = 0x00AA: the inverter **echoed the request** (`06 7615 00aa`), an
  accepted write.
- The next request, 1 s later, **dropped the session**; reconnected after 5 s.
- At 7 s 30230 read **0x0055** again, and every read to 120 s did. The session dropped every fourth snapshot
  after that (every 13th request or so), as before the write.
- No visible dip at 1 s sampling from 7 s on: total DC power 220-245 W throughout (242 W before), MPPT1 402-419 V,
  MPPT2 449-475 V (422 V and 487 V just before), state 0x0040 throughout. Whatever the scan did, it was over by 7 s
  or too small to see at 240 W, or it did not run.

## Second write, 10:26:38, sampled every 0.2 s

Reads of 5011-5018 only (one request each), the write in the same session; the session dropped every 5 s
throughout and the script reconnected in 0.7 s (the drops come at a fixed cadence, before and after the write
alike: contention with the production poll, not the write). From the log (`.testdata/gscan-run2.log`, not tracked),
seconds after the start:

| s | MPPT1 | MPPT2 | total DC |
| --- | --- | --- | --- |
| 0.0-1.4, before | 414-421 V 0.1 A | 465-476 V 0.4 A | 220-231 W |
| 1.64 | write 30230 = 0xAA, echoed `06 7615 00aa` | | |
| 1.84 | 414.0 V | 471.0 V | 220 W |
| 2.05 | 414.0 V | 471.0 V | **0 W** |
| 2.25 | **358.5 V** | **518.0 V** 0.3 A | 196 W |
| 2.46 | 358.5 V | 518.0 V | **0 W** |
| 2.66 | 473.7 V 0.0 A | 517.8 V | 218 W |
| 2.86 | **517.5 V** 0.0 A | **277.2 V** 0.5 A | 140 W |
| 3.07 | 517.5 V | 277.2 V | 210 W |
| 3.27 | 463.1 V | 481.7 V | 224 W |
| 4.2-44.3, after | 423-437 V 0.1 A | 450-469 V 0.4-0.5 A | 212-239 W |

- **The write starts a global MPP scan.** Both trackers swept their voltage (MPPT1 358-518 V, MPPT2 277-518 V)
  within 0.4-1.6 s of the write, total DC power read 0 W twice, and both settled at new points about 1.6 s after
  the write: MPPT1 about 10 V higher than before.
- At about 220 W of PV the scan costs about 1.5 s of reduced power. Sungrow's word reads volts in 0.1 V steps,
  and the 5011-5018 block refreshes about every 0.4 s (pairs of equal readings).
- State stayed Running; nothing else changed. 30230 is not readable as 0xAA after a write at this sampling: the
  inverter writes 0x55 back faster than the session's next read of it (run 1: 0x55 by 7 s).

## The capability test's "global MPP scan" check, 10:37

The library's new check (`capability_test/effects_scan.py`) run alone through the capability test's own preflight
and restore, over the cable; firmware ARM `SAPPHIRE-H_01011.95.12`, inverter `SAPPHIRE-H_B001.V000.P020`.
Preflight found `GLOBAL_MPP_SCAN` (30230 read a mode code) and the link a cable.

- Verdict **the inverter did as it was told** (`CONFIRMED`): "mppt2_voltage went from 481 V to 369 V after 0xAA,
  110 V outside its range before the write".
- The restore found nothing touched to put back; 30230 read 0x55 afterwards.
