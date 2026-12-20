"""What runs of a documented-device capability test established, together.

One run measures what the day let it: a cloud makes a limit's effect
INCONCLUSIVE, a night skips it. The ledger keeps every run's block for one
firmware and folds them per check, so the diagnosis document says what is
established across days, as the hybrid's (`ledger.py`) and the wallbox's
(`wallbox/ledger.py`) do for theirs.

**Established** means at least one run measured the check (CONFIRMED or
MATCH) and none contradicted it (NO_EFFECT, OFF_BY): a check two runs
disagree on is open, and asked again. A run whose restore left the house
changed (code 5) is kept, and says so first.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from ..document_privacy import without_targets
from .documented import (
    CONFIRMED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    UNVERIFIED,
    Options,
    Outcome,
    Sample,
)
from .verdicts import CODES, DRY_RUN_MEANS

#: The block's own schema, inside the diagnosis document's.
SCHEMA = 1

#: Verdicts that measured the check, and verdicts that contradict one.
MEASURED = frozenset({CONFIRMED, MATCH})
CONTRADICTED = frozenset({NO_EFFECT, OFF_BY})

#: A check tried this many times without being established is no longer
#: waited for by auto repeat, as the hybrid's (`ledger.MAX_ATTEMPTS`) and the
#: wallbox's. Only a run that tried it against the device counts (`Step.tried`).
MAX_ATTEMPTS = 3

#: What each check needs the device to be doing before auto repeat starts a
#: run for it: in words, and as a test on a sample of the table's own shape.
Needs = Mapping[str, tuple[str, Callable[[Sample], bool]]]


def block(
    outcome: Outcome,
    options: Options,
    *,
    device: str,
    firmware: str,
    read_at: str,
) -> dict[str, Any]:
    """Return one run as the ledger keeps it and the document publishes it.

    Anonymous by construction: check names, verdicts, words written and read,
    and an error's text without its host.
    """
    built: dict[str, Any] = without_targets(
        {
            "schema": SCHEMA,
            "device": device,
            "firmware": firmware,
            "read_at": read_at,
            "leave": options.leave,
            "consented": sorted(options.checks),
            "code": outcome.code,
            "outcome_means": DRY_RUN_MEANS
            if not options.leave and outcome.code == 0
            else CODES.get(outcome.code, str(outcome.code)),
            "not_restored": [row.control for row in outcome.not_restored],
            "unverified": [row.control for row in outcome.unverified],
            "steps": [
                {
                    "check": step.name,
                    "verdict": step.verdict,
                    "detail": step.detail,
                    "tried": step.tried,
                }
                for step in outcome.steps
            ],
            "restores": [
                {
                    "control": row.control,
                    "original": row.original,
                    "restored": row.restored,
                    "attempts": row.attempts,
                    "detail": row.detail,
                }
                for row in outcome.restores
            ],
            "conditions": {
                key: value
                for key, value in outcome.conditions.items()
                if isinstance(value, str | int | float | bool | dict | list | None)
            },
        }
    )
    return built


def checks(runs: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Fold the runs' steps per check: every verdict, and whether it is settled."""
    folded: dict[str, dict[str, Any]] = {}
    for run in runs:
        for step in run.get("steps", ()):
            row = folded.setdefault(
                step["check"],
                {"verdicts": [], "established": False, "open": False, "attempts": 0},
            )
            row["verdicts"].append(
                {"verdict": step["verdict"], "read_at": run.get("read_at")}
            )
            # A step kept before `tried` was is not counted: waiting on is safe.
            if step.get("tried") and step["verdict"] not in MEASURED:
                row["attempts"] += 1
    for row in folded.values():
        seen = {entry["verdict"] for entry in row["verdicts"]}
        row["established"] = bool(seen & MEASURED) and not seen & CONTRADICTED
        row["open"] = bool(seen & MEASURED) and bool(seen & CONTRADICTED)
        row["last"] = row["verdicts"][-1]["verdict"]
    return folded


def awaited(
    runs: Iterable[Mapping[str, Any]], needs: Needs, allowed: Iterable[str]
) -> list[tuple[str, str]]:
    """Return (check, what it needs) for every allowed check still to settle.

    A check is left out once established, or once it was tried `MAX_ATTEMPTS` times
    without being established: it stays in the document's checks as it is.
    """
    rows = checks(runs)
    out = []
    for name in sorted(allowed):
        row = rows.get(name)
        if row is not None and (row["established"] or row["attempts"] >= MAX_ATTEMPTS):
            continue
        if name in needs:
            out.append((name, needs[name][0]))
    return out


def due(
    runs: Iterable[Mapping[str, Any]],
    needs: Needs,
    allowed: Iterable[str],
    sample: Sample,
) -> list[str]:
    """Return the awaited checks the device is in a state to answer now."""
    return [
        name for name, _words in awaited(runs, needs, allowed) if needs[name][1](sample)
    ]


def given_up(runs: Iterable[Mapping[str, Any]]) -> frozenset[str]:
    """Return the checks tried `MAX_ATTEMPTS` times without being established.

    `awaited` starts no run for them; a run started for another check leaves
    them out too (`Options.futile`) rather than write them again. At kev-wegn's
    iHomeManager six runs each wrote 8031 again, refused every time, while
    they waited on daylight for the export check.
    """
    return frozenset(
        name
        for name, row in checks(runs).items()
        if not row["established"] and row["attempts"] >= MAX_ATTEMPTS
    )


def established(runs: Iterable[Mapping[str, Any]]) -> frozenset[str]:
    """Return the checks the kept runs settled, so a repeat can leave them out."""
    return frozenset(name for name, row in checks(runs).items() if row["established"])


def fold(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the kept runs in the hybrid ledger's folded shape.

    What the results card reads (`results.view`): a summary row per check,
    its last verdict and whether it is settled, the checks two runs disagree
    on, and each run's line with what it put back.
    """
    folded = checks(runs)
    return {
        "summary": {
            name: {
                "kind": "effect",
                "verdict": row["last"],
                "established": row["established"],
                "read_at": row["verdicts"][-1]["read_at"],
                "attempts": row["attempts"],
            }
            for name, row in folded.items()
        },
        "contradictions": [
            {"name": name} for name, row in folded.items() if row["open"]
        ],
        "runs": [
            {
                "read_at": run.get("read_at"),
                "outcome": run.get("code"),
                "outcome_means": run.get("outcome_means"),
                "restored": [
                    {"field": row.get("control"), "restored": row.get("restored")}
                    for row in run.get("restores") or ()
                ],
                "effects": [
                    {"check": step.get("check"), "verdict": step.get("verdict")}
                    for step in run.get("steps") or ()
                ],
            }
            for run in runs
        ],
    }


def document(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the document's section: every kept run, and the checks folded."""
    worst_first = sorted(
        {run.get("code", 0) for run in runs}, key=lambda code: -int(code == 5)
    )
    return {
        "schema": SCHEMA,
        "runs": list(runs),
        "checks": checks(runs),
        "left_changed": any(run.get("not_restored") for run in runs),
        "codes": worst_first,
        "inconclusive_means": INCONCLUSIVE,
        "unverified_means": UNVERIFIED,
    }
