"""What a wallbox puts into a published document.

Its readings, decoded from a dump with each register's confidence mark, and
its serial -- only ever as a stand-in, from the words `WALLBOX_MASKED`
removes from the published dump.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
import hashlib
from typing import Any

from ..dump import WALLBOX_MASKED, decoded_fields
from .discovery import _printable
from .registers import CODES, COMPONENTS, CONFIDENCE, LOCAL_CLOCK, MODELS

#: Where the serial is: the one band `WALLBOX_MASKED` names.
SERIAL_SPACE, SERIAL_START, SERIAL_COUNT = WALLBOX_MASKED[0]


def serial_stand_in(dump: Mapping[str, Any]) -> str | None:
    """Return the wallbox's stand-in serial from an **unmasked** dump, or None.

    The same treatment as the inverter's serial: the words are masked out of
    the published dump, and the document carries `stand_in(serial)` in their
    place, so one wallbox is recognisable across readings without its serial
    leaving the house. None where any word is missing or the words are not
    text -- a stand-in hashed from garbage would claim an identity nobody has.
    """
    values = dump.get(SERIAL_SPACE) or {}
    found = [values.get(str(SERIAL_START + i)) for i in range(SERIAL_COUNT)]
    words = [int(word) for word in found if word is not None]
    if len(words) != SERIAL_COUNT:
        return None
    serial = _printable(words)
    # Imported here: `diagnosis_document` reads the battery package, whose
    # addresses load every device's registers, this package's among them.
    from ..diagnosis_document import stand_in

    return stand_in(serial) if serial else None


#: Digits in a masked block's stand-in. Few on purpose: enough that two units
#: with different words almost never share one (1 in 10^8), too few to undo
#: by trying every value -- a short code of four words has many values per
#: stand-in, where a full hash of it could be searched back to the code.
BLOCK_STAND_IN_DIGITS = 8


def block_stand_ins(dump: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """Return a stand-in per masked block but the serial, from an **unmasked** dump.

    Keyed like the dump (space, then the block's first address), so a reader
    lines one up with the `None` words of `register_dump`. Two documents then
    say whether a block differs between two wallboxes -- an identifier, kept
    masked -- or matches, a model constant that could be published, without
    either revealing the words. The serial has its own, `serial_stand_in`.

    A block gets none unless every word answered and one is not 0: a WiNet-S
    answers 0 where only the wallbox's own address has a value, and a stand-in
    of zeros would make every such reading look like one constant.
    """
    # Imported here, as in `serial_stand_in`.
    from ..diagnosis_document import STAND_IN_PREFIX

    out: dict[str, dict[str, str]] = {}
    for space, start, count in WALLBOX_MASKED[1:]:
        values = dump.get(space) or {}
        found = [values.get(str(start + i)) for i in range(count)]
        words = [int(word) for word in found if word is not None]
        if len(words) != count or not any(words):
            continue
        data = b"".join(word.to_bytes(2, "big") for word in words)
        digest = hashlib.sha256(data).hexdigest()
        digits = "".join(str(int(c, 16) % 10) for c in digest)
        out.setdefault(space, {})[str(start)] = (
            f"{STAND_IN_PREFIX}{digits[:BLOCK_STAND_IN_DIGITS]}"
        )
    return out


async def async_serial_stand_in(
    read_words: Callable[[str, int, int], Any],
) -> str | None:
    """Read the serial and return only its stand-in, or None.

    For a caller that has no dump: `read_words(space, address, count)` is the
    seam a device offers. The real serial lives only inside this function.
    """
    from modbus_connection import ModbusError

    try:
        words = await read_words(SERIAL_SPACE, SERIAL_START, SERIAL_COUNT)
    except (ModbusError, TimeoutError, OSError):
        return None
    if not words:
        return None
    dump = {SERIAL_SPACE: {str(SERIAL_START + i): w for i, w in enumerate(words)}}
    return serial_stand_in(dump)


def readings(dump: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Decode a wallbox's words into named readings, as a document publishes them.

    `dump` is `{"input": {"21299": 17805, ...}, "holding": {...}}`, protocol
    addresses as strings, the shape `dump.async_dump` returns. Run it on the
    **masked** dump, so no reading can come from a register the document
    refuses to publish. Each field is decoded by its own descriptor, so this
    cannot disagree with the integration's entities about a scale.

    Each reading keeps the register it came from and its `CONFIDENCE`; a code
    carries what it `means`, the type code the `model` it names, and the two
    session times the `local_time` they are. A field with any word missing is
    **absent**, not zero -- a failed read publishing 0 would be a claim about
    somebody's configuration made up out of nothing -- and so is an empty
    string. A reading nobody can name is published under its register number,
    because the next person to see one may recognise it.
    """
    out: dict[str, dict[str, Any]] = {}
    for published, field, value in decoded_fields(dump, COMPONENTS):
        entry: dict[str, Any] = {
            "register": field.address + 1,
            "held": CONFIDENCE[published],
        }
        if isinstance(value, str):
            if not value.strip():
                continue
            entry["value"] = value.strip()
        elif published == "device_type_code":
            entry["value"] = f"0x{value:04X}"
            if (model := MODELS.get(value)) is not None:
                entry["model"] = model
        elif published in LOCAL_CLOCK:
            entry["value"] = value
            entry["local_time"] = _local_time(value)
            entry["note"] = "epoch, but the value is the wallbox's local clock"
        elif published in CODES:
            entry["value"] = value
            entry["means"] = CODES[published].get(value, "unknown code")
        else:
            entry["value"] = value
        if unit := getattr(field, "unit", None):
            entry["unit"] = unit
        out[published] = entry
    return out


def _local_time(value: int) -> str | None:
    """Render a wallbox timestamp: local time wearing an epoch's shape.

    Decoded as UTC it reads two hours off in Berlin and matched the wall clock
    exactly, so the number is the device's own local time -- the same quirk
    the inverter's clock registers have. Rendered without a zone suffix,
    because attaching one would be a claim this cannot support.
    """
    if not value:
        return None
    try:
        return datetime.fromtimestamp(value, UTC).strftime("%Y-%m-%dT%H:%M:%S")
    except (OSError, OverflowError, ValueError):
        return None


async def async_mapped_words(
    read: Callable[[str, int, int], Any],
) -> dict[str, dict[str, int]]:
    """Read each component's span once, in the shape `readings` decodes.

    For a document without the dump: one read per component, the ranges the poll
    covers, and never the serial, which no component spans. A span that
    fails is left out, so its fields are absent rather than zero.
    """
    from modbus_connection import ModbusError

    words: dict[str, dict[str, int]] = {}
    for component in COMPONENTS.values():
        fields = component.declared_fields.values()
        start = min(field.address for field in fields)
        end = max(field.address + field.count for field in fields)
        try:
            got = await read(component.register_space, start, end - start)
        except (ModbusError, TimeoutError, OSError):
            continue
        space = words.setdefault(component.register_space, {})
        for offset, word in enumerate(got):
            space[str(start + offset)] = int(word)
    return words
