---
name: copier-agent-workflow-keep-alive-off
description: Stop this session's prompt-cache keep-alive job so the session may go idle. Use when the maintainer says to turn the keep-alive off, stop the pings, or that the session may go idle.
---

# Keep-alive off

1. Load the tools: ToolSearch `select:CronList,CronDelete`.
2. CronList; CronDelete every job whose prompt starts with `keep-alive`.
3. Reply in one line: the job ids deleted, or "no keep-alive job". No save, no other tools.

Back on: skill copier-agent-workflow-keep-alive-on. Off from the start of a session:
`CLAUDE_KEEPALIVE=0` in its environment.
