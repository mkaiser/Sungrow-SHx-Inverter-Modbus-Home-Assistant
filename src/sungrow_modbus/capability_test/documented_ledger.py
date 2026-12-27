"""What runs of a documented-device capability test established, together.

One run measures what the day let it: a cloud makes a limit's effect
INCONCLUSIVE, a night skips it. The ledger keeps every run's block for one
firmware and folds them per check, so the diagnosis document says what is
established across days, as the hybrid's (`ledger.py`) and the wallbox's
(`wallbox/ledger.py`) do for theirs.

**Established** means at least one run measured the check (CONFIRMED or
MATCH) and none contradicted it (NO_EFFECT, OFF_BY), among the runs that
judged it as this library does (`CHECK_REVISIONS`): a check two runs disagree
on is open, and asked again, `attempts.MAX_ATTEMPTS` times at most. A run
whose restore left the house changed (code 5) is kept, and says so first.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from ..attempts import spent, waited_for
from ..document_privacy import without_targets
from .documented import (
    CONFIRMED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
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

#: Which revision of its logic each check runs, by the table's device, 1
#: where it is not named. **Raise a check's number with any change that could
#: change its verdict**, as `coverage.CHECK_REVISIONS` does for the hybrid: a
#: kept run from an older revision no longer counts for that check, so its
#: verdict neither settles nor disputes it, and its tries are forgotten.
#: `tests/test_sg_capability_test.py` holds the keys to the tables.
CHECK_REVISIONS: dict[str, dict[str, int]] = {
    # 2: a limit another writer moved during the watch was judged as the
    # check's own and read `NO_EFFECT`, established as a dispute for ever. Now
    # `INCONCLUSIVE` (`documented._moved_meanwhile`).
    "SG": {"power_limitation_effect": 2},
    "iHomeManager": {
        "feed_in_limitation_effect": 2,
        "feed_in_limitation_effect_battery": 2,
    },
}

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
            "revisions": {
                step.name: revision(device, step.name) for step in outcome.steps
            },
            "code": outcome.code,
            "outcome_means": DRY_RUN_MEANS
            if not options.leave and outcome.code == 0
            else CODES.get(outcome.code, str(outcome.code)),
            "not_restored": [row.control for row in outcome.not_restored],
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


def revision(device: str, check: str) -> int:
    """Return the revision of `check` this library runs on `device`."""
    return CHECK_REVISIONS.get(device, {}).get(check, 1)


def run_revision(run: Mapping[str, Any], check: str) -> int:
    """Return the revision a kept run judged `check` with: 1 before the table."""
    return int((run.get("revisions") or {}).get(check, 1))


def checks(runs: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Fold the runs' steps per check: every verdict, and whether it is settled.

    Only the runs that judged a check with this library's revision settle or
    dispute it, and only their tries count. A run that measured a check which
    is open counts as a try as well: one NO_EFFECT followed by any number of
    CONFIRMED is never established, and auto repeat would write the device
    until the old run aged out.

    `last` is the newest verdict of a run that tried the check: a run that
    left it out as established does not turn a CONFIRMED into "not run".
    """
    folded: dict[str, dict[str, Any]] = {}
    counted: dict[str, list[tuple[str, bool]]] = {}
    # The newest entry per check, by how much it says: of this revision and
    # tried, of this revision, tried at all, any.
    newest: dict[str, list[dict[str, Any] | None]] = {}
    for run in runs:
        device = str(run.get("device") or "")
        for step in run.get("steps", ()):
            name = step["check"]
            row = folded.setdefault(
                name,
                {"verdicts": [], "established": False, "open": False, "attempts": 0},
            )
            current = run_revision(run, name) == revision(device, name)
            entry = {
                "verdict": step["verdict"],
                "read_at": run.get("read_at"),
                "revision": run_revision(run, name),
            }
            row["verdicts"].append(entry)
            # A step kept before `tried` was is shown, and not counted as a
            # try: waiting on is safe.
            shown = step.get("tried") is not False
            ranks = newest.setdefault(name, [None, None, None, None])
            for index, wanted in enumerate((current and shown, current, shown, True)):
                if wanted:
                    ranks[index] = entry
            if current:
                counted.setdefault(name, []).append(
                    (step["verdict"], bool(step.get("tried")))
                )
    for name, row in folded.items():
        mine = counted.get(name, [])
        seen = {verdict for verdict, _tried in mine}
        row["established"] = bool(seen & MEASURED) and not seen & CONTRADICTED
        row["open"] = bool(seen & MEASURED) and bool(seen & CONTRADICTED)
        row["attempts"] = sum(
            tried and (row["open"] or verdict not in MEASURED)
            for verdict, tried in mine
        )
        last = next(entry for entry in newest[name] if entry is not None)
        row["last"] = last["verdict"]
        row["last_read_at"] = last["read_at"]
    return folded


def awaited(
    runs: Iterable[Mapping[str, Any]], needs: Needs, allowed: Iterable[str]
) -> list[tuple[str, str]]:
    """Return (check, what it needs) for every allowed check still to settle.

    A check is left out once established, or once it was tried
    `attempts.MAX_ATTEMPTS` times without being established: it stays in the
    document's checks as it is. Only a run that tried it against the device
    counts (`Step.tried`).
    """
    rows = checks(runs)
    out = []
    for name in sorted(allowed):
        row = rows.get(name)
        if row is not None and not waited_for(
            established=row["established"], attempts=row["attempts"]
        ):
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
    """Return the checks tried `attempts.MAX_ATTEMPTS` times without settling.

    `awaited` starts no run for them; a run started for another check leaves
    them out too (`Options.futile`) rather than write them again.
    """
    return frozenset(
        name
        for name, row in checks(runs).items()
        if not row["established"] and spent(row["attempts"])
    )


def fold_key(run: Mapping[str, Any]) -> bool:
    """Return what two runs must share to be kept together.

    Whether the run was made against a simulator: that is evidence about no
    device, and must not sit among runs that are.
    """
    return bool((run.get("conditions") or {}).get("simulated"))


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
                "read_at": row["last_read_at"],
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
    }
