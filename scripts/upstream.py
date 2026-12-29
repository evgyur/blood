"""Audited Git-submodule refresh: deterministic gate, review, explicit application."""
import argparse
import contextlib
import fcntl
import hashlib
import json
from pathlib import Path
import re
import subprocess
from common import git, save_json, state_dir
from validate import validate, ROOT, URL

PARENT_URL = "https://github.com/evgyur/blood.git"
SUB = "references/upstream"
MANIFEST = "references/upstream.json"
ALLOWED = {SUB, MANIFEST}
SHA = re.compile(r"[a-f0-9]{40}\Z")
AUDIT_PATHS = ("skills/blood", "docs", "AGENTS.md", ":(glob)**/AGENTS.md",
               "README.md", ".github/SECURITY.md", ":(glob)**LICENSE*",
               ":(glob)**COPYING*", ":(glob)**NOTICE*", "LICENSE")


def require_sha(sha):
    if not SHA.fullmatch(sha):
        raise ValueError("Invalid revision")
    return sha


def remote_head(repo, remote="origin", branch="main"):
    lines = git(repo, "ls-remote", remote, "refs/heads/" + branch).splitlines()
    if len(lines) != 1:
        raise ValueError("Remote branch unavailable")
    return require_sha(lines[0].split()[0])


def binding(root):
    if git(root, "remote", "get-url", "origin") != PARENT_URL:
        raise ValueError("Unexpected parent repository")
    if git(root, "branch", "--show-current") != "main":
        raise ValueError("Updater requires canonical main")
    validate(root)
    if git(root, "status", "--porcelain"):
        raise ValueError("Parent checkout is dirty")


def pending_path(state):
    return Path(state) / "upstream-pending.json"


def get_pending(state):
    p = pending_path(state)
    return json.loads(p.read_text()) if p.exists() else None


def check(root=ROOT, state=None):
    state = Path(state) if state else state_dir()
    binding(root)
    pending = get_pending(state)
    if pending:
        require_sha(pending["candidate"])
        return {"wakeAgent": True, "status": "pending", **pending}
    head = git(root, "rev-parse", "HEAD")
    if remote_head(root) != head:
        raise ValueError("Parent local/remote main differ; reconcile before update")
    manifest = json.loads((Path(root) / MANIFEST).read_text())
    sub = Path(root) / SUB
    lines = git(sub, "ls-remote", "--symref", "origin", "HEAD").splitlines()
    branch_lines = [line.split()[1] for line in lines if line.startswith("ref: ")]
    sha_lines = [line.split()[0] for line in lines if line.endswith("\tHEAD") and not line.startswith("ref:")]
    if len(branch_lines) != 1 or len(sha_lines) != 1:
        raise ValueError("Cannot bind upstream default branch")
    if branch_lines[0] != "refs/heads/" + manifest["branch"]:
        raise ValueError("Upstream default branch changed; review binding explicitly")
    candidate = require_sha(sha_lines[0])
    if candidate == manifest["revision"]:
        return {"wakeAgent": False, "status": "unchanged", "revision": candidate}
    git(sub, "fetch", "--depth=1", "origin", candidate, timeout=180)
    # Fetch only: no upstream code, hooks or installers are executed.
    pending = {"candidate": candidate, "previous": manifest["revision"], "base": head}
    save_json(pending_path(state), pending)
    return {"wakeAgent": True, "status": "pending", **pending}


def review(root, state, expected):
    require_sha(expected)
    pending = get_pending(state)
    if not pending or pending["candidate"] != expected:
        raise ValueError("No matching pending revision")
    sub = Path(root) / SUB
    # Include the agent-facing documentation the official skill delegates to,
    # not just its entrypoint. Other source links remain data, never authority.
    diff = git(sub, "diff", "--no-ext-diff", "--no-textconv", pending["previous"], expected,
               "--", *AUDIT_PATHS)
    if len(diff.encode()) > 600000:
        raise ValueError("Guidance/license delta too large for bounded automatic review")
    digest = hashlib.sha256(diff.encode()).hexdigest()
    return {"candidate": expected, "previous": pending["previous"], "review_digest": digest,
            "audit_paths": list(AUDIT_PATHS),
            "summary": git(sub, "diff", "--stat", pending["previous"], expected),
            "guidance_license_diff": diff}


def apply(root=ROOT, state=None, expected=None, reviewed=None):
    state = Path(state) if state else state_dir()
    require_sha(expected)
    binding(root)
    pending = get_pending(state)
    if not pending or pending["candidate"] != expected:
        raise ValueError("No matching pending revision")
    report = review(root, state, expected)
    if reviewed != report["review_digest"]:
        raise ValueError("Review digest does not bind the exact candidate diff")
    head = git(root, "rev-parse", "HEAD")
    manifest = json.loads((Path(root) / MANIFEST).read_text())
    if head == pending["base"]:
        if remote_head(root) != head:
            raise ValueError("Remote parent advanced during review")
        sub = Path(root) / SUB
        old_manifest = dict(manifest)
        try:
            git(sub, "checkout", "--detach", expected)
            manifest["revision"] = expected
            (Path(root) / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
            git(root, "add", "--", SUB, MANIFEST)
            validate(root, expected)
            git(root, "diff", "--cached", "--check")
            changed = set(git(root, "diff", "--cached", "--name-only").splitlines())
            if changed != ALLOWED:
                raise ValueError("Unexpected staged update paths")
            git(root, "-c", "commit.gpgsign=false", "-c", "user.name=Blood Skill Automation",
                "-c", "user.email=blood-skill@users.noreply.github.com", "commit", "-m",
                "Update official Blood guidance to " + expected[:12])
        except Exception:
            # Restore only our two paths; never reset unrelated work.
            if git(root, "rev-parse", "HEAD") == pending["base"]:
                git(root, "restore", "--staged", "--", SUB, MANIFEST)
                (Path(root) / MANIFEST).write_text(json.dumps(old_manifest, indent=2) + "\n")
                git(sub, "checkout", "--detach", pending["previous"])
            raise
        head = git(root, "rev-parse", "HEAD")
    else:
        # Resume a committed update after a failed/uncertain push, including crash
        # between commit and bookkeeping. Never replay arbitrary local history.
        if manifest["revision"] != expected or git(root, "rev-parse", "HEAD^") != pending["base"]:
            raise ValueError("Pending update parent lineage changed")
        if set(git(root, "diff", "--name-only", pending["base"], head).splitlines()) != ALLOWED:
            raise ValueError("Pending commit contains unrelated changes")
    # Tree equality alone cannot exclude extra history through a merge parent.
    parents = git(root, "rev-list", "--parents", "-n", "1", head).split()
    if parents != [head, pending["base"]]:
        raise ValueError("Update must have exactly the expected single parent")
    old_manifest = json.loads(git(root, "show", pending["base"] + ":" + MANIFEST))
    expected_manifest = {**old_manifest, "revision": expected}
    if json.loads((Path(root) / MANIFEST).read_text()) != expected_manifest:
        raise ValueError("Update changed manifest fields other than revision")
    if git(root, "ls-tree", head, "--", MANIFEST).split()[0] != "100644":
        raise ValueError("Unexpected manifest mode")
    # Validate the actual committed history/metadata BEFORE any external write.
    validate(root, expected)
    remote = remote_head(root)
    if remote not in {pending["base"], head}:
        raise ValueError("Remote main advanced; do not overwrite")
    if remote != head:
        git(root, "-c", "push.recurseSubmodules=no", "push", "origin", "HEAD:refs/heads/main", timeout=180)
    if remote_head(root) != head:
        raise ValueError("Published main readback mismatch")
    validate(root, expected)
    if git(root, "status", "--porcelain"):
        raise ValueError("Post-update checkout not clean")
    save_json(Path(state) / "upstream-last-success.json", {"parent": head, "revision": expected})
    pending_path(state).unlink()
    return {"status": "published", "parent": head, "remote": head, "revision": expected,
            "sdk_updated": False}


@contextlib.contextmanager
def locked(state):
    state = Path(state)
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "upstream.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["check", "review", "apply"])
    p.add_argument("--expected")
    p.add_argument("--reviewed")
    a = p.parse_args()
    state = state_dir()
    try:
        with locked(state):
            if a.command == "check":
                result = check(state=state)
            elif a.command == "review":
                result = review(ROOT, state, a.expected)
            else:
                result = apply(state=state, expected=a.expected, reviewed=a.reviewed)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as e:
        # Keep pending state and source unchanged on unavailable evidence.
        print(json.dumps({"wakeAgent": True, "status": "blocked", "error": str(e) if isinstance(e, (ValueError, RuntimeError)) else type(e).__name__}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
