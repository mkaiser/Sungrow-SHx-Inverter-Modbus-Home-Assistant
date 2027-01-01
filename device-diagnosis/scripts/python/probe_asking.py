"""The questions no register can answer, put to the person at the terminal."""

from __future__ import annotations

import signal
import socket
import threading

from modbus_connection import ModbusError
from modbus_connection.tmodbus import ModbusConnection
import probe_link

from sungrow_modbus import battery, model_for_capacity
from sungrow_modbus.addresses import declared_field, field_address
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_CLAIMS
from sungrow_modbus.document_transport import (
    REPORTED_TRANSPORTS as DOCUMENT_TRANSPORTS,
    TRANSPORT_CLAIMS,
)
from sungrow_modbus.prober import Prober

#: Whether a Modbus proxy is in the path, as the contributor understands it.
#: `unknown` is a real answer and the default: somebody who does not know what
#: a Modbus proxy is almost certainly has not installed one, but "probably
#: not" is not a measurement and must not be recorded as one.
PROXY_ANSWERS: dict[str, str] = {
    "yes": "yes -- modbus-proxy, evcc's proxy, a Home Assistant add-on",
    "no": "no, this talks straight to the inverter",
    "unknown": "I do not know what that is",
}

#: The answers to "is there a non-Sungrow inverter here", as a menu.
#:
#: Two, where the proxy question has three. Somebody who does not know what a
#: Modbus proxy is has told us something useful by saying so; somebody who
#: does not know what is on their own roof is not a case worth a menu entry.
#:
#: Keyed by `sungrow_modbus.diagnosis_document.OTHER_INVERTER_CLAIMS`, which is what
#: the integration offers in its own dialog, so the two cannot disagree.
OTHER_INVERTER_ANSWERS: dict[str, str] = dict(
    zip(
        OTHER_INVERTER_CLAIMS,
        (
            "yes -- there is another inverter that is not a Sungrow",
            "no, the Sungrow is the only inverter here",
        ),
        strict=True,
    )
)


#: What `--transport` may say, as the menu line a person is asked to agree
#: with. The rest of each answer -- the verdict it becomes, its table label
#: and its filename word -- is the document's, in
#: `document_transport.REPORTED_TRANSPORTS`.
TRANSPORT_MENU: dict[str, str] = {
    "direct_lan": "the inverter's own LAN port",
    "winet_lan": "a WiNet-S or WiNet-S2 dongle, wired",
    "winet_wlan": "a WiNet-S or WiNet-S2 dongle, over WiFi",
    "winet": "a WiNet-S or WiNet-S2 dongle, medium unknown",
    "logger": "a Logger1000/3000",
    "rs485": "the inverter's RS485 port, through a Modbus gateway or server",
    "unsure": "not sure",
}

#: Each answer whole: (menu line, verdict, table label, filename word). The
#: document's first three fields by position: a newer library's table carries
#: more, which the diagnosis does not show.
REPORTED_TRANSPORTS: dict[str, tuple[str, str, str, str]] = {
    key: (TRANSPORT_MENU[key], *DOCUMENT_TRANSPORTS[key][:3])
    for key in TRANSPORT_CLAIMS
}


def local_ipv4_for(host: str) -> str:
    """Return the local IPv4 address selected for reaching ``host``.

    The UDP socket is never sent; connect only asks the kernel which route and
    interface would carry traffic to the target.
    """
    target = socket.gethostbyname(host)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((target, 9))
        address = sock.getsockname()[0]
    finally:
        sock.close()
    if address.startswith("127."):
        raise OSError(f"no LAN route to {host}")
    return address


def host_from_tail(tail: str) -> str:
    """Combine a published tail with the local LAN interface prefix."""
    parts = tail.split(".")
    if len(parts) != 2 or any(not part.isdigit() for part in parts):
        raise ValueError("address tail must be two decimal IPv4 octets")
    if any(not 0 <= int(part) <= 255 for part in parts):
        raise ValueError("address tail contains an invalid IPv4 octet")
    local = local_ipv4_for("8.8.8.8").split(".")
    return ".".join(local[:2] + [str(int(part)) for part in parts])


def prompt(text: str) -> str:
    """`input()`, where a Ctrl+C raises `KeyboardInterrupt` at the question.

    Every prompt of the scripts runs inside `probe.run`, whose SIGINT handler
    only schedules a cancellation of the run and returns; `input()` then retries
    its read (PEP 475), so a Ctrl+C did nothing until Enter, and a second one
    printed `probe.RESTORING` over a house nothing had touched. Python's own
    handler is put in for the question, and the run's put back after it.

    Safe because no prompt comes while a restore is owed: each comes before its
    run's first write (the diagnosis's questions, the capability test's restart
    question and its Enter, the wallbox tests' leave), and a second device's
    questions in the diagnosis after the first device's capability test has
    returned, its restore done. So the `KeyboardInterrupt` can skip no restore:
    each script takes it as a cancel with nothing written, or, where a restore
    already failed, as its snapshot left on disk.

    `signal.signal` works in the main thread alone: anywhere else this is
    plain `input()`.
    """
    if threading.current_thread() is not threading.main_thread():
        return input(text)
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        return input(text)
    finally:
        # None: a handler not set from Python, which cannot be put back.
        if previous is not None:
            signal.signal(signal.SIGINT, previous)


def _ask(question: str, default: str = "", *, eof: str | None = None) -> str:
    """Ask one question, offering a default that Enter accepts.

    `eof` is the answer when the input ends instead: the default unless given.
    A question whose yes is leave to write gives its no, because input that
    ran out is nobody answering.
    """
    suffix = f" [{default}]" if default else ""
    try:
        answer = prompt(f"{question}{suffix}: ").strip()
    except EOFError:
        # Piped input that ran out. An answer beats a traceback.
        print()
        return default if eof is None else eof
    return answer or default


def _ask_unit(default: int) -> int:
    """Ask for the unit id until the answer is one a Modbus device can have."""
    while True:
        answer = _ask("Modbus unit id (device address)", str(default))
        if answer.isdecimal() and 1 <= int(answer) <= 247:
            return int(answer)
        print(f"  {answer!r} is not a unit id: a whole number from 1 to 247.")


def _ask_yes(question: str, default: bool = True, *, eof: bool | None = None) -> bool:
    """Ask a yes/no question; `eof` is the answer when the input ends."""
    answer = _ask(
        f"{question} (y/n)",
        "y" if default else "n",
        eof=None if eof is None else ("y" if eof else "n"),
    ).lower()
    return answer.startswith("y")


def _ask_menu(keys: list[str], labels: dict[str, str], default: str) -> str:
    """Offer a numbered menu and return the chosen key.

    **Numbered, not lettered.** Letters were worse than they looked: `a-h`
    with six options means half the alphabet is invalid, `l` and `1` are hard
    to tell apart in some terminal fonts, and a contributor reading the answer
    back has to count on their fingers to check it. A number is the position.

    The key itself is still accepted, so a copy-paste of `winet_wlan` from the
    documentation works, and so does re-running a command someone was told.
    """
    for number, key in enumerate(keys, start=1):
        marker = " (default)" if key == default else ""
        print(f"  {number}) {labels[key]}{marker}")
    while True:
        choice = _ask("Choose", str(keys.index(default) + 1)).strip().lower()
        if choice in keys:
            return choice
        if choice.isdigit() and 1 <= int(choice) <= len(keys):
            return keys[int(choice) - 1]
        print(f"  Not one of the options. Pick a number from 1 to {len(keys)}.")


def _ask_transport() -> str:
    """Ask how the reading reaches the device, because Modbus cannot tell.

    Offered as a menu rather than a free-text field: the whole value of this
    answer is that it can be compared between diagnoses, and "WiNet" typed
    six different ways cannot be. "Not sure" is a first-class answer -- most
    people genuinely do not know, and a guess recorded as fact is worse than
    an honest gap.
    """
    keys = list(REPORTED_TRANSPORTS)
    print("\nHow is the inverter connected? Modbus cannot tell, so this is")
    print("the one thing only you can supply.")
    # "not sure" is the default, and deliberately so. A WiNet-S is the
    # commonest fitting, which is what made it tempting -- but a default is
    # what somebody gets for pressing Enter, and the value of this field is
    # that it is testimony. Pre-filling the likeliest answer turns a guess
    # into a record, and this is the one field no measurement can correct.
    return _ask_menu(keys, {k: v[0] for k, v in REPORTED_TRANSPORTS.items()}, "unsure")


def _ask_proxy() -> str:
    """Ask whether anything is multiplexing the connection.

    This changes how nearly every other line in the document should be read,
    which is why it is asked rather than assumed absent.

    A Modbus proxy -- `modbus-proxy`, the evcc one, a Home Assistant add-on --
    exists because a Sungrow accepts very few sessions at once, and it works
    by holding one connection to the inverter and lending it out. So a
    diagnosis taken through one is a reading of *the proxy and* the inverter
    together:

    * a component that never drops says the proxy is serialising well, not
      that this inverter is generous with connections;
    * a proxy rebuilds every request and response, so a frame quirk can be
      normalised away -- or introduced. The padded frames at registers 2613
      and 2629 are exactly that class of finding, and they are the reason
      `layout.py` exists.

    Three answers, and the third is the honest one for most people: somebody
    who does not know what a Modbus proxy is almost certainly does not have
    one, but "probably not" is not a measurement and is not recorded as one.
    """
    print("\nIs anything between you and the inverter multiplexing Modbus")
    print("-- modbus-proxy, evcc's proxy, a Home Assistant add-on?")
    return _ask_menu(list(PROXY_ANSWERS), PROXY_ANSWERS, "unknown")


def _ask_other_inverter() -> tuple[str, str]:
    """Ask whether a non-Sungrow inverter shares this installation.

    Returns the answer and, when it is yes, what they said it is.

    Worth a question because of what it does to a figure that otherwise looks
    like a fault. A Sungrow does not measure house load; it computes it, from
    its own output plus what the grid meter says is coming in. A second
    inverter feeding the same meter therefore makes `load_power` low by
    exactly that inverter's output -- continuously, while every register
    answers normally and every block reads clean.

    From the maintainer's end that is indistinguishable from a decoding bug,
    and no register can settle it: the inverter cannot see the thing that is
    confusing it. So it has to be asked, and the make and size are worth
    having because they say how large the error is.

    The detail is asked **only after a yes**, rather than as a box that sits
    there empty for the many people who have one inverter. A question nobody
    has to answer is cheaper than a field nobody has to fill in.
    """
    answer = _ask_menu(list(OTHER_INVERTER_ANSWERS), OTHER_INVERTER_ANSWERS, "no")
    if answer != "yes":
        return answer, ""
    print()
    print("  What is it? The make, and its size if you know it -- 'Fronius")
    print("  Symo 8.2' or '5 kW string inverter, south roof'. It explains a")
    print("  load figure that would otherwise read as a bug in this project.")
    return answer, _ask("The other inverter")


#: How to stop Home Assistant polling a Sungrow for a couple of minutes.
#: Printed rather than linked because the person who needs it is at a
#: terminal being asked to send a diagnosis, not reading the docs.
PAUSE_ADVICE = """  A Sungrow accepts very few Modbus sessions at once, so
  anything already polling it competes with this script for them. It still
  works -- reads are retried and spread out -- but a quiet inverter gives a
  fuller report.

  To pause the YAML package: comment it out in Home Assistant's
  configuration.yaml -- put a # in front of the line that includes
  modbus_sungrow.yaml -- and then restart Home Assistant:

    Developer Tools  >  YAML  >  "Restart Home Assistant"  >  Restart

  As soon as Home Assistant is back up, carry on with this script.

  AFTERWARDS: take the # out again and restart the same way. Left
  commented, the YAML package stays switched off and those entities
  stop recording.

  For the new integration, or any other config entry: Settings > Devices &
  Services > the entry's menu > Disable, then Enable afterwards.

  Either way the entities go quiet for the duration, which leaves a short
  gap in the recorder and nothing worse."""


def _ask_about_pollers() -> str:
    """Mention the other pollers, and say how to quiet them.

    Asked rather than assumed, because the answer changes what a thin report
    means: on a busy inverter a missing component is probably contention and
    worth re-running, and on a quiet one it is probably the firmware and
    worth reporting. This does not gate anything -- a report from a busy
    inverter is still worth having, and refusing to take one would just mean
    no diagnosis at all.

    Returns "yes" or "no", which `sungrow_diagnosis.py --pollers` takes back.
    """
    print()
    if _ask_yes(
        "Is Home Assistant -- or anything else -- polling this inverter right now?",
        default=True,
    ):
        print(f"\n{PAUSE_ADVICE}\n")
        if not _ask_yes("Carry on anyway?", default=True):
            print("Nothing read. Quiet the pollers and run this again.")
            raise SystemExit(1)
        return "yes"
    print("  Good -- a quiet inverter gives the fullest report.")
    return "no"


async def _ask_battery(host: str, port: int, unit_id: int) -> str:
    """Ask what the battery is, but only for the part no register reports.

    Most of it is readable. A Sungrow pack reports its capacity at register
    5639 and answers a block of its own at unit 200 or, behind a WiNet-S, at
    unit 2; between them that gives the exact model -- SBR096, not merely "a
    Sungrow" -- so asking would be asking for a fact the file already
    derives.

    Even a third-party pack is mostly readable: on the measured Pylontech the
    capacity register reads 0, but max charge and discharge power at
    33047-33048 read true, and so does state of health. What survives all
    that is the **brand**, which no register anywhere reports -- an inverter
    with a Pylontech attached looks exactly like one with an unbranded pack of
    the same size. So that is the only thing asked, and only when there is a
    battery whose module block did not answer -- or when its voltage did not
    read, which leaves the registers unable to say whether one is attached.
    """
    connection = ModbusConnection(probe_link.link_params(host, port), timeout=6)
    capacity: float | None = None
    sungrow_pack = False
    # None until the voltage reads: a read the link lost is not "no battery".
    has_battery: bool | None = None
    extras: dict[str, float] = {}
    try:
        unit = connection.for_unit(unit_id)
        try:
            space, start, count = field_address("battery_capacity_high_precision")
            words = await probe_link._async_read_retrying(
                probe_link._reader(unit, space), start, count, 2
            )
        except (ModbusError, TimeoutError, OSError):
            pass
        else:
            if words[0] not in (0, 0xFFFF):
                capacity = declared_field("battery_capacity_high_precision").decode(
                    words
                )
        try:
            space, start, count = field_address("battery_voltage")
            voltage = await probe_link._async_read_retrying(
                probe_link._reader(unit, space), start, count, 2
            )
        except (ModbusError, TimeoutError, OSError):
            pass
        else:
            has_battery = voltage[0] not in (0, 0xFFFF)
        # Read even where capacity is not, because a third-party pack answers
        # these: showing them keeps the question down to the unreadable fact.
        for name, field in (
            ("charge_power", "battery_max_charge_power"),
            ("discharge_power", "battery_max_discharge_power"),
            ("health", "battery_state_of_health"),
        ):
            space, start, count = field_address(field)
            try:
                got = await probe_link._async_read_retrying(
                    probe_link._reader(unit, space), start, count, 2
                )
            except (ModbusError, TimeoutError, OSError):
                continue
            if got[0] not in (0, 0xFFFF):
                extras[name] = declared_field(field).decode(got)
        # The library's question, not "did anything answer": a WiNet-S answers
        # zeros for a pack that is not there, and a cluster's second inverter
        # is at unit 2 as well. A lost answer leaves the brand asked.
        sungrow_pack = (
            await battery.probe_units(Prober(connection.for_unit, unit_id)) is not None
        )
    finally:
        await connection.close()

    if sungrow_pack:
        model = model_for_capacity(capacity)
        if model is not None:
            print(
                f"\n  Battery: a Sungrow {model.name}, {model.capacity_kwh} kWh. "
                f"Read from register 5639\n  and its own module block, so not asking."
            )
            return ""
        print(
            "\n  Battery: a Sungrow pack -- its module block answers -- though the\n"
            "  capacity matched no model, which the file records as it found it."
        )
        return ""
    if has_battery is False:
        print("\n  Battery: none attached, as far as the registers show. Not asking.")
        return ""

    if has_battery is None:
        print(
            "\n  Battery: its voltage did not read, so the registers cannot say\n"
            "  whether one is attached. What they do say:"
        )
    else:
        print(
            "\n  Battery: attached, but its own module block did not answer just\n"
            "  now, so it is not known to be a Sungrow pack. What the registers\n"
            "  already say:"
        )
    for label, value, unit_name in (
        ("capacity (5639)", capacity, "kWh"),
        ("max charge power (33047)", extras.get("charge_power"), "W"),
        ("max discharge power (33048)", extras.get("discharge_power"), "W"),
        ("state of health (13024)", extras.get("health"), "%"),
    ):
        shown = f"{value:g} {unit_name}" if value else "not reported"
        print(f"    {label:<30}{shown}")
    print(
        "\n  Only the brand is left. No register anywhere reports it, and on the\n"
        "  measured Pylontech the capacity register reads 0 while the power\n"
        "  registers read true."
    )
    return _ask("Brand of the battery, with its size if you know it (blank to skip)")
