"""What a device's own kept runs unlock: watched effects only, the newest decides."""

from __future__ import annotations

from typing import Any

import pytest

from sungrow_modbus.capability_test import ledger, unlock
from sungrow_modbus.capability_test.coverage import CHECK_REVISIONS
from sungrow_modbus.capability_test.verdicts import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    SCALED,
)
from sungrow_modbus.hybrid_inverter.capabilities import (
    CONFIRMED_ON_FIRMWARE,
    Capability,
    grant,
    resolve,
)

SITE = "site import limit"
CAP = Capability.SITE_IMPORT_LIMIT_CONTROL


def _run(
    verdict: str | None,
    *,
    check: str = SITE,
    outcome: int = 3,
    when: str = "2026-12-23T10:00:00+00:00",
    **conditions: Any,
) -> dict[str, Any]:
    effects = [] if verdict is None else [{"check": check, "verdict": verdict}]
    return {
        "read_at": when,
        "block": {
            "conditions": {"direct_connection": True, **conditions},
            "effects": effects,
            "outcome": outcome,
            "revisions": dict(CHECK_REVISIONS),
        },
    }


def _folded(*runs: dict[str, Any]) -> dict[str, Any]:
    return ledger.fold(list(runs))


def test_every_check_named_is_one_the_test_runs() -> None:
    assert set(unlock.CONFIRMS) <= set(CHECK_REVISIONS)


def test_every_control_unlocked_here_is_one_a_firmware_entry_could_grant() -> None:
    assert set(CONFIRMED_ON_FIRMWARE) >= unlock.UNLOCKABLE


def test_a_watched_effect_unlocks_its_control_with_its_time() -> None:
    folded = _folded(_run(CONFIRMED))
    assert unlock.watched(folded) == {CAP: "2026-12-23T10:00:00+00:00"}


@pytest.mark.parametrize("verdict", [NO_EFFECT, SCALED])
def test_a_newer_run_that_saw_it_fail_takes_it_away(verdict: str) -> None:
    folded = _folded(_run(CONFIRMED), _run(verdict, when="2026-12-23T11:00:00+00:00"))
    assert unlock.confirmed_here(folded) == frozenset()


def test_a_newer_run_that_could_not_tell_leaves_it() -> None:
    folded = _folded(
        _run(CONFIRMED), _run(INCONCLUSIVE, when="2026-12-23T11:00:00+00:00")
    )
    assert unlock.confirmed_here(folded) == {CAP}


def test_a_run_that_left_the_house_changed_unlocks_nothing() -> None:
    assert unlock.confirmed_here(_folded(_run(CONFIRMED, outcome=5))) == frozenset()


@pytest.mark.parametrize("condition", ["simulated", "dry_run"])
def test_a_simulated_or_dry_run_is_no_evidence(condition: str) -> None:
    folded = _folded(_run(CONFIRMED, **{condition: True}))
    assert unlock.confirmed_here(folded) == frozenset()


def test_an_outdated_revision_unlocks_nothing() -> None:
    run = _run(CONFIRMED)
    run["block"]["revisions"][SITE] = CHECK_REVISIONS[SITE] - 1
    assert unlock.confirmed_here(_folded(run)) == frozenset()


def test_an_import_limit_confirmed_in_the_wide_decade_window_unlocks_nothing() -> None:
    """T-370 (Cap decade revisions): revision 3 judged with the 0.35 window."""
    run = _run(CONFIRMED)
    run["block"]["revisions"][SITE] = 3
    assert unlock.confirmed_here(_folded(run)) == frozenset()


def test_nothing_kept_unlocks_nothing() -> None:
    assert unlock.watched(None) == {}
    assert unlock.findings(None) == 0


def test_the_newest_runs_findings_are_counted() -> None:
    folded = _folded(_run(CONFIRMED), _run(SCALED, check="EMS heartbeat"))
    assert unlock.findings(folded) == 1


def test_resolve_grants_what_was_watched_here_under_the_same_conditions() -> None:
    probed = frozenset({Capability.SITE_IMPORT_LIMIT})
    unmeasured = "SAPPHIRE-H_B001.V000.P999"
    assert CAP in resolve(None, probed, unmeasured, frozenset({CAP}))
    # The read it acts on must answer here, and a cluster member is refused.
    assert CAP not in resolve(None, frozenset(), unmeasured, frozenset({CAP}))
    member = probed | {Capability.CLUSTER_MEMBER}
    assert CAP not in grant(member, {CAP})
