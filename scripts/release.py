"""Verify official release bytes, qualify the SDK, then atomically activate a default."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import tarfile
import time
import urllib.request

from common import config_path, load_config, save_json, state_dir

STABLE = "https://anoma.ly/release/blood/cli/stable.json"
LATEST = "https://api.github.com/repos/anomalyco/blood/releases/latest"
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")


def version_tuple(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError("Invalid stable SDK version")
    return tuple(map(int, value.split(".")))


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "blood-skill-maintenance", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Release metadata too large")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Release metadata must be an object")
    return value


def latest():
    targets = {("Linux", "x86_64"): ("linux-x64", "linux-x86_64"),
               ("Linux", "aarch64"): ("linux-arm64", "linux-arm64"),
               ("Darwin", "arm64"): ("macos-arm64", "macos-arm64")}
    target = targets.get((platform.system(), platform.machine()))
    if not target:
        raise ValueError("Unsupported shared SDK host")
    stable, github = fetch_json(STABLE), fetch_json(LATEST)
    if not isinstance(stable, dict) or not isinstance(github, dict):
        raise ValueError("Release metadata must be an object")
    if stable.get("schema") != 1 or stable.get("app") != "blood" or stable.get("channel") != "stable":
        raise ValueError("Invalid stable release channel")
    release = stable["release"]
    if not isinstance(release, dict) or not isinstance(release.get("targets"), dict):
        raise ValueError("Invalid stable release schema")
    if not isinstance(github.get("assets"), list) or not all(isinstance(a, dict) for a in github["assets"]):
        raise ValueError("Invalid release assets")
    version = release["version"]
    version_tuple(version)
    if github.get("tag_name") != "v" + version or github.get("draft") is not False or github.get("prerelease") is not False:
        raise ValueError("Official stable channel and GitHub release disagree")
    if release.get("rollout_percent") != 100 or version in release.get("revoked_versions", []):
        raise ValueError("Stable SDK is revoked or not fully rolled out")
    asset_name = f"blood-{version}-{target[1]}.tar.gz"
    assets = [a for a in github["assets"] if a.get("name") == asset_name]
    published = release["targets"][target[0]]
    if not isinstance(published, dict):
        raise ValueError("Invalid release target")
    digest = published["sha256"]
    if not isinstance(digest, str):
        raise ValueError("Invalid release digest")
    if not DIGEST.fullmatch(digest) or len(assets) != 1 or assets[0].get("digest") != "sha256:" + digest:
        raise ValueError("Official release digests disagree")
    if type(published.get("size")) is not int or not 0 < published["size"] <= 500_000_000 or assets[0].get("size") != published["size"]:
        raise ValueError("Official release sizes disagree")
    return {"version": version, "archive_sha256": digest, "archive_size": published["size"]}


def binary_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def trusted_cache(path):
    path = Path(path).absolute()
    for ancestor in [path, *path.parents]:
        info = ancestor.lstat()
        if ancestor.is_symlink() or info.st_uid not in {0, os.getuid()} or info.st_mode & 0o022:
            raise ValueError("SDK cache ancestry is not owner-controlled")


def invoke(executable, args, cwd, env, timeout=120):
    result = subprocess.run([str(executable), *args], cwd=cwd, env=env,
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        # Never export compiler output, paths, provider errors or environment.
        raise ValueError("SDK qualification failed at " + args[0])
    return result.stdout


def clean_env(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith("BLOOD_")}
    env.update(HOME=str(home), BLOOD_JOBS="2")
    return env


def qualify(sdk, version):
    sdk = Path(sdk).resolve()
    if not (sdk / "share/skill/SKILL.md").is_file():
        raise ValueError("SDK guide missing")
    with tempfile.TemporaryDirectory(prefix="blood-sdk-smoke-") as temp:
        home = Path(temp)
        env = clean_env(home)
        executable = sdk / "blood"
        output = invoke(executable, ["--version"], home, env)
        if not re.search(r"\bblood " + re.escape(version) + r"(?:\s|$)", output):
            raise ValueError("Installed SDK version mismatch")
        project = home / "project"
        invoke(executable, ["new", str(project), "--name", "sdk_smoke"], home, env)
        for args in [["check"], ["test"], ["build", "--release", "-o", str(home / "smoke")]]:
            invoke(executable, args, project, env)
        lint = json.loads(invoke(executable, ["--json", "lint"], project, env))
        # The installed CLI wraps lint's structured report in `output`.
        if isinstance(lint.get("output"), str):
            lint = json.loads(lint["output"])
        for field in ["count", "errors", "warnings", "advice"]:
            if type(lint.get(field)) is not int or lint[field] != 0:
                raise ValueError("SDK smoke lint findings or invalid schema")
        if lint.get("findings") != []:
            raise ValueError("SDK smoke lint findings missing or nonempty")
        output = invoke(home / "smoke", [], project, env)
        if output.strip() != "hello from sdk_smoke":
            raise ValueError("SDK smoke executable output mismatch")
    return {"version": version, "binary_sha256": binary_hash(sdk / "blood"),
            "checks": ["version", "check", "test", "lint-zero-findings", "release-build", "run"]}


def download(release, destination):
    name = f"blood-{release['version']}-" + {
        ("Linux", "x86_64"): "linux-x86_64", ("Linux", "aarch64"): "linux-arm64",
        ("Darwin", "arm64"): "macos-arm64"}[(platform.system(), platform.machine())] + ".tar.gz"
    url = f"https://github.com/anomalyco/blood/releases/download/v{release['version']}/{name}"
    digest, size, started = hashlib.sha256(), 0, time.monotonic()
    with urllib.request.urlopen(url, timeout=60) as response, Path(destination).open("xb") as output:
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            if size > release["archive_size"] or time.monotonic() - started > 420:
                raise ValueError("SDK archive size or time limit exceeded")
            digest.update(chunk)
            output.write(chunk)
    if size != release["archive_size"] or digest.hexdigest() != release["archive_sha256"]:
        raise ValueError("Downloaded SDK archive integrity mismatch")


def unpack(archive, destination):
    with tarfile.open(archive, "r:gz") as source:
        members, size = [], 0
        for member in source:
            members.append(member)
            size += member.size
            if len(members) > 20000 or size > 3 * 1024**3:
                raise ValueError("SDK archive expansion limit exceeded")
            path = Path(member.name)
            if path.is_absolute() or ".." in path.parts or not (member.isfile() or member.isdir()):
                raise ValueError("Unsafe SDK archive entry")
        source.extractall(destination, members=members, filter="data")
    binaries = list(Path(destination).glob("blood")) + list(Path(destination).glob("*/blood"))
    if len(binaries) != 1:
        raise ValueError("Ambiguous SDK archive layout")
    return binaries[0].parent


def install(release, cache):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    trusted_cache(cache)
    with tempfile.TemporaryDirectory(prefix=".sdk-install-", dir=cache) as temp:
        home = Path(temp)
        reserve = max(4 * 1024**3, release["archive_size"] * 12)
        if shutil.disk_usage(cache).free < reserve or os.statvfs(cache).f_favail < 20000:
            raise ValueError("Insufficient disk reserve for SDK qualification")
        archive = home / "release.tar.gz"
        download(release, archive)
        candidate = unpack(archive, home / "unpacked")
        proof = qualify(candidate, release["version"])
        destination = cache / release["version"]
        if destination.exists() or destination.is_symlink():
            raise ValueError("SDK destination already exists; preserve for reconciliation")
        candidate.chmod(0o700)
        save_json(candidate / ".blood-skill-release.json", {**release, **proof})
        os.rename(candidate, destination)
        return destination


def maintain(config=None, state=None, cache=None):
    config = Path(config) if config else config_path()
    state = Path(state) if state else state_dir()
    cache = Path(cache) if cache else Path.home() / ".cache/blood-sdk"
    cache.mkdir(parents=True, exist_ok=True)
    trusted_cache(cache)
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "sdk-update.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = config.read_bytes()
        cfg = load_config(config)
        previous = cfg.get("default_version")
        version_tuple(previous)
        release = latest()
        wanted = release["version"]
        if version_tuple(wanted) < version_tuple(previous):
            raise ValueError("Refusing SDK downgrade")
        destination = cache / wanted
        if destination.is_symlink():
            raise ValueError("Unexpected SDK destination symlink")
        registered = cfg.get("sdks", {}).get(wanted)
        if registered and Path(registered).expanduser().resolve() != destination.resolve():
            raise ValueError("SDK version already registered elsewhere; preserve explicit pins")
        if not destination.exists():
            destination = install(release, cache)
        receipt = destination / ".blood-skill-release.json"
        if not receipt.is_file():
            raise ValueError("Existing SDK has no verified installation receipt")
        # Host-owned receipt is local state, not a publisher signature.
        # Same-UID compromise of code/config/receipt is outside this trust boundary.
        for path in [destination, receipt, destination / "blood"]:
            info = path.stat()
            if path.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o022:
                raise ValueError("SDK cache is not owner-controlled")
        proof = json.loads(receipt.read_text())
        if any(proof.get(k) != v for k, v in release.items()) or proof.get("binary_sha256") != binary_hash(destination / "blood"):
            raise ValueError("SDK integrity receipt mismatch")
        # Reconcile a completed installation after a crash before registry activation.
        updated = previous != wanted or not registered
        if updated:
            qualify(destination, wanted)
            if config.read_bytes() != before:
                raise ValueError("Host registry changed during SDK qualification")
            cfg.setdefault("sdks", {}).setdefault(wanted, str(destination.resolve()))
            cfg["default_version"] = wanted
            save_json(config, cfg)
        actual = load_config(config)
        if actual.get("default_version") != wanted or Path(actual["sdks"][wanted]).expanduser().resolve() != destination.resolve():
            raise ValueError("SDK default activation readback mismatch")
        # Execute only the exact hash-verified candidate, never PATH fallback.
        output = invoke(destination / "blood", ["--version"], destination, clean_env(Path.home()))
        if output.split()[:2] != ["blood", wanted]:
            raise ValueError("SDK activation version readback mismatch")
        result = {"status": "updated" if updated else "unchanged", "previous": previous,
                  "version": wanted, "archive_sha256": release["archive_sha256"],
                  "binary_sha256": proof["binary_sha256"], "checks": proof["checks"]}
        save_json(state / "sdk-last-success.json", result)
        return result
