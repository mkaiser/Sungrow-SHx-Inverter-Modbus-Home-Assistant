"""The forms the config flow shows, separated from the flow that shows them.

`probatio` schemas, the option lists they offer, and the paragraphs of prose
Home Assistant renders above them are not flow logic, and reading the flow
should not mean scrolling past them. So the data lives here and the decisions
live in `config_flow.py`, `config_flow_search.py` and `config_flow_entry.py`.
The split is along that line rather than along size -- anything that asks
*what happens next* is there.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from ipaddress import ip_address, ip_network
from typing import Any

import probatio

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    ObjectSelector,
    ObjectSelectorConfig,
    ObjectSelectorField,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_CLAIMS
from sungrow_modbus.document_transport import PROXY_CLAIMS, TRANSPORT_CLAIMS

from .const import (
    CHANNEL_2_NOT_SET,
    CLUSTER_INDEPENDENT,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_BATTERY_CAPACITY_REPORTED,
    CONF_DIAGNOSIS_BATTERY,
    CONF_DIAGNOSIS_COMMENT,
    CONF_DIAGNOSIS_DUMP,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_DIAGNOSIS_POLLERS,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_ENTITY_IDS,
    CONF_KIND,
    CONF_METER_CHANNEL_2,
    CONF_NETWORK,
    CONF_OTHERS,
    CONF_PUBLISH_ADDRESS,
    CONF_REGISTER_DUMP,
    CONF_REPORTER,
    CONF_UNIT_ID,
    DEFAULT_DIAGNOSIS_DUMP,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DEFAULT_UNIT_ID,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_MOVE,
    ENTITY_IDS_NEW,
    KIND_MICRO_INVERTER,
    OTHER_DAILY_ENERGY,
    OTHER_NAME,
    OTHER_POWER,
    OTHER_TOTAL_ENERGY,
    ROLE_MASTER,
    ROLE_SLAVE,
)
from .mac import is_locally_administered, is_sungrow_mac, virtual_nic_vendor
from .texts import Texts

STEP_USER_DATA_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_HOST): TextSelector(),
        probatio.Required(CONF_PORT, default=DEFAULT_PORT): probatio.All(
            NumberSelector(
                NumberSelectorConfig(mode=NumberSelectorMode.BOX, min=1, max=65535)
            ),
            probatio.Coerce(int),
        ),
        probatio.Required(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): probatio.All(
            NumberSelector(
                NumberSelectorConfig(mode=NumberSelectorMode.BOX, min=1, max=247)
            ),
            probatio.Coerce(int),
        ),
    }
)

#: An iHomeManager or a Logger is always unit 247, so only where it is.
UNIT_247_DATA_SCHEMA = probatio.Schema(
    {
        key: value
        for key, value in STEP_USER_DATA_SCHEMA.schema.items()
        if key != CONF_UNIT_ID
    }
)

#: A wallbox has one port and one unit of its own, so only where it is.
WALLBOX_DATA_SCHEMA = probatio.Schema(
    {
        key: value
        for key, value in STEP_USER_DATA_SCHEMA.schema.items()
        if key == CONF_HOST
    }
)


def _scan_schema(network: str) -> probatio.Schema:
    """Return the search form: the range, as text, holding `network`.

    **A text box and no list.** Home Assistant shows a value typed into a
    list as its last row, below whichever guess it highlights, so an owner
    who typed the right range saw another one selected. The usual routers'
    ranges are in the field's help instead.

    **No port.** The honest question behind such a field -- "which number?" --
    has an answer this project already knows: `config_flow_search.SWEEP_PORTS`, every
    port a Sungrow device serves Modbus on, and a sweep tries them all.
    Somebody whose setup
    really is elsewhere, behind a proxy or a forwarded port, has the manual
    step, which is where a specific address and a specific port belong.
    """
    return probatio.Schema(
        {
            probatio.Required(
                CONF_NETWORK, description={"suggested_value": network}
            ): TextSelector()
        }
    )


#: Ranges Docker and Podman hand out to bridge networks by default.
#:
#: `172.17.0.0/16` is Docker's own bridge and the first of a pool it allocates
#: from `172.16.0.0/12`; Podman uses `10.88.0.0/16`. An address in one of
#: these belongs to the container's own network rather than to the network the
#: inverter is on, so sweeping it finds nothing however long it takes.
#:
#: Deliberately *not* every private range: a great many real home networks are
#: `192.168.x.x` and plenty are `10.x.x.x`, and excluding those would break
#: detection for the installations where it works. What is excluded is the
#: narrow band that is a container bridge and essentially never a house.
CONTAINER_BRIDGES = ("172.16.0.0/12", "10.88.0.0/16")


def _is_container_bridge(address: str) -> bool:
    """Whether this address belongs to a container's own bridge network."""
    try:
        parsed = ip_address(address)
    except ValueError:
        return False
    return any(parsed in ip_network(cidr) for cidr in CONTAINER_BRIDGES)


#: Sentinel value for the picker's escape hatch, which cannot collide with a
#: host address.
NOT_LISTED = "__not_listed__"


def _entity_ids_schema(sure: bool) -> probatio.Schema:
    """Return the choice of ids, filled in with the history coming along.

    Starting fresh is filled in where the ids may be another inverter's:
    taking those is a decision, not one to click past.
    """
    default = ENTITY_IDS_MOVE if sure else ENTITY_IDS_NEW
    return probatio.Schema(
        {
            probatio.Required(CONF_ENTITY_IDS, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=[ENTITY_IDS_MOVE, ENTITY_IDS_MIGRATE, ENTITY_IDS_NEW],
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_ENTITY_IDS,
                )
            )
        }
    )


def _entity_id_style_selector() -> SelectSelector:
    """Return the options page's legacy-or-modern choice.

    The same two values the setup flow stores, under labels of their own:
    setup asks whether to *take over* a package, and this asks which ids the
    entities have, which is the question once they exist.
    """
    return SelectSelector(
        SelectSelectorConfig(
            options=[ENTITY_IDS_MIGRATE, ENTITY_IDS_NEW],
            mode=SelectSelectorMode.LIST,
            translation_key="entity_id_style",
        )
    )


def _other_inverter_schema(default: str) -> probatio.Schema:
    """Return the "what is it" box, asked only when the answer was yes.

    Free text and published, like the comment field, so the label says to
    keep identifying details out of it. What is wanted is the make and the
    size -- those say *how large* the load error is, which is the whole
    reason the question exists.
    """
    return probatio.Schema(
        {
            probatio.Optional(
                CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL, default=default
            ): TextSelector(),
        }
    )


def _testimony_schema(
    options: dict[str, Any] | Mapping[str, Any],
) -> probatio.Schema:
    """Return the questions a diagnosis needs and no register can answer.

    The options page's *Contribute a capability diagnosis* section, and the
    only place these are asked: setup does not know whether this entry will
    ever send a reading.

    `suggested_value` rather than `default` on the dropdowns -- a default of
    "" is injected when the field is left alone and "" is not one of the
    choices, which would fail validation for anybody who had never answered.
    """
    schema = probatio.Schema(
        {
            probatio.Optional(
                CONF_REPORTER, default=options.get(CONF_REPORTER, "")
            ): TextSelector(),
            probatio.Optional(
                CONF_DIAGNOSIS_TRANSPORT,
                description={
                    "suggested_value": options.get(CONF_DIAGNOSIS_TRANSPORT) or None
                },
            ): SelectSelector(
                SelectSelectorConfig(
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="diagnosis_transport",
                    options=list(TRANSPORT_CLAIMS),
                )
            ),
            probatio.Optional(
                CONF_DIAGNOSIS_PROXY,
                description={
                    "suggested_value": options.get(CONF_DIAGNOSIS_PROXY) or None
                },
            ): SelectSelector(
                SelectSelectorConfig(
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="diagnosis_proxy",
                    options=list(PROXY_CLAIMS),
                )
            ),
            probatio.Optional(
                CONF_DIAGNOSIS_POLLERS, default=options.get(CONF_DIAGNOSIS_POLLERS, "")
            ): TextSelector(),
            # Yes or no here, and *what it is* only after a yes, on a step of
            # its own. A config flow form cannot show a field conditionally --
            # there is no re-render on change, the whole form is built before
            # it is sent -- so the choice is between a text box that sits
            # there empty for everybody with one inverter, or a second step
            # for the few who have two. The second step is the better trade:
            # it costs a click to the people the question is actually about.
            probatio.Optional(
                CONF_DIAGNOSIS_OTHER_INVERTER,
                description={
                    "suggested_value": options.get(CONF_DIAGNOSIS_OTHER_INVERTER)
                    or None
                },
            ): SelectSelector(
                SelectSelectorConfig(
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="diagnosis_other_inverter",
                    options=list(OTHER_INVERTER_CLAIMS),
                )
            ),
            probatio.Optional(
                CONF_DIAGNOSIS_BATTERY, default=options.get(CONF_DIAGNOSIS_BATTERY, "")
            ): TextSelector(),
            probatio.Optional(
                CONF_DIAGNOSIS_COMMENT, default=options.get(CONF_DIAGNOSIS_COMMENT, "")
            ): TextSelector(TextSelectorConfig(multiline=True)),
            # **On by default, and still a question.** Only the last two
            # octets ever reach a document -- the third is what separates one
            # contributor's network from another's and never leaves the
            # machine -- and what the tail buys is being able to tell four
            # similar-looking files from one house apart: a master, a slave
            # and two dongles otherwise produce four documents that look
            # alike. The box is on the screen and can be cleared before
            # submitting -- its section never starts folded
            # (`options_flow_page.DIAGNOSIS_SECTION`) -- which is what makes it
            # permission rather than an assumption; a document from somebody
            # who cleared it reads `xxx.xxx` and is complete rather than
            # damaged.
            probatio.Required(
                CONF_PUBLISH_ADDRESS,
                default=options.get(CONF_PUBLISH_ADDRESS, True),
            ): BooleanSelector(),
        }
    )
    # Last, because it is the expensive one: the diagnosis is two seconds
    # without it and about five minutes with it. On by default all the same
    # -- the sweep is how every undocumented register was found -- and the
    # description says so.
    return schema.extend(
        {
            probatio.Required(
                CONF_DIAGNOSIS_DUMP,
                default=options.get(CONF_DIAGNOSIS_DUMP, DEFAULT_DIAGNOSIS_DUMP),
            ): BooleanSelector(),
            # The other raw dump: not the diagnosis's sweep, but every mapped
            # register's raw value added to *Download diagnostics*. Here
            # because the two are asked about together or not at all. Off by
            # default.
            probatio.Required(
                CONF_REGISTER_DUMP,
                default=options.get(CONF_REGISTER_DUMP, False),
            ): BooleanSelector(),
        }
    )


def _roles(
    found: dict[str, dict[str, Any]], by_serial: dict[str, list[str]], texts: Texts
) -> dict[str, tuple[str | None, str | None]]:
    """Work out each inverter's role in the house, and say how it is known.

    `{serial: (role, note)}`, for the inverters there is something to say
    about; no note where a dongle hides it. The note names its evidence,
    because the evidence differs in kind:

    * **Measured**: a device address other than 1. That is what a cluster
      slave is configured as, and the only role signal the protocol carries.
      Read wherever it was read -- a dongle presents every inverter as unit
      1, so an address of 2 can only have come from the machine itself.
    * **Inferred** from a measurement about the house: address 1 beside a
      measured slave is that slave's master.
    * **Inferred** from battery ownership, the one signal a dongle forwards:
      at a measured cluster the master reads its pack's capacity and the
      slave reads 0. It says what a machine has, not what it is, and a
      cluster with the pack on the slave would defeat it -- so it is offered
      as a probability, never stated. Never for an inverter whose own register
      says that it is in no cluster (`config_flow_probes.async_probe`): a
      retrofitted one has no battery either.

    One inverter on its own gets no note: "the only inverter found" is all
    there is to say, and the search may have missed another.
    """

    def address(serial: str) -> int:
        return max(int(found[host][CONF_UNIT_ID]) for host in by_serial[serial])

    def battery(serial: str) -> bool | None:
        answers = [found[host].get("battery") for host in by_serial[serial]]
        return True if True in answers else False if False in answers else None

    roles: dict[str, tuple[str | None, str | None]] = {}
    slaves = {serial for serial in by_serial if address(serial) != DEFAULT_UNIT_ID}
    for serial in slaves:
        roles[serial] = (
            ROLE_SLAVE,
            texts("role_slave_measured", address=address(serial)),
        )
    if len(by_serial) < 2:
        return roles

    rest = [serial for serial in by_serial if serial not in slaves]
    on_cable = {
        serial
        for serial in rest
        if any(found[host].get("direct") is True for host in by_serial[serial])
    }
    if slaves and len(rest) == 1:
        (master,) = rest
        roles[master] = (
            ROLE_MASTER,
            texts("role_master_beside_slave"),
        )
        return roles

    with_pack = [serial for serial in rest if battery(serial) is True]
    without = [serial for serial in rest if battery(serial) is False]
    if len(with_pack) == 1 and len(with_pack) + len(without) == len(rest):
        roles[with_pack[0]] = (
            ROLE_MASTER,
            texts("role_master_has_battery"),
        )
        for serial in without:
            roles[serial] = (
                ROLE_SLAVE,
                texts("role_slave_no_battery"),
            )
        return roles

    for serial in rest:
        roles[serial] = (
            None,
            texts("role_address_1") if serial in on_cable else None,
        )
    return roles


def cluster_fields(
    labels: dict[str, str],
    master: str | None,
    slaves: list[str],
    independent: list[str] | None = None,
    *,
    required: bool = False,
) -> dict[Any, Any]:
    """Return the questions about a Site, over these inverters.

    `required` where the Site exists and is being changed: one with no
    inverter on the grid meter is deleted, not emptied.

    One answer for all of them rather than a role per inverter: the form's
    fields are fixed, and what is in no list stands alone.
    """
    options = [
        SelectOptionDict(value=serial, label=label) for serial, label in labels.items()
    ]
    return {
        (probatio.Required if required else probatio.Optional)(
            CLUSTER_MASTER, description={"suggested_value": master}
        ): SelectSelector(
            SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
        ),
        **{
            probatio.Optional(role, default=chosen): SelectSelector(
                SelectSelectorConfig(
                    options=options, mode=SelectSelectorMode.LIST, multiple=True
                )
            )
            for role, chosen in (
                (CLUSTER_SLAVES, slaves),
                (CLUSTER_INDEPENDENT, independent or []),
            )
        },
    }


def channel_2_field(choices: Iterable[str], answer: str | None) -> dict[Any, Any]:
    """Return the question what the meter's channel 2 is on."""
    return {
        probatio.Required(
            CONF_METER_CHANNEL_2, default=answer or CHANNEL_2_NOT_SET
        ): SelectSelector(
            SelectSelectorConfig(
                mode=SelectSelectorMode.LIST,
                translation_key=CONF_METER_CHANNEL_2,
                options=list(choices),
            )
        )
    }


def others_field(others: list[dict[str, Any]]) -> dict[Any, Any]:
    """Return a Site's list of inverters that it does not read itself.

    One record each, because where an inverter is wired is its own answer and
    the dashboard draws it there.
    """

    def sensor(device_class: SensorDeviceClass) -> EntitySelector:
        return EntitySelector(
            EntitySelectorConfig(domain="sensor", device_class=device_class)
        )

    return {
        probatio.Optional(CONF_OTHERS, default=others): ObjectSelector(
            ObjectSelectorConfig(
                multiple=True,
                label_field=OTHER_NAME,
                description_field=OTHER_POWER,
                translation_key="other_inverter",
                fields={
                    OTHER_NAME: ObjectSelectorField(
                        required=True, selector=TextSelector()
                    ),
                    OTHER_POWER: ObjectSelectorField(
                        required=True, selector=sensor(SensorDeviceClass.POWER)
                    ),
                    OTHER_DAILY_ENERGY: ObjectSelectorField(
                        selector=sensor(SensorDeviceClass.ENERGY)
                    ),
                    OTHER_TOTAL_ENERGY: ObjectSelectorField(
                        selector=sensor(SensorDeviceClass.ENERGY)
                    ),
                },
            )
        )
    }


#: Between the parts of a row in the setup's lists, in no language.
ROW_SEPARATOR = " · "


def _address_order(host: str) -> tuple[int, bytes, str]:
    """Order a host as an address, not as text.

    Sorted as text, `.125` comes before `.35` and `.9` comes last, because
    the octets are compared character by character. That is stable but
    arbitrary, and it is not idle: where two cards tie on everything the
    wire measured -- the proxy-and-inverter pair, which answer one serial
    over one route -- this is the tiebreak that picks the default offer.

    A hostname has no numeric order, so it sorts after the addresses and
    among its own kind by name.
    """
    try:
        return (0, ip_address(host).packed, "")
    except ValueError:
        return (1, b"", host)


def _described(
    found: dict[str, dict[str, Any]],
    local: Collection[str] = (),
    *,
    texts: Texts,
) -> dict[str, dict[str, Any]]:
    """Work out what the set of answers means, and say it in the labels.

    Three things a user cannot answer and the wire can, all measured at a
    two-inverter house:

    **Two addresses reporting one serial are one inverter.** A machine with a
    cable in its own LAN port and a WiNet-S dongle answers at both, and every
    reading differs between them -- which measuring points are forwarded,
    which unit ids exist, whether 0xFFFF arrives as 0. The identity is the
    serial and only the serial. Both are still offered, because a house may
    only have the dongle, but the direct path is offered **first**: measured
    twice, a cable forwards 1461 of 1510 dumped addresses and answers all 27
    block reads where a dongle forwards 1020 and refuses two.

    **A device address that is not 1 is a cluster slave.** That is what the
    second inverter is configured as, and it is the only role signal the
    protocol carries -- looked for and not found: the two machines' full
    dumps were diffed, 1510 addresses each, and all 29 stable differences are
    explained by hardware the slave lacks rather than by what it *is*.

    **But a dongle hides the address**, so the role is only readable on a
    direct path. Through a WiNet-S every inverter presents as unit 1 whatever
    it is configured as -- the same machine reads unit 2 on its cable and
    unit 1 through its dongle. So a house whose inverters are each reachable
    only through their own dongle cannot have its roles read at all, and this
    says nothing rather than guessing.

    **Home Assistant's own address is a Modbus proxy**, and `local` is how
    this knows: a sweep of the subnet Home Assistant sits on reaches Home
    Assistant too, and a modbus-proxy in front of the inverter answers every
    identity read with the inverter's own answers -- register 6100 included,
    measured (wiki: *contention*). So the proxy and the inverter are two
    cards carrying one serial *and the same route note*, which is the one
    pair in this list nobody could otherwise tell apart. Named rather than
    hidden, because a proxy is usually the better address: it shares the
    inverter's single Modbus port with whatever else polls it.

    **The MAC's vendor prefix says the same of any machine**, not only this
    one. `AC:19:9F` is Sungrow's one IEEE registration, so an address
    answering as an inverter from another vendor's hardware is not the
    inverter: something there is relaying. Three-valued like every other
    probe here -- an ARP entry exists only on the same segment and only
    after this machine has talked to the address, so behind a router, a VPN
    or a container bridge there is **no answer**, which says nothing rather
    than accusing a device.

    A merely foreign prefix is a note and not a ranking, and only on a direct
    path: a communication dongle carries its network chip's prefix (RAKwireless
    and Espressif, measured), and refuses the register a proxy forwards.
    Sungrow could register a second prefix tomorrow, so the cost of being
    wrong that way is telling somebody
    their inverter is a proxy; the cost of a missing note is only that two
    cards read alike, which is where this started.

    Two prefixes are the exception, and do rank. A **locally administered**
    one says no manufacturer issued the port, which no inverter and no
    dongle can be, and which no future registration can overturn -- IEEE
    issues none with that bit set. A **hypervisor's** one says the same
    thing positively, for the hypervisors that hold a registered block and
    so pass that test (`VIRTUAL_MAC_PREFIXES`).
    """
    by_serial: dict[str, list[str]] = {}
    for host, entry in found.items():
        by_serial.setdefault(entry["serial"], []).append(host)
    roles = _roles(found, by_serial, texts)

    for serial, hosts in by_serial.items():
        for host in hosts:
            entry = found[host]
            model = entry["model"] or DEFAULT_NAME
            notes: list[str] = []
            # How this address reaches the machine, which is measurable and
            # matters: the two routes do not answer the same registers.
            direct = entry.get("direct")
            if (entry.get("kind") or {}).get(CONF_KIND) == KIND_MICRO_INVERTER:
                # No route to measure, and an entry that is only a diagnosis.
                notes.append(texts("row_diagnosis_only"))
            else:
                notes.append(
                    texts(
                        "row_route_direct"
                        if direct is True
                        else "row_route_dongle"
                        if direct is False
                        else "row_route_unknown"
                    )
                )
            # Said straight after the route, because it qualifies it: a proxy
            # forwards 6100, so the line above describes what is *behind*
            # this address rather than this address itself.
            if host in local:
                entry["proxy"] = True
                notes.append(texts("row_proxy_local"))
            prefix = entry.get("mac_prefix")
            hypervisor = virtual_nic_vendor(prefix) if prefix else None
            if hypervisor:
                entry["proxy"] = True
                notes.append(
                    texts("row_proxy_hypervisor", prefix=prefix, hypervisor=hypervisor)
                )
            elif prefix and is_locally_administered(prefix):
                entry["proxy"] = True
                notes.append(texts("row_proxy_locally_administered", prefix=prefix))
            # Only where 6100 answered: a dongle refuses it, a proxy forwards
            # it, and a dongle carries its own network chip's prefix.
            elif prefix and direct is True and not is_sungrow_mac(prefix):
                notes.append(texts("row_foreign_prefix", prefix=prefix))
            if serial in roles:
                entry["role"], entry["role_note"] = roles[serial]
                if entry["role_note"]:
                    notes.append(entry["role_note"])
            # Two addresses, one serial, and **both** behind a dongle: its
            # Ethernet socket and its WiFi radio. Which is which cannot be
            # told from here, and it does not matter: the same dongle is on
            # both, and both returned identical documents -- every probe,
            # every field, even the TLS certificate.
            #
            # `is False` for every address, not merely falsy: an undetermined
            # route is not evidence of a dongle, and calling two addresses one
            # dongle on the strength of two failed reads is the same mistake
            # in a second place.
            if len(hosts) > 1 and all(
                found[other].get("direct") is False for other in hosts
            ):
                entry["same_dongle"] = True
            entry["notes"] = notes
            # The serial always: it is printed on the unit's label, so it is the
            # one identifier somebody can walk up to the hardware and check,
            # and two rows with one serial are one inverter. The address is
            # the one the other rows name it by, never a hostname.
            entry["label"] = ROW_SEPARATOR.join(
                [model, host, *notes, texts("row_serial", serial=serial)]
            )

    # A direct path first, so the default selection is the better one -- and
    # it is measurably better rather than a preference: measured twice, a
    # cable forwards 1461 of 1510 dumped addresses and answers all 27 block
    # reads, where a dongle forwards 1020, refuses inputs 2612 and 2628, and
    # answers 0 where the inverter answers "unavailable", which fabricates
    # capabilities. Picking the dongle where a cable exists costs entities.
    # Then a proxy ahead of the bare address behind it, because it reaches
    # the same path and shares the inverter's one Modbus port rather than
    # taking it -- but *within* a route rather than across one, so a proxy in
    # front of a dongle never outranks a cable. Then unit 1 before a slave's
    # address, and last the address itself, read as an address rather than
    # as text (`_address_order`), so the order is both stable and sensible.
    ranked = sorted(
        found.items(),
        key=lambda item: (
            not item[1].get("direct"),
            not item[1].get("proxy"),
            item[1][CONF_UNIT_ID] != DEFAULT_UNIT_ID,
            _address_order(item[0]),
        ),
    )
    # And an inverter's addresses together, its best one first, where it says
    # which others lead to the same machine.
    ordered: dict[str, dict[str, Any]] = {}
    for _host, first in ranked:
        own = [item for item in ranked if item[1]["serial"] == first["serial"]]
        best = own[0][0]
        for host, entry in own:
            if host not in ordered and host != best:
                note = texts("row_same_inverter", other=best)
                entry["notes"].append(note)
                entry["label"] += ROW_SEPARATOR + note
            ordered.setdefault(host, entry)
    return ordered


def battery_options(answers: Mapping[str, Any]) -> dict[str, Any]:
    """Return the Battery section's answers as options, without the reading.

    The reported capacity is a read-only field, and the form sends it back
    with the rest. Stored, it would be a frozen copy of a register that moves
    when a pack gains a module.
    """
    return {k: v for k, v in answers.items() if k != CONF_BATTERY_CAPACITY_REPORTED}
