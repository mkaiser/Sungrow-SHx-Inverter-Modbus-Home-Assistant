# T046 - Battery power where 5214 is refused (#655, #770)

The fallback to 13022 is built on ten firmwares' evidence but has never met a house that refuses 5214. Once one
is seen: decide whether the *Battery power* entity falls back too, and check *Inverter self consumption
(estimated)* on that path (its other questions are settled: a 15-minute mean, an energy sensor, and the number
kept in Standby). Evidence: `.wiki/wiki/queries/is-battery-power-firmware-dependent.md`.

Decided (maintainer, 2026-11-11): not to be asked for on #655.

Wanted: a diagnosis of an SH8.0RS on #655's firmware, or of SAPPHIRE 51.0x. A third-party battery is not enough:
the maintainer's is one and its 5214 answers, so what is wanted is a house where the register is refused.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
