"""Which device answers at which unit behind one endpoint, found in one sweep.

A pack, a wallbox and an EnergyBridge each live on a unit of their own, and
which one is not a setting: it is whatever answers there
(`.wiki/wiki/concepts/identify-by-what-answers.md`). So every unit is asked
for each kind it may hold, and named by what it answers, never by its number.

**Behind a communication module** the dongle forwards its devices on units of
its own choosing: inverter 1, then 2, 3, 4 at #839 (two SBR192 and an EB80T)
and 1, 2, 3 at bigz2012 (two SBR224), while an AC011E-01 sat at 4 at a house
whose unit 3 nobody knows. So 2 to 4 are always asked, as before, and a unit
past them only while the one before it answered: each unit nobody answers on
costs a timeout, and behind a Modbus proxy about 20 s for every reader of it
(`.wiki/wiki/concepts/contention.md`). A pack and a bridge refuse the other
kinds' registers there (bigz2012 and KuzonCode, P073), so asking a unit that
answered for every kind costs a refusal each. Unit 200 is asked last there,
where no pack answered nearer.

**A busy answer settles nothing** (0x04 or 0x06, `model.SETTLES_NOTHING`): the
prober asks it once more, and a unit busy still is `busy` in `Found.units`. It
is not a unit that answered, so the sweep does not walk on past it, and not a
silent one, so nothing keeps it; a kind whose question it left open is looked
for again while the entry runs (`Found.unsettled`).

**Over the cable** (or where 6100 could not say) the units are fixed by kind:
packs from 200, a pack or a slave inverter at 2, a wallbox at 3 or 248, a
bridge at 3. A further pack is asked at 201 on only where 200 was one (the
WiNet-S2's own record at bigz2012 places the second pack there).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from modbus_connection import ModbusError

from .battery import probe_units as pack_probe
from .energybridge import UNIT as BRIDGE_CABLE_UNIT, async_probe as bridge_probe
from .model import SETTLES_NOTHING
from .wallbox import (
    UNITS as WALLBOX_UNITS,
    probe as wallbox_probe,
    probe_units as wallbox_probe_units,
)

if TYPE_CHECKING:
    from .prober import Prober

PACK = "pack"
WALLBOX = "wallbox"
ENERGYBRIDGE = "energybridge"
KINDS: tuple[str, ...] = (PACK, WALLBOX, ENERGYBRIDGE)

#: What `Found.units` says of a unit no kind was found at: it gave words or a
#: refusal, a read of it ended busy, or it gave nothing.
ANSWERED = "answered"
BUSY = "busy"
SILENT = "silent"

#: Behind a module, always asked: where a pack, a wallbox and a bridge have
#: been measured or reported.
DONGLE_UNITS: tuple[int, ...] = (2, 3, 4)

#: The last unit a sweep behind a module asks, however many answer: an
#: endpoint that refuses every unit would otherwise be asked all 247.
LAST_DONGLE_UNIT = 10

#: Over the cable: the first pack's unit, and the last a further one is asked at.
CABLE_PACK_UNITS: tuple[int, ...] = (200, 201, 202, 203)

#: A wallbox's unit for an RS485-to-TCP adapter wired straight to it,
#: reported, not measured; asked on every path where no wallbox answered.
WALLBOX_ADAPTER_UNIT = 248

#: Every unit a kind may be looked for at, on any path: what a kept silent
#: unit is asked for after all, where the entry has had a device of that kind
#: and the units that answer did not hold it.
KIND_UNITS: dict[str, tuple[int, ...]] = {
    PACK: (*range(2, LAST_DONGLE_UNIT + 1), *CABLE_PACK_UNITS),
    WALLBOX: tuple(sorted({*range(2, LAST_DONGLE_UNIT + 1), *WALLBOX_UNITS})),
    ENERGYBRIDGE: tuple(range(3, LAST_DONGLE_UNIT + 1)),
}


@dataclass(frozen=True)
class Found:
    """What a sweep found, and what each unit it asked said."""

    packs: tuple[int, ...] = ()
    wallbox: int | None = None
    energybridge: int | None = None
    units: dict[int, str] = field(default_factory=dict)
    """Each unit asked, in order: a kind, `answered`, `busy` or `silent`."""
    open: frozenset[str] = frozenset()
    """The kinds a probe of which ended busy at some unit."""

    @property
    def pack(self) -> int | None:
        """The first pack's unit, the one read as the battery."""
        return self.packs[0] if self.packs else None

    def unit_of(self, kind: str) -> int | None:
        """Return where a kind answered: the first pack's unit for a pack."""
        if kind == PACK:
            return self.pack
        return self.wallbox if kind == WALLBOX else self.energybridge

    @property
    def unsettled(self) -> tuple[str, ...]:
        """The kinds not found whose probe a busy answer left open, to ask again."""
        return tuple(
            kind for kind in KINDS if kind in self.open and self.unit_of(kind) is None
        )

    def with_more(self, more: Found) -> Found:
        """Add what a second sweep found of the kinds this one did not."""
        return Found(
            max(self.packs, more.packs, key=len),
            self.wallbox if self.wallbox is not None else more.wallbox,
            self.energybridge if self.energybridge is not None else more.energybridge,
            {
                **self.units,
                **{
                    unit: said
                    for unit, said in more.units.items()
                    if self.units.get(unit) not in KINDS
                },
            },
            self.open | more.open,
        )

    def without_gap(self) -> Found:
        """Drop each pack past a unit that gave nothing, behind a module.

        A pack says no serial, so which stack it is is its place in the row. Where
        2 is silent this once, the stack at 3 would pass for the first, and its
        counters go on in the first one's history. Over the cable the row ends at
        the first unit that is no pack, so it has no gap.
        """
        gap = next(
            (
                unit
                for unit in range(DONGLE_UNITS[0], LAST_DONGLE_UNIT + 1)
                if self.units.get(unit) in (SILENT, BUSY)
            ),
            None,
        )
        if gap is None or not self.packs or self.packs[0] > LAST_DONGLE_UNIT:
            return self
        return replace(self, packs=tuple(unit for unit in self.packs if unit < gap))

    def describe(self) -> str:
        """Say it in one line, for a log: `2 pack, 4 energybridge, 5 silent`."""
        said = (f"{unit} {what}" for unit, what in self.units.items())
        return ", ".join(said) or "none"


class _Sweep:
    """One sweep's state: the prober, the kinds wanted, what each unit said."""

    def __init__(self, prober: Prober, kinds: Iterable[str]) -> None:
        self.prober = prober
        self.kinds = frozenset(kinds)
        self.packs: list[int] = []
        self.wallbox: int | None = None
        self.energybridge: int | None = None
        self.units: dict[int, str] = {}
        self.open: set[str] = set()

    def asking(self, kind: str) -> Callable[[int], Any]:
        """Hand out the prober's units for one kind's probe, noting a busy end."""

        def unit_for(unit_id: int) -> _Watched:
            return _Watched(self.prober(unit_id), lambda: self.open.add(kind))

        return unit_for

    def said(self, unit: int, kind: str | None) -> None:
        """Note what a unit said, by kind or by whether it answered at all.

        Busy before answered: a question it left open outweighs the others.
        """
        if kind is not None:
            self.units[unit] = kind
        elif unit not in self.units:
            self.units[unit] = (
                BUSY
                if unit in self.prober.busy
                else ANSWERED
                if self.prober.has_answered(unit)
                else SILENT
            )

    def silent(self, unit: int) -> bool:
        """Whether a unit was asked and gave nothing: kept silent, or lost.

        A busy one is asked for the other kinds: that costs no second pause.
        """
        return unit in self.prober.silent

    async def pack(self, unit: int) -> bool:
        """Ask a unit for a pack; a slave inverter or a lost read is none."""
        if PACK not in self.kinds:
            return False
        if await pack_probe(self.asking(PACK), (unit,)) != unit:
            return False
        self.packs.append(unit)
        self.said(unit, PACK)
        return True

    async def wallbox_at(self, unit: int) -> bool:
        """Ask a unit for a wallbox, while none is found."""
        if WALLBOX not in self.kinds or self.wallbox is not None:
            return False
        try:
            found = await wallbox_probe(self.asking(WALLBOX)(unit))
        except (ModbusError, TimeoutError, OSError):
            return False
        if found:
            self.wallbox = unit
            self.said(unit, WALLBOX)
        return found

    async def bridge_at(self, unit: int) -> bool:
        """Ask a unit for an EnergyBridge, while none is found."""
        if ENERGYBRIDGE not in self.kinds or self.energybridge is not None:
            return False
        try:
            found = await bridge_probe(self.asking(ENERGYBRIDGE)(unit))
        except (ModbusError, TimeoutError, OSError):
            return False
        if found:
            self.energybridge = unit
            self.said(unit, ENERGYBRIDGE)
        return found

    def result(self) -> Found:
        """Return what was found, and each busy unit no step named."""
        for unit in sorted(self.prober.busy - set(self.units)):
            self.said(unit, None)
        return Found(
            tuple(self.packs),
            self.wallbox,
            self.energybridge,
            self.units,
            frozenset(self.open),
        )


class _Watched:
    """A prober's unit that notes a read of it that ended busy."""

    def __init__(self, unit: Any, note: Callable[[], None]) -> None:
        self._unit = unit
        self._note = note

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        """Read, as the prober's unit does; note a busy end, and raise it."""
        try:
            return list(await self._unit.read_input_registers(address, count))
        except SETTLES_NOTHING:
            self._note()
            raise


async def async_sweep(
    prober: Prober, module: bool, kinds: Iterable[str] = KINDS
) -> Found:
    """Find the packs, the wallbox and the EnergyBridge behind this endpoint.

    `module` is whether a communication module is in the path (register 6100
    refused). `kinds` narrows the sweep to the ones wanted, as a later look for
    one missing device does. Never raises: a unit that could not be asked is
    one where nothing was found.
    """
    sweep = _Sweep(prober, kinds)
    if module:
        await _behind_module(sweep)
        # 200 stays silent through a module at every house read; asked last,
        # as before, where no pack answered nearer.
        if PACK in sweep.kinds and not sweep.packs:
            await sweep.pack(CABLE_PACK_UNITS[0])
            sweep.said(CABLE_PACK_UNITS[0], None)
    else:
        await _over_cable(sweep)
    if sweep.wallbox is None and WALLBOX in sweep.kinds:
        await sweep.wallbox_at(WALLBOX_ADAPTER_UNIT)
        sweep.said(WALLBOX_ADAPTER_UNIT, None)
    return sweep.result()


async def _behind_module(sweep: _Sweep) -> None:
    """Ask 2 to 4, then on while the unit before answered."""
    for unit in range(DONGLE_UNITS[0], LAST_DONGLE_UNIT + 1):
        if unit > DONGLE_UNITS[-1] and not sweep.prober.has_answered(unit - 1):
            return
        await _identify(sweep, unit)


async def _identify(sweep: _Sweep, unit: int) -> None:
    """Name one unit behind a module: a pack, a wallbox or a bridge, in turn.

    The pack first, which tells a slave inverter at unit 2 from a pack. No
    bridge at 2, which is a pack's or a slave's: an inverter serves the meter
    block from 4096 itself. A unit that gave nothing is asked nothing more.
    """
    if (
        not await sweep.pack(unit)
        and not sweep.silent(unit)
        and not await sweep.wallbox_at(unit)
        and unit != DONGLE_UNITS[0]
        and not sweep.silent(unit)
    ):
        await sweep.bridge_at(unit)
    sweep.said(unit, None)


async def _over_cable(sweep: _Sweep) -> None:
    """Ask the units each kind has on the cable, as before, and further packs."""
    if PACK in sweep.kinds:
        for unit in CABLE_PACK_UNITS:
            if not await sweep.pack(unit):
                sweep.said(unit, None)
                break
        if not sweep.packs and not await sweep.pack(DONGLE_UNITS[0]):
            sweep.said(DONGLE_UNITS[0], None)
    if WALLBOX in sweep.kinds:
        units = tuple(u for u in WALLBOX_UNITS if u != WALLBOX_ADAPTER_UNIT)
        found = await wallbox_probe_units(sweep.asking(WALLBOX), units)
        if found is not None:
            sweep.wallbox = found
            sweep.said(found, WALLBOX)
    bridge = BRIDGE_CABLE_UNIT
    if ENERGYBRIDGE in sweep.kinds and sweep.wallbox != bridge:
        await sweep.bridge_at(bridge)
        sweep.said(bridge, None)
