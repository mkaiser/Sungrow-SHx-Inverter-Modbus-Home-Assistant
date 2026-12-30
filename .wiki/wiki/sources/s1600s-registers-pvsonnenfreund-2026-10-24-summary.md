---
type: source
title: s1600s-registers-pvsonnenfreund-2026-10-24.md
source_path: raw/s1600s-registers-pvsonnenfreund-2026-10-24.md
ingested: '2026-12-20'
created: '2026-12-20'
tags: [s1600s, microinverter, registers, unmeasured]
---

# The S1600S's registers, found by an owner

`raw/s1600s-registers-pvsonnenfreund-2026-10-24.md` lists what an owner of two
[S1600S microinverters](../entities/device-s1600s.md) found by scanning and by comparing with iSolarCloud, and
[published](https://github.com/Elric4773/SunGrow-Steuerung/issues/3#issuecomment-6386052363).

| Fact | Value |
| --- | --- |
| Evidence | one owner, two units; no diagnosis, no reading published |
| Transport | Modbus TCP, port 502, unit 1 |
| Registers | 38 values, input only: yield, power, grid, four PV inputs, power limitation, texts |
| Same meaning as on the SH | 5242 (grid frequency), 2582 and 2597 (firmware texts) |
| Not in it | a type code, a daily yield, the codes of 5221 and 5506, holding registers |
| Licence | none stated in the list; the author gave leave to use it in #773 ([the overview](s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md)) |
