"""Starting and stopping the inverter, and why it is not a button.

Register 13000 is the one register in the map that turns the inverter off.
The YAML package puts it on two dashboard buttons behind a danger-mode
toggle; this integration exposes actions instead, because Home Assistant has
no confirmation dialog for a button press and an entity that stops an
inverter would appear in every dashboard picker offering exactly that.

These tests hold both halves: that the actions do write the codes the
specification gives, and that the guards a button could not have are actually
there.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import IllegalDataValueError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.write_owner import WriteOwner
from homeassistant.const import ATTR_DEVICE_ID, CONF_HOST, CONF_PORT
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Register 13000, V1.1.11: 0xCF boots, 0xCE shuts down.
ADDRESS = 12999
START = 0xCF
STOP = 0xCE


@pytest.fixture
async def entry(hass: HomeAssistant, sungrow_unit: MockModbusUnit) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _device_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, SERIAL), entry.entry_id
    )
    assert device is not None
    return device.id


async def test_neither_start_nor_stop_is_an_entity(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The point of the whole design.

    A button entity appears in every dashboard picker and every automation
    editor, and a press has no confirmation. Stopping an inverter must not be
    one press away from anybody browsing a picker -- so start and stop are
    actions, which Home Assistant gates by user group.

    The diagnosis's buttons are on this entry, and that is not a hole in the
    reasoning: a diagnosis reads, and the capability test behind *Diagnosis:
    start* puts back everything it writes and is held by its own permission.
    Shutting the inverter down and leaving it down is the thing no picker may
    offer -- so this names those two rather than counting buttons, which is
    what it always meant and is now what it says.
    """
    buttons = [state.entity_id for state in hass.states.async_all("button")]

    assert buttons, "the diagnosis's buttons should be here"
    for forbidden in ("start_inverter", "stop_inverter"):
        assert not [
            entity_id for entity_id in buttons if entity_id.endswith(forbidden)
        ], f"{forbidden} is an action, never a button"


async def test_the_actions_exist(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert hass.services.has_service(DOMAIN, "start_inverter")
    assert hass.services.has_service(DOMAIN, "stop_inverter")


async def test_stopping_writes_the_shutdown_code(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "stop_inverter",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )
    assert sungrow_unit.holding[ADDRESS] == STOP


async def test_starting_writes_the_boot_code(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "start_inverter",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )
    assert sungrow_unit.holding[ADDRESS] == START


async def test_stopping_works_with_the_realtime_tier_set_to_never(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The running state is read on the realtime tier, which may not be polled.

    An owner may set that tier to never. The write still goes out, through
    the coordinators that are polled; only the read-back waits for a poll.
    """
    from custom_components.sungrow_modbus.const import CONF_INTERVALS, INTERVAL_NEVER

    entry = MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        options={CONF_INTERVALS: {"realtime": INTERVAL_NEVER}},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert "realtime_input" not in entry.runtime_data.coordinators

    await hass.services.async_call(
        DOMAIN,
        "stop_inverter",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )
    assert sungrow_unit.holding[ADDRESS] == STOP


async def test_a_non_admin_cannot_stop_the_inverter(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    sungrow_unit: MockModbusUnit,
    hass_read_only_user,
) -> None:
    """The guard a button could not have had.

    Registered as an admin action, so a household member with a non-admin
    login cannot call it at all -- where a button would have been pressable by
    anybody who could see the dashboard.
    """
    before = sungrow_unit.holding.get(ADDRESS)

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "stop_inverter",
            {ATTR_DEVICE_ID: _device_id(hass, entry)},
            blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )

    assert sungrow_unit.holding.get(ADDRESS) == before


async def test_a_stale_device_id_says_so(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The likeliest mistake: a script that outlived a remove-and-re-add."""
    with pytest.raises(ServiceValidationError, match="No device with ID"):
        await hass.services.async_call(
            DOMAIN, "stop_inverter", {ATTR_DEVICE_ID: "nope"}, blocking=True
        )


async def test_a_device_from_another_integration_is_refused(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    other = MockConfigEntry(domain="other", title="Something else")
    other.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("other", "1")}, name="Kettle"
    )

    with pytest.raises(ServiceValidationError, match="not a Sungrow Modbus device"):
        await hass.services.async_call(
            DOMAIN, "stop_inverter", {ATTR_DEVICE_ID: device.id}, blocking=True
        )


async def test_a_failed_write_is_reported_rather_than_swallowed(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=IllegalDataValueError(),
        ),
        pytest.raises(HomeAssistantError, match="Could not stop"),
    ):
        await hass.services.async_call(
            DOMAIN,
            "stop_inverter",
            {ATTR_DEVICE_ID: _device_id(hass, entry)},
            blocking=True,
        )


async def test_a_shutdown_is_logged_where_somebody_will_find_it(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """It is logged at warning level, so it is findable.

    Somebody working out why their inverter stopped overnight should not have
    to enable debug logging first and wait for it to happen again.
    """
    import logging

    with caplog.at_level(logging.WARNING):
        await hass.services.async_call(
            DOMAIN,
            "stop_inverter",
            {ATTR_DEVICE_ID: _device_id(hass, entry)},
            blocking=True,
        )

    assert "stop requested" in caplog.text
    assert "SH10RT" in caplog.text


def test_every_action_has_a_name_and_a_description_in_both_files():
    """An action with no strings shows in the UI as a slug and a bare field.

    `run_capability_test` shipped that way: it was in `services.yaml`, it was
    registered, it worked -- and `strings.json` had no entry for it, so the one
    action that **writes to somebody's inverter** would have appeared in the
    action picker with no description of what it does, and its device field
    with no label. Nothing failed; it simply read as unfinished, which for this
    particular action is worse than a crash would have been.

    The three files have to agree because they are three descriptions of the
    same thing: `services.yaml` says what an action takes, `strings.json` says
    what it is called, and `translations/en.json` is what Home Assistant
    actually reads. A field in one and not the others is a gap a user sees.
    """
    import json
    from pathlib import Path

    import yaml

    root = Path(__file__).resolve().parent.parent / "custom_components/sungrow_modbus"
    actions = yaml.safe_load((root / "services.yaml").read_text())
    strings = json.loads((root / "strings.json").read_text())["services"]
    english = json.loads((root / "translations/en.json").read_text())["services"]

    assert sorted(actions) == sorted(strings), "services.yaml and strings.json differ"
    assert strings == english, "strings.json and translations/en.json differ"

    for name, action in actions.items():
        assert strings[name].get("name"), f"{name} has no name"
        assert strings[name].get("description"), f"{name} has no description"
        fields = set((action or {}).get("fields", {}) or {})
        described = set(strings[name].get("fields", {}) or {})
        assert fields == described, f"{name}: fields {fields} but strings {described}"


async def test_the_action_counts_as_the_owners_write(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Auto repeat waits a while after it, as after any control."""
    assert not entry.runtime_data.owner_writes
    await hass.services.async_call(
        DOMAIN,
        "start_inverter",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )
    assert list(entry.runtime_data.owner_writes) == ["control"]


async def test_the_action_refuses_while_the_cluster_is_tested(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    """As every control does: the other member's run reads what it changes."""
    before = sungrow_unit.holding.get(ADDRESS)
    with (
        patch(
            "custom_components.sungrow_modbus.write_owner.cluster_busy",
            return_value=_busy_member(),
        ),
        pytest.raises(ServiceValidationError),
    ):
        await hass.services.async_call(
            DOMAIN,
            "stop_inverter",
            {ATTR_DEVICE_ID: _device_id(hass, entry)},
            blocking=True,
        )
    assert sungrow_unit.holding.get(ADDRESS) == before


def _busy_member() -> SimpleNamespace:
    owner = WriteOwner(by="the other inverter", since=dt_util.utcnow())
    return SimpleNamespace(
        title="the other inverter", runtime_data=SimpleNamespace(write_owners=[owner])
    )
