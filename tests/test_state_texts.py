"""Every coded value of an SG, a wallbox and an iHomeManager reads translated.

A state that is not one of the sensor's options is an error in Home
Assistant, and one without a translation is an English word on a German
device page. Both come from the library's tables, so every text in them is
held to what the sensor offers.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.sungrow_modbus.entity import (
    SungrowSensorDescription,
    state_key,
    states_of,
)
from custom_components.sungrow_modbus.ihomemanager_descriptions import (
    IHOMEMANAGER_DESCRIPTIONS,
)
from custom_components.sungrow_modbus.micro_inverter_descriptions import (
    MICRO_INVERTER_DESCRIPTIONS,
)
from custom_components.sungrow_modbus.string_inverter_descriptions import (
    STRING_INVERTER_DESCRIPTIONS,
)
from custom_components.sungrow_modbus.wallbox_descriptions import WALLBOX_DESCRIPTIONS
from homeassistant.components.sensor import SensorDeviceClass
from sungrow_modbus.ihomemanager.registers import FEED_IN_LIMITATION
from sungrow_modbus.string_inverter.registers import WORK_STATES

COMPONENT = Path(__file__).parent.parent / "custom_components" / "sungrow_modbus"
CODED = [
    one
    for one in (
        *STRING_INVERTER_DESCRIPTIONS,
        *WALLBOX_DESCRIPTIONS,
        *IHOMEMANAGER_DESCRIPTIONS,
        *MICRO_INVERTER_DESCRIPTIONS,
    )
    if one.device_class is SensorDeviceClass.ENUM
]


@pytest.mark.parametrize("language", ["en", "de"])
@pytest.mark.parametrize("description", CODED, ids=lambda one: one.key)
def test_every_state_has_its_text(
    description: SungrowSensorDescription, language: str
) -> None:
    table = json.loads(
        (COMPONENT / "translations" / f"{language}.json").read_text(encoding="utf-8")
    )
    assert description.states is not None
    assert description.options == list(description.states)
    assert set(table["entity"]["sensor"][description.key]["state"]) == set(
        description.states
    )


@pytest.mark.parametrize("table", [WORK_STATES, FEED_IN_LIMITATION])
def test_every_word_of_a_table_is_one_of_its_states(table: dict[int, str]) -> None:
    assert {state_key(text) for text in table.values()} == set(states_of(table))


def test_a_remark_in_brackets_is_no_part_of_the_state() -> None:
    assert states_of(FEED_IN_LIMITATION) == {"on": "On", "off": "Off"}
