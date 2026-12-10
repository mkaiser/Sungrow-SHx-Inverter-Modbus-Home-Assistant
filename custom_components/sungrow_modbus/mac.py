"""What a DHCP sighting's MAC address tells this integration about a port.

A Sungrow inverter's own LAN port announces nothing over mDNS, so a DHCP
sighting is the only way Home Assistant notices one by itself. The MAC's
vendor prefix is the signal:

- **A Sungrow network port**, by `AC:19:9F`, the one prefix the IEEE registry
  lists for SUNGROW POWER SUPPLY CO.,LTD. The sighting decides only whether to
  **offer**; what answers over Modbus decides what it is.
- **A port no manufacturer issued** (a hypervisor, a bridge, a bond), by the
  U/L bit or a known virtual-NIC prefix, which a proxy beside an inverter
  carries and an inverter never does.

Nothing here reads the network.
"""

from __future__ import annotations

#: Sungrow's one IEEE vendor prefix, as Home Assistant's DHCP matcher writes
#: it (`manifest.json`, `macaddress`).
SUNGROW_MAC_PREFIX = "AC199F"


def is_sungrow_mac(mac: str) -> bool:
    """Return whether a MAC address carries Sungrow's vendor prefix."""
    return _bare(mac).startswith(SUNGROW_MAC_PREFIX)


def is_locally_administered(mac: str) -> bool:
    """Return whether a MAC address was made up by software rather than issued.

    Bit 1 of the first octet is IEEE's U/L bit, and every registered vendor
    prefix has it clear -- a hypervisor, a bridge or a bond sets it when it
    invents an address. So it does not merely say "not Sungrow", which a
    second registration could undo tomorrow and which a communication dongle
    says too (a Sungrow WiFi dongle is built on a RAKwireless module and
    carries RAKwireless's `AC:1F:09`): it says no manufacturer issued this
    port at all, which no inverter's own port and no dongle can be. Measured
    at the maintainer's house, where the inverter answered `AC:19:9F` and the
    proxy beside it a locally administered prefix
    (`.wiki/wiki/entities/installation-mkaiser.md`).
    """
    bare = _bare(mac)
    try:
        first = int(bare[:2], 16)
    except ValueError:
        return False
    return bool(first & 0b10)


#: Vendor prefixes a hypervisor or a container runtime issues to a port it
#: invented, by the name somebody would recognise.
#:
#: These are *registered* blocks -- Proxmox holds `BC:24:11` since June 2023 --
#: so they pass the U/L test in `is_locally_administered` and need naming
#: separately. Only virtual ports belong here, and the list stays that way: an
#: entry is a positive identification, where Sungrow would have to ship an
#: inverter with a VMware port for it to be wrong. The moment it grows to
#: Raspberry Pi and Intel it has become an attempt to enumerate "not an
#: appliance", which is what the weaker note is for.
#:
#: Going stale costs a label, never a wrong one: an unlisted hypervisor falls
#: through to that note. QEMU's `52:54:00` and Docker's `02:42:…` are absent
#: because they are locally administered and caught a step earlier.
VIRTUAL_MAC_PREFIXES: dict[str, str] = {
    "BC2411": "Proxmox",
    "00155D": "Hyper-V",
    "000C29": "VMware",
    "005056": "VMware",
    "000569": "VMware",
    "001C14": "VMware",
    "080027": "VirtualBox",
    "00163E": "Xen",
    "001C42": "Parallels",
}


def virtual_nic_vendor(mac: str) -> str | None:
    """Return the hypervisor that issued this MAC's prefix, or None.

    None is "not one this knows", never "real hardware": the list is short
    on purpose (`VIRTUAL_MAC_PREFIXES`).
    """
    return VIRTUAL_MAC_PREFIXES.get(_bare(mac)[:6])


def _bare(mac: str) -> str:
    return mac.replace(":", "").replace("-", "").upper()
