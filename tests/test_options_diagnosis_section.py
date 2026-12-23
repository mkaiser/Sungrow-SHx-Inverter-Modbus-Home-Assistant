"""What an options page puts in front of the owner, by the kind of entry.

The address-tail box is in front of whoever saves an options page.
*Publish the last two octets of the address* defaults to on, and that is the
owner's leave only because the box is on the screen when they save. Folded,
an owner who opened Configure to change a poll interval would save it
unseen (T-178 (Address tail default)), so every page that carries it opens
its section.
"""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_KIND,
    CONF_PUBLISH_ADDRESS,
    CONF_REPORTER,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_YES
from sungrow_modbus.document_transport import PROXY_CLAIMS, TRANSPORT_CLAIMS

from .conftest import SERIAL


@pytest.mark.parametrize(
    ("kind", "unique_id"),
    [
        (None, SERIAL),
        (KIND_WALLBOX, "WALLBOX-STAND-IN"),
        (KIND_IHOMEMANAGER, "ihomemanager-192.0.2.7-502"),
    ],
)
async def test_the_diagnosis_section_opens_unfolded(
    hass: HomeAssistant, kind: str | None, unique_id: str
) -> None:
    data: dict[str, Any] = {CONF_HOST: "192.0.2.7", CONF_PORT: 502, CONF_UNIT_ID: 1}
    if kind is not None:
        data[CONF_KIND] = kind
    entry = MockConfigEntry(domain=DOMAIN, data=data, unique_id=unique_id)
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    schema = {str(key): value for key, value in result["data_schema"].schema.items()}
    section = schema[SECTION_DIAGNOSIS]
    assert section.options["collapsed"] is False
    assert CONF_PUBLISH_ADDRESS in {str(key) for key in section.schema.schema}


async def test_an_sg_page_describes_an_sg(hass: HomeAssistant) -> None:
    """Its own tiers, and no battery or generator section it would not read."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.0.2.8",
            CONF_PORT: 502,
            CONF_UNIT_ID: 1,
            CONF_KIND: KIND_STRING_INVERTER,
        },
        unique_id="SG-STAND-IN",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    schema = {str(key) for key in result["data_schema"].schema}
    assert SECTION_ADVANCED not in schema
    assert SECTION_EXTERNAL not in schema
    tiers = result["description_placeholders"]["polling"]
    assert "MPPT 4 to 12" in tiers
    assert "battery" not in tiers

    done = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            SECTION_POLLING: {"realtime": 5, "fast": 10, "medium": 60, "slowest": 600},
            SECTION_PERMISSIONS: {},
            SECTION_DIAGNOSIS: {},
            SECTION_CAPABILITY_TEST: {},
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["intervals"]["fast"] == 10


def _page(diagnosis: dict[str, Any], polling: dict[str, int]) -> dict[str, Any]:
    return {
        SECTION_POLLING: polling,
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: diagnosis,
        SECTION_CAPABILITY_TEST: {},
    }


POLLING = {"realtime": 5, "fast": 10, "medium": 60, "slowest": 600}


async def test_a_cleared_answer_is_taken_back(hass: HomeAssistant) -> None:
    """The form leaves a cleared choice out; kept, it would go on being published."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.0.2.9", CONF_PORT: 502, CONF_UNIT_ID: 1},
        options={
            CONF_DIAGNOSIS_TRANSPORT: TRANSPORT_CLAIMS[0],
            CONF_DIAGNOSIS_PROXY: PROXY_CLAIMS[0],
            CONF_DIAGNOSIS_OTHER_INVERTER: OTHER_INVERTER_YES,
            CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL: "5 kW on the south roof",
        },
        unique_id=SERIAL,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    done = await hass.config_entries.options.async_configure(
        result["flow_id"],
        _page({CONF_DIAGNOSIS_PROXY: PROXY_CLAIMS[-1]}, POLLING),
    )

    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_DIAGNOSIS_PROXY] == PROXY_CLAIMS[-1]
    assert CONF_DIAGNOSIS_TRANSPORT not in entry.options
    assert CONF_DIAGNOSIS_OTHER_INVERTER not in entry.options
    assert CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL not in entry.options


async def test_a_refused_page_keeps_what_was_typed(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.0.2.9", CONF_PORT: 502, CONF_UNIT_ID: 1},
        unique_id=SERIAL,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    refused = await hass.config_entries.options.async_configure(
        result["flow_id"],
        _page({CONF_REPORTER: "a nickname"}, dict.fromkeys(POLLING, 0)),
    )

    assert refused["errors"] == {"base": "nothing_left_to_poll"}
    schema = {str(key): value for key, value in refused["data_schema"].schema.items()}
    suggested = {
        str(key): (key.description or {}).get("suggested_value")
        for key in schema[SECTION_DIAGNOSIS].schema.schema
    }
    assert suggested[CONF_REPORTER] == "a nickname"
