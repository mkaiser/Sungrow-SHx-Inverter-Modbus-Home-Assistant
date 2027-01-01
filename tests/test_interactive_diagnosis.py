"""The interactive diagnosis: its steps, reads and verdicts, with synthetic values."""

from __future__ import annotations

import pytest

from sungrow_modbus import interactive_diagnosis
from sungrow_modbus.ihomemanager.interactive_diagnosis import FEED_IN_LIMIT
from sungrow_modbus.ihomemanager.registers import IHomeManagerSettings
from sungrow_modbus.interactive_diagnosis import Ask, Run, Sample, Step, Watch, label
from sungrow_modbus.micro_inverter import registers as micro_registers
from sungrow_modbus.micro_inverter.interactive_diagnosis import POWER_LIMIT
from sungrow_modbus.micro_inverter.registers import MicroInverterPowerLimitSetting
from sungrow_modbus.string_inverter import registers as sg_registers
from sungrow_modbus.string_inverter.interactive_diagnosis import EXPORT_LIMIT
from sungrow_modbus.string_inverter.registers import SgExportLimit


def _ihm(raw: int, limit_kw: float, ratio: float) -> dict[str, float | int]:
    return {
        "feed_in_limitation_raw": raw,
        "feed_in_limit": limit_kw,
        "feed_in_limitation_ratio": ratio,
    }


def test_catalogue_by_kind() -> None:
    assert interactive_diagnosis.catalogue("ihomemanager") == (FEED_IN_LIMIT,)
    assert interactive_diagnosis.catalogue("string_inverter") == (EXPORT_LIMIT,)
    assert interactive_diagnosis.catalogue("micro_inverter") == (POWER_LIMIT,)
    assert interactive_diagnosis.catalogue("hybrid") == ()
    assert interactive_diagnosis.find(POWER_LIMIT.id) is POWER_LIMIT
    assert interactive_diagnosis.find(FEED_IN_LIMIT.id) is FEED_IN_LIMIT
    assert interactive_diagnosis.find("nothing") is None


@pytest.mark.parametrize("step", [FEED_IN_LIMIT, EXPORT_LIMIT, POWER_LIMIT])
def test_every_step_is_whole(step: Step) -> None:
    ids = [one.id for one in (*interactive_diagnosis.catalogue(step.kind),)]
    assert len(ids) == len(set(ids))
    texts = (
        step.title,
        step.instruction,
        *(ask.label for ask in step.asks),
        *(watch.label for watch in step.watches),
        *step.verdicts.values(),
    )
    for text in texts:
        assert set(text) == {"en", "de"}
        assert all(text.values())
    view = step.view()
    assert [watch["field"] for watch in view["watches"]] == [
        watch.field for watch in step.watches
    ]
    # Every key the judge returns has a name.
    values = {watch.field: 1 for watch in step.watches}
    typed = {ask.key: 1.0 for ask in step.asks}
    assert set(step.judge(values, values, typed)) == set(step.verdicts)


def test_a_watch_names_a_field_of_the_map() -> None:
    with pytest.raises(ValueError, match="no field"):
        Watch(IHomeManagerSettings, "no_such_field", label("a", "a"))


def test_a_step_reads_once_per_register_space() -> None:
    ((space, address, count),) = FEED_IN_LIMIT.spans
    settings = IHomeManagerSettings.declared_fields
    assert space == "holding"
    assert address == settings["feed_in_limitation_raw"].address
    assert count == 4
    assert [watch["register"] for watch in FEED_IN_LIMIT.view()["watches"]] == [
        8028,
        8029,
        8031,
    ]
    with pytest.raises(ValueError, match="holding watches span more than 32"):
        Step(
            id="wide",
            kind="ihomemanager",
            title=label("a", "a"),
            instruction=label("a", "a"),
            watches=(
                Watch(IHomeManagerSettings, "feed_in_limitation_raw", label("a", "a")),
                Watch(SgExportLimit, "export_limit_raw", label("a", "a")),
            ),
            judge=lambda *_: {},
            verdicts={},
        )


def test_the_sg_export_limit_is_not_polled() -> None:
    # Its unit is the open question; it reads only through the step.
    assert SgExportLimit not in sg_registers.COMPONENTS.values()
    ((_space, _address, count),) = EXPORT_LIMIT.spans
    assert count == 6


def test_decode_one_read() -> None:
    # 8028 0x55, 8029 73 (U32 low word first), 8031 600.
    values = FEED_IN_LIMIT.decode([[0x55, 73, 0, 600]])
    assert values == _ihm(0x55, 7.3, 60.0)


def test_a_refused_read_leaves_its_fields_out() -> None:
    # Input 5506 0, 5509 800; holding 31204 and 31206 refused, not None.
    values = POWER_LIMIT.decode([[0, 0, 0, 800], None])
    assert values == {"power_limit_status_raw": 0, "power_limit_raw": 800}


def test_typed_values_are_checked() -> None:
    assert FEED_IN_LIMIT.typed({"pv_kwp": "12.22"}) == {"pv_kwp": 12.22}
    with pytest.raises(ValueError, match="missing"):
        FEED_IN_LIMIT.typed({})
    with pytest.raises(ValueError, match="outside"):
        FEED_IN_LIMIT.typed({"pv_kwp": 0})
    assert Ask("x", label("x", "x"), "kW", 0, 1).check(1) == 1


def test_a_run_records_changes_gaps_and_the_verdict() -> None:
    run = Run(FEED_IN_LIMIT, "2026-01-01T10:00:00+00:00", {"pv_kwp": 10.0}, "P000")
    run.samples += [
        Sample(0, _ihm(0x55, 6.0, 60.0)),
        Sample(10, error="gap"),
        Sample(20, _ihm(0x55, 6.0, 60.0)),
        Sample(30, error="refused"),
        Sample(41.4, _ihm(0x55, 7.0, 70.0)),
    ]
    result = run.result("2026-01-01T10:01:00+00:00", "done")
    assert result["typed"] == {"pv_kwp": 10.0}
    assert (result["reads"], result["gaps"], result["refused"]) == (3, 1, 1)
    assert result["before"] == _ihm(0x55, 6.0, 60.0)
    assert result["after"] == _ihm(0x55, 7.0, 70.0)
    assert result["changes"] == [
        {"t_s": 41, "field": "feed_in_limit", "from": 6.0, "to": 7.0},
        {"t_s": 41, "field": "feed_in_limitation_ratio", "from": 60.0, "to": 70.0},
    ]
    assert result["verdict"] == {
        "ratio_changed": True,
        "limit_changed": True,
        "switch_changed": False,
        "expected_limit_kw": 7.0,
        "limit_matches_before": True,
        "limit_matches_after": True,
        "limit_follows_ratio": True,
    }
    with pytest.raises(ValueError, match="not a way"):
        run.result("x", "whenever")


def test_a_run_with_no_reading_has_no_verdict() -> None:
    run = Run(FEED_IN_LIMIT, "t", {"pv_kwp": 10.0})
    run.samples.append(Sample(0, error="gap"))
    result = run.result("t", "lost")
    assert result["before"] is None and result["verdict"] == {}
    assert interactive_diagnosis.section([result]) == {"schema": 2, "steps": [result]}


def test_a_partly_refused_tick_keeps_what_answered() -> None:
    run = Run(POWER_LIMIT, "t", {"limit_w": 600.0})
    setting = {"power_limitation_raw": 0x55, "power_limit_setting_raw": 8000}
    run.samples += [
        Sample(0, {"power_limit_status_raw": 0, "power_limit_raw": 800, **setting}),
        Sample(
            10,
            {"power_limit_status_raw": 2, "power_limit_raw": 600},
            refused=("power_limitation_raw", "power_limit_setting_raw"),
        ),
        Sample(20, {"power_limit_status_raw": 2, "power_limit_raw": 600, **setting}),
    ]
    result = run.result("t", "done")
    assert (result["reads"], result["refused"]) == (3, 1)
    assert result["refused_fields"] == [
        "power_limit_setting_raw",
        "power_limitation_raw",
    ]
    # A field missing from one tick is no change to None and back.
    assert [change["field"] for change in result["changes"]] == [
        "power_limit_status_raw",
        "power_limit_raw",
    ]


@pytest.mark.parametrize(
    ("before", "after", "follows"),
    [
        # The limit moved with the ratio: derived.
        (_ihm(0x55, 6.1, 50.0), _ihm(0x55, 7.3, 60.0), True),
        # The ratio moved, the limit stayed: a value of its own.
        (_ihm(0x55, 6.1, 50.0), _ihm(0x55, 6.1, 60.0), False),
        # Nothing moved: one matching reading is no evidence.
        (_ihm(0x55, 7.3, 60.0), _ihm(0x55, 7.3, 60.0), None),
        # An absent limit decides nothing.
        (_ihm(0x55, None, 50.0), _ihm(0x55, 7.3, 60.0), None),
    ],
)
def test_feed_in_limit_verdict(before: dict, after: dict, follows: bool | None) -> None:
    verdict = FEED_IN_LIMIT.judge(before, after, {"pv_kwp": 12.22})
    assert verdict["limit_follows_ratio"] is follows


def test_feed_in_limit_verdict_sees_the_switch() -> None:
    verdict = FEED_IN_LIMIT.judge(
        _ihm(0x55, 7.3, 60.0), _ihm(0xAA, 7.3, 60.0), {"pv_kwp": 12.22}
    )
    assert verdict["switch_changed"] is True
    assert verdict["expected_limit_kw"] == 7.33


@pytest.mark.parametrize(
    ("raw", "limit_kw", "unit"),
    [(500, 5.0, "0.01 kW"), (5000, 5.0, "W"), (50, 5.0, "0.1 kW"), (866, 7.0, None)],
)
def test_export_limit_verdict(raw: int, limit_kw: float, unit: str | None) -> None:
    before = {
        "export_limitation_raw": 0x55,
        "export_limit_raw": 0,
        "export_limit_ratio": 0.0,
    }
    after = {
        "export_limitation_raw": 0xAA,
        "export_limit_raw": raw,
        "export_limit_ratio": 50.0,
    }
    verdict = EXPORT_LIMIT.judge(before, after, {"limit_kw": limit_kw})
    assert verdict["limit_unit"] == unit
    assert (
        verdict["limit_changed"]
        and verdict["ratio_changed"]
        and verdict["switch_changed"]
    )


def test_export_limit_verdict_without_a_value() -> None:
    absent = {
        "export_limitation_raw": None,
        "export_limit_raw": None,
        "export_limit_ratio": None,
    }
    verdict = EXPORT_LIMIT.judge(absent, absent, {"limit_kw": 0.0})
    assert verdict["counts_per_kw"] is None and verdict["limit_unit"] is None
    assert verdict["limit_changed"] is None


def test_the_micro_power_limit_step_reads_the_settings_too() -> None:
    # The readback is polled; the settings at 31204 and 31206 are the step's alone.
    assert MicroInverterPowerLimitSetting not in micro_registers.COMPONENTS.values()
    assert POWER_LIMIT.spans == (("input", 5505, 4), ("holding", 31203, 3))


@pytest.mark.parametrize(
    ("raw", "limit_w", "unit"),
    [(800, 800.0, "W"), (8000, 800.0, "0.1 W"), (80, 800.0, "10 W"), (5, 800.0, None)],
)
def test_micro_power_limit_verdict(raw: int, limit_w: float, unit: str | None) -> None:
    before = {
        "power_limit_status_raw": 0,
        "power_limit_raw": 1600,
        "power_limitation_raw": 0x55,
        "power_limit_setting_raw": 16000,
    }
    after = {
        "power_limit_status_raw": 2,
        "power_limit_raw": raw,
        "power_limitation_raw": 0xAA,
        "power_limit_setting_raw": raw,
    }
    verdict = POWER_LIMIT.judge(before, after, {"limit_w": limit_w})
    assert verdict["limit_unit"] == unit
    assert verdict["setting_unit"] == unit
    assert verdict["limit_changed"] and verdict["status_changed"]
    assert verdict["setting_changed"] and verdict["switch_changed"]


def test_micro_power_limit_verdict_without_a_value() -> None:
    absent = {"power_limit_status_raw": None, "power_limit_raw": None}
    verdict = POWER_LIMIT.judge(absent, absent, {"limit_w": 0.0})
    assert verdict["counts_per_w"] is None and verdict["limit_unit"] is None
    assert verdict["limit_changed"] is None
    # The holding read refused throughout: its verdicts are unknown, not False.
    assert verdict["setting_changed"] is None and verdict["switch_changed"] is None
    assert verdict["setting_unit"] is None
