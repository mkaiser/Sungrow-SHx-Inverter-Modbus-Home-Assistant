#!/usr/bin/env python3
"""Render the agents' MCP configuration from one source, .agents/mcp.json.

The source (project-owned) holds {"mcpServers": {name: server}}; a server is what Claude Code
and Cursor take (`command`/`args`/`env`, or `type: "http"` + `url`/`headers`), plus two keys
only this script reads:
  readOnlyTools  tools of the server that read only: allowed without asking (Claude Code
                 permissions.allow in .claude/settings.json)
  agents         limit the server to these agents (default: all)
A value from the environment is written `${env:NAME}` in the source (never a secret itself);
each agent gets its own form:
  claude-code  `${NAME}` (Claude Code expands it in command, args, env, url, headers)
  cursor       `${env:NAME}` as written (Cursor's config interpolation)
  codex        no interpolation: an `Authorization` header `Bearer ${env:NAME}` becomes
               `bearer_token_env_var`, a header that is exactly `${env:NAME}` becomes
               `env_http_headers`, an `env` entry `NAME = "${env:NAME}"` becomes `env_vars`
               (forwarded); anything else with `${env:…}` is an error, not a wrong file
Per agent of the copier answer `agents` (.copier-answers.yml):
  claude-code  .mcp.json, and permissions.allow entries mcp__<server>__<tool> for the
               `readOnlyTools` (added only), plus an empty `attribution` when the key is
               missing (AGENTS.workflow.md: no Co-Authored-By; Claude Code otherwise asks
               for one in every session), and the SessionStart hook keepAlive.py when no
               hook runs it; nothing else in .claude/settings.json changes
  codex        .codex/config.toml, the block between the copier-agent-workflow markers, first
               in the file as dotted keys (Codex loads a project config only for trusted
               projects)
  cursor       .cursor/mcp.json
  cline        its per-user file ~/.cline/data/settings/cline_mcp_settings.json (Cline reads no
               project file; the container's ~/.cline is its own): servers of the source's
               names replaced, others kept, a backup before a change; `type: "http"` becomes
               "streamableHttp", an argument naming a path of the project (".wiki") absolute,
               `${env:NAME}` passed as written. Written only, never checked (outside the repo).
  mcp.py            write the project files
  mcp.py --check    exit 1 when a project file differs from its render (gate, precommit)
Nested copies (`nested_copies` in backlog/config.yml): each with an initialised wiki
(<dir>/.wiki/wiki) gets a server `llmwiki-<folder name>` here, read-only tools as the source's
`llmwiki` (a source server of that name wins). A copy that is itself nested in a larger
repository (git prefix not empty) renders nothing: the agents read the outer repository's files.
Runs in its own copy's root (.agents/tools/../..), from any directory. Upstream-owned.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = ".agents/mcp.json"
META = ("readOnlyTools", "agents")
KEEPALIVE = ".agents/tools/keepAlive.py"
ENV = re.compile(r"\$\{env:([A-Za-z_][A-Za-z0-9_]*)\}")
BARE = re.compile(r"\$\{(?!env:)[A-Za-z_]")


class SourceError(Exception):
    """a source entry an agent's file cannot express"""


def deep(v, fn):
    """apply fn to every string inside v"""
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, list):
        return [deep(x, fn) for x in v]
    if isinstance(v, dict):
        return {k: deep(x, fn) for k, x in v.items()}
    return v


def validate(source):
    for name, s in source.get("mcpServers", {}).items():
        def bare(text):
            if BARE.search(text):
                raise SourceError(f"{name}: {text!r}: write environment values as ${{env:NAME}}")
            return text
        deep({k: v for k, v in s.items() if k not in META}, bare)
BEGIN, END = "# BEGIN copier-agent-workflow mcp (.agents/tools/mcp.py)", "# END copier-agent-workflow mcp"


def agents():
    """the `agents` answer from .copier-answers.yml (block or flow list); default claude-code"""
    try:
        text = open(".copier-answers.yml", encoding="utf-8").read()
    except OSError:
        return ["claude-code"]
    m = re.search(r"^agents:\s*\[(.*?)\]\s*$", text, re.M)
    if m:
        return [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
    m = re.search(r"^agents:\s*\n((?:\s*-\s*.+\n?)+)", text, re.M)
    if m:
        return [re.sub(r"^\s*-\s*", "", x).strip().strip("'\"") for x in m.group(1).splitlines() if x.strip()]
    return ["claude-code"]


def servers_for(source, agent):
    out = {}
    for name, s in source.get("mcpServers", {}).items():
        if agent in (s.get("agents") or [agent]):
            out[name] = {k: v for k, v in s.items() if k not in META}
    return out


def dump(obj, indent=2):
    return json.dumps(obj, indent=indent, ensure_ascii=False) + "\n"


def indent_of(text):
    """the indent of a JSON file's first key, so a rewrite keeps the file's style (2 if none)"""
    m = re.match(r"\{[ \t]*\r?\n([ \t]+)\S", text or "")
    return m.group(1) if m else 2


def toml_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{json.dumps(k)} = {toml_value(x)}" for k, x in v.items()) + " }"
    return json.dumps(str(v), ensure_ascii=False)


def codex_server(name, s):
    """one server in Codex's keys: ${env:NAME} only where Codex reads a variable by name"""
    def plain(what, text):
        if isinstance(text, str) and ENV.search(text):
            raise SourceError(f"{name}: {what} {text!r}: Codex cannot read an environment variable there")
        return text
    out = {}
    if s.get("command") is not None:
        out["command"] = plain("command", s["command"])
    if s.get("args") is not None:
        out["args"] = [plain("argument", a) for a in s["args"]]
    env, env_vars = {}, []
    for k, v in (s.get("env") or {}).items():
        m = ENV.fullmatch(v) if isinstance(v, str) else None
        if m and m.group(1) == k:
            env_vars.append(k)
        elif m:
            raise SourceError(f"{name}: env {k} = {v!r}: Codex forwards a variable only under its own name"
                              f" (write {k} = \"${{env:{k}}}\")")
        else:
            env[k] = plain(f"env {k}", v)
    if env:
        out["env"] = env
    if env_vars:
        out["env_vars"] = env_vars
    if s.get("url") is not None:
        out["url"] = plain("url", s["url"])
    static, from_env = {}, {}
    for h, v in (s.get("headers") or {}).items():
        bearer = re.fullmatch(r"Bearer \$\{env:([A-Za-z_][A-Za-z0-9_]*)\}", v) if isinstance(v, str) else None
        whole = ENV.fullmatch(v) if isinstance(v, str) else None
        if bearer and h.lower() == "authorization":
            out["bearer_token_env_var"] = bearer.group(1)
        elif whole:
            from_env[h] = whole.group(1)
        else:
            static[h] = plain(f"header {h}", v)
    if static:
        out["http_headers"] = static
    if from_env:
        out["env_http_headers"] = from_env
    return out


def codex_block(servers):
    """dotted keys (no table header), so the block can stand at the top of config.toml and
    root keys written after it stay root keys"""
    lines = [BEGIN]
    for name, s in servers.items():
        for key, value in codex_server(name, s).items():
            lines.append(f"mcp_servers.{json.dumps(name)}.{key} = {toml_value(value)}")
    lines.append(END)
    return "\n".join(lines) + "\n"


def with_block(old, block):
    """the block first in the file (dotted keys must precede every table), the rest kept"""
    rest = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", old or "", count=1, flags=re.S)
    rest = rest.lstrip("\n")
    return block + ("\n" + rest if rest.strip() else "")


def claude_settings(old_text, source):
    """.claude/settings.json with the source's read-only tools added to permissions.allow,
    `attribution` empty unless the project set its own, and the keep-alive SessionStart hook
    (startup and resume) unless a hook runs keepAlive.py already. Only adds: entries already there
    (the project's own, or of a tool no longer read-only) stay; remove those by hand. Keeps
    the file's indent."""
    data = json.loads(old_text) if old_text and old_text.strip() else {}
    allow = list(data.get("permissions", {}).get("allow", []))
    for name, s in source.get("mcpServers", {}).items():
        if "claude-code" in (s.get("agents") or ["claude-code"]):
            allow += [e for e in (f"mcp__{name}__{t}" for t in s.get("readOnlyTools", [])) if e not in allow]
    if allow or "allow" in data.get("permissions", {}):
        data.setdefault("permissions", {})["allow"] = allow
    data.setdefault("attribution", {"commit": "", "pr": ""})
    start = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    if not any(KEEPALIVE in h.get("command", "") for e in start for h in e.get("hooks", [])):
        start.append({"matcher": "startup|resume", "hooks": [
            {"type": "command", "command": f'python3 "$CLAUDE_PROJECT_DIR/{KEEPALIVE}"'}]})
    return dump(data, indent_of(old_text))



CLINE_USER = os.path.expanduser("~/.cline/data/settings/cline_mcp_settings.json")


def cline_servers(source):
    out = {}
    for name, s in servers_for(source, "cline").items():
        if s.get("type") == "http":
            s = {**s, "type": "streamableHttp"}
        if isinstance(s.get("args"), list):
            s = {**s, "args": [os.path.join(ROOT, a) if isinstance(a, str) and a.startswith(".")
                               and os.path.exists(os.path.join(ROOT, a)) else a for a in s["args"]]}
        out[name] = s
    return out


def write_cline(source, path=CLINE_USER):
    """merge the source's servers into Cline's per-user file (a symlink is written through)"""
    old = read(path)
    data = json.loads(old) if old and old.strip() else {}
    data.setdefault("mcpServers", {}).update(cline_servers(source))
    new = dump(data)
    if new == old:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if old is not None:
        with open(f"{path}.bak", "w", encoding="utf-8") as f:
            f.write(old)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"mcp.py: wrote {path}")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def renders(source):
    """{path: new text} of the project files"""
    out, chosen = {}, agents()
    if "claude-code" in chosen:
        claude = deep(servers_for(source, "claude-code"), lambda t: ENV.sub(r"${\1}", t))
        out[".mcp.json"] = dump({"mcpServers": claude})
        out[".claude/settings.json"] = claude_settings(read(".claude/settings.json"), source)
    if "cursor" in chosen:
        out[".cursor/mcp.json"] = dump({"mcpServers": servers_for(source, "cursor")})
    if "codex" in chosen:
        out[".codex/config.toml"] = with_block(read(".codex/config.toml"), codex_block(servers_for(source, "codex")))
    return out



READ_ONLY = ["wiki_status", "wiki_query", "wiki_lint", "wiki_list_pages", "wiki_list_sources", "wiki_read_page",
             "wiki_read_index"]


def nested_copies():
    try:
        sys.path.insert(0, os.path.join(ROOT, "backlog", "tools"))
        import backlog_files as bf
        return bf.nested_copies()
    except (ImportError, OSError):
        return []


def with_nested(source):
    """the source plus an llmwiki server per nested copy's wiki"""
    servers = dict(source.get("mcpServers", {}))
    ro = servers.get("llmwiki", {}).get("readOnlyTools", READ_ONLY)
    for d in nested_copies():
        name = "llmwiki-" + re.sub(r"[^a-z0-9-]+", "-", os.path.basename(d).lower()).strip("-")
        if os.path.isdir(os.path.join(d, ".wiki", "wiki")) and name not in servers:
            servers[name] = {"type": "stdio", "command": "llmwiki-mcp", "args": [f"{d}/.wiki"], "readOnlyTools": list(ro)}
    return {**source, "mcpServers": servers}


def nested_in_outer_repo():
    r = subprocess.run(["git", "rev-parse", "--show-prefix"], capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() != ""


def main(argv):
    os.chdir(ROOT)
    if not os.path.exists(SOURCE):
        print(f"mcp.py: no {SOURCE}, nothing to render", file=sys.stderr)
        return 0
    if nested_in_outer_repo():
        if "--check" not in argv:
            print("mcp.py: nested copy, the outer repository renders the agents' files")
        return 0
    source = with_nested(json.loads(read(SOURCE)))
    try:
        validate(source)
        rendered = renders(source)
    except SourceError as e:
        print(f"mcp.py: {SOURCE}: {e}", file=sys.stderr)
        return 1
    stale = []
    for path, text in rendered.items():
        if read(path) == text:
            continue
        if "--check" in argv:
            stale.append(path)
            continue
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"mcp.py: wrote {path}")
    if stale:
        print(f"mcp.py: {', '.join(stale)} differ from {SOURCE}: run python3 .agents/tools/mcp.py", file=sys.stderr)
        return 1
    if "--check" not in argv and "cline" in agents():
        write_cline(source)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
