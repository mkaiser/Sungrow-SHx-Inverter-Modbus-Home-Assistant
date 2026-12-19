#!/usr/bin/env python3
"""Cline's state in the container: its hooks kept on, its API provider shared (agent `cline`).

    python3 .agents/tools/cline.py      (setup.sh runs it when `agents` holds cline)

- Hooks: Cline runs `.clinerules/hooks/PreToolUse` (the agent guard, guard.py --write) only while
  its setting "Enable Hooks" is on. Unset means on (Cline 4.x: `hooksEnabled` in
  ~/.cline/data/globalState.json, read as `value ?? true`); turning it off stores `false`. That
  stored `false` is removed here (a backup first), so every container start turns the guard back
  on. A running Cline keeps its in-memory value until the window reloads.
- API provider (URL, key, model): the devcontainer sets CLINE_PROVIDER_SETTINGS_PATH to
  providers.json in the host's ~/.cline/devcontainer/shared (a bind mount at ~/.cline-shared), so every container shares one file
  and Cline writes changes made in its UI there. A missing shared file is seeded once from this
  container's ~/.cline/data/settings/providers.json; a single provider without
  `lastUsedProvider` gets it (a fresh container has no globalState to pick one). A file still
  holding init-host's placeholders is reported. The key is never printed.
- Cline 4.1.28's extension does not read that path itself (only its core does, which writes
  there): its UI takes URL and key from ~/.cline/data/settings/providers.json and the provider,
  the model and the welcome flag from globalState.json. So a fresh container (no local file) gets
  the shared file copied in and, for a provider in MODEL_KEYS, those globalState keys; a model
  already chosen there stays. A running Cline sees it after a window reload.
Stdlib only. Upstream-owned.
"""
import json
import os
import shutil
import sys

STATE = os.path.expanduser("~/.cline/data/globalState.json")
LOCAL = os.path.expanduser("~/.cline/data/settings/providers.json")
PLACEHOLDERS = ("PUT-API-KEY-HERE", "PUT-MODEL-ID-HERE", "llm.example.invalid")
# provider id -> the middle of its globalState model key (planMode<X>ModelId, actMode<X>ModelId);
# checked live: litellm (Cline 4.1.28). Others get the local providers.json only.
MODEL_KEYS = {"litellm": "LiteLlm"}


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def invalid(path):
    """why a file that is there holds no JSON object (a hand edit gone wrong), else None: such a
    file is left alone and named, never taken for a missing one and written over"""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    if not text.strip():
        return None
    try:
        return None if isinstance(json.loads(text), dict) else "no JSON object"
    except ValueError as e:
        return str(e)


def write_private(path, data):
    """JSON readable by the user only, replaced in one step (other containers read the same file)"""
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def hooks_on(path=STATE):
    """drop a stored hooksEnabled=false; True when the file was changed"""
    state = read_json(path)
    if state is None or state.get("hooksEnabled") is not False:
        return False  # no Cline state yet, or hooks on
    shutil.copy2(path, f"{path}.bak")
    del state["hooksEnabled"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    return True


def mounted(d):
    try:
        with open("/proc/mounts", encoding="utf-8") as f:
            return any(line.split()[1] == d for line in f if len(line.split()) > 1)
    except OSError:
        return True  # no /proc (not Linux): nothing to tell


def seed_local(data, local=LOCAL, state=STATE):
    """a fresh container's Cline: the shared provider into its own files; the lines to print"""
    if os.path.exists(local):
        return []
    name = data.get("lastUsedProvider") or ""
    model = (((data.get("providers") or {}).get(name) or {}).get("settings") or {}).get("model")
    os.makedirs(os.path.dirname(local), exist_ok=True)
    write_private(local, data)
    out = [f"[cline] {local} seeded from the shared file"]
    stem = MODEL_KEYS.get(name)
    if not (stem and model):
        return out + [f"[cline] provider {name or '-'}: choose the model once in Cline (no globalState seed for it)"]
    bad = invalid(state)
    if bad:
        return out + [f"[cline] WARNING: {state} is not valid JSON ({bad}) - left as it is; choose the model in Cline"]
    st = read_json(state) or {}
    if st.get(f"actMode{stem}ModelId"):
        return out
    st.update({"welcomeViewCompleted": True, "planModeApiProvider": name, "actModeApiProvider": name,
               f"planMode{stem}ModelId": model, f"actMode{stem}ModelId": model})
    write_private(state, st)
    return out + [f"[cline] {state}: provider {name}, model {model} (reload the window if Cline is running)"]


def provider_shared(shared=None, local=LOCAL):
    """seed and check the shared providers.json; the lines to print"""
    shared = shared if shared is not None else os.environ.get("CLINE_PROVIDER_SETTINGS_PATH", "").strip()
    if not shared:
        return ["[cline] CLINE_PROVIDER_SETTINGS_PATH not set - the API provider is per container (rebuild with"
                " the current devcontainer.json)"]
    d = os.path.dirname(shared)
    if not os.path.isdir(d):
        return [f"[cline] WARNING: {d} missing - the host mount (~/.cline/devcontainer/shared) is not there"]
    out = [] if mounted(d) else [f"[cline] WARNING: {d} is no host mount - the API provider is per container"]
    bad = invalid(shared)
    if bad:
        return out + [f"[cline] WARNING: {shared} is not valid JSON ({bad}) - left as it is; fix it on the host"
                      " (~/.cline/devcontainer/shared/providers.json), then reload the window"]
    data = read_json(shared)
    seeded = False
    if data is None:
        seed = read_json(local) if os.path.realpath(local) != os.path.realpath(shared) else None
        if not (seed and seed.get("providers")):
            return out + [f"[cline] no API provider in {shared} yet - set it once in Cline (Settings > API"
                          " Provider) or in the file on the host; every container then uses it"]
        data, seeded = seed, True
        out.append(f"[cline] seeded {shared} from {local}")
    providers = data.get("providers") or {}
    if not data.get("lastUsedProvider") and len(providers) == 1:
        data["lastUsedProvider"] = next(iter(providers))
        seeded = True
        out.append(f"[cline] lastUsedProvider set to {data['lastUsedProvider']}")
    if seeded:
        write_private(shared, data)
    name = data.get("lastUsedProvider") or ""
    used = (providers.get(name) or {}).get("settings") or {}
    if any(p in json.dumps(used) for p in PLACEHOLDERS):
        out.append(f"[cline] WARNING: {shared} still holds placeholders - fill in baseUrl, apiKey and model on the"
                   " host (~/.cline/devcontainer/shared/providers.json), then reload the window")
    else:
        out.append(f"[cline] API provider from {shared}: {name or '-'} {used.get('baseUrl') or '-'}"
                   f" model {used.get('model') or '-'}")
        out += seed_local(data, local)
    return out


def main():
    for line in provider_shared():
        print(line)
    if hooks_on():
        print(f"[cline] 'Enable Hooks' was off - turned back on in {STATE} (the agent guard needs it);"
              " reload the window if Cline is running")
    return 0


if __name__ == "__main__":
    sys.exit(main())
