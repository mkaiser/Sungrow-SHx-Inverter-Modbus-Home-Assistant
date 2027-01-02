"""What a driver gives a run, and what the run hands back."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field as dataclass_field
import time
from typing import Any, NamedTuple, Protocol

from .verdicts import EFFECT_SCALED, SCALED, SIGN_INVERTED, SLOPE_WRONG

#: Bumped when the shape of the published `capability_test` block changes, not
#: when a driver does. Carried into the block so a reader of an old document
#: knows which fields to expect.
#:
#: 2 writes 13074 at the factor `export_scale` measured on this device, and
#: says so in `conditions.export_write_scale`. A block at 1 wrote it divided
#: by ten everywhere, so its 13074 row from a 1:1 firmware is a refusal of a
#: tenth of the probe value, not a finding about the register.
#:
#: A block whose `conditions.export_write_scale` has `written_at` wrote 13074
#: only at a known factor: the probe's, else the one measured on its firmware,
#: else None and the register was not written by any check. A block at 2
#: without that key divided by ten where the probe did not answer
#: (`ledger._guessed_scale`). The number stays: 3 is the folded ledger's
#: (`ledger.LEDGER_SCHEMA`), which is told from a run's block by it.
#:
#: An effect row's `members`, where there is one, holds the other cluster
#: members' battery power beside the check (`EffectResult.members`); a row
#: without it had no members read, so it raises nothing.
BLOCK_SCHEMA = 2


# -- what a run produces -----------------------------------------------------


class ProbeResult(NamedTuple):
    """One control, written and read back on both legs."""

    field: str
    register: int
    spec_units_per_count: float
    unit: str
    original: float | None
    written: float | None
    library_read: float | None
    raw_word: int | None
    expected_raw: int | None
    ratio: float | None
    slope: float | None
    expected_slope: float | None
    verdict: str
    visibility: str
    implicates: str | None
    detail: str | None


class EffectResult(NamedTuple):
    """One behavioural check, bracketed by two readings of the same state."""

    check: str
    observable: str
    commanded: float | None
    commanded_unit: str
    before: float | None
    during: float | None
    after: float | None
    before_mad: float | None
    during_mad: float | None
    after_mad: float | None
    drift: float | None
    delta: float | None
    ratio: float | None
    verdict: str
    detail: str | None
    members: dict[str, dict[str, float | None]] | None = None
    """The other cluster members' battery power, by member, before, during and
    after: readings beside the verdict, which none of them decides. Only
    where the driver gives a reader (`CapabilityTest(members_battery=...)`),
    and left out of the published row otherwise."""


def row(
    check: str,
    verdict: str,
    detail: str,
    *,
    commanded: float | None = None,
    unit: str = "",
) -> EffectResult:
    """Return a check's row: what was written and what came of it."""
    return EffectResult(
        check=check,
        observable="the register's answer",
        commanded=commanded,
        commanded_unit=unit,
        before=None,
        during=None,
        after=None,
        before_mad=None,
        during_mad=None,
        after_mad=None,
        drift=None,
        delta=None,
        ratio=None,
        verdict=verdict,
        detail=detail,
    )


class RestoreResult(NamedTuple):
    """One register put back, or not."""

    field: str
    original: float | int | None
    readback: float | int | None
    restored: bool
    attempts: int
    detail: str | None
    changed_elsewhere: bool = False
    """It reads something other than the snapshot, and this run never wrote it:
    left as it is, and named."""


class RestartResult(NamedTuple):
    """What a stop and start cost, in seconds, on this machine.

    The recovery time after a Modbus stop is undocumented upstream, and the
    five minutes the FAQ gives is for a physical cold boot, a different thing.
    Each run adds one more model, firmware and time of day to the measurements
    the restart deadlines in `thresholds.py` are sized from.
    """

    stopped_after: float | None
    running_after: float | None
    generating_after: float | None
    stop_word_seen: int | None
    polls_refused_connection: int
    settings_survived: bool | None
    verdict: str
    detail: str | None


class Outcome(NamedTuple):
    """Everything one run established, and what it could not."""

    code: int
    probes: tuple[ProbeResult, ...]
    effects: tuple[EffectResult, ...]
    restores: tuple[RestoreResult, ...]
    restart: RestartResult | None
    conditions: dict[str, Any]
    unestablished: tuple[str, ...]

    @property
    def findings(self) -> tuple[ProbeResult | EffectResult, ...]:
        """The rows a reader must not miss, scale errors first."""
        scale = [row for row in self.probes if row.verdict in (SCALED, SLOPE_WRONG)]
        acted = [
            row for row in self.effects if row.verdict in (EFFECT_SCALED, SIGN_INVERTED)
        ]
        return (*scale, *acted)

    @property
    def not_restored(self) -> tuple[RestoreResult, ...]:
        """Anything the house is still carrying. Reported first, always."""
        return tuple(row for row in self.restores if not row.restored)


# -- the parts a driver supplies ---------------------------------------------


class Clock(Protocol):
    """Time, injectable, so a test does not wait out a ten-minute budget."""

    def monotonic(self) -> float:
        """Seconds from an arbitrary origin, monotonic."""

    async def sleep(self, seconds: float) -> None:
        """Wait, or pretend to."""


class RealClock:
    """The clock a run against hardware uses."""

    def monotonic(self) -> float:
        """Return the event loop's idea of now."""
        return time.monotonic()

    async def sleep(self, seconds: float) -> None:
        """Wait for real."""
        await asyncio.sleep(seconds)


@dataclass(frozen=True)
class Options:
    """What a run has been given leave to do.

    Every one of these defaults to the cautious answer, and each is a separate
    flag rather than a level, because they are not ordered: somebody who will
    allow a restart is not thereby somebody who will allow export limiting.
    """

    allow_dark: bool = False
    """Run with no PV. Half the procedure is meaningless; the readback half
    still means everything it ever did."""

    enable_export_limit: bool = False
    """Turn on feed-in limitation for the test, and off again afterwards.
    Off by default because this is the one setting whose failed restore leaves
    the house generating less than it could."""

    restart: bool = False
    """Stop and start the inverter, and time it."""

    cut_pv: bool = False
    """Cut PV generation through register 31211 for about a minute.

    Off by default because it is the one check that takes generation away on
    purpose -- briefly, and where the register answers at all. It is what
    `capabilities.CONFIRMED_ON_FIRMWARE` is filled from: a write judged by
    what PV does, which no readback can stand in for."""

    charge_window: bool = False
    """Write a forced-charging window around the inverter's own clock and
    watch the battery start charging, then switch it off again.

    Off by default because it is a charge the house did not ask for, and with
    no sun it comes from the grid: a minute or two of it, towards a target a
    few percent above the battery's level. The window, target, days and enable
    are put back to their snapshot words afterwards, every one checked."""

    discharge_window: bool = False
    """Move both discharge windows, weekday and weekend, away from now and
    watch the battery stop discharging, then put them back.

    Off by default because the house imports from the grid while the battery
    is held. The registers are outside Sungrow's document, so this is the
    watched write that would let the integration offer them as controls."""

    import_limit: bool = False
    """Cap grid import through register 32998 during a short forced charge,
    watch import come down to the cap, and put the limit back.

    Off by default because it is a charge the house did not ask for, from the
    grid where there is no sun: the forced charge check's power, for about two
    minutes. The register is outside Sungrow's document, so this is the
    watched write that would let the integration offer it as a control."""

    ems_heartbeat: bool = False
    """Charge the battery under External EMS with register 13080, the
    heartbeat, at 40 s, write nothing more, and watch the inverter end the
    charge by itself.

    Off by default because it is a charge the house did not ask for, from the
    grid where there is no sun: the forced charge check's power, for under a
    minute. A run with this is the watched write that would let the
    integration offer the heartbeat as a control on another firmware."""

    clock: bool = False
    """Set the inverter's clock (5000-5005) a minute ahead for some seconds,
    watch it run on from there, and give it its own offset back.

    Off by default because everything the inverter does by time -- its
    schedules, its daily counters -- runs on that clock. A run with this is the
    watched write that would let the integration offer setting it."""

    forced_startup: bool = False
    """Run **only** the forced startup check: write 0xAA to register 13017 and
    watch an inverter in low-SoC standby start, then write 0x55 and watch it go
    back, and restore the register.

    A mode rather than one more check, because it needs the inverter in
    standby with the battery at its minimum and no PV -- the state every other
    check refuses to start in. Off by default because it wakes the inverter,
    which then draws its own consumption from the grid until it sleeps again."""

    write_paths: bool = True
    """Run the write-path checks (`writepath.py`): each control nothing else
    writes, written back with its own word; the second charging window read
    back while the schedule is off; each EMS option once, put back at once.
    On by default: none of them changes how the house runs for longer than
    one write."""

    bounds: bool = True
    """Offer each number a step above its maximum, once, and put it back at
    once: the bound a firmware enforces. Part of the write-path checks."""

    simulated: bool = False
    """Stamp the result as evidence about nothing. A simulator stores raw words
    with no scale semantics, so legs A and B agree there by construction."""

    dry_run: bool = False
    """Resolve everything, write nothing, and report what would have happened."""

    restart_only: bool = False
    """Measure the stop and start, and nothing else.

    The readback and behavioural phases write a dozen registers between them,
    and none of that is needed to time a reboot. A house lending its inverter
    for that one measurement should not have to accept the rest as the price
    -- and fewer writes before deliberately stopping somebody's inverter is the
    safer order in any case.

    Preflight still runs, because the snapshot is what answers whether the
    settings survived the restart.
    """

    skip: frozenset[str] = frozenset()
    """Checks this run leaves out, by name: a readback field (`Probe.field`) or
    a behavioural check (`coverage.EFFECT_FIELDS`' keys).

    For a house whose earlier runs have already established them
    (`ledger.established`): a run started for the one check still missing then
    writes only what that check needs, rather than every control again. A
    skipped check produces no row and no note, so a fold keeps the earlier
    run's verdict; the names go into `conditions.skipped_established`, so the
    run's own block says what it did not look at. Preflight, the snapshot and
    the restore are never skipped, and neither is the export limit's write
    scale while anything here still writes 13074."""

    futile: frozenset[str] = frozenset()
    """Checks this run leaves out because no run here will settle them
    (`ledger.futile`): tried `attempts.MAX_ATTEMPTS` times in vain, or noted as
    something waiting cannot change. Named like `skip`, left out the same way,
    and recorded apart, in `conditions.skipped_futile`, because they are not
    established. Without it a run started for another check wrote them again:
    at Mike Grant's SH15T through a WiNet-S2 the forced-charging window was
    refused 31 times and 13052's upper bound written 24 times in three days."""

    configured_battery_w: float | None = None
    """The owner's own ceiling for battery power, in watts, or None.

    The same figure the number entities take, so that `battery.ceiling` gives
    this run and those entities one answer. Without it a run computes the
    unconstrained ceiling and may ask a pack for more than its owner has said
    it should ever be asked for -- the disagreement `battery.ceiling` exists
    to prevent, and the only thing that bounds a manufactured charge or
    discharge on a battery whose owner wants it treated gently."""


Progress = Callable[[float, str], None]


class Guard(Exception):
    """A refusal to run, carrying the exit code it should end in.

    Refusing is a result. Every message here is written to be the whole
    explanation, because in Home Assistant it is the only thing the person who
    pressed the button will see.
    """

    def __init__(self, message: str, code: int = 2) -> None:
        """Record the message and the code the run should end in."""
        super().__init__(message)
        self.code = code


# -- the before-state, persisted before anything is written ------------------


@dataclass
class Snapshot:
    """What every control held before the run touched it.

    Persisted, flushed and its location announced **before the first write**.
    That ordering is the whole value of it: a snapshot written afterwards
    describes a house that has already been changed, and a snapshot held only
    in memory dies with the process that was going to use it.

    A field whose original value could not be read is dropped from the plan
    rather than carried. Never write what you cannot put back.
    """

    taken_at: float
    values: dict[str, float | int] = dataclass_field(default_factory=dict)
    raw: dict[str, int] = dataclass_field(default_factory=dict)
    bounds: dict[str, list[float]] = dataclass_field(default_factory=dict)
    unreadable: dict[str, str] = dataclass_field(default_factory=dict)
    battery_ceiling: float | None = None
    """What the pack takes, in W: the bound of a charge and of 13052."""
    battery_discharge_ceiling: float | None = None
    """What the pack gives, in W. Apart from the charge, which the cold cuts."""
    stopped_at: float | None = None
    """Set the moment before 0xCE goes out and cleared only once the inverter
    has been *seen* running again. A snapshot that still carries it is the one
    thing a recovery path must lead with."""
    touched: list[str] | None = None
    """Every field this run has sent a write to, refused writes included,
    recorded and flushed **before** the write goes out. A restore writes back
    only these. Through a WiNet-S the snapshot is the dongle's cache and can
    be hours old; over a cable a field that differs without a write of this
    run was set by someone else meanwhile, an automation or the app, and
    writing the snapshot's word would undo that. `None` is a snapshot
    saved before this was kept, and then every field is put back."""
    moved: list[str] | None = None
    """Every touched field this run sent a word other than the snapshot's own,
    refused writes included, recorded and flushed **before** the write, as
    `touched` is. A touched field missing here was only ever sent its own word,
    which cannot have changed it whether the write landed or not, so a restore
    through a WiNet-S has nothing to put back there and leaves it alone (Omar,
    2026-11-29: 33209 refused the run's own word and then five restores of it,
    an exit 5 for a register the run could not have moved). A write whose word
    is not known beforehand counts as moved, and so does every write to 13074,
    whose firmware may multiply even its own word. `None` is a snapshot saved
    before this was kept, and then every touched field counts as moved."""

    export_write_scale: int | None = None
    """How this firmware writes 13074, once the run measured it. Saved with the
    words, because a restore on its own -- a repair, `--restore` -- measures
    nothing, and through a WiNet-S a word at the wrong factor goes unseen."""
    from_block: list[str] = dataclass_field(default_factory=list)
    """Every field whose word came from the dongle's block, not its lone read.

    Through a WiNet-S or S2 a read answers by its first register: one starting
    on the control can get the dongle's own copy, one starting below it the
    inverter's word (wiki: device-winet-s, the read framing). Where the lone
    read said 0 and the block and the neighbours' read agreed on another word,
    that word is the snapshot's (`PreflightSteps._agreed_word`), and the restore
    confirms it by reading both blocks again, never alone: a lone read would be
    the dongle's copy, 0 whatever the register holds. Saved, because a repair
    or `--restore` restores with no preflight behind it."""

    def narrowed(self) -> Snapshot:
        """Return a copy holding only what this run may still have changed.

        The leftover a repair lists and puts back. A field never sent another
        word than its own cannot have been moved by this run, so a repair has
        nothing to do there, and listing it hides the few that matter among
        seventy. A snapshot saved before `moved` was kept is returned whole.
        """
        copy = Snapshot.from_dict(self.to_dict())
        if self.moved is not None:
            copy.without([name for name in self.values if name not in self.moved])
        return copy

    def without(self, names: Iterable[str]) -> None:
        """Drop `names` from every part: put back, or the owner's value now."""
        for name in list(names):
            self.values.pop(name, None)
            self.raw.pop(name, None)
            self.bounds.pop(name, None)
            self.unreadable.pop(name, None)
            for kept in (self.touched, self.moved, self.from_block):
                if kept is not None and name in kept:
                    kept.remove(name)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe copy, for a file or Home Assistant's store."""
        return {
            "taken_at": self.taken_at,
            "values": dict(self.values),
            "raw": dict(self.raw),
            "bounds": {name: list(pair) for name, pair in self.bounds.items()},
            "unreadable": dict(self.unreadable),
            "battery_ceiling": self.battery_ceiling,
            "battery_discharge_ceiling": self.battery_discharge_ceiling,
            "stopped_at": self.stopped_at,
            "touched": None if self.touched is None else list(self.touched),
            "moved": None if self.moved is None else list(self.moved),
            "export_write_scale": self.export_write_scale,
            "from_block": list(self.from_block),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Snapshot:
        """Rebuild a snapshot saved by `to_dict`."""
        return cls(
            taken_at=float(data.get("taken_at", 0.0)),
            values=dict(data.get("values", {})),
            raw=dict(data.get("raw", {})),
            bounds={
                name: list(pair) for name, pair in dict(data.get("bounds", {})).items()
            },
            unreadable=dict(data.get("unreadable", {})),
            battery_ceiling=data.get("battery_ceiling"),
            battery_discharge_ceiling=data.get("battery_discharge_ceiling"),
            stopped_at=data.get("stopped_at"),
            touched=None if data.get("touched") is None else list(data["touched"]),
            moved=None if data.get("moved") is None else list(data["moved"]),
            export_write_scale=data.get("export_write_scale"),
            from_block=list(data.get("from_block") or []),
        )


#: Components the observables live in, refreshed together so a sample is one
#: moment rather than three.
SAMPLE_COMPONENTS = ("realtime_input", "fast_input", "battery_power")
STATE_COMPONENTS = (
    "medium_input",
    "energy_input",
    "slowest_input",
    "fast_holding",
    "battery_power_limits",
    "battery_start_power",
)


class Sample(NamedTuple):
    """One moment of the house, read from three components at once."""

    at: float
    pv: float | None
    battery: float | None
    export: float | None
    load: float | None
    soc: float | None
