Hi everyone!

**Sungrow Modbus 1.0 is out**: the Home Assistant integration that replaces the YAML package, with a migration that keeps your history ([install it](../doc/installing.md)). It covers hybrid and string inverters, the battery, and reads Sungrow wallboxes, the iHomeManager, the EnergyBridge and the Logger.

Sungrow publishes no firmware changelogs, and controls behave differently between firmware versions: the export limit is written ×10 on some and 1:1 on others, and a PV cut or a schedule works on one version and not the next. So **a control appears in the integration only on firmware where a test watched it work**. Those tests come from your installations.

<img src="../doc/images/development_cycle.drawio.svg" alt="The development cycle, a circle: developers on the left, users on the right. Developers, in this repository: assume, from Sungrow's documents and earlier diagnoses; write a test that holds the assumption; try it on the simulator, a dev Home Assistant against a seed from the register maps; release through the Marketplace. Users, at their installation: run the diagnosis, read-only or the extended test; if the notification asks for it, send the JSON to the diagnosis issue. Developers again: ingest the JSON into the wiki, the register maps and the firmware gates, which leads to the next assumption. In the middle: a control appears once a test watched it work on your firmware." width="600">

**What helps most: the extended test.** It reads everything a read-only diagnosis reads, then tests the controls: it writes each setting, watches what the inverter does, and puts your value back, checked by reading it again. A control it watched work appears on your inverter right away, and once you send the file, for everyone on your firmware. Best in daylight with some export, and a battery neither full nor empty; [what it does to your house, and how to switch parts of it off](README.md#two-modes-read-only-or-with-capability-tests).

**How:** in Home Assistant, the Sungrow dashboard's **Diagnosis** tab: the mode *Extended test* is already chosen, press **Start** ([step by step, with screenshots](../doc/dashboard_diagnosis.md)). In a terminal or with an AI coding agent, see [the diagnosis README](README.md#contributing-your-device-diagnosis): the last question is the test's, and Enter runs it. 5–40 minutes per device. If you would rather nothing is written, *Read-only* still helps: it shows what your device has.

**What to send:** attach the `.json` file to this issue. Your serial is replaced by a stand-in, and your address is left out unless it is a home-network one (such as `192.168.1.20`), which says nothing about where you live. Keep the `.log` file to yourself.

**Which devices are missing:** below, in order of usefulness.

Thanks!
