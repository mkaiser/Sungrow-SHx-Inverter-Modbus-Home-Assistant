"""What a microinverter puts into a published document.

Everything it answered, raw, because nothing of its map is known yet: the
diagnosis reads where owners found values and the ranges around them, input
and holding (`BANDS`, read with function codes 3 and 4 only). Two masks keep
its serial out:

* its serial at input 5378, and an inverter's serial at 4990 should it answer
  there too, are blanked, and only `serial_anonymized_hashed` is published;
* any other text in a register no field reads is masked as an iHomeManager's
  is (`ihomemanager.masked_text`), because a second copy of the serial would
  otherwise go out as words.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..document_privacy import address_fields, filename_part
from ..dump import DUMP_MASKED, masked
from ..ihomemanager.document import masked_text, readings as decoded
from ..model import words_text
from .registers import (
    COMPONENTS,
    CONFIDENCE,
    SERIAL_ADDRESS,
    SERIAL_COUNT,
    UNIT,
    model_of,
)

#: The `document` key of a microinverter document.
MICRO_INVERTER_DOCUMENT = "micro_inverter"

#: Every serial a microinverter may carry where a field could find it.
MASKED: tuple[tuple[str, int, int], ...] = (
    ("input", SERIAL_ADDRESS, SERIAL_COUNT),
    *DUMP_MASKED,
)


def serial(dump: Mapping[str, Any]) -> str | None:
    """Return the serial as text from an **unmasked** dump, or None."""
    values = dump.get("input")
    if not isinstance(values, Mapping):
        return None
    words = [values.get(str(SERIAL_ADDRESS + i)) for i in range(SERIAL_COUNT)]
    if any(word is None for word in words):
        return None
    return words_text([int(word) for word in words if word is not None]).strip() or None


def readings(dump: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Decode the declared texts from a **masked** dump; the model is checked."""
    out = decoded(dump, COMPONENTS, CONFIDENCE, {})
    if (model := out.get("model")) is not None:
        model["known_model"] = model_of(str(model["value"])) is not None
    return out


def section(raw_dump: Mapping[str, Any], *, port: int) -> dict[str, Any]:
    """Return the `micro_inverter` section from an **unmasked** dump."""
    from ..document_privacy import stand_in

    found = serial(raw_dump)
    blanked = masked(dict(raw_dump), MASKED)
    guarded, records = masked_text(blanked, COMPONENTS)
    return {
        "unit": UNIT,
        "port": port,
        "serial_anonymized_hashed": stand_in(found) if found else None,
        "map": "none published; read raw",
        "readings": readings(guarded),
        "masked_text": records,
        "register_dump": guarded,
    }


def document(
    *,
    command_line: str,
    read_at: str,
    user_inputs: Mapping[str, object],
    host: str,
    connection: Mapping[str, object],
    micro_inverter: Mapping[str, object],
    network_names: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build the document for a microinverter, from an already masked section."""
    from ..diagnosis_document import LIBRARY_VERSION, SCHEMA

    return {
        "schema": SCHEMA,
        "library_version": LIBRARY_VERSION,
        "document": MICRO_INVERTER_DOCUMENT,
        "command_line": command_line,
        "read_at": read_at,
        "user_inputs": {key: value for key, value in user_inputs.items() if value},
        **address_fields(host),
        "connection": dict(connection),
        "micro_inverter": dict(micro_inverter),
        **({"network_names": dict(network_names)} if network_names else {}),
    }


def label_for(document: Mapping[str, Any]) -> str:
    """Name a document: model, who read it, the stand-in serial."""
    section_ = document.get("micro_inverter") or {}
    model = (section_.get("readings") or {}).get("model") or {}
    name = model_of(str(model.get("value") or "")) or "micro"
    reporter = str((document.get("user_inputs") or {}).get("reporter") or "")
    slug = filename_part(reporter)
    parts = [name.lower(), slug, str(section_.get("serial_anonymized_hashed") or "")]
    return "-".join(part for part in parts if part)
