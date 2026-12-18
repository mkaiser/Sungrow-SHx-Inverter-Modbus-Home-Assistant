"""Connection parameters this integration builds for a device of its own."""

from __future__ import annotations

from modbus_connection import ModbusTcpParams, ModbusTlsParams

from .const import WALLBOX_TLS_PORT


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
