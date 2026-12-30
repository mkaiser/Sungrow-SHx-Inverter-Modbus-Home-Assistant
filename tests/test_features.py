"""The feature report: each feature set, and how far a diagnosis tested it.

It summarises evidence the document already holds, so what these tests pin is
that it never claims more than that evidence: a dongle's readback confirms
nothing, a simulator settles nothing, a finding outranks a match, and a read
alone is only *readable*.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sungrow_modbus import features
from sungrow_modbus.capability_test import verdicts
from sungrow_modbus.capability_test.coverage import EFFECT_FIELDS, WATCHED, WRITTEN
from sungrow_modbus.diagnosis_document import SCHEMA, attach_capability_test

REPO = Path(__file__).resolve().parent.parent
DOCUMENTS = sorted((REPO / "device-diagnosis" / "results" / "inverter").glob("*.json"))


def _state(document: dict[str, Any], key: str) -> str:
    rows = {row["feature"]: row for row in features.feature_report(document)}
    return str(rows[key]["state"])


def _document(**block: Any) -> dict[str, Any]:
    conditions = {"direct_connection": True, **block.pop("conditions", {})}
    return {
        "schema": SCHEMA,
        "readings": {"values": block.pop("values", {})},
        "capability_test": {"conditions": conditions, **block},
    }


def test_every_check_and_every_written_field_belongs_to_a_feature_set() -> None:
    """A check the procedure runs that no set claims would vanish from the report."""
    checks = {check for feature in features.FEATURE_SETS for check in feature.checks}
    fields = {field for feature in features.FEATURE_SETS for field in feature.fields}
    assert set(EFFECT_FIELDS) <= checks
    assert fields >= WRITTEN
    assert fields >= WATCHED


def test_a_cable_readback_confirms_and_a_dongle_readback_does_not() -> None:
    row = {"field": "battery_min_soc", "verdict": verdicts.MATCH}
    cable = _document(readback=[row])
    dongle = _document(readback=[row], conditions={"direct_connection": False})

    assert _state(cable, "battery_soc_limits") == features.CONFIRMED
    assert _state(dongle, "battery_soc_limits") == features.INCONCLUSIVE


def test_a_finding_outranks_a_match() -> None:
    document = _document(
        readback=[
            {"field": "battery_min_soc", "verdict": verdicts.MATCH},
            {"field": "battery_max_soc", "verdict": verdicts.SCALED},
        ]
    )
    assert _state(document, "battery_soc_limits") == features.WRONG_SCALE


def test_a_refusal_holds_through_a_dongle() -> None:
    """An exception the dongle does not make up is the device answering."""
    row = {
        "field": "export_power_limit",
        "verdict": verdicts.REFUSED,
        "detail": "IllegalDataValueError: write_register(13073, 60): "
        "Modbus Exception 0x03",
    }
    document = _document(readback=[row], conditions={"direct_connection": False})
    assert _state(document, "export_limit") == features.REFUSED


@pytest.mark.parametrize("direct", [True, False])
def test_0x04_refuses_over_a_cable_and_settles_nothing_through_a_dongle(
    direct: bool,
) -> None:
    """Mike Grant's WiNet-S2 refused with 0x04 writes it took in other runs (#786)."""
    row = {
        "field": "export_power_limit",
        "verdict": verdicts.REFUSED,
        "detail": "ServerDeviceFailureError: write_register(13073, 60): "
        "Modbus Exception 0x04 for function code 0x06",
    }
    document = _document(readback=[row], conditions={"direct_connection": direct})
    expected = features.REFUSED if direct else features.INCONCLUSIVE
    assert _state(document, "export_limit") == expected


@pytest.mark.parametrize(
    ("check", "direct", "expected"),
    [
        ("forced-charging window 2 encoding", True, features.REFUSED),
        ("forced-charging window 2 encoding", False, features.INCONCLUSIVE),
        # One EMS option refused is not the forced charge refused.
        ("EMS mode options", True, features.INCONCLUSIVE),
    ],
)
def test_a_refused_check_is_reported(check: str, direct: bool, expected: str) -> None:
    """An SH6.0RS refused its second window over RS485, and no row said so."""
    document = _document(
        effects=[{"check": check, "verdict": verdicts.REFUSED}],
        conditions={"direct_connection": direct},
    )
    feature = next(f for f in features.FEATURE_SETS if check in f.checks)
    assert _state(document, feature.key) == expected


def test_a_watched_effect_confirms_through_a_dongle() -> None:
    document = _document(
        effects=[{"check": "PV generation cut", "verdict": verdicts.CONFIRMED}],
        conditions={"direct_connection": False},
    )
    assert _state(document, "pv_cut") == features.CONFIRMED


def test_a_simulated_run_settles_nothing() -> None:
    document = _document(
        readback=[{"field": "battery_min_soc", "verdict": verdicts.MATCH}],
        conditions={"simulated": True},
        values={"battery_min_soc": 10.0},
    )
    assert _state(document, "battery_soc_limits") == features.READABLE


def test_a_check_not_allowed_is_switched_off_not_readable() -> None:
    """bar12: the clock read, its step was off, and the report said *readable*."""
    clock = next(f for f in features.FEATURE_SETS if f.key == "clock")
    values = dict.fromkeys(clock.fields, 1)
    allowed = _document(conditions={"not_allowed": []}, values=values)
    off = _document(conditions={"not_allowed": ["clock", "restart"]}, values=values)
    assert _state(allowed, "clock") == features.READABLE
    assert _state(off, "clock") == features.SWITCHED_OFF
    # A simulator settles nothing, but what the run was allowed is still said.
    simulated = _document(
        conditions={"not_allowed": ["clock"], "simulated": True}, values=values
    )
    assert _state(simulated, "clock") == features.SWITCHED_OFF


def test_every_set_a_permission_gates_exists() -> None:
    from sungrow_modbus.capability_test.engine import PERMISSIONS, not_allowed
    from sungrow_modbus.capability_test.records import Options

    assert not_allowed(Options()) == list(PERMISSIONS)
    assert "clock" not in not_allowed(Options(clock=True))
    keys = {feature.key for feature in features.FEATURE_SETS}
    assert set(features.ALLOWED_BY) <= keys
    assert set(features.ALLOWED_BY.values()) <= set(PERMISSIONS)


def test_a_capability_the_integration_withholds_is_not_available() -> None:
    document = _document(conditions={"capabilities": ["battery"]})
    assert _state(document, "pv_cut") == features.NOT_AVAILABLE
    assert _state(document, "backup_mode") == features.NOT_READ


def test_a_value_that_did_not_read_is_not_readable() -> None:
    """None is no answer, and no answer is not a capability."""
    document = {"schema": SCHEMA, "readings": {"values": {"backup_mode_raw": None}}}
    assert _state(document, "backup_mode") == features.NOT_READ
    document["readings"]["values"]["backup_mode_raw"] = 0xAA
    assert _state(document, "backup_mode") == features.READABLE


def test_a_register_of_all_ones_is_not_readable() -> None:
    """0xFFFF is the inverter's word for not there: an SH25T's 33149 and 33150."""
    document: dict[str, Any] = {
        "schema": SCHEMA,
        "readings": {"values": {"battery_charging_start_power": None}},
        "register_dump": {"holding": {"33148": 0xFFFF, "33149": 0xFFFF}},
    }
    assert _state(document, "battery_start_power") == features.NOT_READ
    document["register_dump"]["holding"]["33148"] = 0
    assert _state(document, "battery_start_power") == features.READABLE


def test_attaching_a_block_recomputes_the_report() -> None:
    document: dict[str, Any] = {"schema": SCHEMA, "readings": {"values": {}}}
    block = {
        "conditions": {"direct_connection": True},
        "restart": {"verdict": verdicts.CONFIRMED},
    }
    attach_capability_test(document, block, serial="A123456789")

    rows = {row["feature"]: row for row in document["features"]}
    assert rows["start_stop"]["state"] == features.CONFIRMED


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: p.stem)
def test_every_committed_document_gets_a_report(path: Path) -> None:
    """Schema 24 and before keep their block under `control_test`."""
    document = json.loads(path.read_text(encoding="utf-8"))
    rows = features.feature_report(document)

    assert [row["feature"] for row in rows] == [f.key for f in features.FEATURE_SETS]
    assert all(row["state"] in features.STATES for row in rows)
    restart = (document.get("control_test") or {}).get("restart") or {}
    if restart.get("verdict") == verdicts.CONFIRMED:
        assert {r["feature"]: r for r in rows}["start_stop"]["state"] == (
            features.CONFIRMED
        )
