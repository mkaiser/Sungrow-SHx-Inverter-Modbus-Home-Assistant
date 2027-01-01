"""What the dashboard asks for and saves, over the websocket.

Commands rather than entities. The results are some sixty rows with evidence,
which as attributes the state machine would push to every browser on every
change and the recorder would have to be told to leave out; the settings are
the entry's options; which inverters form a cluster is the owner's answer,
and a device's registry entry has no room for it.

A refusal carries a key of `strings.json`'s exceptions beside its English
message, which the cards' `errorText` (`frontend/shared.js`) shows in the
reader's language, as it does a refused action's.
"""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.components import websocket_api
from homeassistant.const import ATTR_DEVICE_ID, CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from sungrow_modbus.capability_test import results
from sungrow_modbus.capability_test.labels import CONTROLS

from . import cluster, diagnosis_settings, interactive_diagnosis, modes
from .const import DOMAIN
from .coordinator import SungrowConfigEntry
from .download import async_download_url, diagnosis_form_url


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the commands. Called once, from `async_setup`."""
    for command in (
        ws_results,
        ws_settings,
        ws_save_settings,
        ws_clusters,
        ws_modes,
        ws_install_modes,
        ws_interactive_diagnosis_subscribe,
        ws_interactive_diagnosis_start,
        ws_interactive_diagnosis_end,
    ):
        websocket_api.async_register_command(hass, command)


def _entry_of(hass: HomeAssistant, device_id: str) -> SungrowConfigEntry | None:
    """Return the loaded entry behind a device of this integration, or None."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None or device.config_entry_id is None:
        return None
    entry = hass.config_entries.async_get_entry(device.config_entry_id)
    if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
        return None
    return entry


def _refuse(
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    code: str,
    err: HomeAssistantError,
) -> None:
    """Send a refusal with its translation key, domain and placeholders.

    The fields Home Assistant sends for an error raised in a handler; sent
    rather than raised, because a raised one loses its code and is logged as
    an error, which a refusal is not.
    """
    connection.send_error(
        msg["id"],
        code,
        str(err),
        translation_key=err.translation_key,
        translation_domain=err.translation_domain,
        translation_placeholders=err.translation_placeholders,
    )


def _not_loaded() -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN, translation_key="dashboard_device_not_loaded"
    )


def _without(value: Any, host: str) -> Any:
    """Return a view with the host taken out of its texts, the keys untouched.

    A host may be a name such as `inverter`, which is also a word of a key.
    """
    if isinstance(value, str):
        return value.replace(host, "the device")
    if isinstance(value, dict):
        return {key: _without(one, host) for key, one in value.items()}
    if isinstance(value, list | tuple):
        return [_without(one, host) for one in value]
    return value


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/diagnosis/results",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
    }
)
@websocket_api.require_admin
@callback
def ws_results(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the kept runs and the readings' checks of a device's entry.

    The evidence is text the library wrote, and a lost connection's text names
    the address it lost: that is taken out, since a screenshot of this card is
    what gets posted when somebody asks what a check means.

    Beside them: the controls this device lacks only because no test watched
    them on its firmware, which the card counts when it asks for the extended
    test, where a downloaded document is sent, and what makes it worth
    sending: the finished notice's reasons, which a dismissed notice no
    longer shows.
    """
    entry = _entry_of(hass, msg[ATTR_DEVICE_ID])
    if entry is None:
        _refuse(connection, msg, websocket_api.ERR_NOT_FOUND, _not_loaded())
        return
    runner = entry.runtime_data.diagnosis
    view: dict[str, Any] = results.view(runner.tests)
    if host := entry.data.get(CONF_HOST):
        view = _without(view, str(host))
    view["document_url"] = (
        async_download_url(hass, entry) if runner.state.document is not None else None
    )
    view["hidden_controls"] = [
        CONTROLS.get(capability.value)
        or {"en": capability.value, "de": capability.value}
        for capability in sorted(runner.awaiting_test())
    ]
    view["send_to"] = diagnosis_form_url(hass, entry)
    view["worth_sending"] = runner.worth_sending()
    # What a run started now would leave out, and when the last one began.
    view["switched_off"] = diagnosis_settings.switched_off(entry)
    view["settings_step"] = diagnosis_settings.step_of(entry)
    view["started"] = runner.state.started.isoformat() if runner.state.started else None
    since = runner.continuous.started_at if runner.continuous.active else None
    view["continuous_since"] = since.isoformat() if since else None
    connection.send_result(msg["id"], view)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/diagnosis/settings",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
    }
)
@websocket_api.require_admin
@callback
def ws_settings(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the diagnosis's options of a device's entry."""
    if (entry := _entry_of(hass, msg[ATTR_DEVICE_ID])) is None:
        _refuse(connection, msg, websocket_api.ERR_NOT_FOUND, _not_loaded())
        return
    connection.send_result(msg["id"], diagnosis_settings.view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/diagnosis/settings/save",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
        probatio.Required("part"): probatio.In(
            [diagnosis_settings.ANSWERS, diagnosis_settings.TESTS]
        ),
        probatio.Required("values"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_save_settings(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save options of the diagnosis. Not during a run, which has read them."""
    if (entry := _entry_of(hass, msg[ATTR_DEVICE_ID])) is None:
        _refuse(connection, msg, websocket_api.ERR_NOT_FOUND, _not_loaded())
        return
    if entry.runtime_data.diagnosis.state.running:
        _refuse(
            connection,
            msg,
            websocket_api.ERR_NOT_ALLOWED,
            HomeAssistantError(
                translation_domain=DOMAIN, translation_key="settings_during_diagnosis"
            ),
        )
        return
    try:
        options = diagnosis_settings.changed(entry, msg["part"], msg["values"])
    except ValueError as err:
        _refuse(
            connection,
            msg,
            websocket_api.ERR_INVALID_FORMAT,
            HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="setting_not_valid",
                translation_placeholders={"setting": str(err)},
            ),
        )
        return
    hass.config_entries.async_update_entry(entry, options=options)
    connection.send_result(msg["id"], diagnosis_settings.view(hass, entry))


@websocket_api.websocket_command({probatio.Required("type"): "sungrow_modbus/clusters"})
@callback
def ws_clusters(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send which devices are a master and its slaves, to every user.

    The dashboard is built in each viewer's browser, so a plain user's needs
    it too; device ids are all it says.
    """
    connection.send_result(msg["id"], cluster.devices(hass))


def _modes_view(hass: HomeAssistant, device_id: str) -> dict[str, Any]:
    return {
        "available": modes.available(hass),
        "scripts": modes.scripts(hass, device_id),
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/modes",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
    }
)
@websocket_api.require_admin
@callback
def ws_modes(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send this device's scripts made from the shipped blueprints."""
    connection.send_result(msg["id"], _modes_view(hass, msg[ATTR_DEVICE_ID]))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/modes/install",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_install_modes(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Copy the blueprints to where Home Assistant reads them.

    The scripts are the browser's to create, through the address Home
    Assistant's own script editor saves to.
    """
    await modes.async_install(hass)
    connection.send_result(msg["id"], _modes_view(hass, msg[ATTR_DEVICE_ID]))


#: What an entry whose kind has no interactive diagnosis steps answers.
NO_STEPS: dict[str, Any] = {"steps": [], "running": None}


def _steps_of(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> tuple[SungrowConfigEntry | None, Any]:
    """Return the entry and its interactive diagnosis step runner, or send not found."""
    if (entry := _entry_of(hass, msg[ATTR_DEVICE_ID])) is None:
        _refuse(connection, msg, websocket_api.ERR_NOT_FOUND, _not_loaded())
        return None, None
    return entry, entry.runtime_data.interactive_diagnosis


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/interactive_diagnosis/subscribe",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
    }
)
@websocket_api.require_admin
@callback
def ws_interactive_diagnosis_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the view now and on every change, until the card unsubscribes.

    A running step reads every few seconds; the card shows each reading as
    it comes, which polling the view would show late or read twice.
    """
    entry, runner = _steps_of(hass, connection, msg)
    if entry is None:
        return
    if runner is None:
        connection.send_result(msg["id"])
        connection.send_message(websocket_api.event_message(msg["id"], NO_STEPS))
        return

    @callback
    def send() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], runner.view()))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, interactive_diagnosis.signal(entry.entry_id), send
    )
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/interactive_diagnosis/start",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
        probatio.Required("step"): cv.string,
        probatio.Optional("values", default={}): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_interactive_diagnosis_start(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Start an interactive diagnosis step, with the values the owner typed."""
    entry, runner = _steps_of(hass, connection, msg)
    if entry is None:
        return
    if runner is None:
        _refuse(
            connection,
            msg,
            websocket_api.ERR_NOT_FOUND,
            HomeAssistantError(
                translation_domain=DOMAIN, translation_key="no_interactive_steps"
            ),
        )
        return
    try:
        runner.async_start(msg["step"], msg["values"])
    except interactive_diagnosis.Refused as err:
        _refuse(connection, msg, websocket_api.ERR_NOT_ALLOWED, err)
        return
    except (TypeError, ValueError) as err:
        # English: the card's fields check each value first (required, the
        # minimum and maximum), so only a caller other than the card gets here.
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], runner.view())


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "sungrow_modbus/interactive_diagnosis/end",
        probatio.Required(ATTR_DEVICE_ID): cv.string,
        probatio.Required("how"): probatio.In(["done", "cancelled"]),
    }
)
@websocket_api.require_admin
@callback
def ws_interactive_diagnosis_end(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """End the running step: done, read once more and kept; or cancelled."""
    entry, runner = _steps_of(hass, connection, msg)
    if entry is None:
        return
    if runner is not None:
        runner.async_end(msg["how"])
    connection.send_result(msg["id"])
