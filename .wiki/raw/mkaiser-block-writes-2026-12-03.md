# Block writes (0x10) to the schedules at the maintainer's SH10RT, 2026-12-03

The maintainer's SH10RT (`anon-37323352958`), SAPPHIRE-H_B001.V000.P020, over TCP port 502 at the
address the dev instance's entry (`config-real/`) holds, wired, unit 1, from the dev container with pymodbus; the maintainer asked for the test
(T-155 (Forced-charging schedule gate)). Question: does this firmware take function 0x10 on the
forced-charging schedule (33208-33219) and the weekday discharge windows (33151-33158), as it takes
0x06, and is a refused block all or nothing? Baseline for the SH-T, where 0x06 to 33209 is refused.

Register numbers below; on the wire each is one lower. Every write's result is the inverter's own
answer over the cable; "changed" compares a read of 33151-33187 and 33208-33219 before and after it.
The snapshot was written to a file before the first write, and every register that differed from it
was written back with 0x06 and read back before the next test. Times CET.

## Run 2026-12-03 15:42 CET

- 15:42:14 snapshot written before any write: 33151-33158 [0, 0, 24, 0, 0, 0, 24, 0], 33179-33187 [170, 0, 0, 24, 0, 0, 0, 24, 0], 33208-33219 [85, 1, 10, 0, 20, 2, 100, 0, 0, 0, 0, 0]
- 15:44:56 final readback equals the snapshot: True
- 15:42-15:45 a first run wrote nothing: every second request on one connection was closed unanswered (a read-only probe: a request after each answer fails, the next on a new connection is answered). The script opens a connection per request from here on.

## Run 2026-12-03 15:45 CET

- 15:45:56 snapshot written before any write: 33151-33158 [0, 0, 24, 0, 0, 0, 24, 0], 33179-33187 [170, 0, 0, 24, 0, 0, 0, 24, 0], 33208-33219 [85, 1, 10, 0, 20, 2, 100, 0, 0, 0, 0, 0]
- 15:46:02 A: 0x10, one word, 33209 written with its own value (no-op): taken; changed nothing
- 15:46:09 B: 0x10, 33208-33214 written with their own values (no-op): taken; changed nothing
- 15:46:15 C: 0x10, 33208-33219 written with their own values (no-op): taken; changed nothing
- 15:46:22 D: 0x10, 33151-33158 written with their own values (no-op): taken; changed nothing
- 15:46:28 E: 0x10, 33210-33214 set to 02:00-02:30, 10 %, schedule off (33208 0x55): taken; changed {33210: (10, 2), 33212: (20, 2), 33213: (2, 30), 33214: (100, 10)}
- 15:46:30 restore 33210 <- 10 (0x06): taken
- 15:46:31 restore 33212 <- 20 (0x06): taken
- 15:46:33 restore 33213 <- 2 (0x06): taken
- 15:46:35 restore 33214 <- 100 (0x06): taken
- 15:46:39 restored to the snapshot (rounds 2), read back
- 15:46:45 F: 0x10, 33210-33213 with an invalid minute: [2, 60, 2, 30], schedule off: refused: exception 0x04; changed {33210: (10, 2)}
- 15:46:47 restore 33210 <- 10 (0x06): taken
- 15:46:51 restored to the snapshot (rounds 2), read back
- 15:46:57 G: 0x10, 33209 alone set to 0 (weekdays), schedule off: taken; changed {33209: (1, 0)}
- 15:46:59 restore 33209 <- 1 (0x06): taken
- 15:47:03 restored to the snapshot (rounds 2), read back
- 15:47:09 H: 0x06, 33209 set to 0, schedule off: taken; changed {33209: (1, 0)}
- 15:47:11 restore 33209 <- 1 (0x06): taken
- 15:47:15 restored to the snapshot (rounds 2), read back
- 15:47:17 final readback equals the snapshot: True

## What it shows

- P020 takes function 0x10 on the forced-charging schedule (one word, 33208-33214, 33208-33219) and on
  the weekday discharge windows (33151-33158), as it takes 0x06; a no-op block changes nothing.
- 33209 takes 0 (weekdays) by 0x06 and by 0x10 alike, with the schedule off.
- **A refused block is not all or nothing.** The block 33210-33213 with minute 60 in its second word
  was refused with exception 0x04, and its first word, 33210, was stored anyway: the inverter writes
  word by word and stops at the first it refuses. A refused 0x10 can leave the house changed, so
  anything that writes a block must read it back and restore after a refusal too.
- The schedule stayed off (33208 0x55) throughout, so no write could start a charge.
