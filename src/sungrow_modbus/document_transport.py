"""How the device was reached: what 6100 measured, and what the owner said."""

from __future__ import annotations

from collections.abc import Mapping
from typing import NamedTuple

from .document_probes import State

#: The values `user_inputs.transport` may hold, which are part of the format.
#:
#: Keys only. The human wording lives with each producer -- a menu line in the
#: script, a translated string in the integration -- because that is
#: presentation, while the key is what `generate_compatibility.py` groups by.
#:
#: `unsure` is not a gap in the list. A WiNet-S answers identically wired and
#: over WiFi, so an owner who does not know which their dongle is using is
#: reporting the truth, and a document that recorded a guess instead would be
#: worse than one that records the uncertainty.
TRANSPORT_CLAIMS: tuple[str, ...] = (
    "direct_lan",
    "winet_lan",
    "winet_wlan",
    "winet",
    "logger",
    "rs485",
    "unsure",
)

#: The values `user_inputs.modbus_proxy` may hold.
#:
#: An empty string is none of these and means the question was never put,
#: which is a different statement from `unknown` -- where it was put and the
#: answer was that they did not know. Documents written before the question
#: existed are the empty case, and collapsing the two would turn silence into
#: testimony.
PROXY_CLAIMS: tuple[str, ...] = ("yes", "no", "unknown")


def measured_connection(connection: Mapping[str, object]) -> dict[str, object]:
    """Remove owner testimony from the measured connection section."""
    return {
        key: value for key, value in connection.items() if key != "reported_by_hand"
    }


#: What a document says about WiFi versus Ethernet, which is that it cannot say.
#:
#: Settled against the controlled case rather than argued: bar12's SH10RT-20,
#: one dongle, read wired and then over WiFi. The structural diff is **nil** --
#: identical probe states, identical failed components, identical firmware
#: strings. Nothing in the register space moves, so a person has to say it.
#:
#: One sentence for every document, because a reader comparing two must never
#: have to wonder whether a difference here means something.
WIFI_OR_ETHERNET = (
    "not determinable over Modbus. Nothing in the protocol reports it, and "
    "a WiNet-S answers identically wired and over WiFi. Use "
    "user_inputs.transport, which is what the contributor said."
)


def transport_verdict(*, answered_6100: bool, module_named: bool) -> str:
    """Read the two transport signals into one sentence.

    Two signals, both from the specification rather than inferred. Registers
    **6100-6195** are documented "WiNet-S/S2 and Logger is not supported", so
    if they answer we are not behind one. Register **13265** names the
    communication module if there is one, and a direct-LAN inverter has no
    module and answers the specification's UTF-8 unavailable.

    The first decides. The second is not its equal: a module can be *fitted*
    while not being in the path -- a real installation, and the top row
    below -- and through a dongle it can answer empty.

    Both producers call this, because `doc/compatibility.md` groups readings
    by this string and two spellings of one route would split a comparison.
    """
    if answered_6100 and module_named:
        # This installation has both routes and is on the better one. Worth
        # saying out loud: the path it is not using forwards fewer measuring
        # points and answers zero where the inverter answers "unavailable",
        # which fabricates capabilities.
        return (
            "direct to the inverter's LAN port, with a communication module "
            "fitted as well but not in the path"
        )
    if answered_6100:
        return "direct to the inverter's LAN port"
    if module_named:
        return "through a communication module (WiNet-S, WiNet-S2 or Logger)"
    return (
        "through a communication module (WiNet-S, WiNet-S2 or Logger), "
        "which did not name itself"
    )


#: What `winet_restricted_block_6100` says when the block answered at all.
ANSWERED_6100 = "answered"

#: The verdict when register 6100 got no answer at all: neither route is
#: shown, so none is claimed, and no transport goes into a filename.
TRANSPORT_NOT_DETERMINED = (
    "not determined: register 6100 got no answer, so the route could not be told"
)


def connection_block(restricted_state: str, module: str | None) -> dict[str, object]:
    """Build the measured connection section shared by diagnosis producers.

    `restricted_state` may be a probe's `State` or the word `answered`. Any
    answer -- the sentinel included -- is published as `answered`, because
    the question is whether the path forwards the block, not what it holds:
    a dongle refuses 6100, it does not answer 0xFFFF for it.
    """
    if restricted_state in {str(State.PRESENT), str(State.UNAVAILABLE)}:
        restricted_state = ANSWERED_6100
    if restricted_state == str(State.NO_ANSWER):
        verdict = TRANSPORT_NOT_DETERMINED
    else:
        verdict = transport_verdict(
            answered_6100=restricted_state == ANSWERED_6100,
            module_named=bool(module),
        )
    return {
        "communication_module_firmware": module or "",
        "verdict": verdict,
        "wifi_or_ethernet": WIFI_OR_ETHERNET,
        "winet_restricted_block_6100": restricted_state,
    }


class ReportedTransport(NamedTuple):
    """What a reported transport means in a document, beside its key."""

    verdict: str
    """The sentence it becomes, phrased like a measured verdict so everything
    reading a verdict keeps working. Empty for `unsure`, which outranks
    nothing."""
    table: str
    """How `doc/compatibility.md` names it."""
    word: str
    """Its word in a filename."""
    row: str
    """How the wanted list's transport row names it: no comma, since the row
    joins its routes with them."""


#: What each `TRANSPORT_CLAIMS` key means once it is in a document.
#:
#: `winet_lan` and `winet_wlan` are worth separating even though Modbus cannot
#: tell them apart -- that is exactly why. The protocol reports nothing about
#: the medium, so a person has to be the one to say it.
#:
#: The filename word names every route, the inverter's own LAN port included.
#: A reading through a dongle changes which registers answer, so a reader
#: comparing two documents needs the route in front of them, and one dongle
#: read wired and over WiFi produces two documents that would otherwise
#: derive the same name. Only "not sure" adds nothing.
REPORTED_TRANSPORTS: dict[str, ReportedTransport] = {
    "direct_lan": ReportedTransport(
        "direct to the inverter's LAN port (reported by the contributor)",
        "direct LAN port",
        "direct-lan",
        "direct LAN",
    ),
    "winet_lan": ReportedTransport(
        "through a WiNet-S, wired (reported by the contributor)",
        "WiNet-S, wired",
        "winet-lan",
        "WiNet-S wired",
    ),
    "winet_wlan": ReportedTransport(
        "through a WiNet-S, over WiFi (reported by the contributor)",
        "WiNet-S, WiFi",
        "winet-wlan",
        "WiNet-S over WiFi",
    ),
    "winet": ReportedTransport(
        "through a WiNet-S (reported by the contributor)",
        "WiNet-S",
        "winet",
        "WiNet-S",
    ),
    "logger": ReportedTransport(
        "through a Logger (reported by the contributor)",
        "Logger",
        "logger",
        "Logger",
    ),
    # Direct, as 6100 reads it: over the RS485 port the inverter answers as on
    # its LAN port, so only the owner can tell the two apart (T-270 (RS485
    # transport answer)).
    "rs485": ReportedTransport(
        "direct to the inverter's RS485 port, through a Modbus gateway "
        "(reported by the contributor)",
        "RS485",
        "rs485",
        "RS485",
    ),
    "unsure": ReportedTransport("", "", "", ""),
}

#: The filename word for each reported transport.
TRANSPORT_WORDS: dict[str, str] = {
    key: reported.word for key, reported in REPORTED_TRANSPORTS.items()
}

#: The filename word for what a measured verdict claims (`claim_of`), where
#: the owner said nothing. A WiNet-S and a Logger both refuse 6100, so the
#: measurement names a module and never which one.
MEASURED_TRANSPORT_WORDS: dict[str, str] = {"direct": "direct-lan", "module": "module"}


class MeasuredTransport(NamedTuple):
    """How the generated pages name what a measured verdict claims."""

    table: str
    """In `doc/compatibility.md`."""
    row: str
    """In the wanted list's transport row."""


#: The names of what a measured verdict claims (`claim_of`).
MEASURED_TRANSPORTS: dict[str, MeasuredTransport] = {
    "direct": MeasuredTransport("direct LAN port", "direct LAN"),
    "module": MeasuredTransport("WiNet-S / Logger", "WiNet-S or Logger"),
}


def claim_of(verdict: str) -> str | None:
    """Return what a verdict actually claims: `direct`, `module`, or None.

    Verdicts are sentences so that a reader gets the reasoning, which makes
    them the wrong thing to compare. None for the "not determined" cases, so
    a measurement that concluded nothing can contradict nobody.
    """
    if verdict.startswith("direct"):
        return "direct"
    if verdict.startswith(
        ("through a communication module", "through a WiNet-S", "through a Logger")
    ):
        return "module"
    return None


def effective_verdict(connection: Mapping[str, object]) -> str:
    """Return the transport to act on: what somebody said, else what was read.

    Testimony outranks the measurement here, the opposite of the rule
    everywhere else, because the measurement cannot reach the question in
    one case that matters: a WiNet-S answers the same wired as over WiFi --
    one dongle read on both of its addresses produced identical documents.
    `unsure` maps to an empty verdict, so not knowing outranks nothing.
    """
    reported = str(connection.get("reported_by_hand") or "")
    said = REPORTED_TRANSPORTS.get(reported)
    return (said.verdict if said else "") or str(connection.get("verdict", ""))


def transport_contradiction(verdict: str, reported: str) -> tuple[str, str] | None:
    """Return (measured, said) claims when the owner's answer contradicts the wire.

    None when they agree, or when either side claims nothing -- a verdict that
    concluded nothing, or an owner who said they are not sure. Said at the
    moment it can be acted on, never stored: a comparison of two values in
    one file goes stale when the verdict logic changes.
    """
    said = REPORTED_TRANSPORTS.get(reported)
    measured = claim_of(verdict)
    claimed = claim_of(said.verdict) if said else None
    if measured is None or claimed is None or measured == claimed:
        return None
    return measured, claimed
