"""Discover an existing shared SDK. No installation or permissions changes."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from common import load_config

VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9._-]+)?\Z")


def discover(version=None, config=None):
    cfg = load_config(config)
    version = version or cfg.get("default_version")
    if version is not None and (not isinstance(version, str) or not VERSION.fullmatch(version)):
        raise ValueError("Invalid SDK version")
    candidates = []
    if version:
        registered = cfg.get("sdks", {}).get(version)
        if registered:
            candidates.append(Path(registered).expanduser())
        candidates += [Path.home() / ".cache/blood-sdk" / version,
                       Path.home() / ".blood/toolchains" / version]
    found = shutil.which("blood")
    if found:
        candidates.append(Path(found).resolve().parent)
    for sdk in candidates:
        exe = sdk / "blood"
        guide = sdk / "share/skill/SKILL.md"
        if not (exe.is_file() and os.access(exe, os.X_OK) and guide.is_file()):
            continue
        p = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=15)
        match = re.search(r"\bblood ([0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9._-]+)?)", p.stdout)
        if p.returncode or not match or (version and match[1] != version):
            continue
        return {"sdk": str(sdk.resolve()), "executable": str(exe.resolve()),
                "version": match[1], "guide": str(guide.resolve()),
                "private_guide": cfg.get("private_guide"), "installation_performed": False}
    raise ValueError("No matching installed SDK; ask the host owner before downloading")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version")
    p.add_argument("--config")
    a = p.parse_args()
    try:
        print(json.dumps(discover(a.version, a.config), ensure_ascii=False))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
