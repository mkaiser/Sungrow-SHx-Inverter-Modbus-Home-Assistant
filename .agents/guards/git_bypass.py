"""Guard module: no commit around the hooks (AGENTS.workflow.md, Git).

Blocks shell commands that skip or replace the method's git hooks: `--no-verify` on any git
command (commit, push, merge, am, ...), `git commit -n`, `git commit-tree`, `git update-ref`,
`git -c core.hooksPath=...`, and `git config` changing or unsetting core.hooksPath (setup.sh
sets it to .githooks). Commit messages and heredoc bodies are text, never checked.
Upstream-owned (copier-agent-workflow); loaded by .agents/tools/guard.py.
"""
import re
import shlex

HEREDOC = re.compile(r"(?ms)<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$")
# options of git commit that take the next token as their value (the message among them)
COMMIT_VALUE_LONG = {"--message", "--file", "--author", "--date", "--template", "--reuse-message",
                     "--reedit-message", "--fixup", "--squash", "--cleanup", "--trailer", "--pathspec-from-file"}
COMMIT_VALUE_SHORT = set("mFCct")
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}


def _tokens(segment):
    try:
        return shlex.split(segment, comments=True)
    except ValueError:
        return segment.split()


def _commit_skips_hook(args):
    i = 0
    while i < len(args):
        t = args[i]
        if t == "--":
            return False
        if t.startswith("--"):
            if t == "--no-verify":
                return True
            if t in COMMIT_VALUE_LONG:
                i += 1
        elif t.startswith("-") and len(t) > 1:
            for j, ch in enumerate(t[1:]):
                if ch == "n":
                    return True
                if ch in COMMIT_VALUE_SHORT:
                    if j == len(t) - 2:
                        i += 1  # the value is the next token
                    break
        i += 1
    return False


def _check_git(tokens):
    """reason if this git invocation (tokens after 'git') goes around the hooks"""
    i = 0
    while i < len(tokens) and tokens[i].startswith("-"):
        t = tokens[i]
        if t == "-c" and i + 1 < len(tokens) and tokens[i + 1].lower().startswith("core.hookspath"):
            return "git -c core.hooksPath replaces the method's hooks"
        if t.lower().startswith("-ccore.hookspath") or t.lower().startswith("--config-env=core.hookspath"):
            return "git -c core.hooksPath replaces the method's hooks"
        i += 2 if t in GIT_VALUE_OPTS else 1
    if i >= len(tokens):
        return None
    sub, args = tokens[i], tokens[i + 1:]
    if sub in ("commit-tree", "update-ref"):
        return f"git {sub} makes a commit or moves a ref without the hooks"
    if "--no-verify" in args:
        return f"git {sub} --no-verify skips the hooks"
    if sub == "commit" and _commit_skips_hook(args):
        return "git commit -n skips the pre-commit hook"
    if sub == "config" and any(a.lower() == "core.hookspath" for a in args):
        values = [a for a in args if not a.startswith("-") and a.lower() != "core.hookspath"]
        if "--unset" in args or "--unset-all" in args or any(v != ".githooks" for v in values):
            return "core.hooksPath must stay .githooks (setup.sh sets it)"
    return None


def check_command(cmd):
    cmd = HEREDOC.sub("", cmd)
    for segment in re.split(r"&&|\|\||[;|&\n]", cmd):
        tokens = _tokens(segment)
        for k, t in enumerate(tokens):
            if t == "git" or t.endswith("/git"):
                why = _check_git(tokens[k + 1:])
                if why:
                    return why
                break
        # a command handed to another shell: bash -c "git commit -n ...", eval "..."
        for k, t in enumerate(tokens[:-1]):
            name = t.rsplit("/", 1)[-1]
            if (name in ("bash", "sh", "zsh", "dash") and re.fullmatch(r"-\w*c\w*", tokens[k + 1]) and k + 2 < len(tokens)) \
                    or name == "eval":
                why = check_command(tokens[k + 2] if name != "eval" else " ".join(tokens[k + 1:]))
                if why:
                    return why
    return None


def check(call):
    for cmd in call.commands():
        why = check_command(cmd)
        if why:
            return why + " - never commit around the hook (AGENTS.workflow.md, Git): fix what the check reports"
    return None


CASES = [
    ("Bash", {"command": "git commit --no-verify -m x"}, True),
    ("Bash", {"command": "git commit -qnm x"}, True),
    ("Bash", {"command": "git commit -n"}, True),
    ("Bash", {"command": "git -C sub commit --no-verify"}, True),
    ("Bash", {"command": "git -c core.hooksPath=/dev/null commit -m x"}, True),
    ("Bash", {"command": "git push --no-verify origin main"}, True),
    ("Bash", {"command": "git commit-tree HEAD^{tree} -m x"}, True),
    ("Bash", {"command": "git update-ref refs/heads/main abc"}, True),
    ("Bash", {"command": "git config core.hooksPath /tmp/none"}, True),
    ("Bash", {"command": "git config --unset core.hooksPath"}, True),
    ("Bash", {"command": "bash -c \"git commit -n -m x\""}, True),
    ("run_commands", {"commands": ["ls", "git commit --no-verify"]}, True),
    ("Bash", {"command": "make && git commit -n"}, True),
    ("Bash", {"command": "git commit -m 'never use --no-verify'"}, False),
    ("Bash", {"command": "git commit -m \"git commit -n is blocked\""}, False),
    ("Bash", {"command": "git commit -q -F \"$MSG\""}, False),
    ("Bash", {"command": "git commit -F - <<'EOF'\nno --no-verify here\ngit commit -n\nEOF"}, False),
    ("Bash", {"command": "git commit -nm"}, True),
    ("Bash", {"command": "git commit -mn"}, False),
    ("Bash", {"command": "git config core.hooksPath .githooks"}, False),
    ("Bash", {"command": "git config --get core.hooksPath"}, False),
    ("Bash", {"command": "git log -n 3"}, False),
    ("Bash", {"command": "git push -n origin main"}, False),
    ("Bash", {"command": "grep -rn -- --no-verify docs/"}, False),
    ("Read", {"file_path": "docs/no-verify.md"}, False),
]
