"""The fold of several capability test runs into one block."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pytest

from sungrow_modbus.attempts import MAX_ATTEMPTS
from sungrow_modbus.capability_test import ledger
from sungrow_modbus.capability_test.choosing import room_for_discharge
from sungrow_modbus.capability_test.coverage import (
    CHECK_REVISIONS,
    EFFECT_FIELDS,
    EXPORT_DISCHARGE,
    EXPORT_PV,
    NO_DISCHARGE_CHECK,
    NO_PV_CHECK,
    READBACK,
)
from sungrow_modbus.capability_test.probes import bound_check
from sungrow_modbus.capability_test.verdicts import (
    CLAMPED,
    CODES,
    CONFIRMED,
    EFFECT_SCALED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OUT_OF_TIME,
    REFUSED,
    SCALED,
    SLOPE_WRONG,
    STALE_READBACK,
    STOPPED,
    UNCHANGED,
    UNCURABLE,
    UNDETERMINED_SCALE,
)

EFFECTS = sorted(Path(ledger.__file__).parent.glob("effects*.py"))
RESULTS = Path(__file__).resolve().parent.parent / "device-diagnosis" / "results"

SUNNY_NOON_NOTE = (
    "no import limit check: the forced charge drew only 120 W from the grid, "
    "too little for a cap under it to be told from the house moving; PV was "
    "covering it, and a run after dark measures it"
)


def _block(
    *,
    outcome: int = 0,
    readback: list[dict[str, Any]] | None = None,
    effects: list[dict[str, Any]] | None = None,
    notes: list[str] | None = None,
    direct: bool | None = True,
    simulated: bool = False,
) -> dict[str, Any]:
    return {
        "schema": 2,
        "outcome": outcome,
        "outcome_means": CODES[outcome],
        "conditions": {"direct_connection": direct, "simulated": simulated},
        "readback": readback or [],
        "effects": effects or [],
        "restored": [],
        "restart": None,
        "not_established": notes or [],
        # Measured with the logic this library runs, so a raised revision
        # does not make every kept row here outdated.
        "revisions": dict(CHECK_REVISIONS),
    }


def _run(when: str, block: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"read_at": when, "block": block, **extra}


def _effect(check: str, verdict: str) -> dict[str, Any]:
    return {"check": check, "verdict": verdict, "detail": None}


def _probe(field: str, verdict: str) -> dict[str, Any]:
    return {"field": field, "verdict": verdict, "detail": None}


def test_a_check_missing_at_noon_is_established_at_night() -> None:
    noon = _block(
        outcome=3,
        readback=[_probe("battery_max_soc", MATCH)],
        effects=[_effect("forced charge", CONFIRMED)],
        notes=[SUNNY_NOON_NOTE],
    )
    night = _block(effects=[_effect("site import limit", CONFIRMED)])

    first = ledger.fold([_run("2026-11-08T12:00:00+00:00", noon)])
    assert [item["name"] for item in first["still_missing"]] == ["site import limit"]
    assert first["still_missing"][0]["why"] == SUNNY_NOON_NOTE
    assert ledger.progress(first) == (2, 3)

    both = ledger.fold(
        [
            _run("2026-11-08T12:00:00+00:00", noon),
            _run("2026-11-08T22:00:00+00:00", night),
        ]
    )
    assert both["still_missing"] == []
    assert ledger.progress(both) == (3, 3)
    assert both["summary"]["site import limit"]["run"] == 1
    assert (
        both["summary"]["site import limit"]["read_at"] == "2026-11-08T22:00:00+00:00"
    )
    assert [run["read_at"] for run in both["runs"]] == [
        "2026-11-08T12:00:00+00:00",
        "2026-11-08T22:00:00+00:00",
    ]
    # The schema-2 keys every reader of a block uses are still there.
    assert {row["check"] for row in both["effects"]} == {
        "forced charge",
        "site import limit",
    }
    assert both["schema"] == ledger.LEDGER_SCHEMA


def test_a_later_inconclusive_does_not_undo_a_confirmation() -> None:
    folded = ledger.fold(
        [
            _run("t1", _block(effects=[_effect("forced charge", CONFIRMED)])),
            _run(
                "t2",
                _block(outcome=3, effects=[_effect("forced charge", INCONCLUSIVE)]),
            ),
        ]
    )
    assert folded["summary"]["forced charge"]["verdict"] == CONFIRMED
    assert folded["summary"]["forced charge"]["run"] == 0


def test_a_finding_against_a_match_is_shown_and_flagged() -> None:
    folded = ledger.fold(
        [
            _run("t1", _block(readback=[_probe("export_power_limit", MATCH)])),
            _run(
                "t2", _block(outcome=4, readback=[_probe("export_power_limit", SCALED)])
            ),
            _run("t3", _block(effects=[_effect("forced charge", EFFECT_SCALED)])),
            _run("t4", _block(effects=[_effect("forced charge", CONFIRMED)])),
        ]
    )
    assert folded["readback"][0]["verdict"] == SCALED
    assert {item["name"] for item in folded["contradictions"]} == {
        "export_power_limit",
        "forced charge",
    }
    assert folded["outcome"] == 4


@pytest.mark.parametrize(
    ("scale", "verdict", "outcome"),
    [
        ({"write_units_per_count": None}, INCONCLUSIVE, 3),
        (None, INCONCLUSIVE, 3),
        ({"write_units_per_count": 1}, SLOPE_WRONG, 4),
        # A run that says what it wrote at never guessed.
        ({"write_units_per_count": None, "written_at": 10}, SLOPE_WRONG, 4),
        ({"write_units_per_count": None, "written_at": 1}, SLOPE_WRONG, 4),
    ],
)
def test_a_decade_on_a_guessed_export_scale_is_the_guess_coming_back(
    scale: dict[str, Any] | None, verdict: str, outcome: int
) -> None:
    """Only a run that knew 13074's write scale can find it off by a decade."""
    block = _block(
        outcome=4, readback=[_probe("export_power_limit", SLOPE_WRONG)], direct=False
    )
    block["conditions"]["export_write_scale"] = scale

    folded = ledger.fold([_run("t1", block)])

    assert folded["summary"]["export_power_limit"]["verdict"] == verdict
    assert folded["outcome"] == outcome
    if verdict == INCONCLUSIVE:
        assert folded["readback"][0]["detail"] == UNDETERMINED_SCALE
        assert "export_power_limit" not in ledger.established(folded)


def test_biergitkrafts_outcome_four_was_the_runs_own_guess() -> None:
    """The committed SH10T reading, folded again with what is now known.

    Its run 0 (2026-11-21) wrote 90 for 900 W with the scale undetermined at
    0 W and read 90 back through a WiNet-S2; every other check stands.
    """
    path = (
        RESULTS / "inverter" / "sh10t-b001v001p038-3p-biergitkraft-"
        "anon-384313-battery-sbh100-winet-lan-2.json"
    )
    document = json.loads(path.read_text(encoding="utf-8"))
    block = document["capability_test"]
    assert block["outcome"] == 4

    folded = ledger.fold(ledger.unfold(block, read_at=document["read_at"]))

    row = folded["summary"]["export_power_limit"]
    assert row["verdict"] == INCONCLUSIVE
    assert not row["established"]
    assert folded["outcome"] == 3
    assert {
        name: row["verdict"]
        for name, row in folded["summary"].items()
        # Split off since: its run never came to either export limit check.
        if name not in ("export_power_limit", EXPORT_DISCHARGE)
    } == {
        name: row["verdict"]
        for name, row in block["summary"].items()
        if name != "export_power_limit"
    }


def test_any_run_left_unrestored_marks_the_whole_fold() -> None:
    folded = ledger.fold([_run("t1", _block(outcome=5)), _run("t2", _block(outcome=0))])
    assert folded["outcome"] == 5
    assert folded["outcome_means"] == CODES[5]


@pytest.mark.parametrize(
    "others",
    [
        [_block(direct=False)],
        [_block(simulated=True)],
        [_block(direct=None), _block(direct=False)],
    ],
    ids=["dongle", "simulator", "unknown-then-dongle"],
)
def test_runs_that_speak_for_different_things_are_not_folded(
    others: list[dict[str, Any]],
) -> None:
    runs = [_run(f"t{index}", block) for index, block in enumerate(others)]
    with pytest.raises(ValueError, match="cannot be folded"):
        ledger.fold([_run("t", _block()), *runs])


@pytest.mark.parametrize("kept", [True, False], ids=["cable", "dongle"])
def test_a_run_whose_transport_is_unknown_folds_with_either(kept: bool) -> None:
    """One lost read of 6100 must not wipe days of kept runs.

    Its behavioural checks count like any run's; its readback is read as a
    dongle's, so an old value it read back settles nothing.
    """
    unknown = _block(
        direct=None,
        readback=[_probe("battery_max_charge_power", UNCHANGED)],
        effects=[_effect("forced charge", CONFIRMED)],
    )

    folded = ledger.fold(
        [
            _run("t1", _block(direct=kept)),
            _run("t2", unknown),
            _run("t3", _block(direct=kept)),
        ]
    )

    assert len(folded["runs"]) == 3
    assert folded["summary"]["forced charge"]["verdict"] == CONFIRMED
    row = folded["summary"]["battery_max_charge_power"]
    assert row["verdict"] == INCONCLUSIVE and not row["established"]
    assert ledger.can_fold([(None, False, False), (kept, False, False)])
    assert not ledger.can_fold(
        [(True, False, False), (None, False, False), (False, False, False)]
    )


def test_each_run_carries_only_the_readings_that_moved() -> None:
    folded = ledger.fold(
        [
            _run("t1", _block(), readings={"soc": 40, "max_soc": 100}),
            _run("t2", _block(), readings={"soc": 75, "max_soc": 100}),
        ],
        readings={"soc": 75, "max_soc": 100},
    )
    assert folded["runs"][0]["readings_changed"] == {"soc": 40}
    assert folded["runs"][1]["readings_changed"] == {}


def test_a_note_that_stops_every_behavioural_check_marks_them_all() -> None:
    folded = ledger.fold(
        [
            _run(
                "t1",
                _block(
                    outcome=3,
                    notes=["no behavioural checks: a simulator has no power flows"],
                ),
            )
        ]
    )
    missing = {item["name"] for item in folded["still_missing"]}
    assert missing == set(EFFECT_FIELDS) - ledger.MODES


def test_a_note_about_the_battery_leaves_the_other_checks_alone() -> None:
    """A PV cut this model lacks was waited for, and started runs for ever."""
    note = "no behavioural check of the battery: its forced charge power could not"
    folded = ledger.fold([_run("t1", _block(outcome=3, notes=[note]))])
    assert {item["name"] for item in folded["still_missing"]} == {
        "forced charge",
        "forced discharge",
    }


def test_an_inverter_without_a_battery_is_never_due_for_one() -> None:
    """A cluster slave answers 0 %, which reads as a battery with room."""
    note = f"no battery check: this inverter has none, {UNCURABLE}"
    folded = ledger.fold([_run("t1", _block(outcome=3, notes=[note]))])
    slave = ledger.Live(pv=0.0, battery=0.0, export=-400.0, soc=0.0)
    assert folded["still_missing"]
    assert ledger.awaited(folded) == []
    assert ledger.due(folded, slave) == []


@pytest.mark.parametrize("verdict", sorted(ledger.RANK))
def test_every_verdict_lands_in_the_bucket_its_rank_says(verdict: str) -> None:
    """A new verdict is counted by its rank, never left out of every count."""
    rank = ledger.RANK[verdict]
    expected = {
        ledger.FINDING: "failed",
        ledger.ANSWERED: "passed",
        ledger.ESTABLISHED: "not_supported",
    }.get(rank, "inconclusive" if verdict == INCONCLUSIVE else "not_run")
    assert ledger.bucket(verdict) == expected
    assert ledger.bucket(verdict) in ledger.BUCKETS


def test_the_counts_add_up_to_the_total() -> None:
    """Each check once, by its strongest verdict; a check never reached is not run."""
    folded = ledger.fold(
        [
            _run(
                "t1",
                _block(
                    readback=[
                        _probe("export_power_limit", MATCH),
                        _probe("battery_max_soc", SCALED),
                        _probe("battery_min_soc", REFUSED),
                        _probe("backup_reserve", OUT_OF_TIME),
                    ],
                    effects=[_effect("forced charge", INCONCLUSIVE)],
                    notes=[SUNNY_NOON_NOTE],
                ),
            ),
            _run("t2", _block(readback=[_probe("battery_min_soc", MATCH)])),
        ]
    )
    counts = ledger.counts(folded)
    assert counts == {
        "passed": 2,
        "failed": 1,
        "not_supported": 0,
        "inconclusive": 1,
        "not_run": 2,
    }
    assert sum(counts.values()) == ledger.progress(folded)[1]
    assert ledger.counts({}) == dict.fromkeys(ledger.BUCKETS, 0)


def test_the_status_line_fits_a_state() -> None:
    folded = ledger.fold(
        [
            _run(
                "t1",
                _block(
                    outcome=3,
                    notes=["no behavioural checks: a simulator has no power flows"],
                ),
            )
        ]
    )
    line = ledger.status_line(folded)
    total = len(set(EFFECT_FIELDS) - ledger.MODES)
    assert line.startswith(f"0/{total} established · 1 run · waiting for: ")
    assert len(ledger.status_line(folded, limit=40)) == 40


def test_every_skip_note_names_a_check_the_fold_knows() -> None:
    """The prefixes are read from sentences; hold them to the sentences."""
    source = "".join(path.read_text(encoding="utf-8") for path in EFFECTS)
    prefixes = set(re.findall(r'"(no [A-Za-z{}\- ]+? checks?)[: ]', source))
    assert prefixes, "found no skip notes in effects*.py"
    for prefix in prefixes:
        if prefix.startswith("no behavioural check") or prefix == "no battery check":
            assert ledger.note_checks(
                "no behavioural check of the battery" if "behav" in prefix else prefix
            )
            continue
        if "{direction}" in prefix:
            for direction in ("charge", "discharge"):
                name = prefix.replace("{direction}", direction)
                assert ledger.note_check(name) in EFFECT_FIELDS, name
            continue
        assert ledger.note_check(prefix) in EFFECT_FIELDS, prefix
    for _prefix, check in ledger.NOTE_PREFIXES:
        assert check in EFFECT_FIELDS


# -- when to come back -------------------------------------------------------

NOON = ledger.Live(pv=3000.0, battery=-1500.0, export=800.0, soc=70.0)
NIGHT = ledger.Live(pv=0.0, battery=400.0, export=-400.0, soc=60.0)


def _missing(*checks: str, why: str = "no {} check: not this moment") -> dict:
    return ledger.fold(
        [_run("t1", _block(outcome=3, notes=[why.format(c) for c in checks]))]
    )


def test_the_import_limit_is_due_after_dark_and_not_at_noon() -> None:
    folded = _missing("import limit")
    assert ledger.awaited(folded) == [
        ("site import limit", "dark (PV under 200 W), the battery under 85 %")
    ]
    assert ledger.due(folded, NOON) == []
    assert ledger.due(folded, NIGHT) == ["site import limit"]


def test_a_forced_startup_run_alone_leaves_every_check_awaited() -> None:
    """Auto repeat began at night with a cleared history: the mode ran first."""
    forced = _run(
        "t1", _block(effects=[_effect(ledger.FORCED_STARTUP_CHECK, CONFIRMED)])
    )
    refused = _run("t0", _block(outcome=1))
    for runs in ([forced], [refused, forced]):
        folded = ledger.fold(runs)
        assert folded["still_missing"] == []
        assert ledger.awaited(folded) == [("every check", "a first run")]
        assert ledger.due(folded, NOON) == ["every check"]

    day = _run("t2", _block(readback=[_probe("battery_max_soc", MATCH)]))
    assert ledger.awaited(ledger.fold([forced, day])) == []


def test_the_pv_cut_is_due_in_sun() -> None:
    folded = _missing("PV cut")
    assert ledger.due(folded, NOON) == ["PV generation cut"]
    assert ledger.due(folded, NIGHT) == []


def test_a_reading_not_polled_yet_starts_nothing() -> None:
    folded = _missing("import limit")
    assert ledger.due(folded, ledger.Live(None, None, None, None)) == []


def test_a_check_refused_by_the_options_is_not_waited_for() -> None:
    folded = _missing(
        "PV cut", why="no {} check: this run was not given leave to cut PV"
    )
    assert ledger.awaited(folded) == []
    assert ledger.due(folded, NOON) == []


def _vain(check: str, runs: int, skipped: int = 0) -> dict[str, Any]:
    """Fold `runs` runs where `check` could not tell, and `skipped` that skipped it."""
    blocks = [
        _run(f"t{i}", _block(outcome=3, effects=[_effect(check, INCONCLUSIVE)]))
        for i in range(runs)
    ] + [
        _run(f"s{i}", _block(outcome=3, notes=[f"no {check} check: not this moment"]))
        for i in range(skipped)
    ]
    return ledger.fold(blocks)


def test_a_check_tried_in_vain_three_times_is_no_longer_waited_for() -> None:
    """Omar's forced charge, refused through a WiNet-S on every run for two days."""
    twice = _vain("forced charge", MAX_ATTEMPTS - 1)
    assert "forced charge" in dict(ledger.awaited(twice))
    assert twice["summary"]["forced charge"]["attempts"] == MAX_ATTEMPTS - 1

    thrice = _vain("forced charge", MAX_ATTEMPTS)
    assert "forced charge" not in dict(ledger.awaited(thrice))
    assert ledger.due(thrice, NIGHT) == []
    # Still missing, and said so.
    item = next(i for i in thrice["still_missing"] if i["name"] == "forced charge")
    assert ledger.gave_up(item)


def test_a_check_given_up_is_left_out_of_a_run_started_for_another() -> None:
    """Mike Grant's forced-charging window, refused in 31 runs started for others."""
    assert "forced charge" not in ledger.futile(_vain("forced charge", 2))
    thrice = _vain("forced charge", MAX_ATTEMPTS)
    assert ledger.futile(thrice) == {"forced charge"}
    # Left out, not established: it stays missing, and the run says which.
    assert "forced charge" not in ledger.established(thrice)
    assert ledger.futile(None) == frozenset()


def test_a_check_waiting_cannot_change_is_futile_and_one_awaiting_leave_is_not() -> (
    None
):
    bound = bound_check("battery_forced_charge_discharge_power")
    took = {
        **_effect(bound, INCONCLUSIVE),
        "detail": "took 2092 W; a dongle's readback cannot say whether it was "
        f"stored, {UNCURABLE}",
    }
    folded = ledger.fold([_run("t0", _block(effects=[took], direct=False))])
    assert ledger.futile(folded) == {bound}
    assert bound not in dict(ledger.awaited(folded))

    leave = _missing(
        "PV cut", why="no {} check: this run was not given leave to cut PV"
    )
    assert ledger.futile(leave) == frozenset()


def test_a_run_that_skipped_the_check_is_not_a_try() -> None:
    folded = _vain("forced charge", 1, skipped=5)
    assert folded["summary"]["forced charge"]["attempts"] == 1
    assert "forced charge" in dict(ledger.awaited(folded))


def test_the_discharge_windows_wait_for_the_discharge_their_check_needs() -> None:
    """The check skips itself under 500 W, so 200 to 500 W starts no run for it."""
    folded = _missing("discharge window")
    assert "discharge windows away from now" in dict(ledger.awaited(folded))
    soft = ledger.Live(pv=0.0, battery=300.0, export=0.0, soc=60.0)
    hard = ledger.Live(pv=0.0, battery=600.0, export=0.0, soc=60.0)
    assert "discharge windows away from now" not in ledger.due(folded, soft)
    assert "discharge windows away from now" in ledger.due(folded, hard)


def test_with_nothing_kept_a_first_run_is_due() -> None:
    assert ledger.due(None, NIGHT) == ["every check"]


def test_every_behavioural_check_says_what_it_needs() -> None:
    # And the two readbacks that have no safe value under an empty battery.
    readbacks = {"battery_min_soc", "battery_reserved_soc_for_backup"}
    assert set(ledger.NEEDS) == (set(EFFECT_FIELDS) - ledger.MODES) | readbacks


def test_unfold_gives_back_what_fold_took() -> None:
    runs = [
        _run(
            "t1",
            _block(effects=[_effect("forced charge", CONFIRMED)]),
            readings={"soc": 40},
        ),
        _run("t2", _block(), readings={"soc": 75}),
    ]
    folded = ledger.fold(runs, readings={"soc": 75})

    again = ledger.unfold(folded, read_at=None, readings={"soc": 75})

    assert [run["read_at"] for run in again] == ["t1", "t2"]
    assert [run["readings"] for run in again] == [{"soc": 40}, {"soc": 75}]
    assert ledger.fold(again, readings={"soc": 75}) == folded


def test_unfold_dates_a_single_run_by_the_document() -> None:
    assert ledger.unfold(_block(), read_at="t0") == [
        {"read_at": "t0", "block": _block()}
    ]


def test_established_names_what_a_run_may_leave_out() -> None:
    """Established checks, and never one two runs disagree on."""
    first = _block(
        readback=[
            _probe("battery_max_soc", MATCH),
            _probe("battery_min_soc", SCALED),
            _probe("export_power_limit", OUT_OF_TIME),
        ],
        effects=[_effect("forced charge", CONFIRMED)],
    )
    second = _block(readback=[_probe("battery_min_soc", MATCH)])
    folded = ledger.fold(
        [_run("2026-11-08T10:00Z", first), _run("2026-11-08T22:00Z", second)]
    )

    assert ledger.established(folded) == {"battery_max_soc", "forced charge"}
    assert ledger.established(None) == frozenset()


def test_a_restart_measured_once_is_established() -> None:
    """Auto repeat must not stop the inverter again for an answer it has."""
    block = _block(readback=[_probe("battery_max_soc", MATCH)])
    block["restart"] = {"running_after": 41.0, "verdict": "measured"}
    folded = ledger.fold([_run("2026-11-08T10:00Z", block)])

    assert ledger.RESTART in ledger.established(folded)

    block["restart"] = {"running_after": None, "verdict": "never came back"}
    folded = ledger.fold([_run("2026-11-08T10:00Z", block)])
    assert ledger.RESTART not in ledger.established(folded)


def test_every_check_has_a_revision() -> None:
    """A check missing from the table would never be measured again."""
    assert set(CHECK_REVISIONS) == {READBACK, ledger.RESTART, *EFFECT_FIELDS}


def test_a_bound_clamped_under_the_old_rule_is_asked_again() -> None:
    """The fix to the clamp rule reaches ledgers that already recorded it.

    The upper-bound check used to call any readback word below the one
    written a clamp, without asking whether the stored value was inside the
    bound -- so a register that rounds to its own step was recorded as
    enforcing a maximum it does not enforce, and `CLAMPED` counts as
    established. Fixing the rule is not enough by itself: the wrong verdict
    sits in every ledger that took it, and would never be asked again.

    Raising the check's revision is what reaches those houses, with no
    clearing and nothing for anyone to do. This holds the two together, so
    the bump cannot be dropped while the rule stays changed.
    """
    check = bound_check("battery_forced_charge_discharge_power")
    old = _block(effects=[_effect(check, CLAMPED)])
    old["revisions"] = {check: 1}

    folded = ledger.fold([_run("2026-11-17T08:51Z", old)])

    assert check not in ledger.established(folded)
    assert folded["summary"][check]["outdated"]


@pytest.mark.parametrize(
    ("check", "before"),
    [(EXPORT_PV, 4), (EXPORT_DISCHARGE, 4), ("site import limit", 3)],
)
def test_a_cap_judged_with_the_wide_decade_window_is_measured_again(
    check: str, before: int
) -> None:
    """T-370 (Cap decade revisions): the caps share the narrowed decade window.

    A run kept from before it could hold `EFFECT_SCALED` for a cap at 7 % of
    itself, which the current logic calls a change to the wrong value; its
    revision no longer counts, whatever it recorded.
    """
    for verdict in (CONFIRMED, EFFECT_SCALED):
        kept = _block(effects=[_effect(check, verdict)])
        kept["revisions"][check] = before
        folded = ledger.fold([_run("2026-12-30T10:00Z", kept)])
        assert check not in ledger.established(folded)
        assert folded["summary"][check]["outdated"]


def test_a_check_whose_logic_changed_is_measured_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A run from an older revision establishes nothing for that check."""
    old = _block(
        readback=[_probe("battery_max_soc", MATCH)],
        effects=[
            _effect("forced charge", CONFIRMED),
            _effect("PV generation cut", EFFECT_SCALED),
        ],
    )
    old["restart"] = {"running_after": 41.0, "verdict": "measured"}
    runs = [_run("2026-11-08T10:00Z", old)]
    assert {"forced charge", "battery_max_soc", ledger.RESTART} <= (
        ledger.established(ledger.fold(runs))
    )

    for name in ("PV generation cut", "forced charge", ledger.RESTART):
        monkeypatch.setitem(CHECK_REVISIONS, name, CHECK_REVISIONS[name] + 1)
    folded = ledger.fold(runs)
    assert ledger.established(folded) == {"battery_max_soc"}
    assert folded["summary"]["forced charge"]["outdated"]
    assert any("older revision" in item["why"] for item in folded["still_missing"])

    # A run on the new logic answers it, and the old finding no longer
    # contradicts it: it was measured by logic that has since changed.
    new = _block(effects=[_effect("PV generation cut", CONFIRMED)])
    new["revisions"] = dict(CHECK_REVISIONS)
    folded = ledger.fold([*runs, _run("2026-11-09T10:00Z", new)])
    assert "PV generation cut" in ledger.established(folded)
    assert folded["summary"]["PV generation cut"]["verdict"] == CONFIRMED
    assert not folded["contradictions"]
    assert "forced charge" not in ledger.established(folded)


def test_a_stopped_check_still_waits() -> None:
    """Stopped is not answered: it counts as not run, and a later run is due."""
    folded = ledger.fold(
        [
            _run(
                "2026-11-08T10:00Z",
                _block(readback=[_probe("battery_max_soc", STOPPED)]),
            )
        ]
    )

    assert ledger.bucket(STOPPED) == "not_run"
    assert "battery_max_soc" not in ledger.established(folded)


def test_the_fold_lists_only_restores_that_did_something() -> None:
    """Already original is a count; anything else a restore did or found is a row.

    Every run in `runs` keeps every row, so `unfold` gives them back whole.
    """
    block = _block()
    block["restored"] = [
        {"field": "a", "restored": True, "attempts": 0, "detail": "already holding"},
        {"field": "b", "restored": True, "attempts": 1, "detail": None},
        {"field": "c", "restored": False, "attempts": 3, "detail": "refused"},
        {"field": "d", "restored": True, "attempts": 0, "changed_elsewhere": True},
    ]
    folded = ledger.fold([_run("2026-11-08T10:00Z", block)])

    assert [row["field"] for row in folded["restored"]] == ["b", "c", "d"]
    assert folded["restored_already_original"] == 1
    assert len(folded["runs"][0]["restored"]) == 4
    assert (
        ledger.unfold(folded, read_at=None)[0]["block"]["restored"] == block["restored"]
    )


@pytest.mark.parametrize("direct", [True, False, None])
def test_a_kept_dongle_readback_of_the_old_value_settles_nothing(
    direct: bool | None,
) -> None:
    """A run kept before the probe knew better is read as the probe now records it.

    Through a WiNet-S the old value is the dongle's cache, so the check stays
    missing, counted inconclusive rather than not supported, and auto repeat
    does not wait for it: no moment of the day makes the dongle's answer
    fresh. Over a cable the old value is the register refusing, and settles it.
    A run that could not settle its transport is read as a dongle's.
    """
    block = _block(
        readback=[_probe("battery_max_charge_power", UNCHANGED)], direct=direct
    )

    folded = ledger.fold([_run("2026-11-10T09:54:00+01:00", block)])

    row = folded["summary"]["battery_max_charge_power"]
    missing = {item["name"]: item for item in folded["still_missing"]}
    if direct:
        assert row["verdict"] == UNCHANGED and row["established"]
        assert ledger.counts(folded)["not_supported"] == 1
        assert "battery_max_charge_power" not in missing
    else:
        assert row["verdict"] == INCONCLUSIVE and not row["established"]
        assert ledger.counts(folded)["not_supported"] == 0
        assert ledger.counts(folded)["inconclusive"] == 1
        assert missing["battery_max_charge_power"]["why"] == STALE_READBACK
        assert "battery_max_charge_power" not in dict(ledger.awaited(folded))
        # The run itself is kept as it was recorded.
        assert folded["runs"][0]["readback"][0]["verdict"] == UNCHANGED


@pytest.mark.parametrize("direct", [True, False, None])
@pytest.mark.parametrize(("ratio", "shown"), [(1.0, MATCH), (10.0, SCALED)])
def test_a_kept_dongle_clamp_leaves_what_its_first_point_showed(
    direct: bool | None, ratio: float, shown: str
) -> None:
    """Two points with one answer are a clamp over a cable, a cache otherwise."""
    probe = _probe("battery_max_charge_power", CLAMPED) | {"slope": 0.0, "ratio": ratio}

    folded = ledger.fold(
        [_run("2026-11-10T09:54:00+01:00", _block(readback=[probe], direct=direct))]
    )

    verdict = folded["summary"]["battery_max_charge_power"]["verdict"]
    assert verdict == (CLAMPED if direct else shown)


def test_with_no_run_the_status_says_so_and_shows_the_readings() -> None:
    """A fresh entry: no test waiting to run, the readings' checks collecting."""
    folded = {
        "summary": {
            "power balance": {"kind": ledger.PLAUSIBILITY, "established": True},
            "running states": {"kind": ledger.PLAUSIBILITY, "established": False},
        },
        "runs": [],
    }
    line = ledger.status_line(folded)
    assert line == "no capability test run yet · readings: 1/2 settled"
    assert ledger.status_line({"summary": {}, "runs": []}) == ledger.NO_RUN_YET


def test_a_run_for_a_discharge_waits_until_the_battery_is_above_its_floor() -> None:
    """At a 60 % reserve auto repeat would start a run that refuses at once."""
    discharge = ledger.NEEDS["forced discharge"][1]
    at_reserve = NIGHT._replace(floor=60.0)

    assert discharge(NIGHT)
    assert not discharge(at_reserve)
    assert not ledger.NEEDS[EXPORT_DISCHARGE][1](at_reserve)
    assert discharge(at_reserve._replace(soc=70.0))


@pytest.mark.parametrize(
    ("pv", "rated", "cap", "due"),
    [
        (9500.0, 10000.0, None, False),
        (3000.0, 10000.0, None, True),
        (9500.0, None, None, True),
        (None, 10000.0, None, True),
        (9500.0, 0.0, None, True),
        # Under a 500 W cap the check commands 500 W, which has room.
        (9500.0, 10000.0, 500.0, True),
        (9500.0, 10000.0, 0.0, False),
    ],
)
def test_a_run_for_a_discharge_waits_for_room_under_the_rating(
    pv: float | None, rated: float | None, cap: float | None, due: bool
) -> None:
    """bigz2012's SH10RS: 9814 W of PV on 10 kW left 1250 W no room.

    The check skips there (`effects._no_room_for`), and a skip is no try: a
    need that asked only for charge started a run every 30 to 60 minutes of
    a sunny afternoon. Unread, the rating or PV changes nothing.
    """
    live = NIGHT._replace(pv=pv, rated=rated, discharge_cap=cap)

    assert ledger.NEEDS["forced discharge"][1](live) is due


def test_the_need_and_the_check_share_the_room_rule() -> None:
    """At the boundary both say the same: 8750 W of PV leaves 1250 W room."""
    discharge = ledger.NEEDS["forced discharge"][1]
    edge = NIGHT._replace(rated=10000.0)

    assert discharge(edge._replace(pv=8750.0))
    assert not discharge(edge._replace(pv=8751.0))
    assert room_for_discharge(8750.0, 10000.0, 1250.0)
    assert not room_for_discharge(8751.0, 10000.0, 1250.0)


def _by_discharge(verdict: str) -> dict[str, Any]:
    """Return an export limit row as runs wrote it before the check was split."""
    detail = "nothing moved; export was made by discharging 3320 W"
    return {"check": EXPORT_PV, "verdict": verdict, "detail": detail}


def test_an_older_result_made_by_discharging_settles_only_that_check() -> None:
    """Measured at ulfben's cluster: nothing happened, and no PV was exported."""
    block = _block(effects=[_by_discharge(NO_EFFECT)])
    # A run from before the split names one revision for both.
    del block["revisions"][EXPORT_DISCHARGE]
    note = "could not make the house export: the battery is at 12%"
    folded = ledger.fold([_run("t1", block), _run("t2", _block(notes=[note]))])

    assert folded["summary"][EXPORT_DISCHARGE]["established"]
    assert EXPORT_PV not in folded["summary"]
    assert [row["check"] for row in folded["effects"]] == [EXPORT_DISCHARGE]
    # The run itself is kept as it was written.
    assert folded["runs"][0]["effects"][0]["check"] == EXPORT_PV


def test_the_export_limit_on_pv_waits_for_pv_export() -> None:
    note = f"{NO_PV_CHECK}: PV was exporting 0 W"
    folded = ledger.fold(
        [_run("t1", _block(effects=[_by_discharge(CONFIRMED)], notes=[note]))]
    )
    assert [name for name, _need in ledger.awaited(folded)] == [EXPORT_PV]

    sunny = NOON._replace(export=2500.0)
    assert ledger.due(folded, sunny) == [EXPORT_PV]
    assert ledger.due(folded, NIGHT) == []
    # The battery feeding the grid is not PV export.
    assert ledger.due(folded, sunny._replace(battery=2400.0)) == []


def test_each_export_limit_note_is_about_its_own_check() -> None:
    assert ledger.note_checks(f"{NO_PV_CHECK}: x") == (EXPORT_PV,)
    assert ledger.note_checks(f"{NO_DISCHARGE_CHECK}: x") == (EXPORT_DISCHARGE,)
    both = "no export limit check: feed-in limitation is switched off"
    assert ledger.note_checks(both) == (EXPORT_PV, EXPORT_DISCHARGE)
