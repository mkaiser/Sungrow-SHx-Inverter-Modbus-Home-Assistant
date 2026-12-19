---
name: copier-agent-workflow-keep-alive-on
description: Start this session's prompt-cache keep-alive job (the 30-min cron ping that also saves the session), or switch it to ping-only. Use when the maintainer says to keep the session alive, to turn the keep-alive back on, or after a session started with CLAUDE_KEEPALIVE=0.
---

# Keep-alive on

The job is the one `.agents/tools/keepAlive.py` has a session create at start (mechanism: its
docstring); its cron and prompt come from that script, never from a copy here.

1. Load the tools: ToolSearch `select:CronCreate,CronList,CronDelete`.
2. The job's spec, from the hook itself (`ping` when the maintainer asked for pings without
   saves; else the full job):
   `echo '{}' | env -u CLAUDE_KEEPALIVE python3 .agents/tools/keepAlive.py`
   (ping-only: `CLAUDE_KEEPALIVE=ping` in place of `-u CLAUDE_KEEPALIVE`). Its
   `additionalContext` names the cron and the prompt (between the single quotes after
   `prompt`).
3. CronList: a job whose prompt starts with `keep-alive` and matches the wanted mode: report
   it, stop. One of the other mode: CronDelete it first.
4. CronCreate with that cron, `recurring: true`, that prompt.
5. Reply in one line: job id, mode (save or ping-only), next run as CronCreate reports it.
   Denied: say so with the hook's own fallback (`bash .agents/tools/setup.sh` for the next
   sessions, the `/loop` line for this one).
