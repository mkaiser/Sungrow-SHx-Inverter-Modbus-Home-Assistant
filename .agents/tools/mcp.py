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
               hook runs it, and a permissions.ask rule for setup.sh (auto mode's classifier
               denies it; the rule makes Claude Code ask); nothing else in
               .claude/settings.json changes
  codex        .codex/config.toml, the block between the copier-agent-workflow markers, first
               in the file as dotted keys (Codex loads a project config only for trusted
               projects)
  cursor       .cursor/mcp.json
  cline        its per-user file ~/.cline/data/settings/cline_mcp_settings.json (Cline reads no
               project file; the container's ~/.cline is its own): servers of the source's
               names replaced, others kept, a backup before a change; `type: "http"` becomes
               "streamableHttp", an argument naming a path of the project (".wiki") absolute,
               `${env:NAME}` passed as written. Written only, never checked (outside the repo).
  opencode     opencode.json (shared with kilo): `mcp` in the V1 form both read (OpenCode 2
  kilo         migrates it): {type: "local", command: [command, *args], environment} or {type:
               "remote", url, headers}, `${env:NAME}` as `{env:NAME}`; `instructions` gets
               AGENTS.workflow.md (AGENTS.md's `@AGENTS.workflow.md` is Claude Code's import, which
               neither expands); the file's other keys stay. Kilo rejects a project file holding
               `{env:…}` (it trusts environment references only in user config), so opencode.json
               holds the servers both agents get without one; the others go to .opencode/
               opencode.json (opencode: OpenCode reads it, Kilo does not) and to Kilo's per-user
               file ~/.config/kilo/kilo.json (kilo; merged like Cline's, paths absolute, written only).
               kilo also gets .kilo/kilo.json, opencode.json's `mcp` and `instructions` in Kilo's
               project file (Kilo warns that it no longer falls back to OpenCode's config); its
               other keys are the project's (Kilo's own, e.g. `disabled_providers`)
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


def answers_text():
    """the method's copier answers: the answers file whose `_src_path` names copier-agent-workflow
    (a project may name the file otherwise: `copier copy -a`; a vendored layer has answers of its
    own), else .copier-answers.yml, else the one other answers file with an `agents` answer (a
    template cloned under another name); None without one"""
    import glob
    names = dict.fromkeys([".copier-answers.yml"] + sorted(glob.glob(".copier-answers*.yml")))
    texts = [t for t in (read(n) for n in names) if t is not None]
    mine = [t for t in texts if re.search(r"^_src_path:.*copier-agent-workflow", t, re.M)]
    with_agents = [t for t in texts if re.search(r"^agents:", t, re.M)]
    return mine[0] if mine else read(".copier-answers.yml") or (with_agents[0] if len(with_agents) == 1 else None)


def agents():
    """the `agents` answer of the copier answers (block or flow list); default claude-code"""
    text = answers_text()
    if text is None:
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


def same(old, new, path):
    """old file text holds what mcp.py renders: equal bytes, or for a JSON file the same data (an editor
    or an agent that re-saves the file changes its layout, a final newline, not its content)"""
    if old == new:
        return True
    if old is None or not path.endswith(".json"):
        return False
    try:
        return json.loads(old) == json.loads(new)
    except ValueError:
        return False


SETUP_ASK = ("Bash(bash .agents/tools/setup.sh:*)", "Bash(bash ./.agents/tools/setup.sh:*)")


def claude_settings(old_text, source):
    """.claude/settings.json with the source's read-only tools added to permissions.allow, an ask
    rule for setup.sh in permissions.ask, `attribution` empty unless the project set its own, and the
    keep-alive SessionStart hook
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
    # auto mode's classifier denies setup.sh (it writes the user's settings); an ask rule is resolved
    # first, so Claude Code asks the person instead (read at session start)
    ask = data.setdefault("permissions", {}).setdefault("ask", [])
    ask += [r for r in SETUP_ASK if r not in ask]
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
        out[name] = absolute_args(s)
    return out


def write_user(path, key, servers):
    """merge servers into an agent's per-user file under key: those of the source's names replaced,
    others kept (a symlink is written through). Written only when the data changes, not when the
    agent merely saved its file in another layout; the first change keeps the file as it was in
    <path>.bak, later ones leave that backup alone."""
    old = read(path)
    data = json.loads(old) if old and old.strip() else {}
    before = json.dumps(data, sort_keys=True)
    data.setdefault(key, {}).update(servers)
    if old is not None and json.dumps(data, sort_keys=True) == before:
        return
    new = dump(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if old is not None and not os.path.exists(f"{path}.bak"):
        with open(f"{path}.bak", "w", encoding="utf-8") as f:
            f.write(old)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"mcp.py: wrote {path}")


OPENCODE = "opencode.json"
OPENCODE_ONLY = ".opencode/opencode.json"
OPENCODE_SCHEMA = "https://opencode.ai/config.json"
KILO = ".kilo/kilo.json"
KILO_SCHEMA = "https://app.kilo.ai/config.json"
WORKFLOW = "AGENTS.workflow.md"
KILO_USER = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "kilo", "kilo.json")


def uses_env(s):
    found = []
    deep(s, lambda t: found.append(bool(ENV.search(t))) or t)
    return any(found)


def absolute_args(s):
    """an argument naming a path of the project (".wiki") absolute: for a per-user file"""
    if not isinstance(s.get("args"), list):
        return s
    def project_path(a):  # ".wiki", "sub/proj/.wiki" (a nested copy's): relative, and there
        return (isinstance(a, str) and (a.startswith(".") or "/" in a) and not a.startswith(("-", "/"))
                and os.path.exists(os.path.join(ROOT, a)))
    return {**s, "args": [os.path.join(ROOT, a) if project_path(a) else a for a in s["args"]]}


def opencode_server(s):
    """one source server in OpenCode's V1 `mcp` form (Kilo reads it, OpenCode 2 migrates it)"""
    s = deep(s, lambda t: ENV.sub(r"{env:\1}", t))
    if s.get("url") is not None:
        out = {"type": "remote", "url": s["url"]}
        if s.get("headers"):
            out["headers"] = s["headers"]
        return out
    out = {"type": "local", "command": [s["command"], *(s.get("args") or [])]}
    if s.get("env"):
        out["environment"] = s["env"]
    return out


def opencode_split(source, chosen):
    """(shared, opencode only, kilo only): the servers of opencode.json (both agents, no
    environment reference), of .opencode/opencode.json and of Kilo's per-user file"""
    o = servers_for(source, "opencode") if "opencode" in chosen else None
    k = servers_for(source, "kilo") if "kilo" in chosen else None
    both = [x for x in (o, k) if x is not None]
    shared = {n: v for n, v in both[0].items() if all(n in x for x in both) and not uses_env(v)}
    rest = lambda x: {n: v for n, v in (x or {}).items() if n not in shared}
    return shared, rest(o), rest(k)


def opencode_config(old_text, servers, instructions=True, schema=OPENCODE_SCHEMA):
    """an OpenCode (or Kilo) config with `mcp` from the source and AGENTS.workflow.md in
    `instructions` (added only); the project's other keys stay"""
    data = json.loads(old_text) if old_text and old_text.strip() else {}
    data.setdefault("$schema", schema)
    if instructions and os.path.exists(WORKFLOW) and WORKFLOW not in data.setdefault("instructions", []):
        data["instructions"].append(WORKFLOW)
    data["mcp"] = {n: opencode_server(v) for n, v in servers.items()}
    if not data["mcp"]:
        del data["mcp"]
    return dump(data, indent_of(old_text))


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
    if "opencode" in chosen or "kilo" in chosen:
        shared, opencode_only, _ = opencode_split(source, chosen)
        out[OPENCODE] = opencode_config(read(OPENCODE), shared)
        if "kilo" in chosen:
            out[KILO] = opencode_config(read(KILO), shared, schema=KILO_SCHEMA)
        if opencode_only or read(OPENCODE_ONLY) is not None:
            out[OPENCODE_ONLY] = opencode_config(read(OPENCODE_ONLY), opencode_only, instructions=False)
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


def linked_worktree():
    """a linked worktree (git worktree add, e.g. the update skill's temporary one): it goes away, so the
    agents' per-user files must keep pointing at the main worktree"""
    r = [subprocess.run(["git", "rev-parse", "--path-format=absolute", a], capture_output=True, text=True)
         for a in ("--git-dir", "--git-common-dir")]
    return all(x.returncode == 0 for x in r) and r[0].stdout.strip() != r[1].stdout.strip()


def main(argv):
    os.chdir(ROOT)
    if not os.path.exists(SOURCE):
        print(f"mcp.py: no {SOURCE}, nothing to render", file=sys.stderr)
        return 0
    if nested_in_outer_repo():
        if "--check" not in argv:
            print("mcp.py: nested copy, the outer repository renders the agents' files")
        return 0
    # files mcp.py rewrites are plain JSON: a comment or a trailing comma is named, not a traceback
    user = [] if "--check" in argv else [f for a, f in (("cline", CLINE_USER), ("kilo", KILO_USER)) if a in agents()]
    for path in (SOURCE, ".claude/settings.json", OPENCODE, OPENCODE_ONLY, KILO, *user):
        text = read(path)
        try:
            json.loads(text) if text and text.strip() else None
        except ValueError as e:
            print(f"mcp.py: {path}: not JSON ({e}); mcp.py rewrites this file, so it holds no comments"
                  " and no trailing commas", file=sys.stderr)
            return 1
    source = with_nested(json.loads(read(SOURCE)))
    try:
        validate(source)
        rendered = renders(source)
    except SourceError as e:
        print(f"mcp.py: {SOURCE}: {e}", file=sys.stderr)
        return 1
    stale = []
    for path, text in rendered.items():
        if same(read(path), text, path):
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
    if "--check" not in argv and linked_worktree():
        print("mcp.py: linked worktree - per-user Cline / Kilo files left as is")
        return 0
    if "--check" not in argv and "cline" in agents():
        write_user(CLINE_USER, "mcpServers", cline_servers(source))
    if "--check" not in argv and "kilo" in agents():
        kilo_only = opencode_split(source, agents())[2]
        if kilo_only:
            write_user(KILO_USER, "mcp", {n: opencode_server(absolute_args(v)) for n, v in kilo_only.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
