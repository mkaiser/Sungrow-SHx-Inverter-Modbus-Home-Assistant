"""Interactive diagnosis: the owner changes one setting, the registers are watched.

Some questions no register answers alone. What unit an SG's export limit is
held in, which register a microinverter keeps its power limit in, or whether
an iHomeManager's 8029 is the app's ratio times the PV array, can only be
read off a change whose cause is known: the owner changes the setting in
iSolarCloud, types the value the app shows, and the watched
registers are polled until the change arrives (the cloud can take minutes).

**Read only.** A step writes nothing, so it needs no leave, no snapshot and
no restore; what it costs is one short read every few seconds.

**What a step records** (`result`): the readings before and after, every
change with its second, the gaps, the value the owner typed (`typed`, the
one part of a step that came from a person), and a verdict worked out from
them (`Step.judge`). The raw readings stay beside the verdict, so a judge
that turns out wrong is corrected at ingest, not lost.

The steps themselves live beside each device's map
(`ihomemanager/interactive_diagnosis.py`,
`micro_inverter/interactive_diagnosis.py`,
`string_inverter/interactive_diagnosis.py`); `catalogue` gathers them by the
kind of device an entry is.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from modbus_connection.model import Component

from .addresses import register_number

#: The section's own version, beside the document's `SCHEMA`. 2: a run names
#: the fields whose read was refused while the others answered
#: (`refused_fields`).
SCHEMA = 2

type Label = dict[str, str]

#: How a step ended: the owner said it is done, the time ran out, the owner
#: cancelled it, Home Assistant stopped under it, or the link was lost for good.
ENDED_BY = ("done", "time", "cancelled", "restart", "lost")

type Values = dict[str, Any]
type Judge = Callable[[Values, Values, Mapping[str, float]], dict[str, Any]]


def label(en: str, de: str) -> Label:
    """Return a text in English and German, as the dashboard shows it."""
    return {"en": en, "de": de}


@dataclass(frozen=True)
class Watch:
    """A field of a device's map that a step watches, by name, never by address."""

    component: type[Component]
    field: str
    label: Label

    def __post_init__(self) -> None:
        """Refuse a field the map does not declare."""
        if self.field not in self.component.declared_fields:
            raise ValueError(f"{self.component.__name__} has no field {self.field}")

    @property
    def space(self) -> str:
        """The register space it is read from."""
        return self.component.register_space

    @property
    def address(self) -> int:
        """Its protocol address."""
        return self.component.declared_fields[self.field].address

    @property
    def count(self) -> int:
        """How many words it takes."""
        return self.component.declared_fields[self.field].count

    @property
    def register(self) -> int:
        """Its register number, as Sungrow's documents print it."""
        return register_number(self.address)

    @property
    def unit(self) -> str | None:
        """The unit its value is in, where the map gives one."""
        return getattr(self.component.declared_fields[self.field], "unit", None)

    def decode(self, words: Sequence[int]) -> Any:
        """Its value from its own words, None where the map says absent."""
        return self.component.declared_fields[self.field].decode(list(words))


@dataclass(frozen=True)
class Ask:
    """A number the owner types: what the app shows, or what no register holds."""

    key: str
    label: Label
    unit: str
    minimum: float
    maximum: float

    def check(self, value: float) -> float:
        """Return the value, or raise ValueError when it is out of range."""
        if not self.minimum <= value <= self.maximum:
            raise ValueError(
                f"{self.key} {value} is outside {self.minimum} to {self.maximum}"
            )
        return value


@dataclass(frozen=True)
class Step:
    """One thing the owner does, and the registers that should follow it."""

    id: str
    kind: str
    """The kind of entry it applies to (`identity`'s and the integration's kinds)."""
    title: Label
    instruction: Label
    watches: tuple[Watch, ...]
    judge: Judge
    verdicts: dict[str, Label]
    """What each key the judge returns is called in front of a person."""
    asks: tuple[Ask, ...] = ()
    limit: timedelta = timedelta(minutes=10)
    interval: timedelta = timedelta(seconds=10)
    wanted: str | None = None
    """The item of `device-diagnosis/devices-wanted.md` it answers, if any."""

    def __post_init__(self) -> None:
        """Refuse watches that one read per register space cannot cover."""
        for space, _address, count in self.spans:
            if count > 32:
                raise ValueError(
                    f"{self.id}: its {space} watches span more than 32 words"
                )

    @property
    def spans(self) -> tuple[tuple[str, int, int], ...]:
        """Return the reads that cover every watch: space, address, count.

        One per register space, in the order the watches first name each
        space. Two spaces are two reads: a microinverter's power limit is read
        back at input registers and set at holding ones, and a step watches
        both.
        """
        spans = []
        for space in dict.fromkeys(watch.space for watch in self.watches):
            watches = self.watching(space)
            start = min(watch.address for watch in watches)
            end = max(watch.address + watch.count for watch in watches)
            spans.append((space, start, end - start))
        return tuple(spans)

    def watching(self, space: str) -> tuple[Watch, ...]:
        """Return the watches read from one register space."""
        return tuple(watch for watch in self.watches if watch.space == space)

    def decode(self, reads: Sequence[Sequence[int] | None]) -> Values:
        """Every watched field's value from the reads of `spans`, in their order.

        A read that is None was refused: its fields are left out, never None,
        so a refusal does not read as a value that is absent.
        """
        values: Values = {}
        for (space, start, _count), words in zip(self.spans, reads, strict=True):
            if words is None:
                continue
            for watch in self.watching(space):
                offset = watch.address - start
                values[watch.field] = watch.decode(words[offset : offset + watch.count])
        return values

    def typed(self, values: Mapping[str, float]) -> dict[str, float]:
        """Return the owner's values, checked; raise ValueError on a bad one."""
        typed: dict[str, float] = {}
        for ask in self.asks:
            if ask.key not in values:
                raise ValueError(f"{ask.key} is missing")
            typed[ask.key] = ask.check(float(values[ask.key]))
        return typed

    def view(self) -> dict[str, Any]:
        """Return what the dashboard shows of it."""
        return {
            "id": self.id,
            "title": self.title,
            "instruction": self.instruction,
            "asks": [
                {
                    "key": ask.key,
                    "label": ask.label,
                    "unit": ask.unit,
                    "minimum": ask.minimum,
                    "maximum": ask.maximum,
                }
                for ask in self.asks
            ],
            "watches": [
                {
                    "field": watch.field,
                    "label": watch.label,
                    "register": watch.register,
                    "unit": watch.unit,
                }
                for watch in self.watches
            ],
            "verdicts": self.verdicts,
            "limit_s": int(self.limit.total_seconds()),
        }


@dataclass
class Sample:
    """One tick: its values, or why there were none (`gap` or `refused`)."""

    t_s: float
    values: Values | None = None
    error: str | None = None
    refused: tuple[str, ...] = ()
    """The fields whose read was refused while the step's other read answered."""


@dataclass
class Run:
    """A step under way, or ended: what `result` turns into the document's entry."""

    step: Step
    started: str
    typed: dict[str, float]
    firmware: str | None = None
    samples: list[Sample] = field(default_factory=list)

    @property
    def readings(self) -> list[Sample]:
        """The ticks that read."""
        return [sample for sample in self.samples if sample.values is not None]

    def changes(self) -> list[dict[str, Any]]:
        """Each change of a watched field, with the second it was first seen."""
        changes: list[dict[str, Any]] = []
        last: Values = {}
        for sample in self.readings:
            assert sample.values is not None
            changes.extend(
                {
                    "t_s": round(sample.t_s),
                    "field": name,
                    "from": last[name],
                    "to": value,
                }
                for name, value in sample.values.items()
                if name in last and value != last[name]
            )
            last = {**last, **sample.values}
        return changes

    def result(self, ended: str, ended_by: str) -> dict[str, Any]:
        """Return the document's entry for this run."""
        if ended_by not in ENDED_BY:
            raise ValueError(f"not a way to end: {ended_by}")
        readings = self.readings
        before = readings[0].values if readings else None
        after = readings[-1].values if readings else None
        return {
            "id": self.step.id,
            "started": self.started,
            "ended": ended,
            "ended_by": ended_by,
            "firmware": self.firmware,
            "typed": dict(self.typed),
            "interval_s": int(self.step.interval.total_seconds()),
            "reads": len(readings),
            "gaps": sum(sample.error == "gap" for sample in self.samples),
            "refused": sum(
                sample.error == "refused" or bool(sample.refused)
                for sample in self.samples
            ),
            "refused_fields": sorted(
                {name for sample in self.samples for name in sample.refused}
            ),
            "before": before,
            "after": after,
            "changes": self.changes(),
            "verdict": (
                self.step.judge(before, after, self.typed)
                if before is not None and after is not None
                else {}
            ),
        }


def section(results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the document's `interactive_diagnosis` section."""
    return {"schema": SCHEMA, "steps": [dict(result) for result in results]}


def changed(before: Values, after: Values, name: str) -> bool | None:
    """Whether a field moved; None where either reading has no value."""
    if before.get(name) is None or after.get(name) is None:
        return None
    return bool(before[name] != after[name])


def counted_in(
    raw: Any, typed: float, units: Mapping[str, float], tolerance: float
) -> tuple[float | None, str | None]:
    """Return how many counts a register holds per unit typed, and its unit's name.

    `units` maps each candidate's name to its counts per typed unit; the
    quotient is that unit within `tolerance` of its factor, as a fraction,
    because the app rounds what it shows. (None, None) where nothing was read
    or the owner typed 0.
    """
    if raw is None or typed == 0:
        return None, None
    quotient = raw / typed
    unit = next(
        (
            name
            for name, factor in units.items()
            if abs(quotient - factor) <= tolerance * factor
        ),
        None,
    )
    return round(quotient, 3), unit


def _every_step() -> tuple[Step, ...]:
    """Return the steps of every kind, from each device's package."""
    from .ihomemanager import interactive_diagnosis as ihomemanager
    from .micro_inverter import interactive_diagnosis as micro_inverter
    from .string_inverter import interactive_diagnosis as string_inverter

    return (*ihomemanager.STEPS, *micro_inverter.STEPS, *string_inverter.STEPS)


def catalogue(kind: str) -> tuple[Step, ...]:
    """Return the steps an entry of this kind has."""
    return tuple(step for step in _every_step() if step.kind == kind)


def find(step_id: str) -> Step | None:
    """Return a step by its id, of any kind."""
    return next((step for step in _every_step() if step.id == step_id), None)
