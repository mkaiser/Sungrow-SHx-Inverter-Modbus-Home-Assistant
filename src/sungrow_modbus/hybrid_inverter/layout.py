"""Registers that must be read on their own, and why.

The library pools neighbouring registers into single block reads, which is
what makes a full poll 23 reads instead of 105. The cost is that one register
the device cannot answer takes its whole block with it — and a `Component`
either updates or raises, so a bad block loses every field in the component.

That is normally the right trade. `UpdateReport` reports failures per
component precisely so a device that answers a different subset of the map is
ordinary rather than broken. It stops being the right trade when the
component is large and one of its registers is absent on real hardware.

There are two ways a device refuses, and this module handles both. One is a
reply of the wrong length, below. The other is cruder: **the inverter closes
the TCP connection** rather than returning an exception code, which
`modbus-connection` surfaces as `ModbusConnectionError` and which looks
exactly like being dropped by a competing Modbus session. Telling them apart
takes repetition -- a register fault fails every attempt while its neighbours
succeed in the same session -- and the entries below say which was measured.

**Measured on the reference SH10RT, firmware ARM SAPPHIRE-H_V11_V01_B.** The
two firmware strings at 2612 and 2628 come back in a frame the device **pads
to fifteen registers while declaring the correct byte count**. Captured off
the wire, asking for 11:

    -> 00 01 00 00 00 06 01 04 0a 34 00 0b      address 2612, count 11
    <- 00 01 00 00 00 21 01 04 16 53 55 42 ...  39 bytes

`mbap_len = 0x21 = 33` describes 30 data bytes, so the frame is sized for
fifteen registers. `byte_count = 0x16 = 22` says eleven -- which is what was
asked for, and the first 22 bytes hold it correctly; the rest is zero
padding. The two numbers disagree, `modbus-connection` validates against the
MBAP length, and the whole answer is rejected.

Asking for exactly 15 is what makes the frame self-consistent, which is why
`COUNTS` works and why it is a workaround rather than a correction: the data
was never wrong and the count was never wrong either. A lenient client that
trusts the byte count reads these registers perfectly well -- a raw-socket
probe calls them fine while the shipping stack cannot read them at all.
`device-diagnosis/scripts/python/blocks.py` is deliberately as strict as the shipping
stack for that reason, and reports both numbers plus the count that
reconciles them.

Two consequences, and this module fixes both.

`COUNTS` corrects the length. Pooled into `slowest_input` at the YAML's
count, these two fields fail its one block read every time, and **every
other slowest-tier entity stays empty** -- on the maintainer's own inverter.

`ISOLATE` keeps them out of that pool. The corrected length is only correct
for a request that covers exactly one of these fields, so they can never
share a read: 15 registers at 2612 and 15 at 2628 would otherwise pool into
one 31-register request and fail again.

`registers.py` is where the isolation actually happens: each group below is
its own `Component` there, and its docstring says why. This module is the
record of the measurement behind each one. A field listed here pooled back
into its tier, or a count reverted, fails the read on hardware again.

The YAML package never hit the second part because it reads every register in
its own request; it hits the first, and its Sungrow Version 3 is unavailable
on this inverter for the same reason. Block pooling is strictly better for
the wire and strictly worse for blast radius, and this is where the balance
has to be corrected by hand.
"""

from __future__ import annotations

#: Field name to the component it is moved into, away from its tier's main
#: component. Anything here is read in its own request group, so its absence
#: costs only itself.
#:
#: Add to this when hardware proves a register unreadable — not when a
#: document hints it might be, and not when a lenient client says it is fine.
#: `device-diagnosis/scripts/python/blocks.py` is the measurement, because it fails
#: wherever the shipping stack fails. Every entry should name the machine that
#: proved it.
#:
#: Two shapes of evidence are **not** enough on their own, both learned here:
#:
#: * a range the block read test marked `not narrowed`, which means its
#:   narrowing budget ran out rather than that the range is minimal — the
#:   register named would be a guess out of up to fifteen;
#: * a read that only ever *timed out*, with no exception code and no closed
#:   connection. Every entry below that does not say so rests on something
#:   firmer: an exception, a deterministic hangup, or a padded frame. A bare
#:   timeout cannot tell a silent inverter from a lost answer, and the same four
#:   blocks that timed out over a VPN on 2026-09-09 had closed the connection
#:   deterministically on a LAN two days earlier — same machines, different
#:   sentence. Re-measure
#:   from a link that fails fast before adding anything.
ISOLATE: dict[str, str] = {
    # Frame padded to 15 registers on SH10RT firmware ARM_SAPPHIRE-H_V11_V01_B,
    # so anything but a 15-register request is rejected. Not absent: the data
    # is there, and a client that trusts the byte count reads it.
    # One group each rather than one group for both, because they describe
    # different pieces of hardware. Pooled together, an inverter that has a
    # Sungrow battery but no sub-controller string would lose the battery
    # version to its neighbour's silence — the same bug one level down.
    "sungrow_version_3": "sub_controller_firmware",
    "sungrow_version_4_sungrow_battery": "battery_firmware",
    # Measured on fwitten's SH10RT-V112 pair (0x0E0F, ARM
    # SAPPHIRE-H_V11_V01_B, 2026-09-07), both machines identically. These four
    # blocks do not return an exception code -- the inverter **closes the TCP
    # connection**. Deterministically: 3 of 3 attempts each, while their
    # immediate neighbours answered 3 of 3 in the same session.
    #
    # The three firmware strings are adjacent at 15 registers apiece, so they
    # pooled into one 45-register read and took `slowest_input` with them,
    # every field of it. One group each rather than one for the three,
    # because they are adjacent: any two in a group would pool back into a
    # single read and fail together again.
    "inverter_firmware_version": "firmware_block_inverter",
    "communication_module_firmware_version": "firmware_block_communication_module",
    "battery_firmware_version": "firmware_block_battery",
    # And these four killed `fast_input`, every field of it, one of the
    # tiers people actually watch. They are one
    # group because they are one optional device: a second meter either
    # answers or it does not.
    "meter_channel_2_total_active_power": "meter_channel_2",
    "meter_channel_2_phase_a_active_power": "meter_channel_2",
    "meter_channel_2_phase_b_active_power": "meter_channel_2",
    "meter_channel_2_phase_c_active_power": "meter_channel_2",
    # Measured on gerd's SH8.0RT-V112 (0x0E0E, ARM SAPPHIRE-H_V11_V01_B,
    # 2026-09-07) with the block read test
    # (`device-diagnosis/scripts/python/blocks.py`): each of these
    # refused on **every** round while its neighbours answered, and each was
    # the only unanswerable read in a component that then lost every field it
    # had. One field apiece, so isolating them costs one extra read and saves
    # the rest of each component.
    #
    # Both answer on the same inverter through its WiNet-S, and on every other
    # machine measured, so this is the inverter's own LAN port on this
    # firmware refusing them rather than the registers being absent.
    "battery_power": "battery_power",
    "apl_shutdown_at_zero_raw": "apl_shutdown_at_zero",
    # Rests on a timeout, by the maintainer's decision on a
    # second reading: ScotchlineHome's SH5K-30 (0x0D0C) over its own LAN port,
    # 2026-12-28 and 2026-12-29. 5720 for 27 timed out 3 of 3 rounds both days,
    # the second with the other client switched off and every neighbour
    # answering 3 of 3 without a reconnect. It took `fast_input` with it, and
    # with 13020 the battery. Already a read of its own, so it costs nobody
    # else a request.
    **dict.fromkeys(
        (
            "backup_phase_a_current",
            "backup_phase_b_current",
            "backup_phase_c_current",
            "backup_phase_a_power",
            "backup_phase_b_power",
            "backup_phase_c_power",
            "total_backup_power",
            "backup_phase_a_voltage",
            "backup_phase_b_voltage",
            "backup_phase_c_voltage",
            "backup_frequency",
            "meter_phase_a_voltage",
            "meter_phase_b_voltage",
            "meter_phase_c_voltage",
            "meter_phase_a_current",
            "meter_phase_b_current",
            "meter_phase_c_current",
        ),
        "backup_and_meter_phases",
    ),
    # Two SH5K-V13 on LCD_SH5K-V13_V40, neither with a battery: Wayne's timed
    # out on 33047 and 33149 in 3 of 3 rounds (2026-12-30, behind a Modbus
    # proxy), and electric-node's gave up `fast_holding` after every reload on
    # 1.1.0 (#786, 2027-01-01), EMS mode and feed-in limit included. An
    # SH5K-30 with a battery answers both. Each already a read of its own, so
    # it costs nobody else a request; two groups, 102 registers apart.
    "battery_max_charge_power": "battery_power_limits",
    "battery_max_discharge_power": "battery_power_limits",
    "battery_charging_start_power": "battery_start_power",
    "battery_discharging_start_power": "battery_start_power",
    # An anonymous SH8.0RT-20 (0x0E12, SAPPHIRE-H 01011.95.14) through its
    # WiNet-S, 2026-12-31: each refused with exception 0x00 in 3 of 3 rounds,
    # and with them went `fast_input`, 13020 and so the battery. Three groups,
    # because they are three reads on the wire already: it costs nobody else a
    # request.
    "mppt4_voltage": "mppt4",
    "mppt4_current": "mppt4",
    "grid_frequency": "grid_frequency",
    "battery_current": "battery_current",
}

#: Field name to the register count that actually reads, where the YAML's
#: count does not. Only ever set from a measurement against real hardware --
#: the module docstring has the transcript for these two.
#:
#: Safe on firmware that behaves: the extra registers a longer read collects
#: are the nulls after the string, and the decoder stops at the first one.
COUNTS: dict[str, int] = {
    "sungrow_version_3": 15,
    "sungrow_version_4_sungrow_battery": 15,
}
