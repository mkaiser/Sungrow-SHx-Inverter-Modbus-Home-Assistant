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

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .documented import (
    CONFIRMED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    UNVERIFIED,
    Options,
    Outcome,
)
from .procedure import CODES, DRY_RUN_MEANS

#: The block's own schema, inside the diagnosis document's.
SCHEMA = 1

#: Verdicts that measured the check, and verdicts that contradict one.
MEASURED = frozenset({CONFIRMED, MATCH})
CONTRADICTED = frozenset({NO_EFFECT, OFF_BY})


def block(
    outcome: Outcome,
    options: Options,
    *,
    device: str,
    firmware: str,
    read_at: str,
) -> dict[str, Any]:
    """Return one run as the ledger keeps it and the document publishes it.

    Anonymous by construction: check names, verdicts, words written and read.
    """
    return {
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
            {"check": step.name, "verdict": step.verdict, "detail": step.detail}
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


def checks(runs: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Fold the runs' steps per check: every verdict, and whether it is settled."""
    folded: dict[str, dict[str, Any]] = {}
    for run in runs:
        for step in run.get("steps", ()):
            row = folded.setdefault(
                step["check"], {"verdicts": [], "established": False, "open": False}
            )
            row["verdicts"].append(
                {"verdict": step["verdict"], "read_at": run.get("read_at")}
            )
    for row in folded.values():
        seen = {entry["verdict"] for entry in row["verdicts"]}
        row["established"] = bool(seen & MEASURED) and not seen & CONTRADICTED
        row["open"] = bool(seen & MEASURED) and bool(seen & CONTRADICTED)
        row["last"] = row["verdicts"][-1]["verdict"]
    return folded


def established(runs: Iterable[Mapping[str, Any]]) -> frozenset[str]:
    """Return the checks the kept runs settled, so a repeat can leave them out."""
    return frozenset(name for name, row in checks(runs).items() if row["established"])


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
