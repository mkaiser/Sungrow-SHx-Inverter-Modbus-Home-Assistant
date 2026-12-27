"""How one diagnosis reached its device, for every generator that asks.

The measurement first: register 6100 decides transport, and an owner's answer
stands only where it agrees with it or the measurement concluded nothing. An
owner who says "direct LAN" while 6100 was refused read through a module, and
a module's zeros are no evidence of a capability.
"""

from __future__ import annotations

from typing import NamedTuple

from sungrow_modbus.document_transport import (
    REPORTED_TRANSPORTS,
    claim_of,
    transport_contradiction,
)


class Route(NamedTuple):
    """One document's transport: what was measured, and what its owner said."""

    claim: str | None
    """`direct` or `module` (`claim_of`): the measured verdict's, or the
    owner's answer's where the verdict claims nothing. None where neither
    does."""
    said: str
    """The owner's answer (a `REPORTED_TRANSPORTS` key) where it stands: it
    adds what no register says, wired or WiFi, a Logger, RS485. Empty where
    they did not say, were unsure, or the measurement contradicts them."""
    contradicted: str
    """The owner's answer where the measurement contradicts it, else empty."""


def route_of(document: dict) -> Route:
    """Return how `document` reached its device.

    The answer is `user_inputs.transport` since schema 5 gathered every claim
    there, and `connection.reported_by_hand` in a document from before.
    """
    connection = document.get("connection") or {}
    verdict = str(connection.get("verdict") or "")
    said = str(
        (document.get("user_inputs") or {}).get("transport")
        or connection.get("reported_by_hand")
        or ""
    )
    reported = REPORTED_TRANSPORTS.get(said)
    if reported is None or not reported.verdict:
        return Route(claim_of(verdict), "", "")
    if transport_contradiction(verdict, said) is not None:
        return Route(claim_of(verdict), "", said)
    return Route(claim_of(verdict) or claim_of(reported.verdict), said, "")
