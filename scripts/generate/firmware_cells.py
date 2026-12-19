"""What a cell of the firmware page says: the answers, their marks, their split."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

#: A confirmed write on a firmware no dump covers, and a control shown only as
#: a reading because no write was watched on that firmware.
WRITE_ONLY, READ_ONLY = "W", "read"

#: One diagnosis's answer for one entity, best first: how a column's diagnoses
#: combine is decided by `cell_of`.
YES, ZERO, NO, NOT_FITTED, UNTESTED = "yes", "zero", "no", "not fitted", "untested"

#: A read that got no answer (`register_dump.no_answer`, from schema 31): no
#: evidence about the register. And a failed read in a document before 31,
#: which cannot tell a refusal from no answer: shown as a ✗, never counted as
#: a firmware difference (`Mark.settled`).
LOST, UNSETTLED = "no answer", "refused or no answer"

MARKS = {
    YES: "✓",
    ZERO: "0?",
    NO: "✗",
    UNSETTLED: "✗",
    LOST: "?",
    NOT_FITTED: "\u2013",
    UNTESTED: "",
}


class Mark(str):
    """A cell's text, and whether a ✗ in it rests on an answer.

    False where every ✗ behind it is `UNSETTLED`: the cell reads as it always
    did, and `_firmware_differences` leaves it out.

    `withheld` is a control whose register answers and which the integration
    does not offer here. The answer stays the cell's text, so that a gate of
    ours never counts as a difference between firmwares (`shown_as`).
    """

    settled = True
    withheld = False


def _mark(text: str, *, settled: bool = True) -> Mark:
    """Return a cell's text as a `Mark`."""
    mark = Mark(text)
    mark.settled = settled
    return mark


def cell_of(answers: list[tuple[Any, str]], write: bool) -> Mark:
    """Combine one column's diagnoses into a cell.

    Untested and not-fitted readings say nothing about the firmware, so they
    drop out first; what remains either agrees or is a **split**. A read that
    got no answer drops out beside any other answer, as a zero does beside a
    yes. A ✗ from a document before schema 31 (`UNSETTLED`) shows as any ✗
    does; the cell is `settled` only where some ✗ behind it is an answer.
    """
    evidence = [(r, a) for r, a in answers if a not in (UNTESTED, NOT_FITTED)]
    # A zero cannot tell (MPPT3 at night, a dongle's "unavailable"), so beside
    # a reading that answered it disagrees with nothing: P071's SH20T read ✓
    # by day and 0? by night, which is one inverter, not a split.
    if any(a == YES for _, a in evidence):
        evidence = [(r, a) for r, a in evidence if a != ZERO]
    if any(a != LOST for _, a in evidence):
        evidence = [(r, a) for r, a in evidence if a != LOST]
    if not evidence:
        if any(a == NOT_FITTED for _, a in answers):
            return _mark(MARKS[NOT_FITTED])
        return _mark(WRITE_ONLY if write else MARKS[UNTESTED])
    settled = any(a == NO for _, a in evidence) or not any(
        a == UNSETTLED for _, a in evidence
    )
    evidence = [(r, NO if a == UNSETTLED else a) for r, a in evidence]
    states = {a for _, a in evidence}
    if len(states) == 1:
        mark = MARKS[states.pop()]
        return _mark(
            f"{mark} W" if write and mark == MARKS[YES] else mark, settled=settled
        )
    by_state: dict[str, set[str]] = defaultdict(set)
    for reading, answer in evidence:
        by_state[answer].add(reading.model)
    parts = [
        f"{MARKS[state]} {', '.join(sorted(by_state[state]))}"
        for state in (YES, ZERO, NO)
        if state in by_state
    ]
    return _mark("**split**: " + "; ".join(parts), settled=settled)


def row_label(domain: str, name: str) -> str:
    """Return an entity's row label: its name, and its domain unless a sensor."""
    return name if domain == "sensor" else f"{name} *({domain})*"


def escape(text: str) -> str:
    """Return text safe inside a table cell."""
    return text.replace("|", "\\|")


def ranges(fields: list[tuple[str, Any]]) -> str:
    """Return the registers of (space, field) pairs: `5017-5018`, holding `h`.

    Register numbers, as Sungrow's documents count them. A value made of many
    blocks names the first three.
    """
    spans: list[list[Any]] = []
    for space, start, end in sorted(
        (space, field.address + 1, field.address + field.count)
        for space, field in fields
    ):
        if spans and spans[-1][0] == space and start <= spans[-1][2] + 1:
            spans[-1][2] = max(end, spans[-1][2])
        else:
            spans.append([space, start, end])
    texts = [
        (f"{start}" if start == end else f"{start}-{end}")
        + (" h" if space == "holding" else "")
        for space, start, end in spans
    ]
    if len(texts) > 4:
        texts = [*texts[:3], f"and {len(texts) - 3} more"]
    return ", ".join(texts)


def shown_as(cell: str) -> str:
    """Return a cell as the page prints it: *read* for a withheld control."""
    if getattr(cell, "withheld", False) and cell == MARKS[YES]:
        return READ_ONLY
    return cell
