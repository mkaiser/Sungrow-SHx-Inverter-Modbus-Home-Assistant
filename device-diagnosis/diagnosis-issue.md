## ➡️ [Send a diagnosis here](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml), in its own issue

Hi everyone! From now on, each diagnosis is processed in its own issue. This thread has become too long to follow, and questions got lost in it.

- **To send a diagnosis**, [open an issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml) and drag the `.json` file into it. If you send another one for the same installation later, add it there as a comment.
- **Anything still open from this thread?** Please [open a separate issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new/choose) for it, so that it gets an answer.
- **Files you sent here** are taken in. No need to send them again.

**From version 1.2.0 on, this gets easier:** when a diagnosis has finished, its notification and the Diagnosis tab link straight to the new issue, with your model and firmware already in the title. You only add the file. In older versions, the link still leads to this page.

## Why and when your diagnosis matters

<img src="../doc/images/HA-dashboard-diagnosis-send.png" alt="The red box on the Diagnosis tab: Please send us this diagnosis data, with the reason, here a firmware no diagnosis has reached the project from" width="380" align="right">

Sungrow publishes no firmware changelogs, and controls behave differently from one firmware to the next. So **a control appears in the integration only on firmware where a test watched it work**, and those tests come from your installations.

When a run has finished, the Diagnosis tab tells you whether to send it. The red box appears when

- a control worked that is not enabled on your firmware yet: your file unlocks it for everyone with that firmware;
- nobody has sent a diagnosis of your firmware yet;
- a check had an unexpected result.

No red box? Then the run showed nothing new, and you don't need to send it.

## How to run it

In Home Assistant, open the Sungrow dashboard's **Diagnosis** tab and press **Start** ([step by step, with screenshots](../doc/dashboard_diagnosis.md)). No integration installed yet? [Run it in a terminal](README.md#contributing-your-device-diagnosis).

- **The extended, continuous test helps most**: mode *Extended test* with *Continuous mode* on. It tries each control, watches what the inverter does and puts your setting back ([what it does to your house](README.md#two-modes-read-only-or-with-capability-tests)). Then it goes on by itself whenever the sun, the load or the battery allows a check that is still missing.
- **Read-only helps too**, and writes nothing.

Your serial number is replaced by a stand-in, and your address is left out unless it is a home-network one (such as `192.168.1.20`). Keep the `.log` file of a terminal run to yourself: it holds the real serial.

<img src="../doc/images/development_cycle.drawio.svg" alt="The development cycle, a circle: developers on the left, users on the right. Developers, in this repository: assume, from Sungrow's documents and earlier diagnoses; write a test that holds the assumption; try it on the simulator, a dev Home Assistant against a seed from the register maps; release through the Marketplace. Users, at their installation: run the diagnosis, read-only or the extended test; if the notification asks for it, send the JSON in a diagnosis issue. Developers again: ingest the JSON into the wiki, the register maps and the firmware gates, which leads to the next assumption. In the middle: a control appears once a test watched it work on your firmware." width="600">
