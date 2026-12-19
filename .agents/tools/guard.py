#!/usr/bin/env python3
"""The agents' pre-tool hook: one entry point for every agent, rules in guard modules.

  guard.py              the hook: reads the tool call (JSON) from stdin, runs every guard module,
                        answers in the calling agent's form
  guard.py --write      register the hook for each agent of the copier answer `agents`
  guard.py --check      exit 1 when a registration differs from its render (gate, precommit)
  guard.py --selftest   the payload parser and each module's CASES

Guard modules: `.agents/guards/*.py` of this copy (upstream's and the project's own) and of each
top-level folder that carries one (`<layer>/.agents/guards/`: a vendored layer adds its rules there);
a file name already seen wins (this copy's first). A module defines `check(call)` returning a reason
(blocks) or None, and may define `CASES = [(tool, arguments, blocked), ...]` for --selftest.
`call` carries: agent (claude | cline | cursor | opencode | kilo), tool (the agent's tool name), args
(its arguments), shell (a tool that runs commands: a known shell, any tool with a command argument, an MCP
tool with a script / code argument), mcp (an MCP call), commands() (the shell text), segments() (its commands,
each a list of words, quotes resolved; name(word): a command word without its folder), paths() (path arguments
and patch headers; every string of an MCP call), strings() (every string). A module that raises blocks the call.

Payloads (the agent is told by the payload's shape):
  Claude Code; Copilot (VS Code, CLI: PascalCase PreToolUse, Claude tool names); VS Code's Claude
  harness; Codex: tool_name / tool_input - Copilot's camelCase preToolUse: toolName / toolArgs.
  Block: exit 2, the reason on stderr.
  Cline: {"preToolUse": {"toolName", "parameters"}} (CLI: {"tool_call": {"name", "input"}}).
  Answer: {"cancel": true|false, "errorMessage"} on stdout.
  Cursor: hook_event_name beforeShellExecution (command), beforeReadFile (file_path),
  beforeMCPExecution / preToolUse (tool_name, tool_input). Answer: {"permission": "allow"|"deny"};
  a deny also exits 2.
  OpenCode (its plugin): {"opencode": {"action", "resources", "metadata"}}, a permission check (shell:
  the command; read, edit, glob, grep, list, external_directory: paths; an MCP tool: action
  <server>_<tool>, its arguments in metadata.input). Kilo (its plugin): {"kilo": {"tool", "args",
  "mcp"}} (mcp: the tool is one of a running MCP server's, <server>_<tool>). Block: exit 2, the
  reason on stderr (the plugin denies with it).
Registrations (--write; only the guard's own entry changes, the rest of each file stays):
  claude-code  .claude/settings.json hooks.PreToolUse, matcher "*" (Copilot and VS Code's
               Claude harness read this file too)
  codex        .codex/hooks.json, the same shape (Codex reads a repo layer only when trusted)
  cursor       .cursor/hooks.json beforeShellExecution, beforeReadFile, beforeMCPExecution,
               failClosed
  cline        .clinerules/hooks/PreToolUse, a script calling this one (executable); Cline runs
               it only while its setting "Enable Hooks" is on (cline.py turns it back on)
  opencode     .opencode/plugins/agent-guard.ts: OpenCode 2's permission `evaluate` hook, which
               every permission check passes (subagents' too), denies what this script blocks
  kilo         .kilo/plugins/agent-guard.ts: Kilo (OpenCode 1's plugin API) `tool.execute.before`,
               which throws what this script blocks
               (both: a re-export of .agents/tools/guardPlugin.mjs, which runs this script)
The registered command finds this script without CLAUDE_PROJECT_DIR and blocks (exit 2) when the
script or python3 is missing: a guard that cannot run lets nothing through.
Runs in its own copy's root (.agents/tools/../..), from any directory. Upstream-owned.
"""
import importlib.util
import json
import os
import re
import sys

# no __pycache__ beside the guard modules or mcp.py: a project commits with git add -A
sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARK = ".agents/tools/guard.py"
COMMAND = ('g="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}/' + MARK + '"; '
           '[ -f "$g" ] || { echo "agent guard missing: $g" >&2; exit 2; }; python3 "$g"; rc=$?; '
           '[ $rc -ne 127 ] || { echo "agent guard: no python3 here" >&2; exit 2; }; '
           # any other exit (a crash, Windows' python3 alias: 49) blocks too: Claude Code runs the tool on 1
           '[ $rc -eq 0 ] || [ $rc -eq 2 ] || echo "agent guard failed (exit $rc)" >&2; [ $rc -eq 0 ] || exit 2')

# Tool classes across agents (runtime names; Copilot reports Claude names with PascalCase PreToolUse)
SHELL_TOOLS = {"Bash", "bash", "powershell", "Shell", "shell", "run_commands", "execute_command", "run_in_terminal",
               "exec_command", "local_shell", "Monitor"}
# any other tool with one of these arguments runs commands too (PowerShell, a CLI's new shell tool): its text goes
# through the shell checks; an MCP tool also with a script / code argument (a script runner). Patch tools carry their
# patch in `command` and are no shell; a non-MCP `script` (Claude's Workflow: JavaScript with prompts) is none either
COMMAND_KEYS = ("command", "commands", "cmd")
MCP_COMMAND_KEYS = COMMAND_KEYS + ("script", "code")
PATCH_TOOLS = {"apply_patch"}
SHELL_LOWER = {t.lower() for t in SHELL_TOOLS}
# MCP calls: every string argument counts as a path (an MCP server may act where no other guard reaches, e.g. a
# host-side app opening a document by name); Cline wraps them in these tools
MCP_TOOLS = {"use_mcp_tool", "access_mcp_resource"}
# keys whose values are paths (or path patterns, URLs); content keys (content, new_string, file_text,
# diff) stay out, so writing prose about a rule stays possible
PATH_KEYS = {"file_path", "filePath", "path", "paths", "files", "file_paths", "notebook_path", "pattern", "glob",
             "url", "uri", "dir", "directory", "target_file", "absolute_path", "relative_path", "include"}
# OpenCode 2 permission actions whose resources are paths (or path patterns)
OPENCODE_PATH_ACTIONS = {"read", "edit", "glob", "grep", "list", "external_directory"}
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$"
                        r"|^(?:---|\+\+\+) (?:[ab]/)?(\S+)", re.MULTILINE)


def dejson(v):
    """a JSON-encoded string as its value (Cline and Copilot pass some arguments that way)"""
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def strings_of(v):
    """every string inside a JSON value (JSON-encoded strings opened)"""
    v = dejson(v)
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings_of(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings_of(x)


def _path_values(v, key=None):
    v = dejson(v)
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _path_values(x, k)
    elif isinstance(v, list):
        for x in v:
            yield from _path_values(x, key)
    elif isinstance(v, str) and v and key in PATH_KEYS:
        yield v


def _commands(v):
    v = dejson(v)
    if isinstance(v, str):
        return [v]
    if isinstance(v, list):
        return [c for x in v for c in _commands(x)]
    if isinstance(v, dict):
        out = []
        for k in MCP_COMMAND_KEYS:
            if k in v:
                out += _commands(v[k])
        args = dejson(v.get("args"))
        if isinstance(args, list):
            out.append(" ".join(str(a) for a in args))
        return out
    return []


# --- shell text as commands (for guard modules: call.segments()) ---
# a heredoc's body goes, the rest of its opening line stays (`cat <<EOF > f; git commit -n`)
HEREDOC = re.compile(r"(?ms)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$")
# commands whose arguments are text: `echo git commit-tree is blocked`, `grep -v git commit -n`
TEXT_COMMANDS = {"echo", "printf", "grep", "egrep", "fgrep", "rg"}
SEPARATORS = set(";|&\n()`")


def _segments(cmd):
    """the commands of a shell text, each a list of words with the quotes removed: split at an
    unquoted ; | & newline ( ) or backtick; a backslash-newline joins lines; # starts a comment"""
    segments, words, cur, quote, word = [], [], [], None, False
    i, n = 0, len(cmd)

    def end_word():
        nonlocal cur, word
        if word:
            words.append("".join(cur))
        cur, word = [], False

    while i < n:
        c = cmd[i]
        if quote == "'":
            if c == "'":
                quote = None
            else:
                cur.append(c)
        elif quote == '"':
            if c == '"':
                quote = None
            elif c == "\\" and cmd[i + 1:i + 2] in ('"', "\\", "$", "`", "\n"):
                i += 1
                if cmd[i] != "\n":
                    cur.append(cmd[i])
            else:
                cur.append(c)
        elif c in "'\"":
            quote, word = c, True
        elif c == "\\" and i + 1 < n:
            i += 1
            if cmd[i] != "\n":
                cur.append(cmd[i])
                word = True
        elif c in " \t\r":
            end_word()
        elif c == "#" and not word:
            while i + 1 < n and cmd[i + 1] != "\n":
                i += 1
        elif c in SEPARATORS:
            end_word()
            segments.append(words)
            words = []
        else:
            cur.append(c)
            word = True
        i += 1
    end_word()
    segments.append(words)
    return [s for s in segments if s]


def _name(token):
    return re.split(r"[/\\]", token)[-1].lower()


def shell_segments(cmd):
    """the commands inside a shell text, each a list of words: split where the shell splits it, quotes
    respected (a quoted argument, a commit message and a heredoc's body are text; a subshell, a command
    substitution outside double quotes and a continued line are commands). A text command (echo, grep)
    is left out; a command handed to another shell (`bash -c "..."`, `eval "..."`) is opened too."""
    for tokens in _segments(HEREDOC.sub(r"\3", cmd)):
        if _name(tokens[0]) in TEXT_COMMANDS:
            continue
        yield tokens
        for k, t in enumerate(tokens[:-1]):
            name = _name(t)
            if (name in ("bash", "sh", "zsh", "dash") and re.fullmatch(r"-\w*c\w*", tokens[k + 1]) and k + 2 < len(tokens)) \
                    or name == "eval":
                yield from shell_segments(tokens[k + 2] if name != "eval" else " ".join(tokens[k + 1:]))


class Call:
    """one tool call, whatever agent made it"""

    def __init__(self, agent, tool, args, mcp=False):
        self.agent, self.tool, self.args = agent, tool or "", dejson(args) if args is not None else {}
        self.mcp = mcp or self.tool.startswith("mcp__") or self.tool in MCP_TOOLS
        self.shell = (self.tool in SHELL_TOOLS or self.tool.lower() in SHELL_LOWER
                      or (self.tool not in PATCH_TOOLS and isinstance(self.args, dict)
                          and any(k in self.args for k in (MCP_COMMAND_KEYS if self.mcp else COMMAND_KEYS))))

    def commands(self):
        """the shell text of a shell tool (command / commands / cmd / script, + args); [] otherwise"""
        return _commands(self.args) if self.shell else []

    def segments(self):
        """every command of the shell text, as a list of words (shell_segments)"""
        for cmd in self.commands():
            yield from shell_segments(cmd)

    @staticmethod
    def name(token):
        """a command word without its folder, lower case (`/usr/bin/Git` -> git)"""
        return _name(token)

    def paths(self):
        """path arguments (any depth) and the file names in patch headers (apply_patch); of an MCP call every
        string"""
        if self.mcp:
            return self.strings()
        out = list(_path_values(self.args))
        for t in strings_of(self.args):
            if "*** Begin Patch" in t or "\n+++ " in t:
                out += [next(g for g in m.groups() if g) for m in PATCH_FILE.finditer(t)]
        return out

    def strings(self):
        return list(strings_of(self.args))


def parse(data):
    """the Call of a hook payload"""
    if isinstance(data.get("preToolUse"), dict):  # Cline extension
        c = data["preToolUse"]
        return Call("cline", c.get("toolName"), c.get("parameters"))
    if isinstance(data.get("tool_call"), dict):  # Cline CLI
        c = data["tool_call"]
        return Call("cline", c.get("name"), c.get("input"))
    event = data.get("hook_event_name", "")
    if "cursor_version" in data or event in ("beforeShellExecution", "beforeReadFile", "beforeMCPExecution"):
        if event == "beforeShellExecution":
            return Call("cursor", "Shell", {"command": data.get("command", "")})
        if event == "beforeReadFile":
            return Call("cursor", "Read", {"file_path": data.get("file_path", "")})
        return Call("cursor", data.get("tool_name"), data.get("tool_input"), mcp=event == "beforeMCPExecution")
    if isinstance(data.get("opencode"), dict):  # OpenCode 2 plugin: a permission check
        c = data["opencode"]
        res = [r for r in c.get("resources") or [] if isinstance(r, str)]
        action = c.get("action") or ""
        mcp_input = (c.get("metadata") or {}).get("input") if isinstance(c.get("metadata"), dict) else None
        if isinstance(mcp_input, dict):  # an MCP tool's check: action <server>_<tool>, its arguments
            return Call("opencode", action, mcp_input, mcp=True)
        if action == "shell":
            args = {"commands": res}
        elif action in OPENCODE_PATH_ACTIONS:
            args = {"paths": res}
        else:
            args = {"resources": res}
        return Call("opencode", action, args)
    if isinstance(data.get("kilo"), dict):  # Kilo plugin: tool.execute.before
        c = data["kilo"]
        return Call("kilo", c.get("tool"), c.get("args"), mcp=c.get("mcp") is True)
    if "toolName" in data:  # Copilot, camelCase preToolUse
        return Call("claude", data.get("toolName"), data.get("toolArgs"))
    return Call("claude", data.get("tool_name"), data.get("tool_input"))


def answer(agent, why):
    """(stdout, stderr, exit code) in the agent's form"""
    if agent == "cline":
        return json.dumps({"cancel": True, "errorMessage": why} if why else {"cancel": False}), "", 0
    if agent == "cursor":
        out = {"permission": "deny", "user_message": why, "agent_message": why} if why else {"permission": "allow"}
        return json.dumps(out), why or "", 2 if why else 0
    return "", why or "", 2 if why else 0


def guard_files():
    """[(name, path)] of the guard modules: this copy's first, then each top-level folder's"""
    dirs = [os.path.join(ROOT, ".agents", "guards")]
    try:
        tops = sorted(d for d in os.listdir(ROOT) if d != ".git" and os.path.isdir(os.path.join(ROOT, d)))
    except OSError:
        tops = []
    dirs += [os.path.join(ROOT, d, ".agents", "guards") for d in tops]
    seen = {}
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".py") and not f.startswith("_"):
                seen.setdefault(f, os.path.join(d, f))
    return list(seen.items())


def load(name, path):
    spec = importlib.util.spec_from_file_location("guard_" + re.sub(r"\W", "_", name[:-3]), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verdict(call, modules):
    """the first module's reason to block, or None"""
    for name, mod in modules:
        try:
            why = mod.check(call)
        except Exception as e:  # a guard that fails lets nothing through
            return f"guard {name} failed ({type(e).__name__}: {e}) - fix it or report it"
        if why:
            return f"blocked by {name}: {why}"
    return None


def modules():
    out = []
    for name, path in guard_files():
        try:
            out.append((name, load(name, path)))
        except Exception as e:
            out.append((name, _Broken(e)))
    return out


class _Broken:
    def __init__(self, e):
        self.e = e

    def check(self, call):
        raise RuntimeError(f"does not load: {self.e}")


def run_hook():
    raw = sys.stdin.buffer.read()  # bytes: a Windows python decodes stdin as cp1252 and fails on UTF-8
    if not raw.strip():
        return 0  # not a hook call: nothing to guard
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
        if not isinstance(data, dict):
            raise ValueError("no JSON object")
        call = parse(data)
        out, err, rc = answer(call.agent, verdict(call, modules()))
    except Exception as e:  # a call the guard cannot read lets nothing through
        why = f"agent guard could not read the call ({type(e).__name__}: {e}) - report it"
        cline = b'"preToolUse"' in raw or b'"tool_call"' in raw
        out, err, rc = answer("cline" if cline else "claude", why)
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return rc


# --- registrations ---------------------------------------------------------------------------

def _mcp():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mcp
    return mcp


def _own(entry):
    return MARK in json.dumps(entry)


def claude_shape(old_text):
    """a Claude-format hook file (.claude/settings.json, .codex/hooks.json) with the guard first in
    PreToolUse; other entries and keys stay"""
    m = _mcp()
    data = json.loads(old_text) if old_text and old_text.strip() else {}
    hooks = data.setdefault("hooks", {})
    pre = [e for e in hooks.get("PreToolUse", []) if not _own(e)]
    hooks["PreToolUse"] = [{"matcher": "*", "hooks": [{"type": "command", "command": COMMAND}]}] + pre
    return m.dump(data, m.indent_of(old_text))


def cursor_shape(old_text):
    m = _mcp()
    data = json.loads(old_text) if old_text and old_text.strip() else {}
    data.setdefault("version", 1)
    hooks = data.setdefault("hooks", {})
    for event in ("beforeShellExecution", "beforeReadFile", "beforeMCPExecution"):
        hooks[event] = [{"command": COMMAND, "failClosed": True}] + [e for e in hooks.get(event, []) if not _own(e)]
    return m.dump(data, m.indent_of(old_text))


CLINE_HOOK = ".clinerules/hooks/PreToolUse"
CLINE_SCRIPT = f"""#!/usr/bin/env bash
# Cline's pre-tool hook (written by {MARK} --write; never edit): the agent guard, which answers
# Cline with {{"cancel": ...}}. Cline runs it only while "Enable Hooks" is on (.agents/tools/cline.py
# turns it back on at every container start). Without the guard or python3 every tool call is cancelled.
root="$(cd "$(dirname "${{BASH_SOURCE[0]}}")/../.." && pwd)"
guard="$root/{MARK}"
if [ ! -f "$guard" ] || ! command -v python3 >/dev/null 2>&1; then
    echo '{{"cancel": true, "errorMessage": "agent guard missing ({MARK} or python3)"}}'
    exit 0
fi
exec python3 "$guard"
"""
EXECUTABLE = {CLINE_HOOK}

# OpenCode and Kilo load plugins, not hook commands: one re-export of guardPlugin.mjs each, top-level
# lines only, so a formatter of any indent width leaves the file as written
PLUGIN_NOTE = f"// The agent guard (written by {MARK} --write; never edit): .agents/tools/guardPlugin.mjs\n"
OPENCODE_PLUGIN = ".opencode/plugins/agent-guard.ts"
OPENCODE_SCRIPT = PLUGIN_NOTE + 'export { opencodeGuard as default } from "../../.agents/tools/guardPlugin.mjs";\n'
KILO_PLUGIN = ".kilo/plugins/agent-guard.ts"
KILO_SCRIPT = PLUGIN_NOTE + 'export { AgentGuard } from "../../.agents/tools/guardPlugin.mjs";\n'


def renders():
    m = _mcp()
    out, chosen = {}, m.agents()
    if "claude-code" in chosen:
        out[".claude/settings.json"] = claude_shape(m.read(".claude/settings.json"))
    if "codex" in chosen:
        out[".codex/hooks.json"] = claude_shape(m.read(".codex/hooks.json"))
    if "cursor" in chosen:
        out[".cursor/hooks.json"] = cursor_shape(m.read(".cursor/hooks.json"))
    if "cline" in chosen:
        out[CLINE_HOOK] = CLINE_SCRIPT
    if "opencode" in chosen:
        out[OPENCODE_PLUGIN] = OPENCODE_SCRIPT
    if "kilo" in chosen:
        out[KILO_PLUGIN] = KILO_SCRIPT
    return out


def register(check):
    m = _mcp()
    if m.nested_in_outer_repo():
        if not check:
            print("guard.py: nested copy, the outer repository registers the hook")
        return 0
    stale = []
    for path, text in renders().items():
        runs = path not in EXECUTABLE or os.access(path, os.X_OK)
        if m.read(path) == text and runs:
            continue
        if check:
            stale.append(path)
            continue
        if m.read(path) != text:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        if path in EXECUTABLE and not os.access(path, os.X_OK):
            # only when needed: on a Windows bind mount the file is root's and 777, and chmod is refused
            os.chmod(path, 0o755)
        print(f"guard.py: wrote {path}")
    if stale:
        print(f"guard.py: the agent guard is not registered in {', '.join(stale)}: run python3 {MARK} --write",
              file=sys.stderr)
        return 1
    return 0


# --- self-test -------------------------------------------------------------------------------

PAYLOADS = [  # (payload, agent, tool, a shell call, paths)
    ({"tool_name": "Read", "tool_input": {"file_path": "/w/a.md"}}, "claude", "Read", False, ["/w/a.md"]),
    ({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}}, "claude", "Bash", True, []),
    ({"toolName": "view", "toolArgs": "{\"path\": \"/w/a.md\"}"}, "claude", "view", False, ["/w/a.md"]),
    ({"tool_name": "apply_patch", "tool_input": {"command": "*** Begin Patch\n*** Update File: d/x.md\n*** End Patch"}},
     "claude", "apply_patch", False, ["d/x.md"]),
    ({"preToolUse": {"toolName": "read_files", "parameters": {"paths": "[\"d/x.pdf\"]"}}}, "cline", "read_files", False,
     ["d/x.pdf"]),
    ({"preToolUse": {"toolName": "run_commands", "parameters": {"commands": ["ls", "make"]}}}, "cline", "run_commands",
     True, []),
    ({"tool_call": {"name": "read_files", "input": {"files": [{"path": "d/y"}]}}}, "cline", "read_files", False, ["d/y"]),
    ({"hook_event_name": "beforeReadFile", "cursor_version": "2", "file_path": "/w/a"}, "cursor", "Read", False, ["/w/a"]),
    ({"hook_event_name": "beforeShellExecution", "cursor_version": "2", "command": "make"}, "cursor", "Shell", True, []),
    ({"opencode": {"action": "shell", "resources": ["git status"]}}, "opencode", "shell", True, []),
    ({"opencode": {"action": "read", "resources": ["d/x.md"]}}, "opencode", "read", False, ["d/x.md"]),
    ({"opencode": {"action": "subagent", "resources": ["general"]}}, "opencode", "subagent", False, []),
    ({"opencode": {"action": "srv_open", "resources": ["*"], "metadata": {"input": {"name": "d/x"}}}}, "opencode",
     "srv_open", False, ["d/x"]),
    ({"opencode": {"action": "srv_run", "resources": ["*"], "metadata": {"input": {"script": "x"}}}}, "opencode",
     "srv_run", True, ["x"]),
    ({"kilo": {"tool": "bash", "args": {"command": "make", "description": "build"}}}, "kilo", "bash", True, []),
    ({"kilo": {"tool": "edit", "args": {"filePath": "/w/a.md", "oldString": "x", "newString": "y"}}}, "kilo", "edit",
     False, ["/w/a.md"]),
    ({"kilo": {"tool": "srv_open", "args": {"name": "d/x"}, "mcp": True}}, "kilo", "srv_open", False, ["d/x"]),
    ({"tool_name": "Monitor", "tool_input": {"command": "tail -f x.log", "description": "x"}}, "claude", "Monitor",
     True, []),
    ({"tool_name": "PowerShell", "tool_input": {"command": "Get-ChildItem"}}, "claude", "PowerShell", True, []),
    ({"tool_name": "Workflow", "tool_input": {"script": "agent('x')"}}, "claude", "Workflow", False, []),
    ({"tool_name": "mcp__srv__run", "tool_input": {"script": "x", "timeout": 5}}, "claude", "mcp__srv__run", True,
     ["x"]),
    ({"tool_name": "mcp__srv__open_document", "tool_input": {"name": "d/x.SchDoc"}}, "claude",
     "mcp__srv__open_document", False, ["d/x.SchDoc"]),
    ({"preToolUse": {"toolName": "use_mcp_tool", "parameters": {"server_name": "srv", "tool_name": "open",
      "arguments": "{\"name\": \"d/x\"}"}}}, "cline", "use_mcp_tool", False, ["srv", "open", "d/x"]),
    ({"hook_event_name": "beforeMCPExecution", "cursor_version": "2", "tool_name": "open",
      "tool_input": {"name": "d/x"}}, "cursor", "open", False, ["d/x"]),
]


def selftest():
    bad = n = 0
    for data, agent, tool, shell, paths in PAYLOADS:
        n += 1
        c = parse(data)
        if (c.agent, c.tool, c.shell, c.paths()) != (agent, tool, shell, paths):
            bad += 1
            print(f"FAIL parse {data} -> {c.agent}, {c.tool}, {c.shell}, {c.paths()}")
    for agent in ("claude", "cline", "cursor", "opencode", "kilo"):
        n += 1
        out, _, rc = answer(agent, "x")
        blocked = json.loads(out)["cancel"] if agent == "cline" else rc == 2
        if not blocked:
            bad += 1
            print(f"FAIL answer {agent} does not block")
    for name, mod in modules():
        for tool, args, want in getattr(mod, "CASES", []):
            n += 1
            got = verdict(Call("claude", tool, args), [(name, mod)]) is not None
            if got != want:
                bad += 1
                print(f"FAIL {name} {tool} {args} -> blocked={got}, want {want}")
    print(f"guard.py: {n - bad}/{n} ok")
    return 1 if bad else 0


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if argv in (["--write"], ["--check"]):
        os.chdir(ROOT)
        return register(argv == ["--check"])
    if argv:
        print("usage: guard.py [--write | --check | --selftest]  (no argument: the hook, call on stdin)",
              file=sys.stderr)
        return 2
    return run_hook()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
