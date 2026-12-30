"""What kept test results are evidence for: a firmware, and a diagnosis schema.

Every device with tests of its own keeps its runs, and most the checks of its
readings, under a key: the version strings it reports, joined. A string that
changed means other firmware, and everything kept starts again. The devices
differ in what they report, never in the rule, so the rule is here once.

They are kept under the diagnosis document's schema and the integration's
version too. Any update may ask or judge differently, and a document it writes
must not carry results an earlier release gathered: whoever updates the
integration measures all of it again. The schema stays beside the version for
a development install, whose version does not move.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import timedelta
from itertools import zip_longest
from typing import Any

from homeassistant.util import dt as dt_util
from sungrow_modbus.diagnosis_document import LIBRARY_VERSION, SCHEMA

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
    return {
        "schema": SCHEMA,
        "version": LIBRARY_VERSION,
        "firmware": firmware,
        **evidence,
    }


def kept_under(data: Mapping[str, Any] | None, now: str) -> str | None:
    """Return the key a store's evidence goes on under, or None to start again.

    A store without a schema or a version was written before it was kept, so
    by another release. The library's version is the integration's: the
    manifest pins it (`scripts/release/sync_version.py`).
    """
    if not data or data.get("schema") != SCHEMA:
        return None
    if data.get("version") != LIBRARY_VERSION:
        return None
    return kept_for(data.get("firmware"), now)


#: How much a ledger of runs keeps. A day's collection is a handful of runs;
#: the bounds only stop a forgotten automation from growing it without end.
LEDGER_MAX_RUNS = 50
LEDGER_MAX_AGE = timedelta(days=30)


def kept_runs(
    data: Mapping[str, Any] | None, firmware: str
) -> tuple[str, list[dict[str, Any]]]:
    """Return the firmware to keep runs under, and the runs a ledger keeps for it.

    Oldest first and within the bounds, for every device's ledger alike: none
    when the store is another firmware's or another schema's.
    """
    keep_under = kept_under(data, firmware)
    if data is None or keep_under is None:
        return firmware, []
    cutoff = dt_util.utcnow() - LEDGER_MAX_AGE
    runs = [
        run
        for run in data.get("runs") or []
        if (when := dt_util.parse_datetime(str(run.get("read_at")))) is not None
        and when >= cutoff
    ]
    return keep_under, runs[-LEDGER_MAX_RUNS:]
