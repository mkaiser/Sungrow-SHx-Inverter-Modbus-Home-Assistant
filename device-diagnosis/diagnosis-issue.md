## ➡️ [Send a diagnosis here](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=diagnosis.yml), in an issue of your own

Hi everyone! Thanks to you, this thread has become too long to follow. From now on **each installation has its own issue**, so that your files, your questions and the answers stay together.

- **A new file?** [Open your issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=diagnosis.yml) and drag the `.json` file into it.
- **You have a diagnosis issue already?** Add the file there as a comment: [your diagnosis issues](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues?q=is%3Aissue+label%3Adiagnosis+author%3A%40me).
- **You sent files here before?** They are taken in, no need to send them again. Open an issue with your next one.
- **We are in the middle of a conversation here?** Let's finish it here.

Up to version 1.2.0b2, the integration's own link still leads to this page. Please use the links above.

## Why your diagnosis matters

Sungrow publishes no firmware changelogs, and controls behave differently from one firmware to the next. So **a control appears in the integration only on firmware where a test watched it work**, and those tests come from your installations.

## How to run it

In Home Assistant, open the Sungrow dashboard's **Diagnosis** tab and press **Start** ([step by step, with screenshots](../doc/dashboard_diagnosis.md)). It takes 5 to 40 minutes for each device. No integration installed yet? [Run it in a terminal](README.md#contributing-your-device-diagnosis).

- **The extended test helps most.** It tries each control, watches what the inverter does and puts your setting back ([what it does to your house](README.md#two-modes-read-only-or-with-capability-tests)). Best in daylight with some export, and a battery neither full nor empty.
- **Read-only helps too**, and writes nothing.
- **Is it worth sending?** The Diagnosis tab tells you at the end.

Your serial number is replaced by a stand-in, and your address is left out unless it is a home-network one (such as `192.168.1.20`). Keep the `.log` file to yourself: it holds the real serial.

<img src="../doc/images/development_cycle.drawio.svg" alt="The development cycle, a circle: developers on the left, users on the right. Developers, in this repository: assume, from Sungrow's documents and earlier diagnoses; write a test that holds the assumption; try it on the simulator, a dev Home Assistant against a seed from the register maps; release through the Marketplace. Users, at their installation: run the diagnosis, read-only or the extended test; if the notification asks for it, send the JSON in a diagnosis issue. Developers again: ingest the JSON into the wiki, the register maps and the firmware gates, which leads to the next assumption. In the middle: a control appears once a test watched it work on your firmware." width="600">
