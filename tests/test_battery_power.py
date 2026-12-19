"""Naming a Sungrow battery from the capacity register 5639 reports."""

import pytest

from sungrow_modbus.battery.power import MODELS, ceiling, family_of, model_for_capacity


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
