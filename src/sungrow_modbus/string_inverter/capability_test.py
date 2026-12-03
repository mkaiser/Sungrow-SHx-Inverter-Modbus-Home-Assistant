"""The SG's capability test: its documented controls, as a table.

Sungrow's SG protocol V1.1.58 (section 3.2 a)) documents three controls worth
a watched write here; the notes are
`.wiki/raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`:

* **holding 5006, Start/Stop**: 0xCF start, 0xCE stop. Every SG diagnosis reads
  0xCF, an SG15RT in Standby included, so the word is the last command and
  input 5038 is the state.
* **holding 5007, the power limitation switch**: 0xAA on, 0x55 off.
* **holding 5008, the power limitation setting**, 0.1 % of rated power. The
  SG15RT reads 1100 with the switch on; whether that is the overload ceiling
  (5020) or evcc's "reset to 110 % while off" is what check one records.

Three checks, each run only with the owner's consent:

1. `power_limitation_readback`: switch on, a setting written and read back,
   both put back -- the setting first, then the switch.
2. `power_limitation_effect`: a limit near half what the inverter makes now,
   whatever share of its rating that is, so a winter day can judge it; its
   output (input 5031) has to settle under it, and come back once the limit
   is put back. A cloud makes it INCONCLUSIVE, never NO_EFFECT or CONFIRMED.
3. `start_stop`: from Run only: 0xCE, Stop and no output; 0xCF, Starting, Run
   and output again. Off by default: it costs generation.

Never written, read only: the export limitation (5010, 5011, 5015 -- a site's
grid setting), the clock, power factor and reactive power, overload (5020).
The engine is `capability_test.documented`; this is only the SG's table.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..addresses import reg
from ..capability_test.documented import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    Check,
    Control,
    Port,
    Sample,
    StartStop,
    Table,
    Verdict,
    Write,
    switch,
)
from .registers import WORK_STATES

START_WORD = 0xCF
STOP_WORD = 0xCE

START_STOP = Control("start_stop", reg(5006))
LIMITATION_SWITCH = Control(
    "power_limitation_switch", reg(5007), encodings=((0xAA, 0x55),)
)
#: 0-1100 per Appendix 5's power-limited range; restored before the switch,
#: so the setting goes back while the switch still lets it be written.
LIMITATION_SETTING = Control(
    "power_limitation_setting", reg(5008), low=0, high=1100, restore_rank=-1
)

#: Input 5038's codes that mean the inverter feeds the grid, and that it is
#: stopped by a command (Appendix 1).
RUNNING = frozenset(
    code
    for code, name in WORK_STATES.items()
    if name in ("run", "derating run", "alarm run", "dispatch run")
)
STOPPED = frozenset(
    code for code, name in WORK_STATES.items() if name in ("stop", "key stop")
)

#: Below this output an SG's output is too small to judge a limit against.
#: The limit is a share of what it makes now, not of its rating: an SG15RT's
#: sunny December day peaked at 7 % of its rating, and a floor of 20 % kept
#: its check waiting until spring
#: (`.wiki/raw/nicklas-la-sg15rt-recording-2026-12-03.md`).
EFFECT_FLOOR_W = 400

#: How close to the limit the output has to settle, and how far it has to
#: come back once the limit is lifted: a share of the output before.
EFFECT_TOLERANCE = 0.15

#: The lowest limit the effect check writes, in 0.1 % of the rating: never
#: asks an SG to stop altogether by way of its limitation. An output whose
#: half is under it is too small to judge.
LOWEST_LIMIT = 20


async def sample(port: Port) -> dict[str, Any]:
    """Read what the SG is doing: its state, its output and its rating.

    Raises on a lost link, as a sample must: a lost read is not a zero.
    """
    power = await port.read("input", reg(5031), 2)
    state = await port.read("input", reg(5038), 1)
    rated = await port.read("input", reg(5001), 1)
    return {
        "state": state[0],
        "power": power[0] | (power[1] << 16),
        "rated_w": rated[0] * 100,
    }


def _running(sample_: Sample) -> bool:
    return sample_.get("state") in RUNNING


def _producing(sample_: Sample) -> str | None:
    """Why the output is too small to judge a limit against, or None."""
    if not _running(sample_):
        return f"the inverter is not running (work state {sample_.get('state'):#x})"
    rated = sample_.get("rated_w") or 0
    if rated <= 0:
        return "the rated power did not read"
    floor = _lowest_output(rated)
    if sample_.get("power", 0) < floor:
        return (
            f"it makes {sample_.get('power')} W, under {floor:.0f} W: too little "
            "to judge a limit against"
        )
    return None


def _lowest_output(rated: int) -> float:
    """Return the least output a limit is judged against.

    `EFFECT_FLOOR_W`, or twice the lowest limit, so half of it can be written.
    """
    return max(EFFECT_FLOOR_W, 2 * LOWEST_LIMIT / 1000 * rated)


def _other_setting(snapshot: Mapping[str, int], _sample: Sample) -> int | None:
    """Return a setting unlike the house's: 90 %, or 80 % if it was 90."""
    return 800 if snapshot[LIMITATION_SETTING.name] == 900 else 900


def _half_of_now(_snapshot: Mapping[str, int], before: Sample) -> int | None:
    """Return a limit near half the output now, as 0.1 % of the rating."""
    rated = before.get("rated_w") or 0
    if rated <= 0:
        return None
    share = round(float(before.get("power", 0)) / rated * 1000 / 2)
    return max(LOWEST_LIMIT, min(1000, share))


def _limited(
    before: Sequence[Sample], after: Sequence[Sample], written: Mapping[str, int]
) -> Verdict:
    """Judge the output against the limit written, over the last third."""
    rated = before[0].get("rated_w") or 0
    limit_w = written[LIMITATION_SETTING.name] / 1000 * rated
    start = before[0].get("power", 0)
    tolerance = EFFECT_TOLERANCE * start
    powers = _tail(after)
    if powers is None:
        return Verdict(INCONCLUSIVE, "the output did not read")
    detail = (
        f"output {start} W before, {powers[-1]} W after a limit of "
        f"{written[LIMITATION_SETTING.name] / 10:g} % ({limit_w:.0f} W)"
    )
    if all(p <= limit_w + tolerance for p in powers):
        return Verdict(CONFIRMED, detail)
    if all(p >= start - tolerance for p in powers):
        return Verdict(NO_EFFECT, detail)
    # Fell, but not under the limit: the sun or the limit, not told apart.
    return Verdict(INCONCLUSIVE, detail)


def _tail(samples: Sequence[Sample]) -> list[int] | None:
    """Return the output over the last third of a watch, or None if unread."""
    powers = [s.get("power") for s in samples[-max(1, len(samples) // 3) :]]
    if not powers or any(not isinstance(p, int) for p in powers):
        return None
    return powers  # type: ignore[return-value]


def _came_back(
    before: Sequence[Sample], lifted: Sequence[Sample], written: Mapping[str, int]
) -> str | None:
    """Why the output did not rise again once the limit was put back, or None.

    Under the limit and back over it with the restore is the limit; under it
    and staying there is as likely the sun, which a limit-sized cloud does.
    """
    rated = before[0].get("rated_w") or 0
    limit_w = written[LIMITATION_SETTING.name] / 1000 * rated
    margin = limit_w + EFFECT_TOLERANCE * before[0].get("power", 0)
    powers = _tail(lifted)
    if powers is None:
        return "the output did not read after the restore"
    if max(powers) > margin:
        return None
    return (
        f"the output stayed at {powers[-1]} W after the restore, not over "
        f"{margin:.0f} W: the sun may have fallen with the limit"
    )


TABLE = Table(
    device="SG",
    sample=sample,
    checks=(
        Check(
            name="power_limitation_readback",
            writes=(
                switch(LIMITATION_SWITCH, True),
                Write(LIMITATION_SETTING, _other_setting),
            ),
        ),
        Check(
            name="power_limitation_effect",
            gate=_producing,
            writes=(
                switch(LIMITATION_SWITCH, True),
                Write(LIMITATION_SETTING, _half_of_now),
            ),
            effect=_limited,
            released=_came_back,
        ),
        Check(
            name="start_stop",
            gate=_producing,
            start_stop=StartStop(
                START_STOP,
                start=START_WORD,
                stop=STOP_WORD,
                is_stopped=lambda s: (
                    s.get("state") in STOPPED and s.get("power", 0) == 0
                ),
                is_running=lambda s: _running(s) and s.get("power", 0) > 0,
            ),
        ),
    ),
)

#: What auto repeat waits for, in words: `_producing`'s floor.
PRODUCING = (
    f"output over {EFFECT_FLOOR_W} W, and over {2 * LOWEST_LIMIT / 10:g}% of the rating"
)

#: What auto repeat waits for before it starts a run for each check, tested
#: on a sample of `sample`'s shape: the same gates the checks apply, so a run
#: started for a check does not skip it at once. The readback needs the
#: inverter feeding the grid: an SG at night may not answer at all.
NEEDS: dict[str, tuple[str, Callable[[Sample], bool]]] = {
    "power_limitation_readback": (
        "the inverter feeding the grid",
        _running,
    ),
    "power_limitation_effect": (
        PRODUCING,
        lambda s: s.get("state") is not None and _producing(s) is None,
    ),
    "start_stop": (
        PRODUCING,
        lambda s: s.get("state") is not None and _producing(s) is None,
    ),
}

#: The checks a run may do, by the consent each needs.
LIMITATION_CHECKS = frozenset({"power_limitation_readback", "power_limitation_effect"})
START_STOP_CHECKS = frozenset({"start_stop"})


def firmware_key(device: Any) -> str:
    """Return what an SG's evidence is kept for: type code, ARM and DSP.

    An SG reports no inverter firmware string, only these; a finding on one
    triple says nothing about another.
    """
    identity = device.identity
    code = device.device_type_code
    return "/".join(
        (
            f"{code:#06x}" if code is not None else "unknown",
            str(getattr(identity, "arm_software", None) or "").strip(),
            str(getattr(identity, "dsp_software", None) or "").strip(),
        )
    )
