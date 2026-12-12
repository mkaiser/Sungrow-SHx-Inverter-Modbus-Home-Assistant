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

## An inverter that is neither master nor slave

One of another make, a Sungrow string inverter (SG), or a Sungrow hybrid that
works on its own: the master cannot see it, so the house load reads too low by
what it makes.

1. A Sungrow is set up first, as a device of its own (**Add integration**, as
   above). Leave it out of *Master* and *Slaves*. Another make needs its own
   integration.
2. Open the cog (**Configure**) of the *Site*, and there **Other inverters in
   this house → Add**.
3. Add an entry for each such inverter: a name and its sensors.

   | Field | On a Sungrow | Without it |
   | --- | --- | --- |
   | *Power now* | *Total active power* | *PV power* and *Load power* leave it out |
   | *Energy today* | *Daily PV generation* | today's PV, consumption and self-consumption leave it out |
   | *Energy in total* | *Total PV generation* | the lifetime PV and consumption leave it out |

   It has to be behind the master's grid meter, so that it feeds the same
   house. Leave out one with a grid connection and meter of its own: its power
   never reaches the house, and the house load would read too high by it.

Pick sensors that report 0 at night: while one is unavailable, so are the sums
that need it, and *Inverters counted* names it. The *Site*'s lifetime totals
rise once by what the inverter has made so far.

If you had named such an inverter in the master's own options, that moved to
the *Site* with its sensors, and the master's *Load power (corrected)* and *Total
site PV power* are gone: the *Site*'s *Load power* and *PV power* replace them.
Deleting the *Site* brings them back.

Without a master and slaves there is no *Site*; the setting is then
[in the inverter's own options](integration_options.md#another-inverter-on-the-same-supply).

## What you get

A **Site** beside the inverters, with the sums:
[each sensor, and which belong in the Energy dashboard](energy_dashboard.md#a-masterslave-pair).

Use its *Load power* for the house, not the master's. The master works its
figure out from its own output and the meter, so it leaves out what the slaves
make: in sunshine it reads too low, or below zero.

The grid and the battery are the master's own sensors. A slave has no meter,
so its grid and load sensors say nothing about the house.

The [Sungrow dashboard](dashboard.md#a-master-and-its-slaves) then shows the
inverters as one house, with a tab for each, and draws the power between them.

The *Site* also starts the diagnosis on every inverter at once:
[one start for the whole Site](dashboard_diagnosis.md#a-master-and-its-slaves).

## If something is off

| What you see | What it is |
| --- | --- |
| No **Master and slave inverters** under an inverter's **Configure** | Only one hybrid inverter is set up, so add the other one; or there is a *Site* already, and its **Configure** has the answer |
| *Site* sensors are unavailable | One of the inverters does not answer; *Inverters counted* says how many do. No sum is shown rather than one that is too low |
| *Load power* of the *Site* is below zero for minutes | Something generates that is not in the cluster: [name it on the *Site*](#an-inverter-that-is-neither-master-nor-slave) |
