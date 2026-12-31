"""What the setup flow asks an address, before there is an entry.

One question each, through a temporary unit: which inverter, which wallbox,
which iHomeManager or Logger answers there. The steps that decide what to do
with the answers are `config_flow.py`, `config_flow_search.py` and
`config_flow_entry.py`, which call these through the module, so a test
replaces one in one place.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
import logging
from typing import Any

from modbus_connection import ModbusConnectionError, ModbusError

from homeassistant.components import network
from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from sungrow_modbus import SungrowInverter, async_hostname, inverter_kind
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE, field_address, read
from sungrow_modbus.discovery import (
    IHOMEMANAGER_UNIT,
    MICRO_UNIT,
    Identity,
    async_identify_micro_on,
    async_identify_unit_247_on,
    async_port_open,
)
from sungrow_modbus.dump import CONTENTION_BACKOFF
from sungrow_modbus.identity import STRING_INVERTER
from sungrow_modbus.network_names import async_mac_prefix
from sungrow_modbus.string_inverter import model_for as string_inverter_model_for
from sungrow_modbus.wallbox import probe_units as wallbox_probe_units
from sungrow_modbus.wallbox.device import SungrowWallbox

from .const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    KIND_IHOMEMANAGER,
    KIND_MICRO_INVERTER,
    KIND_STRING_INVERTER,
    UNIT_247_KINDS,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
)
from .links import link_params, wallbox_tls_params
from .route import async_direct
from .texts import Texts

_LOGGER = logging.getLogger(__name__)

#: What 33500 reads on an inverter that is in no master/slave cluster.
NO_CLUSTER = 0x55

#: Seconds of quiet before an address somebody typed is asked again after it
#: dropped the session: the backoff's first two steps. Its later ones, 45 and
#: 90 s, are longer than a form can wait.
DROP_PAUSES = CONTENTION_BACKOFF[:2]


class SessionDroppedError(ModbusConnectionError):
    """The device takes the connection and closes it unanswered, every time."""


async def async_local_addresses(hass: HomeAssistant) -> frozenset[str]:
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


@dataclass(frozen=True)
class FoundMicroInverter:
    """A microinverter, in the shape the flow reads an inverter's identity in.

    It answers no type code and nothing a route or battery probe reads, so
    those are None; its model comes from its text (`async_identify_micro_on`).
    """

    serial_number: str | None
    model: str | None
    device_type_code: None = None


async def async_probe(
    hass: HomeAssistant, host: str, port: int, unit_id: int, *, tls: bool = False
) -> tuple[SungrowInverter | FoundMicroInverter, bool | None, bool | None]:
    """Read the identity, the route and whether a battery is attached, or raise.

    Returns the inverter, whether it answered the direct-only register, and
    whether it reports a battery capacity, so the picker can say how each
    address reaches the machine and, in a house of two, which one is which.
    The battery is only a hint at who is master and who is slave, so it is
    None for an inverter that says it is in no cluster.
    Three extra reads per inverter found, which is worth it: a house with a
    cable *and* a dongle offers two addresses for one inverter, and they do
    not answer the same registers -- a dongle forwards 1020 of 1510 dumped
    addresses where a cable forwards 1461, and answers 0 where the inverter
    answers "unavailable".

    A config flow has no config entry yet to hang a connection hold on, which
    is what async_get_temporary_unit exists for: it shares a connection that
    is already up, and closes one it opened itself.

    `tls` for port 516, where a WiNet-S serves the same Modbus inside TLS
    and may be the only port open (`links.link_params`).

    On unit 1, an identity that fails or names no serial is asked once more,
    as a microinverter: nobody has reported one answering 4990.
    """
    params = link_params(host, port, tls=tls)
    async with async_get_temporary_unit(hass, params, unit_id) as unit:
        inverter = SungrowInverter(unit)
        try:
            await inverter.async_update_identity()
        except (ModbusError, HomeAssistantError):
            if (micro := await _async_micro(unit, unit_id)) is None:
                raise
            return micro, None, None
        if inverter.serial_number is None and (
            micro := await _async_micro(unit, unit_id)
        ):
            return micro, None, None
        # No retry here, deliberately: this runs once per candidate address
        # in a /24 sweep, so a retry multiplies the search rather than the
        # certainty. `None` is the honest answer and the prose says so.
        direct = await async_direct(read(unit, DIRECT_ONLY_PROBE))
        # 5639 is the hybrid's register; an SG has no battery to report.
        battery = (
            await _async_has_battery(unit)
            if inverter.serial_number
            and inverter_kind(inverter.device_type_code) != STRING_INVERTER
            and not await _async_in_no_cluster(unit)
            else None
        )
    return inverter, direct, battery


async def async_probe_after_drop(
    hass: HomeAssistant,
    host: str,
    port: int,
    unit_id: int,
    err: ModbusError | HomeAssistantError,
    *,
    tls: bool = False,
) -> tuple[SungrowInverter | FoundMicroInverter, bool | None, bool | None]:
    """Ask one address again after `async_probe` raised `err`, or raise.

    For an address somebody typed, never for the search: there a pause would
    multiply by every host that listens. An SH10RT-20 reset the session on
    each of setup's reads within one second, and setup failed on the first
    (#842), where a poll asks again. Only a lost connection is asked again,
    and only where the port still opens, since a mistyped address raises the
    same error and should say so at once.
    """
    if not isinstance(err, ModbusConnectionError) or not await async_port_open(
        host, port
    ):
        raise err
    for pause in DROP_PAUSES:
        _LOGGER.debug("%s:%s dropped the session, asking in %s s", host, port, pause)
        await asyncio.sleep(pause)
        try:
            return await async_probe(hass, host, port, unit_id, tls=tls)
        except ModbusConnectionError as again:
            err = again
    raise SessionDroppedError(str(err)) from err


async def _async_micro(unit: Any, unit_id: int) -> FoundMicroInverter | None:
    """Return the microinverter answering on this unit, or None."""
    if unit_id != MICRO_UNIT:
        return None
    try:
        who = await async_identify_micro_on(unit)
    except HomeAssistantError:
        return None
    if who is None:
        return None
    return FoundMicroInverter(who.serial, who.model)


async def _async_in_no_cluster(unit: Any) -> bool:
    """Return whether the inverter says that it works on its own.

    33500 reads 0x55 on a lone inverter and 0xAA on a cluster's member, over a
    WiNet-S too (wiki: register-33500). Only on the firmwares read so far, so
    anything else, a refusal and a 0 included, says nothing.
    """
    try:
        (word,) = await read(unit, field_address("cluster_mode_raw"))
    except (ModbusError, HomeAssistantError):
        return False
    return word == NO_CLUSTER


def model_of(inverter: Any) -> str | None:
    """Name what the probe found: a hybrid by its own map, else an SG, or None."""
    return inverter.model or string_inverter_model_for(inverter.device_type_code)


def kind_data(inverter: Any) -> dict[str, str]:
    """Return what the entry records about the inverter's kind.

    Nothing for a hybrid, so every entry made before SGs existed already
    reads as one; `CONF_KIND` for an SG, which setup reads to pick its map,
    and for a microinverter.
    """
    if isinstance(inverter, FoundMicroInverter):
        return {CONF_KIND: KIND_MICRO_INVERTER}
    if inverter_kind(inverter.device_type_code) == STRING_INVERTER:
        return {CONF_KIND: KIND_STRING_INVERTER}
    return {}


async def async_inverter_row(
    inverter: SungrowInverter | FoundMicroInverter,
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
        "model": model_of(inverter),
        "kind": kind_data(inverter),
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


def endpoint(data: Mapping[str, Any]) -> dict[str, Any]:
    """Return the connection part of an entry's data, or of a probe's.

    An inverter speaks TLS on 516 and on 516 only, so the flag follows the
    port; stored, so the link is built from the entry as a Logger's is.
    """
    return {
        **{key: data.get(key) for key in ENDPOINT},
        CONF_TLS: data.get(CONF_PORT) == WALLBOX_TLS_PORT,
    }


def where(data: Mapping[str, Any], prefix: str = "") -> dict[str, str]:
    """Return where an endpoint is as placeholders, values only.

    The words around them are the translation's, so a dialog speaks one
    language (`texts.py`).
    """
    return {
        f"{prefix}host": str(data.get(CONF_HOST)),
        f"{prefix}port": str(data.get(CONF_PORT)),
        f"{prefix}unit": str(data.get(CONF_UNIT_ID)),
    }


def loses_wallbox(entry: ConfigEntry, direct: bool | None) -> bool:
    """Whether moving to a direct path leaves a dongle-read wallbox behind."""
    if direct is not True:
        return False
    runtime = getattr(entry, "runtime_data", None)
    return getattr(runtime, "wallbox", None) is not None


async def async_probe_unit_247(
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
            hass, link_params(host, port, tls=tls), IHOMEMANAGER_UNIT
        ) as unit:
            found = await async_identify_unit_247_on(unit)
    except (ModbusError, TimeoutError, OSError, HomeAssistantError) as err:
        _LOGGER.debug("nothing at unit 247 on %s:%s: %s", host, port, err)
        return None
    if found is None or found.kind not in UNIT_247_KINDS:
        return None
    return found


async def async_unit_247_row(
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


async def async_probe_wallbox(hass: HomeAssistant, host: str) -> tuple[str, str] | None:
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


async def async_wallbox_row(
    wallbox: tuple[str, str], host: str, *, texts: Texts
) -> dict[str, Any]:
    """Return what the picker and the entry need of a wallbox a sweep found."""
    model, serial = wallbox
    hostname = await async_hostname(host)
    return {
        CONF_HOST: host,
        "model": model,
        "serial": serial,
        "label": texts("row_wallbox_at", model=model, host=hostname or host),
    }
