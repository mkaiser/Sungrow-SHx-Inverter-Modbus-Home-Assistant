"""Leg C of a command: start one global MPP scan and watch the trackers sweep."""

from __future__ import annotations

from ..hybrid_inverter.capabilities import Capability
from .effects_bracket import BracketSteps
from .probes import GLOBAL_MPP_SCAN, GLOBAL_MPP_SCAN_START
from .records import EffectResult
from .thresholds import (
    SCAN_BEFORE,
    SCAN_MIN_SAMPLES,
    SCAN_MIN_W,
    SCAN_SAMPLE,
    SCAN_SWEEP_MIN_SAMPLES,
    SCAN_SWEEP_RATIO,
    SCAN_SWEEP_S,
    SCAN_SWEEP_V,
    SCAN_WATCH,
)
from .verdicts import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
    STOPPED,
    median,
)

#: The check's name, as the ledger, the unlock and the coverage know it.
CHECK = "global MPP scan"

#: The trackers' voltages, and the component that holds the first three. The
#: fourth is a read of its own, asked only where the inverter has one.
TRACKERS = ("mppt1_voltage", "mppt2_voltage", "mppt3_voltage")
TRACKER_COMPONENT = "fast_input"
TRACKER_4 = "mppt4_voltage"
TRACKER_4_COMPONENT = "mppt4"

type Voltages = dict[str, float]
#: One reading of the trackers: seconds into its window, and the voltages.
type Reading = tuple[float, Voltages]


class ScanSteps(BracketSteps):
    """Write 30230 and judge it by what the trackers' voltages do."""

    async def _global_mpp_scan_effect(self) -> list[EffectResult]:
        """Start one global MPP scan and watch a tracker leave its range.

        Register 30230 is outside Sungrow's document (#819): 0xAA starts a
        scan and the inverter writes 0x55 back itself, so a readback proves
        nothing and there is nothing to restore (`NEVER_SNAPSHOTTED`). A scan
        sweeps each tracker's operating voltage across its range in about a
        second and a half, which is what this watches, sampling as fast as the
        link answers.

        Through a dongle, nothing seen is `INCONCLUSIVE`, not `NO_EFFECT`: a
        WiNet-S answers from a cache that may not have refreshed inside the
        sweep. Needs PV, because a tracker that is not tracking has nothing to
        sweep, and costs about a second and a half of reduced PV.
        """
        if self._skips(CHECK):
            return []
        if Capability.GLOBAL_MPP_SCAN not in self.capabilities:
            return []
        sample = await self._one_sample()
        pv = sample.pv or 0.0
        if pv < SCAN_MIN_W:
            self._note(
                "no global MPP scan check: "
                + (
                    "the PV power did not read"
                    if sample.pv is None
                    else f"PV was {pv:.0f} W, under the {SCAN_MIN_W:.0f} W at "
                    "which the trackers are surely tracking"
                )
            )
            return []
        if self._expired("effect"):
            return []
        self._step(CHECK)
        if self.options.dry_run:
            return [_result(SKIPPED, "dry run: nothing was written")]
        before = await self._tracker_window(SCAN_BEFORE)
        if self.stopped:
            return [_result(SKIPPED, STOPPED)]
        ranges = _ranges([voltages for _, voltages in before])
        if not ranges:
            self._worst(3)
            return [_result(INCONCLUSIVE, "no tracker voltage read before the write")]
        failure = await self._write(GLOBAL_MPP_SCAN, GLOBAL_MPP_SCAN_START)
        if failure is not None:
            because = self.refusals.get(GLOBAL_MPP_SCAN.field)
            verdict = (
                REFUSED if failure == REFUSED and self.direct is True else INCONCLUSIVE
            )
            if verdict == INCONCLUSIVE:
                self._worst(3)
            return [
                _result(
                    verdict,
                    f"the write of 30230 {failure}"
                    + (f": {because}" if because else ""),
                )
            ]
        after = await self._tracker_window(SCAN_WATCH)
        if self.stopped:
            return [_result(SKIPPED, STOPPED)]
        result = self._scan_verdict(ranges, after)
        if result.verdict == INCONCLUSIVE:
            self._worst(3)
        return [result]

    async def _tracker_window(self, seconds: float) -> list[Reading]:
        """Read every tracker's voltage as often as `SCAN_SAMPLE` allows.

        Only reads that answered, each with its time into the window: a scan
        is over in `SCAN_SWEEP_S`, so when a reading was taken decides what
        it can have seen.
        """
        samples: list[Reading] = []
        fourth = Capability.MPPT4 in self.capabilities
        names = (*TRACKERS, TRACKER_4) if fourth else TRACKERS
        started = self.clock.monotonic()
        while self.clock.monotonic() - started < seconds and not self.stopped:
            if await self._refresh(TRACKER_COMPONENT):
                if fourth:
                    await self._refresh(TRACKER_4_COMPONENT)
                voltages = {
                    name: float(value)
                    for name in names
                    if (value := self._now(name)) is not None
                }
                if voltages:
                    samples.append((self.clock.monotonic() - started, voltages))
            await self._wait(SCAN_SAMPLE)
        return samples

    def _scan_verdict(
        self, ranges: dict[str, tuple[float, float, float]], after: list[Reading]
    ) -> EffectResult:
        """Name the tracker that left its range furthest, or say none did."""
        swept: tuple[float, str, float, float] | None = None
        for _at, voltages in after:
            for name, value in voltages.items():
                if name not in ranges:
                    continue
                low, high, middle = ranges[name]
                margin = max(SCAN_SWEEP_V, SCAN_SWEEP_RATIO * middle)
                excursion = max(low - value, value - high)
                if excursion >= margin and (swept is None or excursion > swept[0]):
                    swept = (excursion, name, middle, value)
        if swept is not None:
            excursion, name, middle, value = swept
            return _result(
                CONFIRMED,
                f"{name} went from {middle:.0f} V to {value:.0f} V after 0xAA, "
                f"{excursion:.0f} V outside its range before the write",
                before=middle,
                during=value,
                delta=excursion,
            )
        in_sweep = sum(1 for at, _ in after if at <= SCAN_SWEEP_S)
        if len(after) < SCAN_MIN_SAMPLES or in_sweep < SCAN_SWEEP_MIN_SAMPLES:
            return _result(
                INCONCLUSIVE,
                f"{len(after)} tracker readings in the {SCAN_WATCH:.0f} s after "
                f"the write, {in_sweep} of them in its first {SCAN_SWEEP_S:.0f} s, "
                "too few to have seen a sweep",
            )
        if self.direct is not True:
            return _result(
                INCONCLUSIVE,
                "no tracker left its range in the "
                f"{SCAN_WATCH:.0f} s after 0xAA, but this link may answer "
                "from a cache that did not refresh inside the sweep",
            )
        return _result(
            NO_EFFECT,
            f"no tracker left its range in the {SCAN_WATCH:.0f} s after 0xAA, "
            f"over {len(after)} readings",
        )


def _ranges(samples: list[Voltages]) -> dict[str, tuple[float, float, float]]:
    """Return each tracker's lowest, highest and median voltage before the write.

    Only trackers that read every time: one that came and went is no
    baseline to leave.
    """
    if not samples:
        return {}
    names = set.intersection(*(set(sample) for sample in samples))
    return {
        name: (
            min(sample[name] for sample in samples),
            max(sample[name] for sample in samples),
            median([sample[name] for sample in samples]),
        )
        for name in sorted(names)
        if median([sample[name] for sample in samples]) > 0
    }


def _result(
    verdict: str,
    detail: str,
    *,
    before: float | None = None,
    during: float | None = None,
    delta: float | None = None,
) -> EffectResult:
    """Report the scan check: one tracker's voltage, before and at its furthest."""
    return EffectResult(
        check=CHECK,
        observable="tracker voltage",
        commanded=float(GLOBAL_MPP_SCAN_START),
        commanded_unit="",
        before=before,
        during=during,
        after=None,
        before_mad=None,
        during_mad=None,
        after_mad=None,
        drift=None,
        delta=delta,
        ratio=None,
        verdict=verdict,
        detail=detail,
    )
