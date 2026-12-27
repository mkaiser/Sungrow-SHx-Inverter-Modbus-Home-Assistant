"""A documented capability test's controls sit where the device's map has them.

The SG's and the iHomeManager's tests type each control's register number from
the manufacturer's document, beside a map that types it too. Nothing else
holds the two together, and a control one register off writes a setting the
test then judges by another's reading.
"""

from __future__ import annotations

from typing import Any

import pytest

from sungrow_modbus.capability_test.documented import Control
from sungrow_modbus.ihomemanager import capability_test as ihomemanager_test
from sungrow_modbus.ihomemanager.registers import IHomeManagerSettings
from sungrow_modbus.string_inverter import capability_test as sg_test
from sungrow_modbus.string_inverter.registers import SgPowerLimit

#: Each test module, and the component that declares its holding registers.
SETTINGS: dict[str, tuple[Any, Any]] = {
    "string inverter": (sg_test, SgPowerLimit),
    "iHomeManager": (ihomemanager_test, IHomeManagerSettings),
}

CONTROLS = [
    pytest.param(component, control, id=f"{device}: {control.name}")
    for device, (module, component) in SETTINGS.items()
    for control in vars(module).values()
    if isinstance(control, Control)
]


def test_both_devices_have_controls_to_check() -> None:
    """An empty list would pass everything below."""
    assert len(CONTROLS) >= 11


@pytest.mark.parametrize(("component", "control"), CONTROLS)
def test_a_control_is_the_maps_own_register(component: Any, control: Control) -> None:
    """Same address, same width, and a name that says it is the same setting."""
    here = [
        field
        for field in component.declared_fields.values()
        if field.address == control.address
    ]

    assert len(here) == 1, f"{control.name}: no one field at {control.address}"
    (field,) = here
    assert field.count == control.words
    assert control.name.startswith(field.name.removesuffix("_raw"))
