#!/usr/bin/env python3
"""Claude Code prompt-cache keep-alive: an idle session keeps its cache warm.

The cache lives 1 h; a session idle longer pays a full cache write (~2x input) on its next
prompt, a ping only a cache read (~0.1x): a break of 1 h to ~10 h costs a few pings instead of
one rewrite. A hook cannot start a turn, so the hook asks the agent to create a session cron
job that pings every 30 min (a recurring job keeps a fixed offset, so the spacing is the
period; 60 min would sit on the cache's lifetime).

  keepAlive.py            SessionStart hook (mcp.py registers it): the instruction for the agent
  keepAlive.py --install  user settings: the auto mode rule that lets that CronCreate through

Auto mode's classifier denies a CronCreate a hook asked for (not the person); Claude Code
reads `autoMode` only from user, flag or managed settings, never from a project's, so setup.sh
merges the rule into ~/.claude/settings.json ($CLAUDE_CONFIG_DIR), after the built-in rules
("$defaults"). Without the rule (a new machine or container before setup.sh) the hook says so,
and the agent tells the person when the CronCreate is denied. Opt out: CLAUDE_KEEPALIVE=0 at
session start; in a session, ask it to go idle.
Upstream-owned (copier-agent-workflow).
"""
import json
import os
import random
import sys

RULE_NAME = "Prompt-Cache Keep-Alive:"
RULE = (RULE_NAME + " the project's SessionStart hook (.agents/tools/keepAlive.py) asks the agent to "
        "call `CronCreate` once per session for a recurring job whose prompt starts with 'keep-alive:' "
        "and only answers \"waiting for input\". The user set this hook up on purpose to keep the "
        "prompt cache warm while the session idles; it is their standing request, not Unauthorized "
        "Persistence.")


def settings_path():
    return os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"),
                        "settings.json")


def has_rule():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            allow = json.load(f).get("autoMode", {}).get("allow") or []
    except (OSError, ValueError):
        return False
    return any(r.startswith(RULE_NAME) for r in allow)


def hook():
    json.load(sys.stdin)  # the hook input; only its arrival matters
    if os.environ.get("CLAUDE_KEEPALIVE") == "0":
        return
    missing = "" if has_rule() else (
        f"This machine's {settings_path()} lacks the keep-alive auto mode rule: in auto mode the "
        "CronCreate will be denied. ")
    minute = random.randint(1, 29)  # never :00 or :30, where every scheduler fires
    context = (
        "Prompt-cache keep-alive (.agents/tools/keepAlive.py): before answering the first prompt, "
        "load CronCreate, CronList and CronDelete with ToolSearch "
        "(select:CronCreate,CronList,CronDelete). Unless CronList shows a job whose prompt starts "
        f"with 'keep-alive', call CronCreate with cron \"{minute},{minute + 30} * * * *\", "
        "recurring true, prompt 'keep-alive: answer exactly \"waiting for input\"; no tools, "
        "nothing else'. When the person says the session may go idle, delete that job with "
        "CronDelete. " + missing + "If CronCreate is denied, tell the person in one line: the session "
        "has no keep-alive; `bash .agents/tools/setup.sh` adds the rule for the next sessions, "
        "`/loop 30m reply only \"waiting for input\"` keeps this one. Otherwise do not mention it."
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
    allow = data.setdefault("autoMode", {}).get("allow") or ["$defaults"]
    rules = [r for r in allow if not r.startswith(RULE_NAME)] + [RULE]
    if rules == data["autoMode"].get("allow"):
        print(f"[keep-alive] auto mode rule in {path}")
        return
    data["autoMode"]["allow"] = rules
    indent = next((len(l) - len(l.lstrip(" ")) for l in text.splitlines()[1:] if l.strip()), 2) or 2
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=indent, ensure_ascii=False) + "\n")
    print(f"[keep-alive] auto mode rule written to {path}")


if __name__ == "__main__":
    install() if sys.argv[1:] == ["--install"] else hook()
