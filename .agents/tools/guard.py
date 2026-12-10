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
`call` carries: agent (claude | cline | cursor), tool (the agent's tool name), args (its arguments),
shell (a shell tool), commands() (the shell text), paths() (path arguments and patch headers),
strings() (every string). A module that raises blocks the call.

Payloads (the agent is told by the payload's shape):
  Claude Code; Copilot (VS Code, CLI: PascalCase PreToolUse, Claude tool names); VS Code's Claude
  harness; Codex: tool_name / tool_input - Copilot's camelCase preToolUse: toolName / toolArgs.
  Block: exit 2, the reason on stderr.
  Cline: {"preToolUse": {"toolName", "parameters"}} (CLI: {"tool_call": {"name", "input"}}).
  Answer: {"cancel": true|false, "errorMessage"} on stdout.
  Cursor: hook_event_name beforeShellExecution (command), beforeReadFile (file_path),
  beforeMCPExecution / preToolUse (tool_name, tool_input). Answer: {"permission": "allow"|"deny"};
  a deny also exits 2.
Registrations (--write; only the guard's own entry changes, the rest of each file stays):
  claude-code  .claude/settings.json hooks.PreToolUse, matcher "*" (Copilot and VS Code's
               Claude harness read this file too)
  codex        .codex/hooks.json, the same shape (Codex reads a repo layer only when trusted)
  cursor       .cursor/hooks.json beforeShellExecution, beforeReadFile, beforeMCPExecution,
               failClosed
  cline        .clinerules/hooks/PreToolUse, a script calling this one (executable); Cline runs
               it only while its setting "Enable Hooks" is on (cline.py turns it back on)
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
           '[ $rc -ne 127 ] || { echo "agent guard: no python3 here" >&2; exit 2; }; exit $rc')

# Tool classes across agents (runtime names; Copilot reports Claude names with PascalCase PreToolUse)
SHELL_TOOLS = {"Bash", "bash", "powershell", "Shell", "shell", "run_commands", "execute_command", "run_in_terminal",
               "exec_command", "local_shell"}
# keys whose values are paths (or path patterns, URLs); content keys (content, new_string, file_text,
# diff) stay out, so writing prose about a rule stays possible
PATH_KEYS = {"file_path", "filePath", "path", "paths", "files", "file_paths", "notebook_path", "pattern", "glob",
             "url", "uri", "dir", "directory", "target_file", "absolute_path", "relative_path", "include"}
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
        for k in ("command", "commands", "cmd", "script"):
            if k in v:
                out += _commands(v[k])
        args = dejson(v.get("args"))
        if isinstance(args, list):
            out.append(" ".join(str(a) for a in args))
        return out
    return []


class Call:
    """one tool call, whatever agent made it"""

    def __init__(self, agent, tool, args):
        self.agent, self.tool, self.args = agent, tool or "", dejson(args) if args is not None else {}
        self.shell = self.tool in SHELL_TOOLS

    def commands(self):
        """the shell text of a shell tool (command / commands / cmd / script, + args); [] otherwise"""
        return _commands(self.args) if self.shell else []

    def paths(self):
        """path arguments (any depth) and the file names in patch headers (apply_patch)"""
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
        return Call("cursor", data.get("tool_name"), data.get("tool_input"))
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
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # not a hook call: nothing to guard
    if not isinstance(data, dict):
        return 0
    call = parse(data)
    out, err, rc = answer(call.agent, verdict(call, modules()))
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
        if path in EXECUTABLE:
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
]


def selftest():
    bad = n = 0
    for data, agent, tool, shell, paths in PAYLOADS:
        n += 1
        c = parse(data)
        if (c.agent, c.tool, c.shell, c.paths()) != (agent, tool, shell, paths):
            bad += 1
            print(f"FAIL parse {data} -> {c.agent}, {c.tool}, {c.shell}, {c.paths()}")
    for agent in ("claude", "cline", "cursor"):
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
