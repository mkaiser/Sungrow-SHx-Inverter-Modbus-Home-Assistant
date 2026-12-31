"""Config flow for the Sungrow Modbus integration: every way into it.

The user's start, what Home Assistant discovered, what an earlier search left
over, and *Reconfigure*. The search is `config_flow_search.py`, what follows
once a device is known `config_flow_entry.py`.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import ModbusError

from homeassistant.config_entries import (
    SOURCE_DHCP,
    ConfigEntry,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from sungrow_modbus import network_names

from . import config_flow_probes as probes, entry_migration, mac, wallbox_address
from .config_flow_schemas import (
    STEP_USER_DATA_SCHEMA,
    UNIT_247_DATA_SCHEMA,
    WALLBOX_DATA_SCHEMA,
)
from .config_flow_search import DEVICE_UNIT_247, DEVICE_WALLBOX, SungrowSearchSteps
from .const import (
    CONF_HOST_TYPED,
    CONF_KIND,
    CONF_MODE,
    CONF_TLS,
    CONF_UNIT_ID,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_SITE,
    KIND_WALLBOX,
    MODE_DEVICES,
    UNIT_247_KINDS,
    UNIT_247_PORTS,
    WALLBOX_TLS_PORT,
)
from .flow_entity_ids import flow_texts

#: Flow context: the address a discovery offers, so a DHCP sighting and an
#: mDNS record of one device make one offer, not two.
CONTEXT_HOST = "discovered_host"


class SungrowConfigFlow(SungrowSearchSteps, domain=DOMAIN):
    """Handle a Sungrow Modbus config flow."""

    VERSION = 1
    #: What each step changed: `entry_migration.py`.
    MINOR_VERSION = entry_migration.MINOR_VERSION

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow, which is where diagnostics are turned up."""
        from .options_flow import SungrowOptionsFlow

        return SungrowOptionsFlow()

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
        placeholders: dict[str, str] = {**probes.where(entry.data), "error": ""}
        if user_input is not None:
            typed = (
                self.hass,
                user_input[CONF_HOST],
                user_input[CONF_PORT],
                user_input[CONF_UNIT_ID],
            )
            tls = user_input[CONF_PORT] == WALLBOX_TLS_PORT
            try:
                try:
                    probed = await probes.async_probe(*typed, tls=tls)
                except (ModbusError, HomeAssistantError) as err:
                    probed = await probes.async_probe_after_drop(*typed, err, tls=tls)
                inverter, direct, _battery = probed
            except probes.SessionDroppedError as err:
                errors["base"] = "connection_dropped"
                placeholders["error"] = str(err)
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
                            "model": probes.model_of(inverter) or DEFAULT_NAME,
                        },
                    )
                elif probes.endpoint(user_input) == probes.endpoint(entry.data):
                    return self.async_abort(reason="connection_unchanged")
                else:
                    self._move = (entry, probes.endpoint(user_input), direct)
                    return await self.async_step_move()
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_DATA_SCHEMA, user_input or probes.endpoint(entry.data)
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
            who = await probes.async_probe_unit_247(self.hass, host, port, tls=tls)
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
            wallbox = await probes.async_probe_wallbox(self.hass, host)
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
        """Offer a WiNet-S, a wallbox or an iHomeManager announced over mDNS.

        All advertise `_http._tcp` with a TXT record naming the device and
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
        elif advert.kind in ("wallbox", KIND_IHOMEMANAGER):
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
            # A wallbox's entry may be left without its address, so it is told
            # of this one (`wallbox_address`). An inverter's may be its LAN
            # port while the dongle announces it: never moved from here.
            if advert.kind == "wallbox" and (
                entry := self.hass.config_entries.async_entry_for_domain_unique_id(
                    DOMAIN, named.serial
                )
            ):
                wallbox_address.async_announced(self.hass, entry, host)
            self._abort_if_unique_id_configured()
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
        """Offer a Sungrow network port seen by DHCP.

        A Sungrow port (`mac.SUNGROW_MAC_PREFIX`) is offered as the zeroconf
        step offers a dongle: nothing read until the owner confirms, anything
        set up at that address left alone, and identified over Modbus once
        confirmed. An inverter's own LAN port announces nothing over mDNS, so
        this is how Home Assistant notices one by itself -- if it asks the
        router for its address; a fixed address is never seen.
        """
        host = discovery_info.ip
        if not mac.is_sungrow_mac(discovery_info.macaddress):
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
            if (wallbox := await probes.async_probe_wallbox(self.hass, host)) is None:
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
        if found["kind"] == KIND_IHOMEMANAGER:
            return await self._async_add_announced_ihomemanager(host)
        return await self._async_identify_discovered(host)

    async def _async_add_announced_ihomemanager(self, host: str) -> ConfigFlowResult:
        """Add the iHomeManager at the first of its ports that answers.

        Each port takes one connection, so one another client holds looks
        closed and the next is asked. Its record's serial is not kept: the
        entry is known by where it answers, as every iHomeManager's is.
        """
        for port in UNIT_247_PORTS:
            who = await probes.async_probe_unit_247(self.hass, host, port, tls=False)
            if who is None or who.kind != KIND_IHOMEMANAGER:
                continue
            key = f"{host}:{port}"
            self._unit_247 = {
                key: await probes.async_unit_247_row(
                    who, host, port, tls=False, texts=await flow_texts(self)
                )
            }
            return await self._async_add_unit_247(key)
        return self.async_abort(
            reason="ihomemanager_not_reached", description_placeholders={"host": host}
        )

    async def _async_identify_discovered(self, host: str) -> ConfigFlowResult:
        """Identify a discovered inverter over Modbus, then take the search's path."""
        self._mode = MODE_DEVICES
        self._found = await self._async_identify([(host, DEFAULT_PORT)])
        if host not in self._found:
            return self.async_abort(
                reason="not_identified", description_placeholders={"host": host}
            )
        return await self.async_step_pick({CONF_HOST: host})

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
