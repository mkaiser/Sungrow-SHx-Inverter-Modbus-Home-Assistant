"""What kept test results are evidence for: a firmware, and a diagnosis schema.

Every device with tests of its own keeps its runs, and most the checks of its
readings, under a key: the version strings it reports, joined. A string that
changed means other firmware, and everything kept starts again. The devices
differ in what they report, never in the rule, so the rule is here once.

They are kept under the diagnosis document's schema too. A new schema means
the diagnosis asks or judges differently, and a document in it must not carry
results from before: whoever updates the integration measures all of it again.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import timedelta
from itertools import zip_longest
from typing import Any

from sungrow_modbus.diagnosis_document import SCHEMA

#: How often a runner compares the polled version strings with the kept ones.
FOLLOW_EVERY = timedelta(minutes=1)

#: What a library key says for a version nobody read (`ihomemanager`).
UNREAD = "unknown"


def key_of(strings: Iterable[object]) -> str:
    """Join version strings into a key; the device's own firmware goes first.

    Cut at a NUL: some packs send leftover bytes after it, which are not the
    version.
    """
    return "|".join(
        str(value or "").partition("\0")[0].strip().replace("|", "/")
        for value in strings
    )


def kept_for(kept: object, now: str) -> str | None:
    """Return the key to keep evidence under, or None where it is another's.

    A string that did not answer now is no change: during an update they go
    unread for a while, and that alone must not drop days of evidence, nor
    replace the string it was kept under. Evidence kept without the device's
    own firmware is of an unknown one, so it does not count for a known one;
    a string beside it (the battery's) may turn up later.
    """
    merged: list[str] = []
    for index, (before, after) in enumerate(
        zip_longest(str(kept or "").split("|"), now.split("|"), fillvalue="")
    ):
        before = "" if before == UNREAD else before
        after = "" if after == UNREAD else after
        if after and after != before and (before or index == 0):
            return None
        merged.append(after or before)
    return "|".join(merged)


def to_keep(firmware: str | None, **evidence: Any) -> dict[str, Any]:
    """Return evidence as a store holds it, with what it is evidence for."""
    return {"schema": SCHEMA, "firmware": firmware, **evidence}


def kept_under(data: Mapping[str, Any] | None, now: str) -> str | None:
    """Return the key a store's evidence goes on under, or None to start again.

    A store without a schema was written before it was kept, so by another.
    """
    if not data or data.get("schema") != SCHEMA:
        return None
    return kept_for(data.get("firmware"), now)
