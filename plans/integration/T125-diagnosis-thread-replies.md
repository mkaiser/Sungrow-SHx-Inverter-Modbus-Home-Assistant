# T125 - Replies owed in the diagnosis thread (#786)

Drafts for the maintainer to post. **No agent posts or opens anything on GitHub in the maintainer's name**
(`AGENTS.md`); a draft lives here until the maintainer has posted it, then goes.

## Owed

- **Omar** (`omarr1000`): why *Reset these settings* never cleared, and what to press. His repair was raised by a
  run whose snapshot predates `Snapshot.moved`, so it lists the whole snapshot: *Try again* fails once on 33209,
  then *Keep the current value* closes it, and auto repeat can be switched on again.
- **nicklas-la**: the SG capability test and its auto repeat, and the recording, for a sunny day after the snow.
- **The announcement**: recording, and auto repeat for an SG and an iHomeManager, pointing at
  `device-diagnosis/devices-wanted.md` rather than at a person (the asks are its rows 2, 4 and 9). The
  maintainer posts it when more work here has landed.

## Drafts

### Omar

> @omarr1000 Thanks, both your runs found real problems. The register that held your repair up is 33209
> (forced-charging days): it refuses every write on your firmware, the test's own write of the value it
> already held included, so it was most likely never changed. The repair kept asking to put back something it
> cannot write, and while it stayed open, auto repeat stayed blocked. With 0.1.61 (preview channel): press
> *Try again* once, then **Keep the current value**, and switch auto repeat on again. The test no longer counts a
> register as changed when it only wrote back its own value.

### nicklas-la

> @nicklas-la An SG now has its own capability test, and auto repeat for it is on the preview channel: set
> **Diagnosis: mode** to *Extended test (auto repeat)* and press **Diagnosis: start**. Whenever the inverter
> feeds in enough, it checks the power limitation and puts your setting back, until each check has an answer.
> Switch **Diagnosis: record** on beside it, for a day of sun once the snow is gone, and send the file here.

### Announcement

Check against what has landed before posting.

> Two things are new.
>
> **Recording (since 0.1.59).** Every device page has a **Diagnosis: record** switch. It only reads, keeps going
> through restarts until you switch it off, and travels inside the diagnosis file. A day or more shows what one
> diagnosis, a moment, cannot. Most wanted for an iHomeManager, a Sungrow Logger and any SG string inverter
> across a sunny day: which and why are in
> [devices wanted](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/proper-ha-integration/device-diagnosis/devices-wanted.md).
>
> **Auto repeat for SG inverters and the iHomeManager (0.1.61, preview channel).** Set *Diagnosis: mode* to *Extended
> test (auto repeat)* and press *Diagnosis: start*. It runs whenever the device can answer a check still open,
> puts every setting back, and stops once nothing is left. An SG checks its power limitation in daylight; an
> iHomeManager reads back its feed-in and active power limitations and caps export for half a minute while the
> house exports, never touching a limitation that is already on. What each may do is under *Configure*. Leave
> the recording on beside it, and send the diagnosis file here.

## Status

- 2026-11-30: written; nothing posted.
- 2026-11-30: 0.1.61 is released, carrying everything the three drafts name; the versions in them are
  corrected (the recording shipped in 0.1.59). Nothing posted.
