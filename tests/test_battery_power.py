"""Naming a Sungrow battery from the capacity register 5639 reports."""

import pytest

from sungrow_modbus.battery.power import (
    MODELS,
    ceiling,
    family_of,
    is_sungrow_capacity,
    model_for_capacity,
    power_from_bms,
    stacks_for_capacity,
)


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.name)
def test_a_rated_capacity_names_its_own_model(model):
    assert model_for_capacity(model.capacity_kwh) == model


def test_two_packs_summed_name_no_model():
    """44.8 kWh is two SBR224 (22.4 kWh each) on one SH10RS, through a WiNet-S.

    The register sums the packs while the voltage is one stack's, so no single
    model fits it; the caller falls back to what the BMS reports rather than
    handing the pair one pack's datasheet power.
    """
    assert model_for_capacity(44.8) is None


@pytest.mark.parametrize(
    ("capacity", "family", "rated"),
    [
        (38.4, "SBR", 38.4),  # Adam Grieger's two SBR192 (#839)
        (38.6, "SBR", 38.4),  # Maximo101's, reading over
        (44.8, "SBR", 44.8),  # brendan's and bigz2012's SBR224
        (102.4, "SBR", 102.4),  # four SBR256, the most
        (80.0, "SBH", 80.0),  # two SBH400
    ],
)
def test_parallel_stacks_are_a_sungrow_pack_on_whole_modules(
    capacity: float, family: str, rated: float
) -> None:
    assert stacks_for_capacity(capacity, family) == rated
    assert is_sungrow_capacity(capacity, family)


@pytest.mark.parametrize(
    ("capacity", "family"),
    [
        (38.4, None),  # no family word: an SBR sum can land on an SBH's size
        (19.2, "SBR"),  # one model's own size is that model
        (36.0, "SBR"),  # not a whole number of 3.2 kWh modules
        (105.6, "SBR"),  # more than four of the largest
        (None, "SBR"),
    ],
)
def test_parallel_stacks_need_the_family_and_a_whole_number_of_modules(
    capacity: float | None, family: str | None
) -> None:
    assert stacks_for_capacity(capacity, family) is None


def test_a_single_model_is_a_sungrow_pack_and_an_sbh_needs_its_word() -> None:
    assert is_sungrow_capacity(19.2, "SBR")
    assert is_sungrow_capacity(19.2, None)
    assert not is_sungrow_capacity(20.0, None)  # an SBH200, or two SBRs' sum
    assert is_sungrow_capacity(20.0, "SBH")


def test_parallel_stacks_get_the_bms_figure_not_a_summed_datasheet() -> None:
    """#839: 2 x SBR192 on an SH25T, the BMS at 30 A for both stacks.

    Stacks in parallel add capacity only (Sungrow's SBR/SBH cross-reference
    chart V2.2), so 30 A x 406 V is the pack's limit, not 2 x 9720 W.
    """
    assert (
        ceiling(
            sungrow_capacity_kwh=38.4,
            sungrow_family="SBR",
            bms_max_charging_current_a=30.0,
            battery_voltage_v=406.0,
            bdc_rated_power_w=25000,
        )
        == 12100
    )


def test_no_capacity_names_no_model():
    assert model_for_capacity(None) is None


def test_the_firmware_string_names_the_family() -> None:
    """Register 13280, as the diagnoses read it."""
    assert family_of("SBRBCU-S_22011.01.30") == "SBR"
    assert family_of("SBHBCU-S_22011.04.09") == "SBH"
    assert family_of("") is None
    assert family_of(None) is None


def test_the_family_decides_between_two_close_models() -> None:
    """25.34 kWh lies between an SBH250 and an SBR256: bleughb's SBH."""
    assert model_for_capacity(25.34) is None
    found = model_for_capacity(25.34, "SBH")
    assert found is not None
    assert found.name == "SBH250"


@pytest.mark.parametrize(
    ("capacity", "on_sh_rt", "configured", "expected"),
    [
        (6.4, True, None, 2160),  # 20 A, Sungrow's exception
        (6.4, False, None, 3240),
        (9.6, True, None, 4860),
        (6.4, True, 3000, 3000),  # the owner's figure wins
    ],
)
def test_an_sbr064_gets_less_on_an_sh_rt(
    capacity: float, on_sh_rt: bool, configured: float | None, expected: int
) -> None:
    """Only that pack on that inverter, and not over what the owner typed."""
    assert (
        ceiling(
            sungrow_capacity_kwh=capacity,
            sungrow_family="SBR",
            on_sh_rt=on_sh_rt,
            configured_w=configured,
            bdc_rated_power_w=6000,
        )
        == expected
    )


@pytest.mark.parametrize(
    ("rating", "charge", "discharge"),
    [
        (5000, 7500, 6000),
        (6000, 9000, 7200),
        (8000, 10600, 10600),
        (10000, 10600, 10600),
    ],
)
def test_an_sh_rts_power_limits_reach_its_datasheet(
    rating: int, charge: int, discharge: int
) -> None:
    """With a pack that takes more; the forced power stays at 5628."""

    def most(**kwargs: bool) -> int | None:
        return ceiling(
            sungrow_capacity_kwh=25.6,
            sungrow_family="SBR",
            bdc_rated_power_w=rating,
            **kwargs,
        )

    assert most(on_sh_rt=True, limit_register=True) == charge
    assert most(on_sh_rt=True, limit_register=True, discharging=True) == discharge
    assert most(on_sh_rt=True) == rating
    assert most(limit_register=True) == rating  # another family keeps 5628


def test_the_datasheet_power_needs_a_known_pack() -> None:
    """The pack still bounds it, and an unknown one leaves 5628."""

    def most(capacity: float | None) -> int | None:
        return ceiling(
            sungrow_capacity_kwh=capacity,
            sungrow_family="SBR",
            bdc_rated_power_w=6000,
            on_sh_rt=True,
            limit_register=True,
        )

    assert most(9.6) == 4860
    assert most(None) == 6000


def test_a_wobbling_voltage_leaves_the_bms_figure_still() -> None:
    """T-333 (Battery maximum flickers): tenths of a volt move no maximum."""
    figures = {power_from_bms(35.0, volts) for volts in (340.0, 340.1, 340.2, 340.4)}
    assert figures == {11900}


def test_a_real_drop_of_the_current_lowers_it_at_once() -> None:
    assert power_from_bms(35.0, 340.0) == 11900
    assert power_from_bms(20.0, 340.0) == 6800


def test_a_figure_under_one_step_stays_exact() -> None:
    assert power_from_bms(0.2, 340.0) == 68


@pytest.mark.parametrize(
    ("firmware", "named"),
    [
        ("SBRBCU-S_22011.01.30", None),  # an SBR160 beside an SBR192: 35.2 kWh
        ("SBHBCU-S_22011.04.09", "SBH350"),
        (None, "SBH350"),  # no firmware read: the capacity alone, as before
    ],
)
def test_the_pack_device_is_named_within_its_family(firmware, named) -> None:
    """The battery device's model, where a sum of SBRs lands on an SBH's capacity."""
    from modbus_connection.mock import MockModbusConnection

    from sungrow_modbus.battery.device import SungrowBattery

    pack = SungrowBattery(MockModbusConnection().for_unit(200), 200)
    assert pack.model(35.2, firmware) == named
