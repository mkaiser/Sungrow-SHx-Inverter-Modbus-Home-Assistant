---
id: T-378
title: Wallbox entry disturbs iHomeManager
status: Hands
assignee: []
created_date: '2027-01-01T15:59:26Z'
updated_date: '2027-01-01T17:29:55Z'
field_updated_at:
  status: '2027-01-01T16:27:33.597Z'
  assignee: '2027-01-01T16:27:33.597Z'
  labels: '2027-01-01T16:00:06.168Z'
  content: '2027-01-01T17:29:55.074Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 218000
workflow_history:
  - at: '2027-01-01T15:59:27Z'
    status: Ready
  - at: '2027-01-01T16:20:58Z'
    from: Hands
    status: WIP
  - at: '2027-01-01T16:27:33Z'
    from: WIP
    status: Ready
requires:
  - "hands: the #816 owner's debug log of the wallbox entry on 1.2.0b2 during Eco Charging"
  - "hands: gerd's yes, through the maintainer, to count the sessions their wallbox serves, no car charging"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether a wallbox entry of its own keeps an iHomeManager from regulating the wallbox, and stop it if so.

#816 (s-wolfgang, 2026-12-31 and 2027-01-01; SH25T, SBH250, iHomeManager, AC22E-01 on the LAN): with the wallbox entry loaded, Eco Charging did not regulate the power as it should, the iHomeManager's commands reaching the wallbox only in part; it worked again once the owner disabled that entry. Commands by hand in the iSolarCloud app worked throughout. The day before, the wallbox's sensors had dropouts. The owner suspects the shared port 516. One report, no log, not measured here.

What is known (wiki: queries/how-many-clients-does-a-wallbox-serve.md): the iHomeManager is a client of the wallbox on 516. Our entry keeps one session there and only reads, so it cannot overwrite a command; it can take a session or the wallbox's time. Two clients read well beside each other at Maximo101's, where nobody watched the regulation; three did not. This owner has a TLS tool of their own, which may have been the third.

Since 1.2.0b2 the entry waits up to five minutes after a lost link, and the owner is told when adding the wallbox, in a repair and in doc/integration_help.md. Simulated only.

Steps:
1. The owner's answer: was their own tool connected, was the working mode still changed, and a debug log of the entry on 1.2.0b2 during Eco Charging with the tool closed.
2. Count the sessions a wallbox serves, and whether a new one puts an older one out, as bar12's WiNet-S was counted: read only, no car charging, at gerd's AC22E-01, once T-353 (Gerd backup download) no longer needs the tunnel. The maintainer has agreed; gerd's yes is theirs to get.
3. By the count, decide whether the entry connects at all where an iHomeManager drives the wallbox, or shows that one's values instead. Polling less often in the same session is no way out: by evcc's account the wallbox drops a client after 60 s of silence and applies its fallback current.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 17:25 CET: investigated from the code, the wiki and evcc's discussion #20739; nothing changed in the code. Our entry only reads, so either the number of sessions or the wallbox's time is the suspect, neither proven. Reply draft for #816 in tmp/replies.md asks the questions of step 1. Next: the owner's answer, the maintainer's word on steps 2 and 3.

2027-01-01 17:48 CET: investigated further, no code changed. A wallbox serving one client, the newer putting the older out, fits both of the owner's symptoms too; our entry reopens its session 10 s after a loss, for as long as it runs. Step 3's poll once a minute is withdrawn: by evcc's account the wallbox drops a client after 60 s of silence and applies its fallback current. Proposed for 1.2.0b3, asked of the maintainer, not answered yet: a growing wait after a lost session (10 s, 30 s, 1 min, 5 min); a warning where an iHomeManager entry reports a charger, and the known limitation; then the count at gerd's (read only, no car, after T-353 (Gerd backup download), with gerd's yes), which decides whether the entry connects at all beside an iHomeManager. That one's own entry already shows the charger's status and power.

2027-01-01 17:59 CET: the maintainer follows the recommendation, and wants it in 1.2.0b2. Built: the wait after a lost link (next poll, 30 s, 1 min, 5 min, started again only after 30 good polls), one read instead of one per block when the link is gone, a step of its own before a wallbox is added beside an iHomeManager that reports a charger, a repair while it runs (an ignored one stays ignored, a disabled entry takes it down), and the known limitation. Left: the count at gerd's, read only, no car, after T-353 (Gerd backup download) and with gerd's yes, which the maintainer gets; then whether the entry connects at all beside an iHomeManager; and the #816 owner's word on 1.2.0b2.

2027-01-01 18:12 CET: committed as 6b4fb52, in 1.2.0b2 (release run 53170884608, not published yet). Next as above: the count at gerd's, and the #816 owner's word.

2027-01-01 18:29 CET: 1.2.0b2 with it is published.
<!-- SECTION:NOTES:END -->
