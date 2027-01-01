---
type: query
title: "How many clients does a wallbox serve on 516?"
tags: [wallbox, ac22e-01, ihomemanager, contention, open]
created: '2027-01-01'
query: "How many TLS sessions does an AC22E-01 serve on port 516 at once, and what does one more do to the others?"
results_count: 0
---

# How many clients does a wallbox serve on 516?

**Open.** No one has counted, as was done for the [WiNet-S](../entities/device-winet-s.md)
([three](../sources/bar12-winet-connections-2026-12-19-summary.md)). What the reports add up to:

| House | Clients of the [wallbox](../entities/device-wallbox.md) | What happened |
| --- | --- | --- |
| [Maximo101](../entities/installation-maximo101.md) | iHomeManager, the owner's own integration, ours | ours got [one word, then nothing](../sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md) |
| Maximo101 | iHomeManager, ours | [everything read](../sources/ac22e01-maximo101-anon-930604-wallbox-tls-summary.md) |
| [WS](../entities/installation-ws.md) | iHomeManager, ours, perhaps the owner's own tool | [dropouts, and the iHomeManager's commands arrived in part](../sources/wallbox-beside-an-ihomemanager-2027-01-01-summary.md) |
| [Omar](../entities/installation-omar.md) | iHomeManager on the LAN, ours | the LAN address was not found, the WLAN address answered, unavailable at times |

A limit of two would fit all four, and so would a wallbox that answers one request at a time and keeps the others waiting.
So would a limit of one where a new client puts the older one out: our entry opens a new session at the next poll, 10 s after a
loss, so the two would take turns, seen as gaps here and as commands arriving in part there. Another project reports about one
client per port on Sungrow's devices (`.wiki/raw/cross-reference-modbus-manager.md`), and at Maximo101 nobody watched whether
charging was still regulated. None of them proves any of the three. At [gerd](../entities/installation-gerd.md) a charge was regulated well beside one TLS client,
but there the inverter reaches the wallbox through its WiNet-S, and by which port is not known.

**What would settle it**: with no car charging, open sessions to 516 one after another and read one word on each, as the
WiNet-S was counted; then see whether the first ones still answer. Read only. And from WS, a debug log of the entry during
Eco Charging with their own tool closed.
