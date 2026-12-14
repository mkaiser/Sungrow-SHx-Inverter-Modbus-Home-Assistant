"""Starting and stopping the inverter, deliberately not as entities.

Register 13000 is the one register in the map that turns the inverter off:
`0xCF` boots it, `0xCE` shuts it down. Reading it gives the running state,
which is why `running_state_raw` sits on the same address.

The YAML package exposes this as two dashboard buttons behind a toggle it
calls danger mode. This integration exposes **actions** instead, for a reason
a button cannot address: Home Assistant has no confirmation dialog for a
button press. A card copied from somebody else's screenshot, a stale
automation, or a misclick while scrolling a phone all stop somebody's
inverter, and the entity would sit in every dashboard picker offering exactly
that.

An action has to be written into a script or called from Developer Tools,
which is the first guard and is not available to a button.

The second is who may call it, and that is **configurable per entry** --
administrators only by default, or anyone who may control the device's
entities. It is checked here rather than by
`async_register_admin_service`, for two reasons. The setting belongs to a
config entry and a service belongs to the integration, so one household
running two endpoints would otherwise have to accept one answer for both. And
"anyone" has to mean *anyone who could already change a setting* -- a
read-only login must not be able to stop an inverter it cannot even set the
minimum state of charge on, which a plainly-registered service would let it
do, because Home Assistant applies `POLICY_CONTROL` to entities and not to
actions.

Hiding and showing the control stays a dashboard concern, which is where the
YAML package already solves it well — see
its `dashboards/DefaultDashboard`, whose danger-mode toggle is the pattern
to copy.
"""

from __future__ import annotations

from datetime import timedelta
import logging
import time
from typing import Any

from modbus_connection import ModbusError
import probatio

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import Context, HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
    UnknownUser,
)
from homeassistant.helpers import config_validation as cv, device_registry as dr
from sungrow_modbus import Capability

from .const import (
    AUDIENCE_USERS,
    CONF_KIND,
    CONF_PERMISSIONS,
    DEFAULT_PERMISSIONS,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DOMAIN,
    KIND_SITE,
    PERMISSION_CAPABILITY_TEST,
    PERMISSION_START_STOP,
)
from .coordinator import SungrowConfigEntry
from .write_owner import refuse_while_cluster_tested, refuse_while_test_writes

_LOGGER = logging.getLogger(__name__)

SERVICE_START_INVERTER = "start_inverter"
SERVICE_STOP_INVERTER = "stop_inverter"

#: Running a capability diagnosis from a script or an automation, which
#: *Diagnosis: start* on the device page does by hand.
SERVICE_RUN_DIAGNOSIS = "run_diagnosis"

#: Part A and then part B, which writes to every control and puts it back.
SERVICE_RUN_CAPABILITY_TEST = "run_capability_test"

#: Register 13000, from V1.1.11: "0xCF: Boot, 0xCE: Shutdown".
START = 0xCF
STOP = 0xCE

#: Register 13000 is in **both** of Sungrow's tables, and they are different
#: address spaces: Table 3 is read-only over function code 0x04, where reading
#: it gives the running state, and Table 4 is read/write over 0x03/0x06/0x10,
#: where it is Start/Stop. So the write goes to the holding-side field, which
#: is hand-written in the library because nothing reads it and it therefore
#: has no entity and no poll tier.
COMPONENT = "control"
FIELD = "start_stop"

#: The group whose refresh makes the change visible. The running state is read
#: from the *input* side, which is the realtime group -- refreshing the group
#: that was written would show the old state.
STATE_COMPONENT = "realtime_input"

#: A one-off charge the inverter ends by itself (#808): External EMS with a
#: charge command, under a heartbeat. The fallback is self-consumption, always.
SERVICE_CHARGE_BATTERY = "charge_battery"
SERVICE_END_BATTERY_CHARGE = "end_battery_charge"
ATTR_POWER = "power"
ATTR_DURATION = "duration"
#: Register 13080's range, V1.1.17: "0-1000 s". 900 was watched taken.
LONGEST_CHARGE = timedelta(seconds=1000)
#: V1.1.11: EMS mode 0 self-consumption, 3 External EMS; command 0xAA charge.
SELF_CONSUMPTION, EXTERNAL_EMS, CHARGE = 0, 3, 0xAA
#: Where the heartbeat lives, read and written.
EMS_COMPONENT = "fast_holding"

SCHEMA = probatio.Schema({probatio.Required(ATTR_DEVICE_ID): cv.string})
CHARGE_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_DEVICE_ID): cv.string,
        probatio.Required(ATTR_POWER): probatio.All(
            probatio.Coerce(int), probatio.Range(min=1, max=30000)
        ),
        probatio.Required(ATTR_DURATION): probatio.All(
            cv.time_period,
            probatio.Range(min=timedelta(seconds=10), max=LONGEST_CHARGE),
        ),
    }
)
#: The capability test's: `forced_startup` runs the forced startup check
#: alone, on an inverter in low-SoC standby.
ATTR_FORCED_STARTUP = "forced_startup"
CAPABILITY_TEST_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_DEVICE_ID): cv.string,
        probatio.Optional(ATTR_FORCED_STARTUP, default=False): cv.boolean,
    }
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions once, for the integration rather than an entry.

    Registered plainly rather than as admin actions, because the audience is
    a per-entry setting and has to be read from the entry the call targets --
    see the module docstring. `_async_authorize` is the guard, and it defaults
    to exactly what an admin action would have done.
    """
    hass.services.async_register(
        DOMAIN, SERVICE_START_INVERTER, _async_start, schema=SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_STOP_INVERTER, _async_stop, schema=SCHEMA
    )
    # Not authorised the way start and stop are: this writes nothing, and the
    # worst a stray call can do is occupy the connection for one diagnosis.
    hass.services.async_register(
        DOMAIN, SERVICE_RUN_DIAGNOSIS, _async_run_diagnosis, schema=SCHEMA
    )
    # Authorised the way start and stop are, under its own permission, and for
    # the same reason: it writes. The route a script can take to what the
    # diagnosis's buttons and mode select start.
    hass.services.async_register(
        DOMAIN,
        SERVICE_RUN_CAPABILITY_TEST,
        _async_run_capability_test,
        schema=CAPABILITY_TEST_SCHEMA,
    )
    # Who may call them: whoever may change this device's settings, since the
    # forced charge's own entities already let them do as much.
    hass.services.async_register(
        DOMAIN, SERVICE_CHARGE_BATTERY, _async_charge_battery, schema=CHARGE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_END_BATTERY_CHARGE, _async_end_battery_charge, schema=SCHEMA
    )


async def _async_charge_battery(call: ServiceCall) -> None:
    """Charge the battery at a power for a while; the inverter ends it.

    External EMS (13050 = 3) with a charge command at that power, under a
    heartbeat (13080) of the duration: when it runs out the inverter returns
    to self-consumption and clears the command itself, so the end does not
    depend on Home Assistant (wiki: register-13080). Only from
    self-consumption, since that is where the inverter falls back to: a house
    in forced mode or VPP would come back to something else than its owner
    set, and an energy manager's External EMS is not self-consumption either.
    Gated to firmware a charge was watched on (`TIMED_CHARGE_CONTROL`).
    """
    entry, device = await _async_timed_charge_entry(call)
    mode = device.field("ems_mode_selection_raw")
    if mode != SELF_CONSUMPTION:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="charge_needs_self_consumption",
            translation_placeholders={"title": entry.title},
        )
    power = call.data[ATTR_POWER]
    seconds = int(call.data[ATTR_DURATION].total_seconds())
    _LOGGER.warning(
        "%s: battery charge at %s W for %s s requested through the %s.%s action "
        "by %s; the inverter returns to self-consumption by itself after it",
        entry.title,
        power,
        seconds,
        DOMAIN,
        SERVICE_CHARGE_BATTERY,
        call.context.user_id or "an automation or script",
    )
    ems = device.component(EMS_COMPONENT)
    # The order watched: power and command before the mode, the heartbeat last.
    await _async_charge_write(
        entry,
        (ems, "battery_forced_charge_discharge_power", power),
        (ems, "battery_forced_charge_discharge_cmd_raw", CHARGE),
        (ems, "ems_mode_selection_raw", EXTERNAL_EMS),
        (device.component(COMPONENT), "ems_heartbeat", seconds),
    )
    entry.runtime_data.timed_charge_until = time.monotonic() + seconds


async def _async_end_battery_charge(call: ServiceCall) -> None:
    """End a running timed charge now: a heartbeat of one second.

    The inverter then does what it does at the end of any: self-consumption,
    the command and its power cleared. Nothing to do where none runs. Only a
    charge this Home Assistant started: External EMS can as well be an energy
    manager's, which a second of heartbeat would knock out of control, and
    nothing on the wire tells the two apart.
    """
    entry, device = await _async_timed_charge_entry(call)
    runtime = entry.runtime_data
    if device.field("ems_mode_selection_raw") != EXTERNAL_EMS:
        runtime.timed_charge_until = None
        return
    until = runtime.timed_charge_until
    if until is None or time.monotonic() >= until:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="charge_not_ours",
            translation_placeholders={"title": entry.title},
        )
    _LOGGER.warning(
        "%s: battery charge ended through the %s.%s action by %s",
        entry.title,
        DOMAIN,
        SERVICE_END_BATTERY_CHARGE,
        call.context.user_id or "an automation or script",
    )
    await _async_charge_write(entry, (device.component(COMPONENT), "ems_heartbeat", 1))
    runtime.timed_charge_until = None


async def _async_timed_charge_entry(
    call: ServiceCall,
) -> tuple[SungrowConfigEntry, Any]:
    """Return the entry and inverter a timed charge may act on, or refuse."""
    entry = _async_entry_for(call.hass, call.data[ATTR_DEVICE_ID])
    _refuse_on_other_devices(entry)
    _refuse_on_string_inverter(entry)
    await async_authorize_control(call.hass, call.context)
    refuse_while_test_writes(entry.runtime_data, entry.title)
    refuse_while_cluster_tested(call.hass, entry)
    runtime = entry.runtime_data
    if Capability.TIMED_CHARGE_CONTROL not in runtime.capabilities:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="timed_charge_unconfirmed",
            translation_placeholders={"title": entry.title},
        )
    return entry, runtime.inverter_coordinator.device


async def _async_charge_write(
    entry: SungrowConfigEntry, *writes: tuple[Any, str, int]
) -> None:
    """Write in order, then refresh what shows the result."""
    try:
        for component, field, value in writes:
            await component.write(field, value)
    except ModbusError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="write_failed",
            translation_placeholders={"entity_id": entry.title, "error": str(err)},
        ) from err
    if (ems := entry.runtime_data.coordinators.get(EMS_COMPONENT)) is not None:
        await ems.async_refresh()


async def async_authorize_control(hass: HomeAssistant, context: Context | None) -> None:
    """Raise unless the caller may change settings: as an entity's control does."""
    if context is None or not context.user_id:
        return
    user = await hass.auth.async_get_user(context.user_id)
    if user is None:
        raise UnknownUser(context=context)
    if not user.is_admin and not user.permissions.access_all_entities(POLICY_CONTROL):
        raise Unauthorized(context=context)


async def _async_run_capability_test(call: ServiceCall) -> None:
    """Run the diagnosis and then the capability test.

    Refuses when a run is already in flight, as the diagnosis action does -- but
    here the reason is stronger than a session count: two runs writing at once
    would restore each other's probe values, and each would then report the
    other's leftovers as a finding.

    Every device's own test, as its *Diagnosis: start* in the extended mode
    starts it: an SG's and an iHomeManager's (`documented_capability_test.py`),
    a wallbox's at its own address, and on a Site every inverter's, one after
    another (`site_diagnosis.py`). A Logger has no test and is refused, and
    forced startup is a hybrid inverter's alone.
    """
    entry = _async_entry_for(call.hass, call.data[ATTR_DEVICE_ID], site=True)
    forced = call.data.get(ATTR_FORCED_STARTUP, False)
    if forced:
        _refuse_forced_startup(entry)
    if entry.data.get(CONF_KIND) == KIND_SITE:
        from .site_diagnosis import site_diagnosis

        _log_capability_test(call, entry)
        # Its own checks of every member, authorisation and answers included.
        await site_diagnosis(call.hass, entry).async_start(
            call.context, DIAGNOSIS_MODE_EXTENDED
        )
        return
    runner = entry.runtime_data.diagnosis
    if not runner.has_capability_test:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="no_capability_test",
            translation_placeholders={"title": entry.title},
        )
    await _async_authorize(call, entry, PERMISSION_CAPABILITY_TEST)
    # The same gate the button has: a run that writes is read against the
    # house it ran in, and a script is no more able to say what the house is
    # than a press is (`testimony.py`). Imported here rather than at the top,
    # because `testimony` is imported by the entities that import this module.
    from .testimony import async_refuse_if_unanswered

    async_refuse_if_unanswered(call.hass, entry)
    refuse_while_cluster_tested(call.hass, entry)
    _log_capability_test(call, entry)
    if not runner.async_start(capability_test=True, forced_startup=forced):
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="diagnosis_already_running"
        )


def _log_capability_test(call: ServiceCall, entry: SungrowConfigEntry) -> None:
    """Say who asked for a run that writes, where somebody will look."""
    _LOGGER.warning(
        "%s: capability test requested through the %s.%s action by %s. It writes to "
        "every control this integration can write to, and puts each one back.",
        entry.title,
        DOMAIN,
        SERVICE_RUN_CAPABILITY_TEST,
        call.context.user_id or "an automation or script",
    )


async def _async_start(call: ServiceCall) -> None:
    """Boot the inverter."""
    await _async_write(call, START, "start")


async def _async_stop(call: ServiceCall) -> None:
    """Shut the inverter down."""
    await _async_write(call, STOP, "stop")


async def _async_run_diagnosis(call: ServiceCall) -> None:
    """Read the inverter and offer the document, as the button does.

    Refuses politely when one is already running: two diagnoses interleaving
    their reads on one serialized connection is what a Sungrow's very small
    session count cannot take. Every device's own, and on a Site every
    inverter's at once, as its *Start all* in the read-only mode.
    """
    entry = _async_entry_for(call.hass, call.data[ATTR_DEVICE_ID], site=True)
    if entry.data.get(CONF_KIND) == KIND_SITE:
        from .site_diagnosis import site_diagnosis

        await site_diagnosis(call.hass, entry).async_start(
            call.context, DIAGNOSIS_MODE_READ_ONLY
        )
        return
    if not entry.runtime_data.diagnosis.async_start():
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="diagnosis_already_running"
        )


async def _async_authorize(
    call: ServiceCall,
    entry: SungrowConfigEntry,
    permission: str = PERMISSION_START_STOP,
) -> None:
    """Raise unless the caller may do this to *this* inverter."""
    await async_authorize(call.hass, call.context, entry, permission)


async def async_authorize(
    hass: HomeAssistant,
    context: Context | None,
    entry: SungrowConfigEntry,
    permission: str,
) -> None:
    """Raise unless whoever is behind `context` may do this to *this* inverter.

    Public because an action is not the only door: the capability test's button
    reaches the same writes, and a button press carries the presser's context
    the way a service call does.

    Follows `homeassistant.helpers.service._async_admin_handler` where the
    cases overlap, deliberately: no user on the context means an automation,
    a script's own trigger or an internal call, which core allows and so does
    this -- the audience setting is about who may click, and an automation is
    the household's own decision expressed in advance.
    """
    if context is None or not context.user_id:
        return

    user = await hass.auth.async_get_user(context.user_id)
    if user is None:
        raise UnknownUser(context=context)
    if user.is_admin:
        return

    permissions = {**DEFAULT_PERMISSIONS, **entry.options.get(CONF_PERMISSIONS, {})}
    if permissions.get(permission) != AUDIENCE_USERS:
        raise Unauthorized(context=context)

    # Opened to users means users who can already change this device, not
    # everyone with a login. A read-only account can read every sensor and
    # change nothing, and stopping the inverter is not the exception to that.
    if not user.permissions.access_all_entities(POLICY_CONTROL):
        raise Unauthorized(context=context)


async def _async_write(call: ServiceCall, value: int, what: str) -> None:
    """Write the start/stop register of the device this call targets."""
    entry = _async_entry_for(call.hass, call.data[ATTR_DEVICE_ID])
    _refuse_on_other_devices(entry)
    _refuse_on_string_inverter(entry)
    await _async_authorize(call, entry)
    # A run that holds the controls may itself have stopped the inverter, and
    # its restore starts it again.
    refuse_while_test_writes(entry.runtime_data, entry.title)
    runtime = entry.runtime_data

    # Logged at warning, not debug. Somebody working out why their inverter
    # stopped overnight should find this without turning anything on first.
    _LOGGER.warning(
        "%s: %s requested through the %s.%s_inverter action by %s",
        entry.title,
        what,
        DOMAIN,
        what,
        call.context.user_id or "an automation or script",
    )
    try:
        await runtime.inverter_coordinator.device.component(COMPONENT).write(
            FIELD, value
        )
    except ModbusError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="start_failed" if what == "start" else "stop_failed",
            translation_placeholders={"device": entry.title, "error": str(err)},
        ) from err
    # Only where the realtime tier is polled: an owner may set it to never.
    if (state := runtime.coordinators.get(STATE_COMPONENT)) is not None:
        await state.async_refresh()


def _refuse_on_string_inverter(entry: SungrowConfigEntry) -> None:
    """Refuse on an SG what writes to registers only a hybrid has."""
    if entry.runtime_data.is_string_inverter:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="not_on_string_inverter",
            translation_placeholders={"title": entry.title},
        )


def _refuse_on_other_devices(entry: SungrowConfigEntry) -> None:
    """Refuse on a wallbox, iHomeManager or Logger entry what only an inverter has."""
    if entry.runtime_data.is_wallbox_only or entry.runtime_data.is_device_only:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_on_wallbox",
            translation_placeholders={"title": entry.title},
        )


def _refuse_forced_startup(entry: SungrowConfigEntry) -> None:
    """Refuse forced startup on anything but one hybrid inverter."""
    if entry.data.get(CONF_KIND) == KIND_SITE or (
        entry.runtime_data.is_wallbox_only or entry.runtime_data.is_device_only
    ):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="forced_startup_hybrid_only",
            translation_placeholders={"title": entry.title},
        )
    _refuse_on_string_inverter(entry)


def _async_entry_for(
    hass: HomeAssistant, device_id: str, *, site: bool = False
) -> SungrowConfigEntry:
    """Return the loaded config entry behind a device id, or explain why not.

    A Site's only where the action has something to do there (`site`).

    Every failure here is the caller's mistake rather than the device's — a
    stale device id in a script that outlived a re-add, most often — so each
    says which one it was.
    """
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="device_not_found",
            translation_placeholders={"device_id": device_id},
        )

    # `config_entry_id`, not `config_entries`: a device belongs to one entry,
    # and the set is a deprecated property over this attribute that core
    # removes in 2027.10. Iterating it logged a warning on every action call.
    entry = hass.config_entries.async_get_entry(device.config_entry_id)
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_a_sungrow_device",
            translation_placeholders={"name": device.name or device_id},
        )
    if entry.data.get(CONF_KIND) == KIND_SITE:
        if site:
            return entry
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_on_site",
            translation_placeholders={"title": entry.title},
        )
    if not hasattr(entry, "runtime_data"):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_loaded",
            translation_placeholders={"title": entry.title},
        )
    return entry
