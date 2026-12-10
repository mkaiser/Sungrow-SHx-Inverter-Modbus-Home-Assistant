"""Config flow for the Sungrow Modbus integration."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from contextlib import suppress
import logging
from typing import Any

from modbus_connection import ModbusError, ModbusTcpParams
import probatio

from homeassistant.components import network
from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import (
    SOURCE_DHCP,
    SOURCE_IGNORE,
    SOURCE_INTEGRATION_DISCOVERY,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import UnknownFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, discovery_flow
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.util import slugify
from sungrow_modbus import (
    MAX_HOSTS,
    NetworkTooLarge,
    SungrowInverter,
    async_hostname,
    async_sweep,
    hosts_in,
    inverter_kind,
    network_names,
    network_of,
)
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE, field_address, read
from sungrow_modbus.discovery import (
    CONCURRENCY,
    IHOMEMANAGER_UNIT,
    TIMEOUT,
    Identity,
    async_identify_unit_247_on,
    async_port_open,
)
from sungrow_modbus.identity import STRING_INVERTER
from sungrow_modbus.network_names import async_mac_prefix
from sungrow_modbus.string_inverter import model_for as string_inverter_model_for
from sungrow_modbus.wallbox import probe_units as wallbox_probe_units
from sungrow_modbus.wallbox.device import SungrowWallbox

from . import cluster, wifi_module
from .config_flow_schemas import (
    NOT_LISTED,
    STEP_USER_DATA_SCHEMA,
    UNIT_247_DATA_SCHEMA,
    WALLBOX_DATA_SCHEMA,
    _described,
    _is_container_bridge,
    _scan_schema,
    cluster_fields,
)
from .const import (
    CLUSTER_ASKED,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_ENTITY_IDS,
    CONF_HOST_TYPED,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    CONF_MODE,
    CONF_NETWORK,
    CONF_TLS,
    CONF_UNIT_ID,
    CONF_WIFI_MODULE,
    DASHBOARD_GUIDE_URL,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DIAGNOSIS_ISSUE_URL,
    DOMAIN,
    ENERGY_DASHBOARD_GUIDE_URL,
    ENTITY_IDS_NEW,
    IDENTIFY_UNITS,
    KIND_IHOMEMANAGER,
    KIND_SITE,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    MODE_DEVICES,
    ROLE_MASTER,
    ROLE_SLAVE,
    SCAN_PORTS,
    UNIT_247_KINDS,
    UNIT_247_PORTS,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
)
from .flow_entity_ids import async_ask_entity_ids, flow_texts
from .links import unit_247_params, wallbox_tls_params
from .migration import (
    async_measured_slot,
    async_plain_slot_taken,
    async_resolve_legacy_slot,
)
from .route import async_direct
from .texts import Texts, async_cached_texts

_LOGGER = logging.getLogger(__name__)

#: Flow context: the address a discovery offers, so a DHCP sighting and an
#: mDNS record of one device make one offer, not two.
CONTEXT_HOST = "discovered_host"

#: The WiFi module step's one field: the inverter entry it belongs to.
CONF_INVERTER = "inverter"


async def _async_local_addresses(hass: HomeAssistant) -> frozenset[str]:
    """Return every IPv4 address this Home Assistant answers on.

    Which is how an address is recognised as a Modbus proxy rather than an
    inverter: a proxy add-on runs on the machine Home Assistant runs on, so
    its address *is* one of these. Nothing else distinguishes it -- a proxy
    forwards the inverter's answers unchanged, serial and register 6100
    included, so over Modbus the two addresses are one device.

    Only an add-on, or a proxy on this machine, is caught. One on a third
    machine is not, and is not guessed at: the cost of being wrong is telling
    somebody their inverter is a proxy.

    Unfiltered, container bridges included, unlike `_async_default_network`:
    a bridge address is a poor thing to *sweep*, but it is still this
    machine, and that is the whole question here.
    """
    return frozenset(
        address["address"]
        for adapter in await network.async_get_adapters(hass)
        if adapter["enabled"]
        for address in adapter["ipv4"]
    )


async def _async_probe(
    hass: HomeAssistant, host: str, port: int, unit_id: int
) -> tuple[SungrowInverter, bool | None, bool | None]:
    """Read the identity, the route and whether a battery is attached, or raise.

    Returns the inverter, whether it answered the direct-only register, and
    whether it reports a battery capacity, so the picker can say how each
    address reaches the machine and, in a house of two, which one is which.
    Two extra reads per inverter found, which is worth it: a house with a
    cable *and* a dongle offers two addresses for one inverter, and they do
    not answer the same registers -- a dongle forwards 1020 of 1510 dumped
    addresses where a cable forwards 1461, and answers 0 where the inverter
    answers "unavailable".

    A config flow has no config entry yet to hang a connection hold on, which
    is what async_get_temporary_unit exists for: it shares a connection that
    is already up, and closes one it opened itself.
    """
    params = ModbusTcpParams(host=host, port=port)
    async with async_get_temporary_unit(hass, params, unit_id) as unit:
        inverter = SungrowInverter(unit)
        await inverter.async_update_identity()
        # No retry here, deliberately: this runs once per candidate address
        # in a /24 sweep, so a retry multiplies the search rather than the
        # certainty. `None` is the honest answer and the prose says so.
        direct = await async_direct(read(unit, DIRECT_ONLY_PROBE))
        # 5639 is the hybrid's register; an SG has no battery to report.
        battery = (
            await _async_has_battery(unit)
            if inverter.serial_number
            and inverter_kind(inverter.device_type_code) != STRING_INVERTER
            else None
        )
    return inverter, direct, battery


def _model_of(inverter: Any) -> str | None:
    """Name what the probe found: a hybrid by its own map, else an SG, or None."""
    return inverter.model or string_inverter_model_for(inverter.device_type_code)


def _kind_data(device_type_code: int | None) -> dict[str, str]:
    """Return what the entry records about the inverter's kind.

    Nothing for a hybrid, so every entry made before SGs existed already
    reads as one; `CONF_KIND` for an SG, which setup reads to pick its map.
    """
    if inverter_kind(device_type_code) == STRING_INVERTER:
        return {CONF_KIND: KIND_STRING_INVERTER}
    return {}


async def _async_inverter_row(
    inverter: SungrowInverter,
    host: str,
    port: int,
    unit_id: int,
    *,
    direct: bool | None,
    battery: bool | None,
) -> dict[str, Any]:
    """Return what the picker needs of an inverter that answered here."""
    return {
        CONF_HOST: host,
        CONF_PORT: port,
        CONF_UNIT_ID: unit_id,
        "serial": inverter.serial_number,
        "model": _model_of(inverter),
        "kind": _kind_data(inverter.device_type_code),
        "hostname": await async_hostname(host),
        # Asked after the identity read, never before: an ARP entry exists
        # only once this machine has talked to the address.
        # `network_records.py` asks it the same way for the diagnosis.
        "mac_prefix": await async_mac_prefix(host),
        "direct": direct,
        "battery": battery,
        # Rebuilt by `_described`, which is the only place that knows whether
        # this address shares a serial with another.
        "label": "",
    }


async def _async_has_battery(unit: Any) -> bool | None:
    """Return whether the inverter reports a battery capacity, if it answers.

    The one role signal a WiNet-S forwards. At a measured cluster the master
    reads 960 at 5639 and the slave 0, on the cable and through the dongle
    alike, where the device address -- the real signal -- is hidden by the
    dongle. It says what a machine *has*, not what it *is*, so the picker
    calls anything built on it an inference. 0 and 0xFFFF are both "none":
    a slave answers zeros for hardware it lacks, a lone inverter answers
    unavailable.
    """
    try:
        (word,) = await read(unit, field_address("battery_capacity_high_precision"))
    except (ModbusError, HomeAssistantError):
        return None
    return word not in (0, 0xFFFF)


#: What a connection is, in an entry's data: the address, the port and the
#: Modbus unit. Everything else in `data` belongs to the inverter.
ENDPOINT = (CONF_HOST, CONF_PORT, CONF_UNIT_ID)


def _endpoint(data: Mapping[str, Any]) -> dict[str, Any]:
    """Return the connection part of an entry's data, or of a probe's."""
    return {key: data.get(key) for key in ENDPOINT}


def _where(data: Mapping[str, Any], texts: Texts) -> str:
    """Say where an endpoint is, the way the user typed it."""
    return texts(
        "endpoint",
        host=data.get(CONF_HOST),
        port=data.get(CONF_PORT),
        unit=data.get(CONF_UNIT_ID),
    )


def _loses_wallbox(entry: ConfigEntry, direct: bool | None) -> bool:
    """Whether moving to a direct path leaves a dongle-read wallbox behind."""
    if direct is not True:
        return False
    runtime = getattr(entry, "runtime_data", None)
    return getattr(runtime, "wallbox", None) is not None


#: Every port a sweep looks on: the inverter's two, the other two an
#: iHomeManager or a Logger may serve unit 247 on, and 516, where a wallbox
#: or a Logger speaks Modbus inside TLS. A port is only a TCP connect here;
#: what answers is asked afterwards.
SWEEP_PORTS: tuple[int, ...] = tuple(
    sorted({*SCAN_PORTS, *UNIT_247_PORTS, WALLBOX_TLS_PORT})
)

#: The picker's value for a wallbox, so it cannot collide with an inverter's
#: address.
WALLBOX_PREFIX = "wallbox:"

#: The picker's value for an iHomeManager or Logger: `unit247:<host>:<port>`.
UNIT_247_PREFIX = "unit247:"

#: What a search's leftover offer holds (`_async_offer_the_rest`).
DEVICE_INVERTER = "inverter"
DEVICE_WALLBOX = "wallbox"
DEVICE_UNIT_247 = "unit_247"


async def _async_probe_unit_247(
    hass: HomeAssistant, host: str, port: int, *, tls: bool
) -> Identity | None:
    """Return the iHomeManager or Logger answering unit 247 here, or None.

    One read of the type code at input 8000 (two for an iHomeManager), through
    a temporary unit: an iHomeManager takes one TCP connection per port, so
    a shared one is the only polite way to ask. Anything else answering at
    247 -- a type code nobody has documented -- is not offered: there is no
    map to diagnose it with.
    """
    try:
        async with async_get_temporary_unit(
            hass, unit_247_params(host, port, tls=tls), IHOMEMANAGER_UNIT
        ) as unit:
            found = await async_identify_unit_247_on(unit)
    except (ModbusError, TimeoutError, OSError, HomeAssistantError) as err:
        _LOGGER.debug("nothing at unit 247 on %s:%s: %s", host, port, err)
        return None
    if found is None or found.kind not in UNIT_247_KINDS:
        return None
    return found


async def _async_unit_247_row(
    who: Identity, host: str, port: int, *, tls: bool, texts: Texts
) -> dict[str, Any]:
    """Return what the picker and the entry need of an iHomeManager or Logger."""
    hostname = await async_hostname(host)
    model = (who.model or str(who.kind)).removeprefix("a ")
    label = texts("row_unit_247_at", model=model, host=hostname or host, port=port)
    if who.kind != KIND_IHOMEMANAGER:
        label += " " + texts("row_diagnosis_only")
    return {
        CONF_HOST: host,
        CONF_PORT: port,
        CONF_TLS: tls,
        CONF_KIND: who.kind,
        "model": model,
        "label": label,
    }


async def _async_probe_wallbox(
    hass: HomeAssistant, host: str
) -> tuple[str, str] | None:
    """Return a wallbox's model and own serial at this address, or None.

    Over TLS at unit 248, the way setup reads it: a model *name* first, as
    the options flow's check does, then the serial, because an entry of its
    own is identified by nothing else. A wallbox that names itself and will
    not give a serial is not offered. A failed read is no answer, never a
    refusal.
    """
    try:
        async with async_get_temporary_unit(
            hass, wallbox_tls_params(host), WALLBOX_TLS_UNIT
        ) as unit:
            if (
                await wallbox_probe_units(lambda _unit_id: unit, (WALLBOX_TLS_UNIT,))
                is None
            ):
                return None
            device = SungrowWallbox(unit, WALLBOX_TLS_UNIT)
            await device.async_update(only=("wallbox_identity",))
            serial = await device.async_read_serial()
            model = device.model
    except (ModbusError, TimeoutError, OSError, HomeAssistantError) as err:
        _LOGGER.debug("no wallbox over TLS at %s: %s", host, err)
        return None
    if serial is None:
        _LOGGER.debug("a wallbox at %s named itself but gave no serial", host)
        return None
    return model or "Sungrow wallbox", serial


class SungrowConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a Sungrow Modbus config flow."""

    VERSION = 1
    #: 2 names the diagnosis and the capability test, 3 takes the wallbox
    #: options from an inverter entry: `entry_migration.py`.
    MINOR_VERSION = 4

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow, which is where diagnostics are turned up."""
        from .options_flow import SungrowOptionsFlow

        return SungrowOptionsFlow()

    def __init__(self) -> None:
        """Start with no connection details and no id choice."""
        self._data: dict[str, Any] = {}
        self._title = DEFAULT_NAME
        self._found: dict[str, dict[str, Any]] = {}
        #: Wallboxes the sweep found at their own address, by host. Kept apart
        #: from `_found`, which is inverters: a wallbox has no inverter
        #: serial, no role and no path to describe.
        self._wallboxes: dict[str, dict[str, Any]] = {}
        #: iHomeManagers and Loggers the sweep found, by `host:port`.
        self._unit_247: dict[str, dict[str, Any]] = {}
        self._searched = ""
        #: Every range swept in this flow, so the picker can stop offering
        #: one that already found nothing and the form can say what was
        #: covered. A user on their third attempt otherwise has no idea.
        self._tried: list[str] = []
        self._candidates = 0
        #: The sweep in flight, so the progress step can wait on it. A sweep
        #: of a quiet /24 spends its whole time on connect timeouts, which is
        #: exactly when a silent dialog looks broken.
        self._sweep_task: asyncio.Task[None] | None = None
        #: What the sweep is doing, rendered under the bar. Held here rather
        #: than passed, because the progress step is re-entered to show it
        #: and has no other way to know.
        self._stage = ""
        self._role: str | None = None
        #: Whether the user was asked for a name and gave one.
        self._named = False
        #: How many distinct inverters the search found, by serial. Decides
        #: whether the name is worth asking about at all.
        self._others = 1
        #: What this entry is for. Decided in the first step, because it
        #: decides whether the migration question is asked at all.
        self._mode = MODE_DEVICES
        #: The entry to move, the endpoint to move it to, and whether that
        #: endpoint is the inverter's own LAN port -- set when this flow finds
        #: an inverter that is already set up somewhere else.
        self._move: tuple[ConfigEntry, dict[str, Any], bool | None] | None = None
        #: The owner's answer about the master/slave cluster this inverter is
        #: in, as `cluster.py` stores it.
        self._cluster: cluster.Record | None = None
        #: What an mDNS record announced: host, kind, model and the serial it
        #: named, if any. A hint until the device answers over Modbus.
        self._discovered: dict[str, Any] = {}
        #: A RAK WiFi module DHCP saw: host, MAC and hostname, until the owner
        #: says which inverter it belongs to.
        self._wifi_module: dict[str, Any] = {}
        #: What a search handed this flow to offer: one device it found and
        #: the owner did not pick (`_async_offer_the_rest`).
        self._offered: dict[str, Any] = {}

    async def _async_take_unique_id(self, unique_id: str) -> None:
        """Set the flow's unique id, ahead of any card offering the same device.

        A flow the owner started from *Add integration* goes on past a
        discovery card waiting for the same device -- a WiNet-S announcing the
        inverter, a search's offer -- instead of ending in "already in
        progress": the owner asked for this device now, and the card is only
        an offer. Home Assistant drops the card itself once this flow creates
        the entry. A card's own flow keeps the default and gives way to
        whichever flow holds the device first.
        """
        await self.async_set_unique_id(
            unique_id, raise_on_progress=self.source != SOURCE_USER
        )

    async def _async_claim(
        self, serial: str, endpoint: Mapping[str, Any], direct: bool | None
    ) -> ConfigFlowResult | None:
        """Take this inverter for the flow, or offer to move its entry here.

        The serial is the unique id, so one inverter is never set up twice.
        Found again at the **same** endpoint, that is the end of it. Found at
        another -- its own LAN port after a dongle, a new address -- it is the
        owner's choice which path to use, and moving the entry keeps every
        entity id and all of their history: they belong to the inverter, not
        to the address it was reached through.

        **An ignored card is no entry to move.** It holds no endpoint and is
        never set up, so moving it would end the flow with nothing running.
        The owner's own flow goes on and creates the entry, which Home
        Assistant puts in the ignored one's place; a discovery leaves it
        ignored.
        """
        await self._async_take_unique_id(serial)
        existing = self.hass.config_entries.async_entry_for_domain_unique_id(
            DOMAIN, serial
        )
        if existing is not None and existing.source == SOURCE_IGNORE:
            self._abort_if_unique_id_configured()
            return None
        if existing is None:
            return None
        if _endpoint(existing.data) == _endpoint(endpoint):
            return self.async_abort(reason="already_configured")
        self._move = (existing, _endpoint(endpoint), direct)
        return await self.async_step_move()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Point this entry at another connection to the same inverter.

        Somebody lays a cable to the inverter that was reached through its
        WiNet-S, or the router hands it a new address. The probe is the
        config flow's, and it has to find **this** inverter there: another
        serial is another machine, and switching to it would hand one
        inverter's entities, history and settings to a different one.
        """
        entry = self._get_reconfigure_entry()
        if entry.data.get(CONF_KIND) == KIND_WALLBOX:
            return await self.async_step_reconfigure_wallbox()
        if entry.data.get(CONF_KIND) in UNIT_247_KINDS:
            return await self.async_step_reconfigure_unit_247()
        if entry.data.get(CONF_KIND) == KIND_SITE:
            return self.async_abort(reason="site_entry")
        errors: dict[str, str] = {}
        texts = await flow_texts(self)
        placeholders: dict[str, str] = {
            "current": _where(entry.data, texts),
            "error": "",
        }
        if user_input is not None:
            try:
                inverter, direct, _battery = await _async_probe(
                    self.hass,
                    user_input[CONF_HOST],
                    user_input[CONF_PORT],
                    user_input[CONF_UNIT_ID],
                )
            except (ModbusError, HomeAssistantError) as err:
                errors["base"] = "cannot_connect"
                placeholders["error"] = str(err)
            else:
                if inverter.serial_number is None:
                    errors["base"] = "no_serial_number"
                elif inverter.serial_number != entry.unique_id:
                    return self.async_abort(
                        reason="wrong_device",
                        description_placeholders={
                            "title": entry.title,
                            "model": _model_of(inverter) or DEFAULT_NAME,
                        },
                    )
                elif _endpoint(user_input) == _endpoint(entry.data):
                    return self.async_abort(reason="connection_unchanged")
                else:
                    self._move = (entry, _endpoint(user_input), direct)
                    return await self.async_step_move()
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_DATA_SCHEMA, user_input or _endpoint(entry.data)
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_reconfigure_unit_247(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Point an iHomeManager's or a Logger's entry at another address or port.

        An iHomeManager takes one connection per port, so another client can
        take the port an entry was made on. Neither device documents a serial,
        so all that can be checked is that the same **kind** answers there,
        and the form says so. The entry keeps its unique id, the place it was
        first found: its entities and its device are keyed by it, and a new
        one would detach their history.
        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host, port = user_input[CONF_HOST], user_input[CONF_PORT]
            if (host, port) == (entry.data[CONF_HOST], entry.data[CONF_PORT]):
                return self.async_abort(reason="connection_unchanged")
            self._async_abort_entries_match(
                {CONF_HOST: host, CONF_PORT: port, CONF_KIND: entry.data[CONF_KIND]}
            )
            tls = port == WALLBOX_TLS_PORT
            who = await _async_probe_unit_247(self.hass, host, port, tls=tls)
            if who is not None and who.kind == entry.data[CONF_KIND]:
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={
                        **entry.data,
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_TLS: tls,
                    },
                )
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(
                    reason="connection_moved",
                    description_placeholders={"title": entry.title},
                )
            errors["base"] = "unit_247_not_there"
        return self.async_show_form(
            step_id="reconfigure_unit_247",
            data_schema=self.add_suggested_values_to_schema(
                UNIT_247_DATA_SCHEMA, user_input or entry.data
            ),
            errors=errors,
            description_placeholders={
                "title": entry.title,
                "host": entry.data[CONF_HOST],
                "port": str(entry.data[CONF_PORT]),
            },
        )

    async def async_step_reconfigure_wallbox(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Point a wallbox's entry at another of its addresses.

        Its serial has to be the entry's. From here on the address is the
        owner's choice (`CONF_HOST_TYPED`), also where it is the one the
        entry already uses.
        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST]
            data = {**entry.data, CONF_HOST: host, CONF_HOST_TYPED: True}
            if host == entry.data[CONF_HOST]:
                self.hass.config_entries.async_update_entry(entry, data=data)
                return self.async_abort(reason="connection_unchanged")
            wallbox = await _async_probe_wallbox(self.hass, host)
            if wallbox is not None:
                placeholders = {"title": entry.title}
                if wallbox[1] != entry.unique_id:
                    return self.async_abort(
                        reason="wrong_wallbox", description_placeholders=placeholders
                    )
                self.hass.config_entries.async_update_entry(entry, data=data)
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(
                    reason="connection_moved", description_placeholders=placeholders
                )
            errors["base"] = "wallbox_not_there"
        return self.async_show_form(
            step_id="reconfigure_wallbox",
            data_schema=self.add_suggested_values_to_schema(
                WALLBOX_DATA_SCHEMA, user_input or entry.data
            ),
            errors=errors,
            description_placeholders={
                "title": entry.title,
                "host": entry.data[CONF_HOST],
            },
        )

    async def async_step_move(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say what moving the entry changes, and move it when confirmed.

        Sub-devices are found again on the new endpoint at the reload. The
        SBR follows by itself -- unit 200 on a cable, 2 through a dongle --
        but a wallbox the dongle was carrying is not reachable through the
        inverter's own LAN port, so that is said before, not discovered
        after. The owner's transport answer for the diagnosis described the old
        path, so it goes.

        **Leaving a Modbus proxy is said too.** This step is where a DHCP
        sighting of an inverter that is already set up *through* a proxy
        arrives: the sighting carries the inverter's own address, which no
        check before here can match against the proxy's, so the offer looks
        like any other new path. Accepting it takes the entry off the proxy
        and onto the inverter's scarce sessions, which is a real change and
        not one anybody would infer from two addresses.
        """
        assert self._move is not None
        entry, endpoint, direct = self._move
        if user_input is not None:
            options = {
                key: value
                for key, value in entry.options.items()
                if key != CONF_DIAGNOSIS_TRANSPORT
            }
            loaded = entry.state is ConfigEntryState.LOADED
            self.hass.config_entries.async_update_entry(
                entry, data={**entry.data, **endpoint}, options=options
            )
            if not loaded:
                # The update listener reloads a loaded entry. One whose old
                # address had stopped answering never got that far, and is
                # the usual reason somebody is here.
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_abort(
                reason="connection_moved",
                description_placeholders={"title": entry.title},
            )
        texts = await flow_texts(self)
        local = await _async_local_addresses(self.hass)
        leaves_proxy = (
            entry.data.get(CONF_HOST) in local and endpoint.get(CONF_HOST) not in local
        )
        return self.async_show_form(
            step_id="move",
            description_placeholders={
                "title": entry.title,
                "old": _where(entry.data, texts),
                "new": _where(endpoint, texts),
                "wallbox": (
                    "\n\n" + texts("wallbox_lost")
                    if _loses_wallbox(entry, direct)
                    else ""
                ),
                "proxy": "\n\n" + texts("proxy_left") if leaves_proxy else "",
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start the only setup there is: find the inverter, then set it up.

        No question about what the entry is for: every entry carries the
        diagnosis and the capability test on its own device page, so somebody
        who came to send a reading gets the same entry as everybody else.

        What follows is the wiring (search or type an address), the device,
        and then the one question that is genuinely a decision: whether to
        take over `modbus_sungrow.yaml`'s entity ids. That one is asked only
        where there is something to take over.
        """
        self._mode = MODE_DEVICES
        return await self.async_step_find()

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        """Offer a WiNet-S or a wallbox that announced itself over mDNS.

        Both advertise `_http._tcp` with a TXT record naming the device and
        its serial; a dongle's also names the inverter behind it (wiki: *Does
        a WiNet-S advertise over mDNS?*). The record decides only whether to
        **offer**: nothing Modbus is read here, because this runs at every
        start for every announcing device, and a Sungrow grants very few
        sessions. Anything already set up -- by the serial the record names,
        or by its address -- is left alone. What the device is, is decided
        when the owner confirms, by what answers over Modbus.

        An inverter on its own LAN port announces nothing, and is still found
        by the search.
        """
        advert = network_names.Advert(
            instance=network_names.instance_of(
                discovery_info.name, discovery_info.type
            ),
            service_type=discovery_info.type,
            port=discovery_info.port,
            server=discovery_info.hostname,
            addresses=tuple(str(address) for address in discovery_info.ip_addresses),
            properties=network_names.text_properties(discovery_info.properties),
        )
        host = discovery_info.host
        if advert.kind == "dongle":
            named = advert.inverter
        elif advert.kind == "wallbox":
            named = advert.board
        else:
            named = None
        if not advert.is_sungrow or named is None:
            # A dongle naming no inverter has nothing behind it to set up.
            return self.async_abort(reason="not_supported")
        self._async_abort_entries_match({CONF_HOST: host})
        self.context[CONTEXT_HOST] = host  # type: ignore[literal-required]
        if named.serial:
            await self.async_set_unique_id(named.serial)
            # A wallbox's entry is its own address, so it follows a new one,
            # unless its owner typed the address: one on LAN and WLAN may
            # announce the other. An inverter's may be its LAN port while the
            # dongle announces it: never moved from here, only left alone.
            follows = advert.kind == "wallbox" and not any(
                entry.unique_id == named.serial and entry.data.get(CONF_HOST_TYPED)
                for entry in self._async_current_entries()
            )
            self._abort_if_unique_id_configured(
                updates={CONF_HOST: host} if follows else None
            )
        model = named.model or (
            "Sungrow wallbox" if advert.kind == "wallbox" else DEFAULT_NAME
        )
        board = advert.board
        self._discovered = {
            CONF_HOST: host,
            "kind": advert.kind,
            "model": model,
            "via": (board.model if board else None) or advert.instance,
        }
        self.context["title_placeholders"] = {"name": f"{model} ({host})"}
        # The record names more than a DHCP sighting of the same address did:
        # one offer, this one.
        for flow in self._async_in_progress(include_uninitialized=True):
            if (
                flow["context"].get(CONTEXT_HOST) == host
                and flow["context"].get("source") == SOURCE_DHCP
            ):
                self.hass.config_entries.flow.async_abort(flow["flow_id"])
        return await self.async_step_discovery_confirm()

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> ConfigFlowResult:
        """Offer a Sungrow network port, or link a RAK WiFi module, seen by DHCP.

        A Sungrow port (`wifi_module.SUNGROW_MAC_PREFIX`) is offered as the
        zeroconf step offers a dongle: nothing read until the owner confirms,
        anything set up at that address left alone, and identified over
        Modbus once confirmed. An inverter's own LAN port announces nothing
        over mDNS, so this is how Home Assistant notices one by itself -- if
        it asks the router for its address; a fixed address is never seen.

        A RAK WiFi module is not a Modbus device; the owner is asked which
        inverter it is plugged into (`async_step_wifi_module`).
        """
        host = discovery_info.ip
        if wifi_module.is_rak_module(discovery_info.hostname):
            return await self._async_wifi_module_seen(
                host, discovery_info.macaddress, discovery_info.hostname
            )
        if not wifi_module.is_sungrow_mac(discovery_info.macaddress):
            return self.async_abort(reason="not_supported")
        self._async_abort_entries_match({CONF_HOST: host})
        for flow in self._async_in_progress(include_uninitialized=True):
            if flow["context"].get(CONTEXT_HOST) == host:
                return self.async_abort(reason="already_in_progress")
        self.context[CONTEXT_HOST] = host  # type: ignore[literal-required]
        # Until the serial is read: lets the owner ignore this one device.
        await self.async_set_unique_id(
            f"dhcp-{dr.format_mac(discovery_info.macaddress)}"
        )
        self._abort_if_unique_id_configured()
        self._discovered = {
            CONF_HOST: host,
            "kind": "inverter",
            "model": DEFAULT_NAME,
            "via": None,
        }
        self.context["title_placeholders"] = {"name": f"Sungrow ({host})"}
        return await self.async_step_dhcp_confirm()

    async def async_step_dhcp_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask before connecting to a Sungrow port DHCP saw, then identify it."""
        host = self._discovered[CONF_HOST]
        if user_input is None:
            self._set_confirm_only()
            return self.async_show_form(
                step_id="dhcp_confirm", description_placeholders={"host": host}
            )
        return await self._async_identify_discovered(host)

    async def _async_wifi_module_seen(
        self, host: str, mac: str, hostname: str
    ) -> ConfigFlowResult:
        """Follow a linked module to its new address, or ask whom a new one serves."""
        await self.async_set_unique_id(
            f"{wifi_module.IDENTIFIER_PREFIX}{dr.format_mac(mac)}"
        )
        self._abort_if_unique_id_configured()
        entries = self._async_current_entries(include_ignore=False)
        if (linked := wifi_module.linked_to(entries, mac)) is not None:
            module = linked.data[CONF_WIFI_MODULE]
            if module.get(CONF_HOST) != host:
                # The device page's link follows; nothing reloads.
                self.hass.config_entries.async_update_entry(
                    linked,
                    data={**linked.data, CONF_WIFI_MODULE: {**module, CONF_HOST: host}},
                )
                wifi_module.async_refresh(self.hass, linked)
            return self.async_abort(reason="already_configured")
        if not wifi_module.inverter_entries(entries):
            return self.async_abort(
                reason="wifi_module_no_inverter",
                description_placeholders={"host": host},
            )
        self._wifi_module = {
            CONF_HOST: host,
            wifi_module.MAC: dr.format_mac(mac),
            wifi_module.HOSTNAME: hostname,
        }
        self.context["title_placeholders"] = {"name": f"WiFi module ({host})"}
        return await self.async_step_wifi_module()

    async def async_step_wifi_module(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which inverter a RAK WiFi module is plugged into, and link it there.

        Only the owner knows: the inverter does not report the module over
        Modbus. Linking stores it on that inverter's entry and shows the module
        under the inverter, with a link to its web page; nothing reloads.
        Closing the dialog links nothing; *Ignore* stops the offer.
        """
        module = self._wifi_module
        inverters = wifi_module.inverter_entries(
            self._async_current_entries(include_ignore=False)
        )
        if user_input is not None:
            entry = next(
                (e for e in inverters if e.entry_id == user_input[CONF_INVERTER]),
                None,
            )
            if entry is None:
                return self.async_abort(reason="not_supported")
            self.hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_WIFI_MODULE: module}
            )
            wifi_module.async_refresh(self.hass, entry)
            return self.async_abort(
                reason="wifi_module_linked",
                description_placeholders={"title": entry.title},
            )
        return self.async_show_form(
            step_id="wifi_module",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_INVERTER, default=inverters[0].entry_id
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(value=e.entry_id, label=e.title)
                                for e in inverters
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
            description_placeholders={
                "host": module[CONF_HOST],
                "hostname": module[wifi_module.HOSTNAME],
                "url": wifi_module.web_page(module),
            },
        )

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask before connecting, then identify over Modbus as the search does.

        From here on it is the search's path: an inverter goes through `pick`,
        with its naming, its move offer and the entity id question; a wallbox
        gets its own entry by its own serial.
        """
        found = self._discovered
        host = found[CONF_HOST]
        if user_input is None:
            self._set_confirm_only()
            return self.async_show_form(
                step_id="discovery_confirm",
                description_placeholders={
                    "model": found["model"],
                    "host": host,
                    "via": found["via"],
                },
            )
        self._mode = MODE_DEVICES
        if found["kind"] == "wallbox":
            if (wallbox := await _async_probe_wallbox(self.hass, host)) is None:
                return self.async_abort(
                    reason="not_identified", description_placeholders={"host": host}
                )
            model, serial = wallbox
            self._wallboxes = {
                host: {
                    CONF_HOST: host,
                    "model": model,
                    "serial": serial,
                    "label": (await flow_texts(self))(
                        "row_wallbox_at", model=model, host=host
                    ),
                }
            }
            return await self._async_add_wallbox(host)
        return await self._async_identify_discovered(host)

    async def _async_identify_discovered(self, host: str) -> ConfigFlowResult:
        """Identify a discovered inverter over Modbus, then take the search's path."""
        self._mode = MODE_DEVICES
        self._found = await self._async_identify([(host, DEFAULT_PORT)])
        if host not in self._found:
            return self.async_abort(
                reason="not_identified", description_placeholders={"host": host}
            )
        return await self.async_step_pick({CONF_HOST: host})

    async def async_step_find(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to look for the inverter, or to be told where it is.

        Searching first, because the question this flow opens with -- what is
        the inverter's IP address -- is one many users cannot answer without
        going to look at their router.
        """
        return self.async_show_menu(step_id="find", menu_options=["search", "manual"])

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the range to sweep, and start the sweep once it parses.

        The sweep itself, and why an open port is not an inverter, is
        `_async_sweep_and_identify`.
        """
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            self._searched = user_input[CONF_NETWORK]
            try:
                # Validated here rather than inside the task, so a typed
                # range that cannot be parsed comes straight back to this
                # form. A progress step that appeared for a second and
                # returned an error would be a worse way to say the same
                # thing.
                hosts_in(self._searched)
            # `NetworkTooLarge` subclasses `ValueError`, so this order is not
            # cosmetic: catching the general one first turns "that is 16
            # million addresses" into "that is not a network", which is both
            # wrong and unhelpful.
            except NetworkTooLarge as err:
                errors["base"] = "network_too_large"
                placeholders["hosts"] = str(err.hosts)
                placeholders["limit"] = str(MAX_HOSTS)
            except ValueError as err:
                errors[CONF_NETWORK] = "invalid_network"
                placeholders["error"] = str(err)
            else:
                if self._searched not in self._tried:
                    self._tried.append(self._searched)
                return await self.async_step_searching()

        own = await self._async_default_network()
        # After a search that found nothing the field is empty, because any
        # range filled in there would be a guess.
        network = "" if self._tried else own
        if errors:
            # Mistyped: correcting it beats typing it again.
            network = self._searched
        texts = await flow_texts(self)
        return self.async_show_form(
            step_id="search",
            data_schema=_scan_schema(network),
            errors=errors,
            description_placeholders={
                **placeholders,
                # Says whether the field was prefilled from a real adapter or
                # left empty because nothing usable was found. Without this a
                # blank box looks like a bug rather than an honest answer.
                "detected": (
                    texts("search_already_tried", tried=", ".join(self._tried))
                    if self._tried
                    else texts("search_prefilled")
                    if own
                    else texts("search_not_detected")
                ),
            },
            last_step=False,
        )

    async def async_step_searching(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sweep, with a bar, because a quiet network is slow and silent.

        Every address with nothing listening costs the full connect timeout,
        so the sweep of a /24 spends most of its time proving absences. That
        is exactly when somebody wonders whether it has hung.

        The bar is driven by addresses settled rather than by time: how long
        a sweep takes depends on how many addresses are quiet, which is the
        thing nobody knows in advance.
        """
        if self._sweep_task is None:
            self._sweep_task = self.hass.async_create_task(
                self._async_sweep_and_identify(), eager_start=False
            )

        if not self._sweep_task.done():
            return self.async_show_progress(
                step_id="searching",
                progress_action="searching",
                progress_task=self._sweep_task,
                description_placeholders={
                    "network": self._searched,
                    "stage": self._stage,
                },
            )

        self._sweep_task = None
        return self.async_show_progress_done(
            next_step_id=(
                "pick"
                if self._found or self._wallboxes or self._unit_247
                else "nothing_found"
            )
        )

    async def _async_sweep_and_identify(self) -> None:
        """Look on every port this project knows, and ask what answered.

        Both passes matter, and the second is the one that decides: an open
        port 502 is not a Modbus device. A sweep of the maintainer's own LAN
        turned up a gateway that accepts the connection and echoes bytes
        back, so nothing is called an inverter until it has answered a read
        of its device type register.
        """
        texts = await flow_texts(self)
        candidates: list[tuple[str, int]] = []
        addresses = len(hosts_in(self._searched))
        settled = 0

        # **Two phases, one bar.** Counting only the sweep would leave the
        # bar at 100% while identification runs, which on a real /24 is
        # about 45 silent seconds: every candidate that is not a Sungrow
        # costs one Modbus read per unit id in `IDENTIFY_UNITS`, each with
        # its own timeout, before it can be ruled out.
        #
        # Weighted rather than counted, because the two phases are not the
        # same size and the number of candidates is unknown until the first
        # one ends. A connect timeout is 1 second and concurrent; a refused
        # identification is five sequential reads.
        sweeping = 0.7

        def _sweep_progress(done: int, _of: int) -> None:
            self.async_update_progress(
                sweeping * (settled + done) / (addresses * len(SWEEP_PORTS))
            )

        for port in SWEEP_PORTS:
            found = await async_sweep(
                self._searched, port=port, on_progress=_sweep_progress
            )
            # The one line that makes a failed search diagnosable afterwards:
            # which network was swept, on which port, and what answered --
            # the first thing anybody would ask, and the one thing that
            # cannot be recovered from the dialog.
            _LOGGER.debug(
                "Swept %s on port %s: %s answered",
                self._searched,
                port,
                ", ".join(found) or "nothing",
            )
            candidates.extend((host, port) for host in found)
            settled += addresses
            self._set_stage(
                texts(
                    "search_checked",
                    settled=settled,
                    total=addresses * len(SWEEP_PORTS),
                    answered=len({host for host, _ in candidates}),
                )
            )

        # **A sweep that found nothing gets one slower second chance**, and
        # this is not defensive programming -- it is a measured failure.
        #
        # `async_port_open` gives each address one connect and `wait_for`
        # measures wall clock, so an address is ruled out on a stopwatch
        # rather than on an answer. With 64 sockets in flight and a one
        # second budget, anything that slows the event loop takes the budget
        # away from connects that would have completed in six milliseconds.
        # Measured here: under an asyncio debug-mode loop -- which is exactly
        # what `hass --debug` runs -- a sweep of a /24 holding two live
        # inverters reported **nothing at all**, three runs out of three,
        # while the same sweep on a normal loop found both every time. A
        # Raspberry Pi doing something else is the same shape of problem.
        #
        # Retried only when *nothing* answered, because that is both the
        # cheapest moment to spend the time -- the alternative is telling
        # somebody their inverter does not exist -- and the case where a
        # false absence does the most damage. Half the concurrency and twice
        # the timeout, which was enough for three runs out of three under the
        # same debug loop that failed three out of three at the defaults.
        if not candidates:
            self._set_stage(texts("search_retry"))
            for port in SWEEP_PORTS:
                found = await async_sweep(
                    self._searched,
                    port=port,
                    concurrency=max(1, CONCURRENCY // 2),
                    timeout=TIMEOUT * 2,
                )
                _LOGGER.debug(
                    "Re-swept %s on port %s slowly: %s answered",
                    self._searched,
                    port,
                    ", ".join(found) or "nothing",
                )
                candidates.extend((host, port) for host in found)

        # Addresses, not address-and-port pairs. One device answering on
        # both 502 and 503 is one thing that answered, and telling somebody
        # "2 answered but none was a Sungrow" when there is one box on their
        # wall is a worse lie than saying nothing.
        self._candidates = len({host for host, _ in candidates})
        wallbox_hosts = sorted(
            {host for host, port in candidates if port == WALLBOX_TLS_PORT}
        )
        unit_247_candidates = sorted(
            (h, p) for h, p in candidates if p in UNIT_247_PORTS
        )
        # Every port that answered at an address, for the stage line: the
        # identification itself only asks 502 and 503, but what the dialog
        # reports is what this address has open, which is what somebody
        # looking at their own network wants to compare against.
        open_ports: dict[str, list[int]] = {}
        for host, port in candidates:
            open_ports.setdefault(host, []).append(port)
        candidates = [(h, p) for h, p in candidates if p in SCAN_PORTS]

        def _identifying(host: str, index: int, of: int) -> None:
            self.async_update_progress(sweeping + (1 - sweeping) * (index - 1) / of)
            self._set_stage(
                texts(
                    "search_asking",
                    host=host,
                    index=index,
                    of=of,
                    ports=", ".join(str(p) for p in sorted(set(open_ports[host]))),
                )
            )

        self._found = await self._async_identify(candidates, on_candidate=_identifying)
        self._wallboxes = {}
        for host in wallbox_hosts:
            if (wallbox := await _async_probe_wallbox(self.hass, host)) is None:
                continue
            model, serial = wallbox
            hostname = await async_hostname(host)
            self._wallboxes[host] = {
                CONF_HOST: host,
                "model": model,
                "serial": serial,
                "label": texts("row_wallbox_at", model=model, host=hostname or host),
            }
        _LOGGER.debug(
            "Identified %s wallbox(es) on %s: %s",
            len(self._wallboxes),
            self._searched,
            ", ".join(sorted(self._wallboxes)) or "none",
        )
        # Unit 247 last: on a plain port wherever one was open, and over TLS
        # on 516 wherever no wallbox answered there -- a current Logger1000
        # opens only 516. One device per address: an iHomeManager may answer
        # on more than one port, and the first is enough.
        self._unit_247 = {}
        tls_hosts = [h for h in wallbox_hosts if h not in self._wallboxes]
        tried = [(h, p, False) for h, p in unit_247_candidates]
        tried += [(h, WALLBOX_TLS_PORT, True) for h in tls_hosts]
        seen: set[str] = set()
        for host, port, tls in tried:
            if host in seen:
                continue
            if (
                who := await _async_probe_unit_247(self.hass, host, port, tls=tls)
            ) is None:
                continue
            seen.add(host)
            self._unit_247[f"{host}:{port}"] = await _async_unit_247_row(
                who, host, port, tls=tls, texts=texts
            )
        _LOGGER.debug(
            "Identified %s device(s) at unit 247 on %s: %s",
            len(self._unit_247),
            self._searched,
            ", ".join(sorted(self._unit_247)) or "none",
        )
        _LOGGER.debug(
            "Identified %s of %s candidate(s) on %s as Sungrow: %s",
            len(self._found),
            len(candidates),
            self._searched,
            ", ".join(sorted(self._found)) or "none",
        )
        self.async_update_progress(1.0)

    @callback
    def _set_stage(self, stage: str) -> None:
        """Say what is happening, and make the dialog show it.

        Home Assistant re-renders a progress step when its placeholders
        change -- but only when the step is entered again, which nothing does
        on its own while a task runs. So the flow is reconfigured from inside
        the task, which is what HACS's own device-code step does. Without it
        the first text stays on screen for the whole sweep.

        The flow can be gone by the time the task runs -- the owner closed
        the dialog mid-sweep -- so `UnknownFlow` is caught inside the task,
        where it is raised.
        """
        if stage == self._stage:
            return
        self._stage = stage

        async def _async_show() -> None:
            with suppress(UnknownFlow):
                await self.hass.config_entries.flow.async_configure(
                    flow_id=self.flow_id
                )

        self.hass.async_create_task(_async_show(), eager_start=False)

    async def async_step_nothing_found(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say what was looked at, and offer a way onwards from it.

        Home Assistant renders a menu as buttons, which is the only way to
        give a step somewhere to go other than forwards: a form with an error
        leaves the user staring at the same fields with no way back to the
        menu they came from.
        """
        return self.async_show_menu(
            step_id="nothing_found",
            menu_options=["search", "manual", "start_over"],
            description_placeholders={
                "scanned": self._searched,
                "answered": (await flow_texts(self))(
                    "nothing_answered_some" if self._candidates else "nothing_answered",
                    count=self._candidates,
                ),
            },
        )

    async def async_step_start_over(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Return to the choice of *how to find* the inverter.

        Which is where the flow starts anyway: "back to the start" and the
        first screen are the same screen.
        """
        return await self.async_step_find()

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user choose between the inverters that answered."""
        if user_input is not None:
            if user_input[CONF_HOST] == NOT_LISTED:
                return await self.async_step_manual()
            self._async_offer_the_rest(user_input[CONF_HOST])
            if user_input[CONF_HOST].startswith(UNIT_247_PREFIX):
                return await self._async_add_unit_247(
                    user_input[CONF_HOST].removeprefix(UNIT_247_PREFIX)
                )
            if user_input[CONF_HOST].startswith(WALLBOX_PREFIX):
                return await self._async_add_wallbox(
                    user_input[CONF_HOST].removeprefix(WALLBOX_PREFIX)
                )
            found = self._found[user_input[CONF_HOST]]
            if (
                claimed := await self._async_claim(
                    found["serial"], found, found.get("direct")
                )
            ) is not None:
                return claimed
            self._data = {
                CONF_HOST: found[CONF_HOST],
                CONF_PORT: found[CONF_PORT],
                CONF_UNIT_ID: found[CONF_UNIT_ID],
                **found.get("kind", {}),
            }
            self._title = found["model"] or DEFAULT_NAME
            self._role = found.get("role")
            # Only where there is more than one inverter to tell apart, and
            # counted by **serial**: two addresses of one machine are one
            # inverter, so a house with a cable and a dongle is not asked to
            # name anything. An offered inverter brings the search's count.
            self._others = max(
                len({entry["serial"] for entry in self._found.values()}),
                found.get("inverters", 1),
            )
            return await self.async_step_cluster()

        # In the order `_described` put them, not re-sorted by address: it
        # ranks a direct path above a dongle, which a plain `sorted()` here
        # would throw away.
        options = [
            SelectOptionDict(value=host, label=found["label"])
            for host, found in self._found.items()
        ]
        options.extend(
            SelectOptionDict(value=f"{WALLBOX_PREFIX}{host}", label=wallbox["label"])
            for host, wallbox in self._wallboxes.items()
        )
        options.extend(
            SelectOptionDict(value=f"{UNIT_247_PREFIX}{key}", label=device["label"])
            for key, device in self._unit_247.items()
        )
        # The search can identify a real inverter that is not the one the user
        # meant -- a neighbour's, on a shared network, or the second of two.
        # Without this the only way out of the list is to abandon the flow.
        texts = await flow_texts(self)
        options.append(SelectOptionDict(value=NOT_LISTED, label=texts("pick_none")))
        # **Devices, not rows.** Inverters are counted by serial, because one
        # inverter on a cable and a dongle -- or beside a Modbus proxy --
        # answers at two addresses and is one device; the list below still
        # shows a row per address, which `pick_addresses` says where the two
        # numbers differ. Told apart by kind, because "2 devices" when one is
        # a wallbox answers none of the questions somebody has here.
        inverters = len({entry["serial"] for entry in self._found.values()})
        ihomemanagers = sum(
            1
            for device in self._unit_247.values()
            if device[CONF_KIND] == KIND_IHOMEMANAGER
        )
        # Spelled out rather than built from the kind, so every sentence the
        # dialog can show is greppable from the table (`tests/test_flow_texts.py`).
        counted = (
            ("pick_inverter_one", "pick_inverter_many", inverters),
            ("pick_wallbox_one", "pick_wallbox_many", len(self._wallboxes)),
            ("pick_ihomemanager_one", "pick_ihomemanager_many", ihomemanagers),
            (
                "pick_logger_one",
                "pick_logger_many",
                len(self._unit_247) - ihomemanagers,
            ),
        )
        breakdown = ", ".join(
            texts(one if number == 1 else many, count=number)
            for one, many, number in counted
            if number
        )
        count = sum(number for *_, number in counted)
        summary = texts(
            "pick_found_one" if count == 1 else "pick_found_many",
            count=count,
            breakdown=breakdown,
        )
        if len(options) - 1 != count:
            summary += " " + texts("pick_addresses", rows=len(options) - 1)
        return self.async_show_form(
            step_id="pick",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_HOST, default=options[0]["value"]
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            description_placeholders={
                "summary": summary,
                "count": str(count),
                "note": (
                    "\n\n" + texts("search_same_dongle")
                    if any(entry.get("same_dongle") for entry in self._found.values())
                    else ""
                )
                + (
                    # The inverter entry gives a wallbox up to the entry at its
                    # own address. Only a dongle forwards one, so only there
                    # could somebody expect both.
                    "\n\n" + texts("search_wallbox_own_entry")
                    if self._wallboxes
                    and any(
                        entry.get("direct") is False for entry in self._found.values()
                    )
                    else ""
                )
                + (
                    "\n\n" + texts("search_through_ihomemanager")
                    if any(
                        device[CONF_KIND] == KIND_IHOMEMANAGER
                        and device[CONF_HOST] in self._found
                        for device in self._unit_247.values()
                    )
                    else ""
                ),
            },
            last_step=False,
        )

    @callback
    def _async_offer_the_rest(self, picked: str) -> None:
        """Offer every device the search found and the owner did not pick.

        A flow makes one entry, so each of the others becomes a discovery
        flow of its own: a *Discovered* card, confirmed without searching
        again. One per **serial** for inverters -- a cable and a dongle to
        one machine are one card, its first address the one `_described`
        ranked first -- and the picked inverter's other address is no card
        at all. Anything already set up or already offered is dropped by
        the discovery step itself, by unique id.

        Only from a search the owner started: a flow that is itself an
        offer has nothing else to hand on.
        """
        if self.source != SOURCE_USER:
            return
        picked_serial = (found := self._found.get(picked)) and found["serial"]
        serials = {entry["serial"] for entry in self._found.values()}
        offers: list[dict[str, Any]] = []
        seen: set[str] = {picked_serial} if picked_serial else set()
        for host, entry in self._found.items():
            if entry["serial"] in seen:
                continue
            seen.add(entry["serial"])
            offers.append(
                {
                    **entry,
                    "device": DEVICE_INVERTER,
                    "key": host,
                    "inverters": len(serials),
                }
            )
        offers.extend(
            {**wallbox, "device": DEVICE_WALLBOX, "key": host}
            for host, wallbox in self._wallboxes.items()
            if f"{WALLBOX_PREFIX}{host}" != picked
        )
        offers.extend(
            {**device, "device": DEVICE_UNIT_247, "key": key}
            for key, device in self._unit_247.items()
            if f"{UNIT_247_PREFIX}{key}" != picked
        )
        for offer in offers:
            discovery_flow.async_create_flow(
                self.hass,
                DOMAIN,
                {"source": SOURCE_INTEGRATION_DISCOVERY},
                {**offer, CONF_MODE: self._mode},
            )

    async def async_step_integration_discovery(
        self, discovery_info: dict[str, Any]
    ) -> ConfigFlowResult:
        """Hold one device a search found and the owner did not pick.

        Identified by what the search already read, so nothing is asked over
        Modbus until the owner confirms; set up already, or offered by
        another flow, it is dropped here. An inverter's entry is never moved
        from a card: that is the search's question, asked in its dialog.
        """
        device = discovery_info["device"]
        if device == DEVICE_UNIT_247:
            self._async_abort_entries_match(
                {key: discovery_info[key] for key in (CONF_KIND, CONF_HOST, CONF_PORT)}
            )
            unique_id = (
                f"{discovery_info[CONF_KIND]}-{discovery_info[CONF_HOST]}"
                f"-{discovery_info[CONF_PORT]}"
            )
        else:
            unique_id = discovery_info["serial"]
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        self._offered = discovery_info
        # The card has room for what it is and where, not for the whole label.
        self.context["title_placeholders"] = {
            "name": f"{discovery_info['model']} ({discovery_info[CONF_HOST]})"
        }
        return await self.async_step_offered_confirm()

    async def async_step_offered_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask before setting up what the search found, then do as `pick` would."""
        offer = self._offered
        if user_input is None:
            self._set_confirm_only()
            return self.async_show_form(
                step_id="offered_confirm",
                description_placeholders={"label": offer["label"]},
            )
        self._mode = offer[CONF_MODE]
        key = offer["key"]
        if offer["device"] == DEVICE_WALLBOX:
            self._wallboxes = {key: offer}
            return await self._async_add_wallbox(key)
        if offer["device"] == DEVICE_UNIT_247:
            self._unit_247 = {key: offer}
            return await self._async_add_unit_247(key)
        self._found = {key: offer}
        return await self.async_step_pick({CONF_HOST: key})

    async def _async_wallbox_at(self, host: str) -> ConfigFlowResult | None:
        """Add the wallbox at a typed address, or None where none answers there."""
        if (wallbox := await _async_probe_wallbox(self.hass, host)) is None:
            return None
        model, serial = wallbox
        self._wallboxes = {host: {"model": model, "serial": serial}}
        return await self._async_add_wallbox(host, typed=True)

    async def _async_add_wallbox(
        self, host: str, *, typed: bool = False
    ) -> ConfigFlowResult:
        """Create an entry for a wallbox found at its own address.

        Identified by its **own** serial, because there is no inverter here
        to borrow one from. Found again at another address it is the same
        wallbox: the entry follows it. This is the path preferred for a
        wallbox with an address of its own: an inverter entry that read the
        same wallbox through its dongle gives it up when this entry is set up
        (`_async_wallbox` in `__init__.py`).
        """
        wallbox = self._wallboxes[host]
        await self._async_take_unique_id(wallbox["serial"])
        chosen = {CONF_HOST_TYPED: True} if typed else {}
        self._abort_if_unique_id_configured(updates={CONF_HOST: host, **chosen})
        return self.async_create_entry(
            title=wallbox["model"],
            data={
                CONF_HOST: host,
                CONF_PORT: WALLBOX_TLS_PORT,
                CONF_UNIT_ID: WALLBOX_TLS_UNIT,
                CONF_KIND: KIND_WALLBOX,
                **chosen,
            },
        )

    async def _async_add_unit_247(self, key: str) -> ConfigFlowResult:
        """Create an entry for an iHomeManager or a Logger.

        Neither documents a serial, so the entry is named by what it is and
        where it answers: kind, host and port. Found again at the same place
        it is the same entry. An iHomeManager's shows its readings and its
        diagnosis; a Logger's, never measured, only its diagnosis.
        """
        device = self._unit_247[key]
        # By its connection too: an entry moved by *Reconfigure* keeps the
        # unique id of the place it was first found.
        self._async_abort_entries_match(
            {key: device[key] for key in (CONF_KIND, CONF_HOST, CONF_PORT)}
        )
        unique_id = f"{device[CONF_KIND]}-{device[CONF_HOST]}-{device[CONF_PORT]}"
        await self._async_take_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=device["model"],
            data={
                CONF_HOST: device[CONF_HOST],
                CONF_PORT: device[CONF_PORT],
                CONF_UNIT_ID: IHOMEMANAGER_UNIT,
                CONF_KIND: device[CONF_KIND],
                CONF_TLS: device[CONF_TLS],
            },
        )

    async def _async_default_network(self) -> str:
        """Return the subnet worth searching, or "" if it cannot be known.

        Anything wider than the sweep limit is offered as a /24 around the
        address instead, because prefilling a form with 65534 addresses
        invites a very long wait.

        **A container bridge is skipped.** Home Assistant in Docker with
        bridge networking sits on `172.17.0.2/16` and reports exactly that; a
        /24 around it is `172.17.0.0/24`, which is the bridge and never the
        inverter. The
        container can still *reach* the inverter -- the bridge NATs, so it
        follows the host's routing -- so a search looks like it should work
        and sweeps 254 addresses of nothing. Measured in this project's own
        devcontainer, where it offered the bridge while the inverter was two
        networks away.

        There is no way to discover the right range from inside: the bridge
        hides the host's routing, and multicast does not cross it either, so
        mDNS finds nothing. So this returns **""** rather than a guess, and
        the form says why and asks. A wrong default that looks right is worse
        than an empty field, because it sends somebody to a dead end and
        tells them their inverter is not there.
        """
        fallbacks: list[str] = []
        for adapter in await network.async_get_adapters(self.hass):
            if not adapter["enabled"]:
                continue
            for address in adapter["ipv4"]:
                if _is_container_bridge(address["address"]):
                    continue
                candidate = network_of(address["address"], address["network_prefix"])
                if address["network_prefix"] >= 22:
                    return candidate
                fallbacks.append(network_of(address["address"], 24))
        return fallbacks[0] if fallbacks else ""

    async def _async_identify(
        self,
        candidates: list[tuple[str, int]],
        on_candidate: Callable[[str, int, int], None] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Ask each candidate what it is, keeping only the ones that answer.

        Takes address **and port** together, and every candidate in one call.
        Both matter: a sweep tries more than one port, and `_described`
        at the end is the only thing that can see that two addresses carry
        one serial -- so identifying them one at a time would describe a
        two-path inverter as two strangers.

        Every candidate unit, not just unit 1. Measured at a two-inverter
        house: the second answers on unit **2** at its own LAN port and times
        out on 1, because a cluster slave's own device address is 2 -- so
        asking only unit 1 would report that inverter absent. Only the rare
        case pays for it: an address with an inverter on unit 1 stops at the
        first unit.
        """
        found: dict[str, dict[str, Any]] = {}
        for index, (host, port) in enumerate(candidates, start=1):
            if on_candidate is not None:
                on_candidate(host, index, len(candidates))
            if host in found:
                # Already identified on an earlier port. `SCAN_PORTS` is
                # ordered so that is 502, the one Sungrow's own documentation
                # names.
                continue
            for unit_id in IDENTIFY_UNITS:
                try:
                    inverter, direct, battery = await _async_probe(
                        self.hass, host, port, unit_id
                    )
                except (ModbusError, HomeAssistantError):
                    # Something is listening on the Modbus port that is not a
                    # Sungrow inverter -- common enough to be unremarkable,
                    # and measured: one of five endpoints on one subnet
                    # refuses the serial register on every unit id.
                    continue
                serial = inverter.serial_number
                if serial is None:
                    # Answered and named nothing. Something is there and
                    # talking, so a later unit answering would be a different
                    # device, and reporting it as this address's identity
                    # would be wrong.
                    break
                found[host] = await _async_inverter_row(
                    inverter, host, port, unit_id, direct=direct, battery=battery
                )
                break
        local = await _async_local_addresses(self.hass)
        return _described(found, local, texts=await flow_texts(self))

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Take the connection details from the user, and add what is there.

        The typed port first, and only where nothing answers on it the other
        ports a Sungrow device may serve, so that the address alone is enough.
        An answer that cannot be used ends it: its error says more than the
        next port would.
        """
        errors: dict[str, str] = {}
        # The description ends in `{error}`, so it must be present on the
        # first showing too, or the frontend prints a formatjs error instead.
        placeholders: dict[str, str] = {"error": ""}

        if user_input is not None:
            added = await self._async_add_typed(user_input, errors, placeholders)
            if added is None and errors["base"] == "cannot_connect":
                added = await self._async_add_at_other_ports(user_input)
            if added is not None:
                return added

        return self.async_show_form(
            step_id="manual",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def _async_add_at_other_ports(
        self, typed: dict[str, Any]
    ) -> ConfigFlowResult | None:
        """Add what answers at the typed address on a port nobody typed, or None.

        The search's ports and its division of them: an inverter is asked for
        on `SCAN_PORTS`, unit 247 on every plain port. Only where a connection
        opens, because a closed port costs a second and a Modbus request to it
        ten.

        516 comes last, and the wallbox is asked there without that look: it
        refuses connections in quick succession.
        """
        host, typed_port = typed[CONF_HOST], typed[CONF_PORT]
        for port in SWEEP_PORTS:
            if port in (typed_port, WALLBOX_TLS_PORT):
                continue
            if await async_port_open(host, port) and (
                added := await self._async_add_typed(
                    {**typed, CONF_PORT: port}, {}, {}, ask_inverter=port in SCAN_PORTS
                )
            ):
                return added
        if typed_port == WALLBOX_TLS_PORT:
            return None
        if (added := await self._async_wallbox_at(host)) is not None:
            return added
        if not await async_port_open(host, WALLBOX_TLS_PORT):
            return None
        return await self._async_add_typed(
            {**typed, CONF_PORT: WALLBOX_TLS_PORT}, {}, {}, ask_inverter=False
        )

    async def _async_add_typed(
        self,
        typed: dict[str, Any],
        errors: dict[str, str],
        placeholders: dict[str, str],
        *,
        ask_inverter: bool = True,
    ) -> ConfigFlowResult | None:
        """Add what answers at one address and port, or say why not in `errors`.

        Unit 247 is asked at the same place, after the inverter and never
        beside it: an iHomeManager takes one connection per port. Asked even
        where an inverter answered, because an iHomeManager may pass on the
        one behind it, and then the owner says which of the two they meant --
        before the inverter is claimed, or an entry it already has would be
        offered a move to the iHomeManager's address.

        On 516 a wallbox is asked for first, because it refuses connections in
        quick succession.
        """
        host, port = typed[CONF_HOST], typed[CONF_PORT]
        unit_id = typed[CONF_UNIT_ID]
        tls = port == WALLBOX_TLS_PORT
        inverter = None
        direct = battery = None
        if ask_inverter:
            if tls and (added := await self._async_wallbox_at(host)) is not None:
                return added
            try:
                inverter, direct, battery = await _async_probe(
                    self.hass, host, port, unit_id
                )
            except (ModbusError, HomeAssistantError) as err:
                errors["base"] = "cannot_connect"
                placeholders["error"] = str(err)
            else:
                code = inverter.device_type_code
                if inverter.serial_number is None:
                    errors["base"] = "no_serial_number"
                elif _model_of(inverter) is None:
                    errors["base"] = "unrecognized_inverter"
                    placeholders["code"] = (
                        "unknown" if code is None else f"0x{code:04X}"
                    )
        who = await _async_probe_unit_247(self.hass, host, port, tls=tls)
        if who is not None:
            texts = await flow_texts(self)
            key = f"{host}:{port}"
            self._unit_247 = {
                key: await _async_unit_247_row(who, host, port, tls=tls, texts=texts)
            }
            if inverter is None or errors:
                return await self._async_add_unit_247(key)
            row = await _async_inverter_row(
                inverter, host, port, unit_id, direct=direct, battery=battery
            )
            local = await _async_local_addresses(self.hass)
            self._found = _described({host: row}, local, texts=texts)
            self._wallboxes = {}
            return await self.async_step_pick()
        if inverter is None or errors:
            return None
        serial = inverter.serial_number
        assert serial is not None
        if (claimed := await self._async_claim(serial, typed, direct)) is not None:
            return claimed
        self._data = {**typed, **_kind_data(inverter.device_type_code)}
        self._title = _model_of(inverter) or DEFAULT_NAME
        # `_found` is what the later steps read about this address, so a typed
        # one carries the probe's findings as a searched one does.
        self._found = {
            host: {
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_UNIT_ID: unit_id,
                "serial": serial,
                "model": _model_of(inverter),
                "direct": direct,
            }
        }
        return await self.async_step_cluster()

    async def async_step_entity_ids(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether to take over the YAML package's entity ids.

        Only asked when there is something to take over. A user who never ran
        `modbus_sungrow.yaml` has no history to preserve and no decision to
        make, so they are not shown a question about a package they have never
        heard of — the entry is created with device-scoped ids directly.
        """
        # The YAML package reads only hybrids, so an SG has no history there.
        if self._data.get(CONF_KIND) == KIND_STRING_INVERTER:
            return self._async_create(ENTITY_IDS_NEW)

        # Which of the YAML package's inverter slots this device was, decided
        # here because this is when the evidence is best: the package may
        # still be running, and the migration's next instruction is to remove
        # it. Stored as it comes back, `None` included, because `None` is a
        # statement -- a numbered slot existed and nothing ties this inverter
        # to one -- and the claim at setup reads it as "claim nothing".
        slot = await async_resolve_legacy_slot(self.hass, self.unique_id)
        self._data[CONF_LEGACY_SLOT] = slot
        proven = await async_measured_slot(self.hass, self.unique_id) is not None
        if (
            slot == ""
            and not proven
            and self._others > 1
            and (self._role == ROLE_SLAVE or async_plain_slot_taken(self.hass))
        ):
            # One set of old ids and two inverters. They were the master's,
            # or the other inverter has them already: either way this one has
            # nothing to take over, and asking would offer it their history.
            self._data[CONF_LEGACY_SLOT] = None
            return self._async_create(ENTITY_IDS_NEW)
        if slot is None:
            return await self.async_step_slot_unknown()
        asked = await async_ask_entity_ids(
            self,
            step_id="entity_ids",
            slot=slot,
            name=self._title,
            # Beside another inverter, an unproven slot is the owner's to
            # decide, and no answer is suggested.
            sure=proven or self._others < 2,
            user_input=user_input,
        )
        if isinstance(asked, str):
            return self._async_create(asked)
        return asked

    async def async_step_slot_unknown(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say why the YAML package's ids are not offered, then go on without.

        Not a question: the only other answer would be a guess about whose
        history this inverter gets. The page says how to make it answerable
        -- the package running again for one setup -- and submitting sets the
        entry up with device-scoped ids.
        """
        if user_input is not None:
            return self._async_create(ENTITY_IDS_NEW)
        return self.async_show_form(
            step_id="slot_unknown", data_schema=probatio.Schema({})
        )

    async def async_step_cluster(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which inverters are a cluster's master and slaves.

        Asked because only the owner knows it for certain: a WiNet-S hides the
        device address that tells a slave, and no register names the cluster.
        Asked once for every inverter the search found or that is set up, and
        only where there are two; the next one set up finds the answer.
        """
        assert self.unique_id is not None
        if self._data.get(CONF_KIND) is not None:
            return await self.async_step_name()
        labels, units = self._cluster_candidates()
        # An inverter typed in by its address needs a name of its own too,
        # beside one of the same model.
        self._others = max(self._others, len(labels))
        if (known := cluster.known_answer(self.hass, self.unique_id)) is not None:
            self._cluster = known
            self._role_from_cluster()
            return await self.async_step_name()
        if len(labels) < 2:
            return await self.async_step_name()

        errors: dict[str, str] = {}
        master, slaves = cluster.suggestion(units)
        if user_input is not None:
            master = user_input.get(CLUSTER_MASTER)
            slaves = user_input.get(CLUSTER_SLAVES, [])
            if (problem := cluster.problem(master, slaves)) is None:
                self._cluster = cluster.record(master, slaves, labels)
                self._role_from_cluster()
                return await self.async_step_name()
            errors["base"] = problem
        return self.async_show_form(
            step_id="cluster",
            data_schema=probatio.Schema(cluster_fields(labels, master, slaves)),
            errors=errors,
            description_placeholders={"count": str(len(labels))},
            last_step=False,
        )

    async def async_step_import(self, answer: cluster.Record) -> ConfigFlowResult:
        """Create the Site of a cluster the owner named (`cluster.async_store`).

        From the answer alone, with nothing to show: the question was put in
        an inverter's setup or options. The answer again, for the same
        master, has its Site already.
        """
        if any(
            site.options[CONF_CLUSTER][CLUSTER_MASTER] == answer[CLUSTER_MASTER]
            for site in cluster.site_entries(self.hass)
        ):
            return self.async_abort(reason="already_configured")
        texts = await flow_texts(self)
        return self.async_create_entry(
            title=texts("site_title"),
            data={CONF_KIND: KIND_SITE},
            options={CONF_CLUSTER: answer},
        )

    def _cluster_candidates(self) -> tuple[dict[str, str], dict[str, int]]:
        """Return a label and the highest device address seen, by serial.

        By name, address and serial: two of one model read alike without. An
        inverter answers at
        two addresses where it has a dongle; only its own port gives its real
        device address, which is never below the dongle's 1.
        """
        labels: dict[str, str] = {}
        units: dict[str, int] = {}
        for entry in self._found.values():
            if entry.get("kind"):
                continue
            serial = entry["serial"]
            labels.setdefault(
                serial,
                cluster.label(
                    entry.get("model") or self._title,
                    entry[CONF_HOST],
                    serial,
                    entry.get("role_note"),
                ),
            )
            units[serial] = max(units.get(serial, 0), int(entry[CONF_UNIT_ID]))
        for serial, configured in cluster.hybrid_entries(self.hass).items():
            labels[serial] = cluster.entry_label(self.hass, configured)
            units[serial] = max(units.get(serial, 0), cluster.unit_of(configured))
        return labels, units

    def _role_from_cluster(self) -> None:
        """Take the role the suggested name carries from the owner's answer."""
        assert self._cluster is not None
        if self.unique_id == self._cluster[CLUSTER_MASTER]:
            self._role = ROLE_MASTER
        elif self.unique_id in self._cluster[CLUSTER_SLAVES]:
            self._role = ROLE_SLAVE
        else:
            self._role = None

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what to call this inverter, where there is more than one.

        Asked rather than derived, and only where it matters. With one
        inverter the model is a perfectly good name and a question about it
        is noise. With two, the model is the **same string** for both, and
        Home Assistant appends `_2` to whichever was set up second:
        `sensor.sh10rt_total_pv_input_power_2`. That suffix records click order and
        nothing else.

        Deriving something better fixes uniqueness and not legibility. The
        serial's last four, the address tail, `inv 2` as the YAML package
        does -- `sensor.sh10rt_0234_total_pv_input_power` is unique, permanent, and
        still does not say which roof. Only the owner knows that it is the
        one over the garage.

        The answer becomes the device name, and therefore the entity ids, and
        therefore what years of history are keyed to. So it is asked once,
        here, before anything is created -- a rename afterwards leaves every
        id already made exactly where it was.
        """
        if self._others < 2:
            return await self.async_step_entity_ids()

        if user_input is not None:
            chosen = user_input.get(CONF_NAME, "").strip()
            if chosen:
                self._title = chosen
                self._named = True
            return await self.async_step_entity_ids()

        return self.async_show_form(
            step_id="name",
            data_schema=probatio.Schema(
                {probatio.Optional(CONF_NAME, default=self._suggested_name()): str}
            ),
            description_placeholders={
                "count": str(self._others),
                "model": self._title,
                "suggestion": self._suggested_name(),
                "example": (
                    f"sensor.{slugify(self._suggested_name())}_total_pv_input_power"
                ),
            },
            last_step=False,
        )

    def _suggested_name(self) -> str:
        """Return the name to offer, which is the most the wire can say.

        The model, plus the role where a **direct** connection made it
        readable -- through a WiNet-S every inverter presents as unit 1
        whatever it is configured as, so a dongle path gets the model alone
        rather than a guess.

        It is a starting point and not an answer: two inverters in a cluster
        are genuinely "master" and "slave", and that is worth offering, but
        nothing on the wire knows which one is over the garage.

        Numbered where an entry has the name already, as a second slave of
        one model would: Home Assistant would append its `_2` to every id.
        """
        name = self._title
        if self._role == ROLE_SLAVE:
            name = f"{name} slave"
        elif self._role == ROLE_MASTER:
            name = f"{name} master"
        taken = {slugify(entry.title) for entry in self._async_current_entries()}
        number = 1
        offered = name
        while slugify(offered) in taken:
            number += 1
            offered = f"{name} {number}"
        return offered

    @callback
    def _async_still_waiting(self) -> str:
        """Name the devices a search found that are still to be added.

        They are cards on the page behind this dialog, and nothing else in
        it says that one of two inverters is not done yet.
        """
        names = sorted(
            flow["context"]["title_placeholders"]["name"]
            for flow in self.hass.config_entries.flow.async_progress_by_handler(DOMAIN)
            if flow["flow_id"] != self.flow_id
            and flow["context"]["source"] == SOURCE_INTEGRATION_DISCOVERY
            and flow["context"].get("unique_id") != self.unique_id
            and "title_placeholders" in flow["context"]
        )
        if not names:
            return ""
        texts = async_cached_texts(self.hass)
        return (
            texts(
                "waiting_one" if len(names) == 1 else "waiting_many",
                names=", ".join(names),
                count=len(names),
            )
            + "\n\n"
        )

    def _async_create(self, entity_ids: str) -> ConfigFlowResult:
        """Create the entry with the id style already decided."""
        data = {**self._data, CONF_ENTITY_IDS: entity_ids, CONF_MODE: self._mode}
        # Stored only where the name question was actually asked and answered.
        # An entry without it keeps a `DeviceInfo` carrying no name, so a
        # single-inverter house is not given an id derived from a name it was
        # never shown.
        if self._named:
            data[CONF_NAME] = self._title
        options: dict[str, Any] = {}
        if self._cluster is not None:
            if self.unique_id not in cluster.members(self._cluster):
                options[CONF_CLUSTER_ASKED] = self._cluster[CLUSTER_ASKED]
            cluster.async_store(self.hass, self._cluster)
        return self.async_create_entry(
            title=self._title,
            data=data,
            options=options,
            # The last screen of the wizard, and the only place left to say
            # what happens next -- including the ask for a reading. The
            # diagnosis is a button somebody has to find and press, and the
            # document arrives in a notification they have no reason to be
            # watching.
            # `async_create_entry` renders this as markdown on the success
            # dialog; the key is `config.create_entry.<description>`.
            description="default",
            # hassfest refuses a URL inside a translation string.
            description_placeholders={
                "waiting": self._async_still_waiting(),
                "diagnosis_issue_url": DIAGNOSIS_ISSUE_URL,
                "dashboard_url": DASHBOARD_GUIDE_URL,
                "energy_dashboard_url": ENERGY_DASHBOARD_GUIDE_URL,
            },
        )
