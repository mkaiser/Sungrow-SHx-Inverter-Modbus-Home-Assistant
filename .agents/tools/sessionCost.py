#!/usr/bin/env python3
"""What a fresh Claude Code session sends before any work, from its session transcripts.

  sessionCost.py history                     first-call usage per session, oldest first
  sessionCost.py breakdown <session.jsonl>   size of each part of that session's first request
                                             (--skills: the skill listing by source)
  sessionCost.py overrides                   skillOverrides keys that name no skill (exit 1)

Reads ~/.claude/projects/<cwd, non-alphanumerics as '-'>/*.jsonl (--project: another cwd).
`breakdown` needs the recorded request (`api-request-shape` / `api-request-blob` entries of
recent Claude Code versions; undocumented, may change); `/context` is the documented view.
Its tokens are the part's characters scaled by the measured usage (prefix and messages apart).
Every turn re-reads the whole context (cache read ~0.1x input); a new session writes its
messages part afresh (1 h cache write ~2x). A/B a setting: from the project root, with a clean
environment, `claude -p "Reply with the single word ok. Use no tools." --max-turns 1
--output-format json --settings '<json>'` and compare `usage` (headless loads fewer tools and
connectors than an IDE session: compare like with like).

Hide what the project never uses in .claude/settings.json: `enableArtifact: false`,
`disableClaudeAiConnectors: true` (every claude.ai connector), `skillOverrides` keyed by the
listed name (`anthropic-skills:docx`). Project and local settings can only turn these off.
An override whose key names no skill is ignored without a word, and its skill comes back when
a release renames it; `overrides` finds such keys: one headless run (Haiku, one turn, a few
tenths of a cent) with every key forced on lists every skill there is, and a key missing from
that list names none (--listing: a saved stream-json init line instead of the run).
"""
import argparse, glob, json, os, re, subprocess, sys


def config_dir():
    """Claude Code's user folder: CLAUDE_CONFIG_DIR (the devcontainer sets it), else ~/.claude"""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def project_dir(cwd):
    return os.path.join(config_dir(), "projects", re.sub(r"[^A-Za-z0-9]", "-", cwd))


def entries(path):
    for line in open(path):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):  # a line that is JSON but no entry (a bare list or string) is skipped
            yield d


def first_call(path):
    """(timestamp, start kind, usage, model) of the first API reply, or None."""
    kind, ts = "startup", None
    for d in entries(path):
        if d.get("type") == "user":
            ts = ts or d.get("timestamp")
            if "<command-name>/clear" in json.dumps(d.get("message", {}).get("content", "")):
                kind = "clear"
        if d.get("type") == "attachment" and (d.get("attachment") or {}).get("type") == "hook_success":
            m = re.search(r"SessionStart:(\w+)", json.dumps(d["attachment"]))
            if m:
                kind = m.group(1)
        if d.get("type") == "assistant" and d.get("message", {}).get("usage"):
            return ts or d.get("timestamp"), kind, d["message"]["usage"], d["message"].get("model")
    return None


def history(args):
    rows = []
    for f in glob.glob(os.path.join(project_dir(args.project), "*.jsonl")):
        r = first_call(f)
        if r:
            rows.append((r[0] or "", os.path.basename(f)[:8]) + r[1:])
    print("timestamp                 session  kind     total   read   write  model")
    for ts, sid, kind, u, model in sorted(rows):
        rd, wr = u.get("cache_read_input_tokens", 0), u.get("cache_creation_input_tokens", 0)
        print(f"{ts[:19]:25} {sid}  {kind:7} {rd + wr + u.get('input_tokens', 0):6} {rd:6} {wr:6}  {model}")


def section_sizes(text):
    """Split the environment system message at its known section headers."""
    heads = list(re.finditer(r"^(# .*|## [^\n]*|The following [^\n]*|Available agent types[^\n]*|"
                             r"While auto mode[^\n]*|Today.s date[^\n]*)$", text, re.M))
    out, prev = [], ("(before first header)", 0)
    for m in heads:
        out.append((prev[0], m.start() - prev[1]))
        prev = (m.group(0)[:60], m.start())
    out.append((prev[0], len(text) - prev[1]))
    return [(h, n) for h, n in out if n]


def breakdown(args):
    es = list(entries(args.session))
    shapes = [d for d in es if d.get("type") == "api-request-shape"]
    reqs = [d for d in es if d.get("type") == "api-request"]
    if not shapes or not reqs:
        sys.exit("no recorded request in this transcript")
    shape, req = shapes[0]["shape"], reqs[0]
    blobs = {d["hash"]: d["message"] for d in es if d.get("type") == "api-request-blob"}
    usage = first_call(args.session)[2]
    prefix_chars = len(json.dumps(shape.get("tools", []))) + sum(len(b.get("text", "")) for b in shape["system"])
    msg_chars = sum(len(c.get("text", "")) for h in req["tail"] for c in blobs[h]["content"])
    rp = usage.get("cache_read_input_tokens", 0) / max(prefix_chars, 1)
    rm = (usage.get("cache_creation_input_tokens", 0) + usage.get("input_tokens", 0)) / max(msg_chars, 1)

    def row(label, n, r):
        print(f"{n:7}  {round(n * r):6}  {label}")

    print(f"usage: {usage.get('cache_read_input_tokens')} read + {usage.get('cache_creation_input_tokens')} write"
          f" + {usage.get('input_tokens')} input")
    print("  chars  ≈tokens  part")
    tools = shape.get("tools", [])
    groups = {}
    for t in tools:
        name = t.get("name", "?")
        g = "mcp " + name.split("__")[1] if name.startswith("mcp__") else "built-in tools"
        groups[g] = groups.get(g, 0) + len(json.dumps(t))
    for g, n in sorted(groups.items(), key=lambda x: -x[1]):
        row(f"[prefix] {g}", n, rp)
    for i, b in enumerate(shape["system"]):
        row(f"[prefix] system[{i}]", len(b.get("text", "")), rp)
    for h in req["tail"]:
        m = blobs[h]
        for c in m["content"]:
            t = c.get("text", "")
            if not t:
                continue
            if m["role"] == "system" and len(t) > 5000:
                for head, n in section_sizes(t):
                    row(f"[msg] {head}", n, rm)
            else:
                row(f"[msg] {m['role']}: {t[:60]!r}", len(t), rm)
    if args.skills:
        proj = set(os.listdir(os.path.join(args.project, ".claude/skills"))) if os.path.isdir(
            os.path.join(args.project, ".claude/skills")) else set()
        for h in req["tail"]:
            for c in blobs[h]["content"]:
                t = c.get("text", "")
                if "The following skills are available" not in t:
                    continue
                s = t[t.index("The following skills are available"):]
                s = s[:s.index("\nWhile auto mode")] if "\nWhile auto mode" in s else s
                grp = {}
                for it in re.split(r"\n(?=- )", s)[1:]:
                    name = re.match(r"- ([A-Za-z0-9:_-]+)", it).group(1).rstrip(":")
                    k = "project" if name in proj else name.split(":")[0] if ":" in name else "other"
                    grp.setdefault(k, [0, 0])
                    grp[k][0] += len(it)
                    grp[k][1] += 1
                for k, (n, cnt) in sorted(grp.items(), key=lambda x: -x[1][0]):
                    row(f"  skills {k} ({cnt})", n, rm)


def overrides(args):
    keys = {}
    for f in (os.path.join(args.project, ".claude/settings.json"),
              os.path.join(args.project, ".claude/settings.local.json"),
              os.path.join(config_dir(), "settings.json")):
        try:
            for k in json.load(open(f)).get("skillOverrides", {}):
                keys.setdefault(k, f)
        except (OSError, ValueError):
            continue
    if not keys:
        print("no skillOverrides")
        return
    if args.listing:
        lines = open(args.listing).read().splitlines()
    else:
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        try:
            run = subprocess.run(
                ["claude", "-p", "ok", "--max-turns", "1", "--model", "haiku", "--output-format", "stream-json",
                 "--verbose", "--no-session-persistence",
                 "--settings", json.dumps({"skillOverrides": {k: "on" for k in keys}})],
                cwd=args.project, env=env, capture_output=True, text=True, timeout=300)
            lines = run.stdout.splitlines()
        except (OSError, subprocess.TimeoutExpired):
            lines = []  # no claude on PATH: the message below
    init = None
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("type") == "system" and d.get("subtype") == "init":
            init = d
            break
    if init is None:
        sys.exit("no init event: is claude on PATH and signed in?")
    names = set(init.get("skills", [])) | set(init.get("slash_commands", []))
    stale = {k: f for k, f in keys.items() if k not in names}
    for k, f in sorted(stale.items()):
        print(f"names no skill: {k}  ({f})")
    print(f"{len(keys) - len(stale)} of {len(keys)} skillOverrides keys name a skill")
    if stale:
        sys.exit(1)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--project", default=os.getcwd())
sub = p.add_subparsers(dest="cmd", required=True)
sub.add_parser("history").set_defaults(fn=history)
b = sub.add_parser("breakdown")
b.add_argument("session")
b.add_argument("--skills", action="store_true", help="split the skill listing by source")
b.set_defaults(fn=breakdown)
o = sub.add_parser("overrides")
o.add_argument("--listing", help="a saved stream-json output to read instead of running claude")
o.set_defaults(fn=overrides)
a = p.parse_args()
a.fn(a)
