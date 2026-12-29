"""Portable host-state and bounded subprocess helpers (stdlib only)."""
import json
import os
from pathlib import Path
import subprocess


def config_path():
    return Path(os.environ.get("BLOOD_SKILL_CONFIG", Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "blood-skill/local.json")).expanduser()


def load_config(path=None):
    p = Path(path) if path else config_path()
    if not p.exists():
        return {}
    if p.stat().st_size > 65536:
        raise ValueError("Host registry too large")
    data = json.loads(p.read_text())
    if not isinstance(data, dict):
        raise ValueError("Host registry must be an object")
    return data


def state_dir():
    cfg = load_config()
    p = Path(cfg.get("state_dir") or Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "blood-skill").expanduser()
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".writing")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def git(repo, *args, timeout=90):
    # Never echo credential-bearing stderr or accept shell fragments.
    # Environment identities override Git's -c user.email; do not inherit them
    # into commits that may later become public.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    p = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(repo), *args],
                       capture_output=True, text=True, timeout=timeout,
                       env=env)
    if p.returncode:
        raise RuntimeError("Git operation failed: " + args[0])
    return p.stdout.strip()
