"""Validate the wrapper, initialized official gitlink, links and public surface."""
import argparse
import json
from pathlib import Path
import re
from common import git
from privacy import findings

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/anomalyco/blood.git"
ENTRY = "skills/blood/SKILL.md"


def validate(root=ROOT, expected=None):
    root = Path(root)
    manifest = json.loads((root / "references/upstream.json").read_text())
    pin = manifest["revision"]
    if not re.fullmatch(r"[a-f0-9]{40}", pin):
        raise ValueError("Invalid upstream revision")
    if expected and pin != expected:
        raise ValueError("Unexpected upstream revision")
    if manifest["url"] != URL or manifest["entry"] != ENTRY or manifest["path"] != "references/upstream":
        raise ValueError("Upstream binding mismatch")
    sub = root / manifest["path"]
    stage = git(root, "ls-files", "--stage", "--", manifest["path"]).split()
    if len(stage) < 3 or stage[0] != "160000" or stage[1] != pin:
        raise ValueError("Gitlink/manifest mismatch")
    if git(sub, "rev-parse", "HEAD") != pin:
        raise ValueError("Checkout/pin mismatch")
    if git(sub, "remote", "get-url", "origin") != URL:
        raise ValueError("Unexpected upstream origin")
    if git(sub, "status", "--porcelain"):
        raise ValueError("Dirty upstream source")
    if not (sub / ENTRY).is_file() or "MIT License" not in (sub / "LICENSE").read_text():
        raise ValueError("Missing official guidance/license")
    if git(root, "config", "-f", ".gitmodules", "--get", "submodule.references/upstream.url") != URL:
        raise ValueError("Unexpected submodule URL")
    source = (root / "SKILL.md").read_text()
    for email in git(root, "log", "HEAD", "--format=%ae%n%ce").splitlines():
        if not (email.endswith("@users.noreply.github.com") or email.endswith(".invalid")):
            raise ValueError("Public history contains a non-public Git email identity")
    if not source.startswith("---\nname: blood\n"):
        raise ValueError("Invalid root skill")
    size = len(source.encode("utf-8"))
    if size > 10000:
        raise ValueError(f"Root skill exceeds 10000-byte limit: {size} bytes; move detailed guidance to references")
    for required in ["scripts/sdk.py", "scripts/lesson.py", "private", "pkg search", "Pre-alpha", "upstream"]:
        if required not in source:
            raise ValueError("Missing root contract: " + required)
    checked = 0
    for name in git(root, "ls-files").splitlines():
        if name == "references/upstream":
            continue
        p = root / name
        if p.is_symlink():
            raise ValueError("Symlink in public wrapper")
        if name.startswith(".github/workflows/"):
            raise ValueError("Actions are not part of this package")
        text = p.read_text()
        issues = findings(text)
        if issues:
            raise ValueError("Public scan: " + name + ": " + ", ".join(issues))
        if p.suffix == ".md":
            for link in re.findall(r"\]\(([^ )]+)\)", text):
                if "://" in link or link.startswith("#"):
                    continue
                if not (p.parent / link.split("#")[0]).exists():
                    raise ValueError("Broken link: " + name + ": " + link)
        checked += 1
    return {"valid": True, "files_checked": checked, "upstream_revision": pin,
            "upstream_initialized": True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected")
    args = p.parse_args()
    try:
        print(json.dumps(validate(expected=args.expected)))
    except (ValueError, KeyError, OSError, RuntimeError) as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
