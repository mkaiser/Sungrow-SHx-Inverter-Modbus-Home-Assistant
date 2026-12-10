# Master and slave inverters

Two or more Sungrow hybrid inverters joined by Sungrow's own communication
cable work as one system. The **master** has the grid meter and controls the
**slaves**. Tell the integration which is which, and it adds them up for the
whole house.

Two inverters that each have a meter of their own are not such a system. Leave
them alone here; [what to do with them](energy_dashboard.md#inverters-that-do-not-work-together).

## Setting both up

Each inverter is added on its own, and it does not matter which comes first.

1. **Settings → Devices & services → Add integration → Sungrow Modbus
   (preview)**, then **Search my network for it**. The range to search is the
   one the *inverters* are in, which need not be Home Assistant's.
2. Pick the first inverter. One that is listed twice answers at its own LAN
   port and through its WiNet-S: take the LAN port.
3. **Do these inverters work together?** Choose the master and tick the
   slaves.

   ![The setup's question, with a master chosen and one slave ticked](images/HA-settings-setup-cluster.png)

   Where the integration could tell, they are filled in already: a slave's
   device address is not 1. Through a WiNet-S that address is hidden and you
   answer yourself. The master is the one the grid meter is wired to. The
   serial number is on the inverter's nameplate.
4. Give the inverter a name. It becomes part of every entity id.
5. The other inverter now waits under **Settings → Devices & services**, as
   *Discovered*. Press **Add** there. You are not asked about master and slave
   again.

**Site** has meanwhile appeared beside the first inverter. Until the second one
is there, it says under **Settings → Repairs** which is missing.

If you type the addresses in yourself (**I know the address**), the second
inverter's device address is usually 2 on its own LAN port and 1 through a
WiNet-S. The question then comes with the second inverter.

## Inverters that are set up already

Open **Settings → Devices & services → Sungrow Modbus (preview)**, press the
cog (**Configure**) of either inverter, and open **Master and slave
inverters**.

![The options' section with a master chosen and one slave ticked](images/HA-settings-configure-cluster.png)

One answer is enough, at either inverter.

## Changing it later

The **Site** has the answer from then on, not the inverters:

- **Another master, or one inverter more or less**: the cog (**Configure**) of
  the *Site*. Its sensors and their history stay.
- **No longer adding them up**: delete the *Site*.
- **An inverter's entry deleted**: the *Site* stays and names it under
  **Settings → Repairs**. Add the inverter again and it is counted again.

The inverters' own entities and their history stay as they are either way.

## What you get

A **Site** beside the inverters, with the sums:
[each sensor, and which belong in the Energy dashboard](energy_dashboard.md#a-masterslave-pair).

Use its *Load power* for the house, not the master's. The master works its
figure out from its own output and the meter, so it leaves out what the slaves
make: in sunshine it reads too low, or below zero.

The grid and the battery are the master's own sensors. A slave has no meter,
so its grid and load sensors say nothing about the house.

The [Sungrow dashboard](dashboard.md#a-master-and-its-slaves) then shows both
inverters as one house.

## If something is off

| What you see | What it is |
| --- | --- |
| No **Master and slave inverters** under an inverter's **Configure** | Only one hybrid inverter is set up, so add the other one; or there is a *Site* already, and its **Configure** has the answer |
| *Site* sensors are unavailable | One of the inverters does not answer; *Inverters counted* says how many do. No sum is shown rather than one that is too low |
| *Load power* of the *Site* is below zero for minutes | Something generates that is not in the cluster. Another make's inverter is [an option of its own](integration_options.md#another-inverter-on-the-same-supply) |
