"""Typing an address: every answer the form can give, and what it says next.

The manual form is the fallback after a search found nothing, which makes it
the worst place for an error to be wrong. Each refusal is the inverter's own
answer turned into words: nothing answered, it answered without a serial (no
entity could be identified), or it answered with a model code nobody has
mapped. Past the form, the testimony page says what was measured about the
route, in the same three answers as register 6100 itself.

The probe is replaced by its result here; `test_config_flow_topology.py`
covers the probe against whole houses.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import ModbusConnectionError, ModbusTimeoutError
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_MODE,
    CONF_UNIT_ID,
    DOMAIN,
    MODE_DEVICES,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import SERIAL

ADDRESS = {CONF_HOST: "192.0.2.5", CONF_PORT: 502, CONF_UNIT_ID: 1}
PROBE = "custom_components.sungrow_modbus.config_flow_probes.async_probe"


@pytest.fixture(autouse=True)
def only_an_inverter():
    """No iHomeManager and no wallbox: each has a `*_by_address.py` of its own."""
    flow = "custom_components.sungrow_modbus.config_flow"
    with (
        patch(f"{flow}_probes.async_probe_unit_247", return_value=None),
        patch(f"{flow}_probes.async_probe_wallbox", return_value=None),
        patch(f"{flow}_search.async_port_open", return_value=False),
        # Nothing listens at a mistyped address; a test of a dropped session
        # opens the port itself.
        patch(f"{flow}_probes.async_port_open", return_value=False),
    ):
        yield


def _inverter(serial: str | None = SERIAL, code: int | None = 0x0E0F, model="SH10RT"):
    return SimpleNamespace(serial_number=serial, device_type_code=code, model=model)


async def _manual_form(hass: HomeAssistant) -> dict:
    """Walk Add integration to the address form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    assert result["step_id"] == "manual"
    return result


async def _submit(hass: HomeAssistant, probe: dict) -> dict:
    result = await _manual_form(hass)
    with patch(PROBE, **probe):
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], ADDRESS
        )


@pytest.mark.parametrize(
    ("probe", "error", "placeholder"),
    [
        (
            {"side_effect": ModbusConnectionError("refused")},
            "cannot_connect",
            ("error", "refused"),
        ),
        (
            {"return_value": (_inverter(serial=None), True, None)},
            "no_serial_number",
            None,
        ),
        (
            {"return_value": (_inverter(model=None), True, None)},
            "unrecognized_inverter",
            ("code", "0x0E0F"),
        ),
        (
            {"return_value": (_inverter(code=None, model=None), True, None)},
            "unrecognized_inverter",
            ("code", "unknown"),
        ),
    ],
    ids=["nothing answered", "no serial", "unknown code", "no code at all"],
)
async def test_the_address_form_says_what_the_inverter_answered(
    hass: HomeAssistant, probe: dict, error: str, placeholder: tuple | None
) -> None:
    result = await _submit(hass, probe)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"
    assert result["errors"] == {"base": error}
    if placeholder is not None:
        key, text = placeholder
        assert text in result["description_placeholders"][key]


#: #842's own error: the port opened, and the session was reset on the read.
DROPPED = ModbusConnectionError(
    "read_input_registers(4951, 51): Connection lost before response was received."
)
PROBES = "custom_components.sungrow_modbus.config_flow_probes"


@pytest.fixture
def dropping():
    """Open the port, and count the pauses rather than wait them out."""
    with (
        patch(f"{PROBES}.async_port_open", return_value=True) as port_open,
        patch(f"{PROBES}.DROP_PAUSES", (0, 0)),
    ):
        yield port_open


async def _submit_to(hass: HomeAssistant, answers: list) -> tuple[dict, int]:
    """Type the address, with one answer per probe; how many were asked."""
    result = await _manual_form(hass)
    with patch(PROBE, side_effect=answers) as probe:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], ADDRESS
        )
    return result, probe.call_count


@pytest.mark.parametrize("drops", [1, 2])
async def test_a_dropped_session_is_asked_again(
    hass: HomeAssistant, dropping, drops: int
) -> None:
    """#842: setup gave up on the first reset, where a poll asks again."""
    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        result, asked = await _submit_to(
            hass, [*[DROPPED] * drops, (_inverter(), True, None)]
        )
        await hass.async_block_till_done()
    assert asked == drops + 1
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_a_session_dropped_every_time_says_so(
    hass: HomeAssistant, dropping
) -> None:
    result, asked = await _submit_to(hass, [DROPPED] * 3)
    assert asked == 3
    assert result["step_id"] == "manual"
    assert result["errors"] == {"base": "connection_dropped"}
    assert "Connection lost" in result["description_placeholders"]["error"]


async def test_a_mistyped_address_is_asked_once(hass: HomeAssistant) -> None:
    """The same error type, but the port is closed: no pause, the old error."""
    result, asked = await _submit_to(hass, [DROPPED])
    assert asked == 1
    assert result["errors"] == {"base": "cannot_connect"}


async def test_a_timeout_is_asked_once(hass: HomeAssistant, dropping) -> None:
    """What a wrong device address gives; asking again would add two timeouts."""
    result, asked = await _submit_to(hass, [ModbusTimeoutError("no answer")])
    assert asked == 1
    assert result["errors"] == {"base": "cannot_connect"}
    dropping.assert_not_called()


async def test_what_answers_after_a_drop_is_still_judged(
    hass: HomeAssistant, dropping
) -> None:
    result, _asked = await _submit_to(
        hass, [DROPPED, (_inverter(serial=None), True, None)]
    )
    assert result["errors"] == {"base": "no_serial_number"}


async def test_an_ihomemanager_never_waits_for_the_pauses(
    hass: HomeAssistant, dropping
) -> None:
    """Unit 247 answered at the address, so the inverter is not asked again."""
    who = SimpleNamespace(kind="ihomemanager")
    result = await _manual_form(hass)
    add = (
        "custom_components.sungrow_modbus.config_flow.SungrowConfigFlow"
        "._async_add_unit_247"
    )
    with (
        patch(PROBE, side_effect=[DROPPED]) as probe,
        patch(f"{PROBES}.async_probe_unit_247", return_value=who),
        patch(f"{PROBES}.async_unit_247_row", return_value={}),
        patch(add, return_value={"type": FlowResultType.ABORT, "reason": "added"}),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], ADDRESS
        )
    assert result["reason"] == "added"
    assert probe.call_count == 1


def test_the_pauses_are_the_backoffs_first_two() -> None:
    from custom_components.sungrow_modbus.config_flow_probes import DROP_PAUSES

    assert DROP_PAUSES == (5.0, 20.0)


async def test_the_search_asks_an_address_once(hass: HomeAssistant, dropping) -> None:
    """A pause there would multiply by every host that listens."""
    from custom_components.sungrow_modbus.config_flow import SungrowConfigFlow
    from custom_components.sungrow_modbus.config_flow_search import IDENTIFY_UNITS

    flow = SungrowConfigFlow()
    flow.hass = hass
    with patch(PROBE, side_effect=DROPPED) as probe:
        assert await flow._async_identify([(ADDRESS[CONF_HOST], 502)]) == {}
    assert probe.call_count == len(IDENTIFY_UNITS)
    dropping.assert_not_called()


@pytest.mark.parametrize(
    ("answers", "error"),
    [
        ([DROPPED, (_inverter(serial=None), True, None)], "no_serial_number"),
        ([DROPPED] * 3, "connection_dropped"),
    ],
    ids=["answers later", "never answers"],
)
async def test_reconfigure_rides_out_a_dropped_session(
    hass: HomeAssistant, dropping, answers: list, error: str
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ADDRESS, CONF_MODE: MODE_DEVICES},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    with patch(PROBE, side_effect=answers) as probe:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**ADDRESS, CONF_HOST: "192.0.2.6"}
        )
    assert probe.call_count == len(answers)
    assert result["errors"] == {"base": error}
    assert entry.data[CONF_HOST] == ADDRESS[CONF_HOST]


async def test_reconfigure_refuses_an_inverter_without_a_serial(
    hass: HomeAssistant,
) -> None:
    """Without a serial nothing proves it is the same inverter, so it stays put."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ADDRESS, CONF_MODE: MODE_DEVICES},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)

    with patch(PROBE, return_value=(_inverter(serial=None), True, None)):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**ADDRESS, CONF_HOST: "192.0.2.6"}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_serial_number"}
    assert entry.data[CONF_HOST] == "192.0.2.5"


async def test_an_address_typed_while_a_card_offers_the_same_inverter_goes_on(
    hass: HomeAssistant,
) -> None:
    """A WiNet-S card waiting for the inverter does not end the owner's flow.

    gerd's migration, 2026-11-21: the dongle's announcement was waiting as a
    card, and adding the inverter by address aborted "already in progress".
    The owner's flow takes the device; the card goes once the entry exists.
    """
    from homeassistant.config_entries import SOURCE_ZEROCONF

    from .flow_helpers import dongle_advert

    card = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=dongle_advert()
    )
    assert card["step_id"] == "discovery_confirm"

    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        result = await _submit(hass, {"return_value": (_inverter(), True, None)})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["context"]["unique_id"] == SERIAL
    assert result["data"][CONF_HOST] == ADDRESS[CONF_HOST]
    assert not [
        flow
        for flow in hass.config_entries.flow.async_progress()
        if flow["flow_id"] == card["flow_id"]
    ]


async def test_a_second_card_for_the_same_inverter_still_gives_way(
    hass: HomeAssistant,
) -> None:
    """Only a flow the owner started takes a device a card holds."""
    from homeassistant.config_entries import SOURCE_ZEROCONF

    from .flow_helpers import dongle_advert

    first = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=dongle_advert()
    )
    second = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=dongle_advert()
    )
    assert first["step_id"] == "discovery_confirm"
    assert second["type"] is FlowResultType.ABORT
    assert second["reason"] == "already_in_progress"
