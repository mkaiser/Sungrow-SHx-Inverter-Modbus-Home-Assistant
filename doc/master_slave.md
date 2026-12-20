# Several inverters in one house

Two or more inverters that feed the same house behind **one grid meter** can be
added up. Tell the integration which inverter the meter is wired to and what
else makes power, and a **Site** appears beside them: PV, house load and
consumption of the whole house.

You need it because only the inverter with the grid meter knows about the grid,
and it works out the house load from its own output and that meter. What the
other inverters make is missing from it: in sunshine the load reads too low, or
below zero.

| Your second inverter is | It is | Go to |
| --- | --- | --- |
| a Sungrow hybrid (SH), joined by Sungrow's own communication cable | a **slave**; the one with the meter is its **master** | [Setting them up](#setting-them-up) |
| a Sungrow hybrid (SH), added later, without that cable | **on its own** | [Example: a second hybrid added later](#example-a-second-hybrid-added-later) |
| another make, or a Sungrow string inverter (SG) | an **other inverter** | [Another make, or an SG](#another-make-or-an-sg) |
| only measured by the meter's second clamp | on the **meter's channel 2** | [The meter's channel 2](#the-meters-channel-2) |

Inverters that each have a **grid meter of their own** are not one Site. Leave
them alone here; [what to do with them](energy_dashboard.md#inverters-that-do-not-work-together).

## Setting them up

Each Sungrow is added on its own, and it does not matter which comes first.

1. **Settings → Devices & services → Add integration → Sungrow Modbus
   (preview)**, then **Search my network for it**. The range to search is the
   one the *inverters* are in, which need not be Home Assistant's.
2. Pick the first inverter. One that is listed twice answers at its own LAN
   port and through its WiNet-S: take the LAN port.
3. **Do these inverters belong together?** Choose the **inverter with the grid
   meter**. Then tick the others: under **Slaves** if Sungrow's communication
   cable joins them to it, otherwise under **Other Sungrow hybrids on their
   own**.

   ![The setup's question, with the inverter on the grid meter chosen and one slave ticked](images/HA-settings-setup-cluster.png)

   Where the integration could tell, master and slaves are filled in already: a
   slave's device address is not 1. Through a WiNet-S that address is hidden and
   you answer yourself. The serial number is on the inverter's nameplate.
4. Give the inverter a name. It becomes part of every entity id.
5. The other inverter now waits under **Settings → Devices & services**, as
   *Discovered*. Press **Add** there. You are not asked about the two again.

**Site** has meanwhile appeared beside the first inverter. Until the second one
is there, it says under **Settings → Repairs** which is missing.

If you type the addresses in yourself (**I know the address**), a slave's
device address is usually 2 on its own LAN port, and every inverter's is 1
through a WiNet-S. The question then comes with the second inverter.

### Inverters that are set up already

Open **Settings → Devices & services → Sungrow Modbus (preview)**, press the
cog (**Configure**) of either inverter, and open **Inverters that belong
together**. One answer is enough, at either inverter.

![The options' section with the inverter on the grid meter chosen and one slave ticked](images/HA-settings-configure-cluster.png)

## Example: a second hybrid added later

A house has an **SH6.0RT** with a battery and the grid meter, a DTSU666-20.
An **SH5.0RT** without a battery is added. There is no cable between the two
inverters; the new one's output runs through the meter's **second set of
clamps** (channel 2), and only the SH6.0RT reads that meter.

**What to set**

1. Add the SH5.0RT as a device of its own: **Add integration → Search my
   network for it**. It needs a network connection of its own, its LAN port or
   a WiNet-S.
2. When asked whether they belong together (for inverters that are there
   already: **Configure → Inverters that belong together**):

   | Field | Choose |
   | --- | --- |
   | *Inverter with the grid meter (master)* | SH6.0RT |
   | *Slaves* | nothing |
   | *Other Sungrow hybrids on their own* | SH5.0RT |

3. Only if you had already answered *What is on the meter's channel 2?* at the
   SH6.0RT: open **Configure** of the *Site* and check that it now says **An
   inverter picked above**. It is set that way for you.

   ![The Site's options: SH6.0RT with the grid meter, no slave, SH5.0RT ticked as on its own, and channel 2 set to an inverter picked above](images/HA-settings-configure-site-retrofit.png)

That is all. No power sensor has to be picked anywhere: the SH5.0RT is counted
from its own readings, and channel 2 adds nothing on top. It does not matter to
the *Site* then whether the second clamps were fitted the right way round.

**What you get**, with the SH6.0RT making 3000 W, the SH5.0RT 2000 W and 4200 W
going to the grid:

| Sensor | Shows | |
| --- | --- | --- |
| SH6.0RT *Load power* | -1200 W | wrong for the house: it leaves the SH5.0RT out |
| *Site* *PV power* | 5000 W | both inverters |
| *Site* *Load power* | 800 W | what the house uses |

(Conversion losses are left out of the example.)

![The Site's drawing: both inverters with their PV, one grid and one house](images/HA-dashboard-site-retrofit.png)

- **If you had *Load power (corrected)* and *Total site PV power***, they have
  become the *Site*'s *Load power* and *PV power*. Their entity ids and their
  history stay.
- **Energy dashboard**: add *Total PV generation* of **each** inverter as a
  solar source of its own. Grid and battery come from the SH6.0RT
  ([every field](energy_dashboard.md#several-inverters)).
- **The SH5.0RT's own grid and load sensors** say nothing about the house,
  because it has no meter.

Check it once in daylight: the *Site*'s *Load power* should look like what your
house uses, and never stay below zero. This has been tested with simulated
inverters and not yet at a real house of this kind, so
[tell us](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions)
if it does not add up.

## Another make, or an SG

The integration cannot read another make's inverter, and an SG is read as a
device of its own, so name their sensors.

**Without a Site yet** (one Sungrow hybrid and, say, a Fronius):

1. Set the other inverter up first: another make with its own integration, an
   SG with this one.
2. **Configure** of the Sungrow with the grid meter → **Another inverter on the
   same supply**, and pick its power sensor. That alone gives you [two corrected
   power sensors](integration_options.md#another-inverter-on-the-same-supply).
3. For the whole house in kWh and the dashboard's drawing too, also tick
   **Show the whole house on a Site**. The two corrected sensors become the
   *Site*'s and keep their history.
4. Then open **Configure** of the *Site*, and under **Other inverters in this
   house** give the inverter its energy sensors.

**With a Site**: **Configure** of the *Site* → **Other inverters in this house →
Add**, one entry for each such inverter:

| Field | On an SG | Without it |
| --- | --- | --- |
| *Power now* | *Total active power* | it has to be there |
| *Energy today* | *Daily PV generation* | today's PV, consumption and self-consumption leave it out |
| *Energy in total* | *Total PV generation* | the lifetime PV and consumption leave it out |

It has to be behind the same grid meter, so that it feeds the same house. Leave
out one with a grid connection and meter of its own: its power never reaches
the house, and the house load would read too high by it.

Pick sensors that report 0 at night: while one is unavailable, so are the sums
that need it, and *Inverters counted* names it. The *Site*'s lifetime totals
rise once by what the inverter has made so far.

## The meter's channel 2

Some meters have a second set of clamps (a DTSU666-20, an EnergyBridge). The
question *What is on the meter's channel 2?* appears under **Configure** while
they measure power, so open it in daylight. On a *Site*:

| Answer | When | What it does |
| --- | --- | --- |
| *An inverter picked above* | the clamps are on a Sungrow hybrid that the *Site* counts already | nothing is added: it would be counted twice |
| *Another inverter* | the clamps are the only thing that measures it, or its integration is missing | its power is added to *PV power* and *Load power*. The sums in kWh leave it out, because the clamps count none |
| *A load in the house* | a heat pump, a wallbox | nothing: the house load has it already |

Name an inverter **once**: on this page by its sensors, or by channel 2, not
both.

## Changing it later

The **Site** has the answer from then on, not the inverters:

- **The meter on another inverter, or one inverter more or less**: the cog
  (**Configure**) of the *Site*. Its sensors and their history stay.
- **No longer adding them up**: delete the *Site*. What you had named in an
  inverter's own options goes back there, and so do its corrected sensors.
- **An inverter's entry deleted**: the *Site* stays and names it under
  **Settings → Repairs**. Add the inverter again and it is counted again.

The inverters' own entities and their history stay as they are either way.

## What you get

A **Site** beside the inverters, with the sums:
[each sensor, and which belong in the Energy dashboard](energy_dashboard.md#a-site).

Use its *Load power* for the house, not an inverter's. The grid is the sensors
of the inverter with the meter, and a battery those of the inverter it is
wired to. An inverter without a meter has grid and load sensors that say
nothing about the house.

The [Sungrow dashboard](dashboard.md#a-site) then shows the
inverters as one house, with a tab for each, and draws the power between them.

The *Site* also starts the diagnosis on every Sungrow hybrid it counts:
[one start for the whole Site](dashboard_diagnosis.md#a-master-and-its-slaves).

## If something is off

| What you see | What it is |
| --- | --- |
| No **Inverters that belong together** under an inverter's **Configure** | Only one hybrid inverter is set up, so add the other one; or there is a *Site* already, and its **Configure** has the answer |
| *Site* sensors are unavailable | One of the inverters does not answer; *Inverters counted* says how many do. No sum is shown rather than one that is too low |
| *Load power* of the *Site* is below zero for minutes | Something generates that the *Site* does not know: [name it](#another-make-or-an-sg) |
| *Load power* or *PV power* of the *Site* is too high by one inverter | It is counted twice: by its own readings and by [channel 2](#the-meters-channel-2) or a sensor |
