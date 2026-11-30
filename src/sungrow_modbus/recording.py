"""A recording: a device's readings and raw words, kept until it is stopped.

A diagnosis reads a device once, and once is the wrong length of time for
most of what is still open: an SG read at night shows no tracker current, a
Logger has never been read at all, and a day's cycle -- standby, start,
derating, the evening -- is what tells a decoded value from a guessed one. A
recording keeps reading, writes nothing, and is published inside the
diagnosis document, so an owner nobody can reach over a VPN can still hand
over a day or a week.

**What is kept is records, one JSON object a line**, so the file it lives in
only ever grows at its end and a crash loses at most the line in flight:

- ``{"t", "start": {...}}`` when it starts or resumes, with what it is of;
- ``{"t", "full": {...}}`` every reading, the first sample and then hourly;
- ``{"t", "v": {...}}`` the readings that changed since the sample before;
- ``{"t", "dump": {space: {address: word}}, "whole": bool}`` the raw words,
  all of them the first time and then only those that changed;
- ``{"t", "stop": why}`` when it stops.

`expand` turns the deltas back into one row a sample, for whoever reads it.

**Nothing here masks.** The caller hands in readings with no serial among
them and a dump already masked (`masked_readings`, and each package's own
mask); the recording only records.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from datetime import datetime, timedelta
from enum import Enum
import math
from typing import Any

from .diagnosis_document import publishable

#: The recording's own schema, inside the diagnosis document's.
SCHEMA = 1

#: How often a sample carries every reading, so a reader can start anywhere
#: and a record lost to a crash costs at most this much.
FULL_EVERY = timedelta(hours=1)

#: The JSON scalars a reading is recorded as.
Scalar = bool | int | float | str | None


def _at(when: str) -> datetime:
    return datetime.fromisoformat(when.replace("Z", "+00:00"))


def scalar(value: object) -> Scalar:
    """Return a reading as something JSON keeps exactly.

    An enum is its value, a float that is not a number is None (JSON has no
    NaN), and anything else unknown is its text rather than an error: a
    recording that stops on an odd type is a recording lost.
    """
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if isinstance(value, Enum):
        return scalar(value.value)
    return str(value)


def masked_readings(
    values: Mapping[str, object], serials: Iterable[str | None] = ()
) -> dict[str, Scalar]:
    """Return readings fit to publish: no serial field, no serial's text.

    A field named for a serial is left out, and so is any reading whose text
    is one of `serials` -- a serial can sit in a field that is not named for
    it, and a recording publishes every field there is.
    """
    known = {serial for serial in serials if serial}
    out: dict[str, Scalar] = {}
    for name, value in values.items():
        if not publishable(name):
            continue
        kept = scalar(value)
        if isinstance(kept, str) and any(serial in kept for serial in known):
            continue
        out[name] = kept
    return out


class Recording:
    """Turns samples and dumps into records, remembering what came before.

    Holds only the last readings and the last dump, so it can say what
    changed; the records themselves go wherever the caller keeps them.
    """

    def __init__(self) -> None:
        """Start with nothing seen, so the first sample and dump are whole."""
        self._values: dict[str, Scalar] | None = None
        self._words: dict[str, dict[str, int | None]] | None = None
        self._full_at: datetime | None = None
        self.started: str | None = None
        self.last: str | None = None
        self.samples = 0
        self.dumps = 0

    def start(self, at: str, about: Mapping[str, object]) -> dict[str, Any]:
        """Return the record that opens (or resumes) a recording."""
        if self.started is None:
            self.started = at
        self.last = at
        return {"t": at, "start": {"schema": SCHEMA, **about}}

    def stop(self, at: str, why: str) -> dict[str, Any]:
        """Return the record that closes a stretch of recording."""
        self.last = at
        return {"t": at, "stop": why}

    def sample(self, at: str, values: Mapping[str, Scalar]) -> dict[str, Any] | None:
        """Return the record for one sample, or None if nothing changed.

        Whole on the first sample and every `FULL_EVERY`; otherwise only what
        changed, a reading that disappeared recorded as None.
        """
        now = _at(at)
        current = dict(values)
        self.samples += 1
        self.last = at
        if (
            self._values is None
            or self._full_at is None
            or now - self._full_at >= FULL_EVERY
        ):
            self._values = current
            self._full_at = now
            return {"t": at, "full": current}
        changed: dict[str, Scalar] = {
            name: value
            for name, value in current.items()
            if name not in self._values or self._values[name] != value
        }
        for gone in self._values.keys() - current.keys():
            changed[gone] = None
        self._values = current
        return {"t": at, "v": changed} if changed else None

    def dump(self, at: str, dump: Mapping[str, object]) -> dict[str, Any] | None:
        """Return the record for one raw dump, or None if no word changed.

        Only the register spaces are kept; a dump's other keys (the bands its
        budget did not reach) say how the read went, not what the device
        holds.
        """
        words = {
            space: dict(values)
            for space, values in dump.items()
            if isinstance(values, dict)
        }
        self.dumps += 1
        self.last = at
        if self._words is None:
            # A copy kept, not the record's own: later dumps update this one.
            self._words = {space: dict(values) for space, values in words.items()}
            return {"t": at, "dump": words, "whole": True}
        changed: dict[str, dict[str, int | None]] = {}
        for space, values in words.items():
            before = self._words.get(space, {})
            delta = {
                address: word
                for address, word in values.items()
                if before.get(address, -1) != word
            }
            if delta:
                changed[space] = delta
            self._words.setdefault(space, {}).update(values)
        return {"t": at, "dump": changed, "whole": False} if changed else None

    def replay(self, records: Iterable[Mapping[str, Any]]) -> None:
        """Take back the state a recording had, from its records, to resume it."""
        for record in records:
            at = record.get("t")
            if not isinstance(at, str):
                continue
            if self.started is None:
                self.started = at
            self.last = at
            if "full" in record and isinstance(record["full"], dict):
                self._values = dict(record["full"])
                self._full_at = _at(at)
                self.samples += 1
            elif "v" in record and self._values is not None:
                self._values.update(record["v"])
                self.samples += 1
            elif "dump" in record:
                self.dumps += 1
                if record.get("whole") or self._words is None:
                    self._words = {
                        space: dict(values) for space, values in record["dump"].items()
                    }
                else:
                    for space, values in record["dump"].items():
                        self._words.setdefault(space, {}).update(values)


def document(records: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the `recording` section of a diagnosis document, from its records."""
    kept = [dict(record) for record in records]
    times = [record["t"] for record in kept if isinstance(record.get("t"), str)]
    return {
        "schema": SCHEMA,
        "started": times[0] if times else None,
        "last": times[-1] if times else None,
        "samples": sum(
            1
            for record in kept
            if isinstance(record.get("full"), dict) or "v" in record
        ),
        "dumps": sum(1 for record in kept if "dump" in record),
        "records": kept,
    }


def expand(
    section: Mapping[str, Any],
) -> Iterator[tuple[str, dict[str, Scalar]]]:
    """Yield every sample as a whole row: (time, every reading at that time).

    A sample that changed nothing wrote no record, so a row stands until the
    next; this yields the rows that were written.
    """
    values: dict[str, Scalar] | None = None
    for record in section.get("records", ()):
        if isinstance(record.get("full"), dict):
            values = dict(record["full"])
        elif "v" in record and values is not None:
            values.update(record["v"])
        else:
            continue
        yield record["t"], dict(values)


def words(
    section: Mapping[str, Any],
) -> Iterator[tuple[str, dict[str, dict[str, int | None]]]]:
    """Yield every dump as whole words: (time, {space: {address: word}})."""
    current: dict[str, dict[str, int | None]] = {}
    for record in section.get("records", ()):
        if "dump" not in record:
            continue
        if record.get("whole"):
            current = {space: dict(values) for space, values in record["dump"].items()}
        else:
            for space, values in record["dump"].items():
                current.setdefault(space, {}).update(values)
        yield record["t"], {space: dict(values) for space, values in current.items()}


def _text_words(text: str) -> list[tuple[int, ...]]:
    """Return the word runs a text is held as, high byte first and low first."""
    data = text.encode("ascii", errors="ignore")
    if len(data) % 2:
        data += b"\0"
    high = tuple((data[i] << 8) | data[i + 1] for i in range(0, len(data), 2))
    low = tuple((data[i + 1] << 8) | data[i] for i in range(0, len(data), 2))
    return [high, low]


def mask_serial_words(
    dump: Mapping[str, object], serials: Iterable[str | None]
) -> dict[str, object]:
    """Return a dump with every run of words spelling a serial blanked.

    Each package masks the address its serial is documented at. This catches
    the one that is not documented -- a serial a device repeats elsewhere --
    in either byte order, since a dongle and a cable do not agree on it. A
    blanked word is None, as a masked one is.
    """
    out: dict[str, object] = {
        space: dict(values) if isinstance(values, dict) else values
        for space, values in dump.items()
    }
    runs = [
        run
        for serial in serials
        if serial and len(serial) >= 4
        for run in _text_words(serial)
    ]
    for values in out.values():
        if not isinstance(values, dict):
            continue
        for address in list(values):
            try:
                start = int(address)
            except ValueError:
                continue
            for run in runs:
                if all(
                    values.get(str(start + i)) == word for i, word in enumerate(run)
                ):
                    for i in range(len(run)):
                        values[str(start + i)] = None
    return out
