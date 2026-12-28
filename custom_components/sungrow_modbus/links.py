"""Connection parameters this integration builds for a device of its own."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from modbus_connection import ModbusTcpParams, ModbusTlsParams

from homeassistant.const import CONF_HOST, CONF_PORT

from .const import CONF_KIND, CONF_TLS, KIND_WALLBOX, WALLBOX_TLS_PORT


def link_params(
    host: str, port: int, *, tls: bool
) -> ModbusTcpParams | ModbusTlsParams:
    """Return the link to a device: plain Modbus TCP, or Modbus inside TLS.

    TLS is port 516: a WiNet-S may serve an inverter there with 502 switched
    off, which is Sungrow's default (`.wiki/wiki/entities/device-winet-s.md`),
    and a Logger opens only 516. Unverified, as for a wallbox: the certificate
    is Sungrow's own, and what answers is checked by its type code and
    serial, not by the certificate.
    """
    if tls:
        return ModbusTlsParams(host=host, port=port, verify=False, check_hostname=False)
    return ModbusTcpParams(host=host, port=port)


def wallbox_tls_params(host: str) -> ModbusTlsParams:
    """Return the link to a wallbox's own address: Modbus inside TLS, unverified.

    Not verified because there is nothing to verify against: the certificate
    is Sungrow's own, signed by `OT.SUNGROW`, and byte-identical on a WiNet-S
    and a wallbox at the same house.
    """
    return ModbusTlsParams(
        host=host, port=WALLBOX_TLS_PORT, verify=False, check_hostname=False
    )


def link_of(data: Mapping[str, Any]) -> ModbusTcpParams | ModbusTlsParams | None:
    """Return the link an entry with this data talks over, None without one (a Site).

    The one place that says so, for an entry's setup and for a run that holds
    the link beside it: core's shared connection refuses a second user whose
    settings differ. A wallbox's own entry says nothing of TLS in its data,
    because a wallbox's own address offers nothing else.
    """
    host = data.get(CONF_HOST)
    if host is None:
        return None
    if data.get(CONF_KIND) == KIND_WALLBOX:
        return wallbox_tls_params(host)
    port = data.get(CONF_PORT)
    if port is None:
        return None
    return link_params(host, port, tls=data.get(CONF_TLS, False))
