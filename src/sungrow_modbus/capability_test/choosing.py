"""What a run writes: a value that shows a decade error, a window, a cap.

And where the owner's settings stop a discharge. Pure functions of what was read.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
import math

from .probes import MODE_ON, Probe
from .thresholds import FORCED_EFFECT_W

#: Values a device might already be holding, so writing one proves nothing when
#: the device ignores the write. Avoided rather than forbidden: `_admissible`
#: rejects them, and `choose_probe` steps away rather than giving up.
ROUND_NUMBERS = frozenset({0, 5, 10, 50, 100, 500, 1000, 5000, 10000})

TWO_SIDED = "a decade error either way would be visible"
ONE_SIDED_UP = "only a ten-times-too-large value would be visible"
ONE_SIDED_DOWN = "only a ten-times-too-small value would be visible"
DECADE_OUT_OF_RANGE = "no decade error would be visible; it could only be refused"


def _admissible(
    value: float,
    lo: float,
    hi: float,
    step: float,
    factor: float,
    current: float | None,
) -> bool:
    """Whether a probe value can carry evidence.

    Six conditions, and each one exists because its absence produces a result
    that *looks* like a measurement:

    * zero is the worst probe there is, because ten times zero and a tenth of
      zero are both zero;
    * out of bounds is refused, and a refusal says nothing about scale;
    * the value the register already holds cannot distinguish a device that
      wrote it from a device that ignored the write;
    * a value off the step or off the factor comes back rounded. On a scale-10
      field `encode` rounds half to even -- 205 W lands at 200 and 215 W at 220
      -- so a probe on a half-step produces an off-by-one raw that reads
      exactly like a finding and is not one;
    * a round number is what a device is most likely to be sitting on already.
    """
    if value == 0:
        return False
    if not lo <= value <= hi:
        return False
    if current is not None and math.isclose(value, current):
        return False
    if step and not math.isclose(value % step, 0.0, abs_tol=1e-9):
        return False
    if factor and not math.isclose((value / factor) % 1.0, 0.0, abs_tol=1e-9):
        return False
    return value not in ROUND_NUMBERS


def visibility(value: float, lo: float, hi: float) -> str:
    """Say which decade errors this value would make visible.

    A decade error is worth far more as an *accepted wrong value* than as an
    exception: exception 0x04 is what the inverter also returns for a value
    that is legitimately out of range, so a refusal cannot tell the two apart.
    The window where both `10*v` and `v/10` stay inside the bounds is where the
    evidence is.
    """
    up = value * 10 <= hi
    down = value / 10 >= lo and value / 10 > 0
    if up and down:
        return TWO_SIDED
    if up:
        return ONE_SIDED_UP
    if down:
        return ONE_SIDED_DOWN
    return DECADE_OUT_OF_RANGE


def choose_probe(
    probe: Probe,
    lo: float,
    hi: float,
    current: float | None,
    taken: Iterable[float] = (),
) -> tuple[float | None, str]:
    """Return a value to write, and what it would be able to show.

    Prefers the top of the decade window, because the largest signal is the one
    least likely to be lost in a clamp or a rounding. A hand-picked `preferred`
    wins where it is admissible and unused, since a few of these registers have
    a value that is obviously better than arithmetic would find -- 3 % for a
    minimum state of charge is chosen to sit below any real battery level, not
    because it is near a window edge.

    `taken` makes every value in a run unique, which is how a wrong address
    becomes visible: reading 800 out of the export register when 600 was
    written there names the mix-up instead of reporting two unrelated failures.
    """
    seen = {float(value) for value in taken}
    step = probe.step or 1.0
    factor = probe.spec_units_per_count

    if probe.preferred is not None:
        candidate = float(probe.preferred)
        if candidate not in seen and _admissible(
            candidate, lo, hi, step, factor, current
        ):
            return candidate, visibility(candidate, lo, hi)

    # The window first, then the whole range: a value that can show a decade
    # error is worth more than one that merely fits.
    windows = ((max(lo, 10 * lo), min(hi, hi / 10)), (lo, hi))
    for low, high in windows:
        if high < low:
            continue
        top = math.floor(high / step) * step
        bottom = math.ceil(low / step) * step
        candidate = top
        while candidate >= bottom:
            if candidate not in seen and _admissible(
                candidate, lo, hi, step, factor, current
            ):
                return candidate, visibility(candidate, lo, hi)
            candidate -= step
    return None, DECADE_OUT_OF_RANGE


def window_around(
    now: datetime, before: int, after: int
) -> tuple[int, int, int, int] | None:
    """Return a window from `before` minutes before now to `after` after it.

    As (start hour, start minute, end hour, end minute), or None where it
    would cross midnight: a schedule window is one day's, and which way a
    wrapping one is read is not known.
    """
    minute = now.hour * 60 + now.minute
    start, end = minute - before, minute + after
    if start < 0 or end >= 24 * 60:
        return None
    return (*divmod(start, 60), *divmod(end, 60))


def window_away(now: datetime) -> tuple[int, int, int, int]:
    """Return a one-hour window that cannot contain now, far from it.

    Late in the evening for a morning run and early in the morning for an
    afternoon one, so a window that is still in place when somebody looks is
    plainly not the owner's.
    """
    return (22, 0, 23, 0) if now.hour < 12 else (1, 0, 2, 0)


def discharge_floor(
    minimum: float | None, reserve: float | None, backup_mode: float | None
) -> float:
    """Return the state of charge the owner's settings stop a discharge at, in %.

    The higher of the minimum (13059) and, with backup mode (13075) on, the
    backup reserve (13100). Measured: at the reserve five forced discharges at
    two houses read 0 W, and the same inverters gave 1250 W above it
    (`.wiki/wiki/entities/register-13100.md`). With backup mode off the reserve
    binds nothing, and a mode that did not read is not taken as on.
    """
    floor = float(minimum or 0.0)
    if backup_mode == MODE_ON and reserve is not None:
        floor = max(floor, float(reserve))
    return floor


def export_cap() -> float:
    """Return the cap to ask for, which is simply `FORCED_EFFECT_W`.

    Not a fraction of the current export. The write scale of 13074 is measured
    per device by `export_scale` and written at that factor, so the cap on the
    wire is the cap in reality, and a fraction small enough to stay binding
    under a decade error would curtail every honest house that much harder on
    every run.

    What leg C can still show: a write that lands a decade *small* -- 125 W
    where 1250 was asked -- binds harder and reads `EFFECT_SCALED`. A write
    that lands a decade *large* binds on nothing and reads `NO_EFFECT`,
    indistinguishable from an ignored write; leg B sees that from the raw word,
    and `tests/test_write_safety.py` fails on the library's half of it at
    commit time.
    """
    return FORCED_EFFECT_W


def pv_export(export: float | None, battery: float | None) -> float | None:
    """Return the export PV alone makes: all of it but what the battery gives.

    `battery` is positive while discharging. None where the export is unread.
    """
    if export is None:
        return None
    return float(export) - max(0.0, float(battery or 0.0))


def under_cap(power: float, cap: float | None) -> float:
    """Return `power`, or the house's cap (33047/33048) where that holds less.

    **A 0 is not a cap**: a dongle answers 0 for what it does not forward
    (`capabilities.ZERO_MEANS_ABSENT`), so only a positive limit counts.
    """
    if cap is None or float(cap) <= 0 or float(cap) >= power:
        return power
    return float(cap)


def room_for_discharge(pv: float | None, rated: float | None, discharge: float) -> bool:
    """Whether PV plus a forced discharge stays within the inverter's rating (5001).

    bigz2012's SH10RS on P073 gave 174.5 W of a 1250 W discharge with 9814 W
    of PV on its 10 kW rating, where the same machine gave 1256 W with 3.5 kW
    of PV: the inverter's output was full, and what it held back was judged a
    decade off. Without room, the check measures the rating, not the setting.
    The one rule for the check (`effects._no_room_for`) and for auto repeat's
    need (`ledger.NEEDS`), so a run is not started for a check it skips at
    once. True where PV or the rating is unread, or the rating reads 0.
    """
    return pv is None or not rated or float(pv) + discharge <= float(rated)
