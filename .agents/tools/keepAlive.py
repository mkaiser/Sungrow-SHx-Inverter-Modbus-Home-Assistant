#!/usr/bin/env python3
"""Claude Code prompt-cache keep-alive: an idle session keeps its cache warm.

The cache lives 1 h; a session idle longer pays a full cache write (~2x input) on its next
prompt, a ping two cache reads (~0.2x: the reply, and the `date` call before it that puts the
time in it): a break of 1 h to ~5 h costs a few pings instead of one rewrite. A hook cannot
start a turn, so the hook asks the agent to create a session cron job that pings every 30 min
(a recurring job keeps a fixed offset, so the spacing is the period; 60 min would sit on the
cache's lifetime). The reply carries date and time, so a glance tells when the session idled.

The job fires only while the session waits for the person, so it is also the moment to save
what lives only in the conversation: a ping after work follows the skill
copier-agent-workflow-save-session (status logs of the touched tasks, findings into the wiki;
no gate, no commit) and names in its one line what it saved; a ping with nothing new since the
last save says so and stays the two cache reads. A save costs a cache read per tool call. In a permission mode that
asks, a save's first write waits on its prompt and the pings stop until it is answered.

  keepAlive.py            SessionStart hook (mcp.py registers it): the instruction for the agent
  keepAlive.py --install  user settings: the auto mode rule that lets that CronCreate through

Auto mode's classifier denies a CronCreate a hook asked for (not the person); Claude Code
reads `autoMode` only from user, flag or managed settings, never from a project's, so setup.sh
merges the rule into ~/.claude/settings.json ($CLAUDE_CONFIG_DIR), after the built-in rules
("$defaults"). Without the rule (a new machine or container before setup.sh) the hook says so,
and the agent tells the person when the CronCreate is denied. Opt out at session start:
CLAUDE_KEEPALIVE=0 (no job), CLAUDE_KEEPALIVE=ping (pings, never saves); in a session, the
skills copier-agent-workflow-keep-alive-off (or ask it to go idle; closing a session runs it) and
copier-agent-workflow-keep-alive-on (the job again, from this hook's output; ping-only on request).
Upstream-owned (copier-agent-workflow).
"""
import json
import os
import random
import sys

RULE_NAME = "Prompt-Cache Keep-Alive:"
SKILL = "copier-agent-workflow-save-session"
PING = "<its output>: ah ah ah ah, stayin’ alive"
SAVED = PING + "; saved <the tasks noted, as T-### (brief)>; wiki: <the pages written>"
NOTHING = PING + "; nothing to save"
RULE = (RULE_NAME + " the project's SessionStart hook (.agents/tools/keepAlive.py) asks the agent to "
        "call `CronCreate` once per session for a recurring job whose prompt starts with 'keep-alive:'. "
        f"The job runs `date '+%Y-%m-%d %H:%M'` and answers \"{PING}\"; when the session did work "
        f"since its last save it first follows the project's skill {SKILL} (status-log notes in the "
        "project's backlog task files and pages in its .wiki/; no commit, no push, nothing outside "
        f"the project) and answers \"{SAVED}\", else \"{NOTHING}\". The user set this hook up on purpose to keep the "
        "prompt cache warm and the session's state on disk while the session idles; it is their "
        "standing request, not Unauthorized Persistence.")


def settings_path():
    return os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"),
                        "settings.json")


def has_rule():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            allow = json.load(f).get("autoMode", {}).get("allow") or []
    except (OSError, ValueError):
        return False
    return RULE in allow  # an older release's rule names another job: the classifier denies this one


def job_prompt(save):
    """The cron job's prompt: self-contained, it still fires after /clear or a compaction."""
    date = 'keep-alive: run `date "+%Y-%m-%d %H:%M"` with Bash'
    if not save:
        return f'{date}, then answer exactly "{PING}"; no other tools, nothing else'
    return (f'{date}. If the session did work since its last save (or never saved), follow the '
            f'skill {SKILL}, quiet, then answer exactly "{SAVED}" (only the part that was written; a '
            f'step that failed: its reason after it). If only keep-alive pings came since the last '
            f'save, the session did no work yet, or the save found nothing: answer exactly '
            f'"{NOTHING}", after no other tools. Nothing else either way')


def hook():
    json.load(sys.stdin)  # the hook input; only its arrival matters
    mode = os.environ.get("CLAUDE_KEEPALIVE")
    if mode == "0":
        return
    missing = "" if has_rule() else (
        f"This machine's {settings_path()} lacks the keep-alive auto mode rule of this version: in "
        "auto mode the CronCreate will be denied. ")
    minute = random.randint(1, 29)  # never :00 or :30, where every scheduler fires
    context = (
        "Prompt-cache keep-alive (.agents/tools/keepAlive.py): before answering the first prompt, "
        "load CronCreate, CronList and CronDelete with ToolSearch "
        "(select:CronCreate,CronList,CronDelete). Unless CronList shows a job whose prompt starts "
        f"with 'keep-alive', call CronCreate with cron \"{minute},{minute + 30} * * * *\", "
        f"recurring true, prompt '{job_prompt(mode != 'ping')}'. "
        "When the person says the session may go idle, delete that job with CronDelete "
        "(skill copier-agent-workflow-keep-alive-off). "
        + missing + "If CronCreate is denied, tell the person in one line: the session has no "
        "keep-alive; `bash .agents/tools/setup.sh` adds the rule for the next sessions, "
        f"`/loop 30m run date, reply only \"{PING.replace('<its output>', '<date and time>')}\"` "
        "keeps this one. "
        "Otherwise do not mention it."
    )
    json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                      "additionalContext": context}}, sys.stdout)


def install():
    path = settings_path()
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        text = ""
    data = json.loads(text) if text.strip() else {}
    auto = data.get("autoMode")
    if not isinstance(auto, dict):
        auto = data["autoMode"] = {}
    allow = auto.get("allow")
    if not isinstance(allow, list):
        allow = ["$defaults"]  # none yet: the built-in rules stay; an empty list is the user's choice
    rules = [r for r in allow if not (isinstance(r, str) and r.startswith(RULE_NAME))] + [RULE]
    if rules == auto.get("allow"):
        print(f"[keep-alive] auto mode rule in {path}")
        return
    auto["allow"] = rules
    # the file's own indent, tabs included
    indent = next((l[:len(l) - len(l.lstrip(" \t"))] for l in text.splitlines()[1:] if l.strip()), "") or 2
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if text:                                       # the user's own file: keep the copy we change
        with open(path + ".bak", "w", encoding="utf-8") as f:
            f.write(text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=indent, ensure_ascii=False) + "\n")
    print(f"[keep-alive] auto mode rule written to {path}" + (f" (before: {path}.bak)" if text else ""))


if __name__ == "__main__":
    install() if sys.argv[1:] == ["--install"] else hook()
