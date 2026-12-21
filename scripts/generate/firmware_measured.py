"""The firmware page's table of what the capability test measured."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from firmware_readings import Column, Reading

from sungrow_modbus.capability_test import coverage, ledger, verdicts

#: A tenfold factor, as the measurements table writes it.
TIMES_TEN = "\N{MULTIPLICATION SIGN}10"

#: An effect verdict's mark in the measurements table, in the order shown.
EFFECT_MARKS = {
    verdicts.CONFIRMED: "✓",
    verdicts.EFFECT_SCALED: TIMES_TEN,
    verdicts.SIGN_INVERTED: "±",
    verdicts.NO_EFFECT: "✗",
    verdicts.REFUSED: "refused",
    verdicts.CLAMPED: "clamped",
    verdicts.INCONCLUSIVE: "?",
    verdicts.DROPPED: "?",
}


def effect_verdict(reading: Reading, effect: dict[str, Any]) -> str:
    """Return a check's verdict, a refusal through a dongle as *could not tell*.

    A busy WiNet-S refuses writes it takes at other times, and runs from before
    the checks knew recorded that as the inverter's refusal.
    """
    verdict = str(effect.get("verdict"))
    if verdict == verdicts.REFUSED and reading.dongle:
        return verdicts.INCONCLUSIVE
    return verdict


def export_factor(reading: Reading) -> int | None:
    """Return how this firmware writes 13074 (10 or 1), None if never asked."""
    conditions = reading.capability_test.get("conditions") or {}
    for block in (reading.export_scale, conditions.get("export_write_scale") or {}):
        factor = block.get("write_units_per_count")
        if factor in (1, 10):
            return int(factor)
    return None


def agreed(values: list[tuple[Reading, str]]) -> str:
    """Return one cell from per-diagnosis marks: the mark, or a split by model."""
    if not values:
        return ""
    marks = {mark for _, mark in values}
    if len(marks) == 1:
        return marks.pop()
    by_mark: dict[str, set[str]] = defaultdict(set)
    for reading, mark in values:
        by_mark[mark].add(reading.model)
    return "**split**: " + "; ".join(
        f"{mark} {', '.join(sorted(models))}"
        for mark, models in sorted(by_mark.items())
    )


def tally(verdicts: list[str]) -> str:
    """Return a count per effect verdict, `✓ 3, ? 1`, best first."""
    counts = dict.fromkeys(EFFECT_MARKS.values(), 0)
    for verdict in verdicts:
        if verdict in EFFECT_MARKS:
            counts[EFFECT_MARKS[verdict]] += 1
    return ", ".join(f"{mark} {n}" for mark, n in counts.items() if n)


def distinct_runs(members: list[Reading]) -> list[tuple[Reading, dict[str, Any]]]:
    """Return every run of these diagnoses once, with a diagnosis that carries it.

    A diagnosis carries the runs kept before it, so a run is in each later
    document of its inverter too. An inverter runs one test at a time, so its
    stand-in serial and the run's own time name the run. Runs with equal
    results at two times are two runs.
    """
    found: dict[tuple[str, str | None], tuple[Reading, dict[str, Any]]] = {}
    for reading in members:
        if not reading.capability_test:
            continue
        for run in ledger.unfold(reading.capability_test, read_at=reading.read_at):
            key = (reading.serial or reading.label, run["read_at"])
            found.setdefault(key, (reading, run["block"]))
    return list(found.values())


def _cable_readback(reading: Reading, run: dict[str, Any]) -> list[dict[str, Any]]:
    """Return a run's readback rows that are evidence: over a cable, on hardware."""
    conditions = run.get("conditions") or {}
    if reading.dongle or conditions.get("simulated") or conditions.get("dry_run"):
        return []
    return [
        row
        for row in run.get("readback") or []
        # A lost answer is none: it neither matched nor failed to.
        if row.get("verdict") not in (None, verdicts.SKIPPED, verdicts.DROPPED)
    ]


def measured_table(columns: dict[Column, list[Reading]]) -> list[str]:
    """Return the section of what the capability test measured, per column."""
    count = len(columns)
    runs = [distinct_runs(members) for members in columns.values()]
    header = "| Measurement | " + " | ".join(str(i) for i in range(1, count + 1)) + " |"
    rows: list[tuple[str, list[str]]] = []
    marks = {10: TIMES_TEN, 1: "1:1"}
    rows.append(
        (
            "Export power limit write scale (13074)",
            [
                agreed(
                    [
                        (r, marks[factor])
                        for r in members
                        if (factor := export_factor(r)) is not None
                    ]
                )
                for members in columns.values()
            ],
        )
    )
    cells = []
    for column in runs:
        rows_read = [row for r, run in column for row in _cable_readback(r, run)]
        matched = sum(row.get("verdict") == verdicts.MATCH for row in rows_read)
        cells.append(f"{matched}/{len(rows_read)}" if rows_read else "")
    rows.append(("Settings read back as written, over a cable", cells))
    cells = []
    for column in runs:
        seconds = [
            float(restart["running_after"])
            for _, run in column
            if (restart := run.get("restart") or {}).get("verdict")
            == verdicts.CONFIRMED
            and isinstance(restart.get("running_after"), int | float)
        ]
        if not seconds:
            cells.append("")
        elif round(min(seconds)) == round(max(seconds)):
            cells.append(f"{min(seconds):.0f} s")
        else:
            cells.append(f"{min(seconds):.0f}\u2013{max(seconds):.0f} s")
    rows.append(("Restart: running again after", cells))
    for check in coverage.EFFECT_FIELDS:
        rows.append(
            (
                f"Behaviour: {check}",
                [
                    tally(
                        [
                            effect_verdict(r, effect)
                            for r, run in column
                            for effect in run.get("effects") or []
                            if coverage.effect_check(effect) == check
                        ]
                    )
                    for column in runs
                ],
            )
        )
    findings = sorted(
        {
            (index, str(row.get("field")), str(row.get("verdict")))
            for index, column in enumerate(runs, 1)
            for r, run in column
            for row in _cable_readback(r, run)
            if row.get("verdict") != verdicts.MATCH
        }
    )
    lines = [
        "### What the capability test measured",
        "",
        "Findings about the firmware rather than about one entity, from every",
        "diagnosis whose run had the capability test, in the columns above. The",
        "13074 write scale is asked by a write the device refuses or accepts,",
        "so it holds through a dongle too; a readback counts over a cable only,",
        "because a WiNet-S answers a written register stale. A behaviour cell",
        "counts that check's runs, each once however many diagnoses carry it:",
        "",
        "- ✓ the inverter did as it was told; in a *write path* row, the register"
        " took the write; in an *upper bound* row, it refused a value above the"
        " maximum;",
        f"- {TIMES_TEN} it acted on a value off by a decade, ± right magnitude,"
        " wrong direction;",
        "- ✗ nothing measurable happened; in an *upper bound* row, it stored the"
        " value above the maximum;",
        "- *refused*: the inverter answered the write with an exception, over a"
        " cable; *clamped*: it stored the maximum instead;",
        "- ? could not tell, or the link dropped.",
        "",
        "An empty cell is a column no diagnosis measured. A write watched outside a",
        "diagnosis is recorded in the wiki and shows only as the W in *Settings*.",
        "",
        header,
        "| --- |" + " --- |" * count,
        *(f"| {label} | " + " | ".join(cells) + " |" for label, cells in rows),
    ]
    if findings:
        lines += [
            "",
            "Readbacks over a cable that did not match:",
            "",
            *(
                f"- column {index}: `{field}`, {verdict}"
                for index, field, verdict in findings
            ),
        ]
    return lines
