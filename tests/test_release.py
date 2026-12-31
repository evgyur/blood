"""Offline SDK maintenance contracts; native compiler smoke is exercised separately."""
import contextlib
import hashlib
import io
import tarfile
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import maintenance
import release
from common import save_json


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "local.json"
        self.cache = self.root / "cache"
        self.state = self.root / "state"
        self.sdk = self.cache / "0.0.28"
        self.sdk.mkdir(parents=True)
        (self.sdk / "blood").write_bytes(b"synthetic offline SDK fixture")
        self.release = {"version": "0.0.28", "archive_sha256": "a" * 64, "archive_size": 100}
        self.proof = {**self.release, "binary_sha256": release.binary_hash(self.sdk / "blood"), "checks": ["fixture"]}
        save_json(self.sdk / ".blood-skill-release.json", self.proof)
        self.cfg = {"default_version": "0.0.26", "sdks": {"0.0.26": "/synthetic/old"}, "private_guide": "preserve"}
        save_json(self.config, self.cfg)

    def discover(self, **kwargs):
        cfg = json.loads(self.config.read_text())
        v = cfg["default_version"]
        return {"version": v, "sdk": cfg["sdks"][v], "executable": cfg["sdks"][v] + "/blood"}

    def run_maintenance(self):
        return release.maintain(self.config, self.state, self.cache)

    def mocks(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(release, "latest", return_value=self.release))
        stack.enter_context(patch.object(release, "invoke", return_value="blood 0.0.28"))
        return stack

    def test_activate_preserves_old_sdk_and_private_registry(self):
        with self.mocks(), patch.object(release, "qualify", return_value=self.proof) as smoke:
            self.assertEqual(self.run_maintenance()["status"], "updated")
            cfg = json.loads(self.config.read_text())
            self.assertEqual(cfg["sdks"]["0.0.26"], "/synthetic/old")
            self.assertEqual(cfg["private_guide"], "preserve")
            self.assertEqual(cfg["default_version"], "0.0.28")
            self.assertEqual(self.run_maintenance()["status"], "unchanged")
            self.assertEqual(smoke.call_count, 1)

    def test_smoke_failure_keeps_default(self):
        before = self.config.read_bytes()
        with self.mocks(), patch.object(release, "qualify", side_effect=ValueError("SDK qualification failed at test")):
            with self.assertRaisesRegex(ValueError, "qualification"):
                self.run_maintenance()
        self.assertEqual(self.config.read_bytes(), before)

    def test_tampered_binary_fails_before_activation(self):
        (self.sdk / "blood").write_bytes(b"modified fixture")
        with self.mocks(), patch.object(release, "qualify") as smoke:
            with self.assertRaisesRegex(ValueError, "integrity"):
                self.run_maintenance()
            smoke.assert_not_called()
        self.assertEqual(json.loads(self.config.read_text()), self.cfg)

    def test_concurrent_registry_edit_preserved(self):
        def change(*args):
            save_json(self.config, {**self.cfg, "concurrent": True})
            return self.proof
        with self.mocks(), patch.object(release, "qualify", side_effect=change):
            with self.assertRaisesRegex(ValueError, "registry changed"):
                self.run_maintenance()
        self.assertTrue(json.loads(self.config.read_text())["concurrent"])
        self.assertEqual(json.loads(self.config.read_text())["default_version"], "0.0.26")

    def test_registered_explicit_pin_is_never_redirected(self):
        cfg = {**self.cfg, "sdks": {**self.cfg["sdks"], "0.0.28": "/synthetic/existing-pin"}}
        save_json(self.config, cfg)
        with self.mocks(), patch.object(release, "qualify") as smoke:
            with self.assertRaisesRegex(ValueError, "preserve explicit pins"):
                self.run_maintenance()
            smoke.assert_not_called()
        self.assertEqual(json.loads(self.config.read_text()), cfg)

    def test_active_tampered_sdk_is_never_executed(self):
        cfg = {**self.cfg, "default_version": "0.0.28", "sdks": {"0.0.28": str(self.sdk)}}
        save_json(self.config, cfg)
        (self.sdk / "blood").write_bytes(b"modified fixture")
        with patch.object(release, "latest", return_value=self.release), patch.object(release, "invoke") as invoke:
            with self.assertRaisesRegex(ValueError, "integrity"):
                self.run_maintenance()
            invoke.assert_not_called()

    def test_download_digest_binds_actual_bytes(self):
        content = b"synthetic offline release"
        valid = {**self.release, "archive_size": len(content), "archive_sha256": hashlib.sha256(content).hexdigest()}
        path = self.root / "archive"
        with patch.object(release.urllib.request, "urlopen", return_value=io.BytesIO(content)):
            release.download(valid, path)
        self.assertEqual(path.read_bytes(), content)
        path.unlink()
        with patch.object(release.urllib.request, "urlopen", return_value=io.BytesIO(content)):
            with self.assertRaisesRegex(ValueError, "integrity mismatch"):
                release.download({**valid, "archive_sha256": "0" * 64}, path)

    def test_archive_rejects_escape_and_links_before_extraction(self):
        for name, kind in [("../outside", tarfile.REGTYPE), ("/absolute", tarfile.REGTYPE), ("link", tarfile.SYMTYPE)]:
            archive = self.root / "input.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                member = tarfile.TarInfo(name);member.type = kind;member.linkname = "outside"
                output.addfile(member)
            with self.assertRaisesRegex(ValueError, "Unsafe SDK archive entry"):
                release.unpack(archive, self.root / "unpack")
            self.assertFalse((self.root / "unpack").exists())
        with tarfile.open(archive, "w:gz") as output:
            member = tarfile.TarInfo("sdk/blood");member.size = 3
            output.addfile(member, io.BytesIO(b"sdk"))
        self.assertEqual(release.unpack(archive, self.root / "unpack"), self.root / "unpack/sdk")

    def test_equivalent_registered_path_string_is_preserved(self):
        registered = str(self.sdk) + "/."
        cfg = {**self.cfg, "sdks": {**self.cfg["sdks"], "0.0.28": registered}}
        save_json(self.config, cfg)
        with self.mocks(), patch.object(release, "qualify", return_value=self.proof):
            self.run_maintenance()
        self.assertEqual(json.loads(self.config.read_text())["sdks"]["0.0.28"], registered)

    def test_group_writable_receipt_never_executes(self):
        (self.sdk / ".blood-skill-release.json").chmod(0o660)
        with self.mocks(), patch.object(release, "invoke") as invoke:
            with self.assertRaisesRegex(ValueError, "owner-controlled"):
                self.run_maintenance()
            invoke.assert_not_called()

    def test_writable_cache_ancestor_rejected(self):
        self.root.chmod(0o777)
        with self.mocks(), patch.object(release, "invoke") as invoke:
            with self.assertRaisesRegex(ValueError, "ancestry"):
                self.run_maintenance()
            invoke.assert_not_called()
        self.root.chmod(0o700)

    def test_downgrade_rejected(self):
        self.release["version"] = "0.0.25"
        with self.mocks():
            with self.assertRaisesRegex(ValueError, "downgrade"):
                self.run_maintenance()

    def test_unreceipted_existing_destination_not_overwritten(self):
        (self.sdk / ".blood-skill-release.json").unlink()
        with self.mocks():
            with self.assertRaisesRegex(ValueError, "no verified installation receipt"):
                self.run_maintenance()
        self.assertTrue((self.sdk / "blood").is_file())

    def test_metadata_must_agree(self):
        stable = {"schema": 1, "app": "blood", "channel": "stable", "release": {
            "version": "0.0.28", "rollout_percent": 100,
            "targets": {"linux-x64": {"sha256": "a" * 64, "size": 100}}}}
        github = {"tag_name": "v0.0.28", "draft": False, "prerelease": False,
                  "assets": [{"name": "blood-0.0.28-linux-x86_64.tar.gz", "digest": "sha256:" + "a" * 64, "size": 100}]}
        with patch.object(release.platform, "system", return_value="Linux"), patch.object(release.platform, "machine", return_value="x86_64"):
            with patch.object(release, "fetch_json", side_effect=[stable, github]):
                self.assertEqual(release.latest()["version"], "0.0.28")
            for field, value in [("digest", "sha256:" + "b" * 64), ("size", 99)]:
                invalid = json.loads(json.dumps(github));invalid["assets"][0][field] = value
                with patch.object(release, "fetch_json", side_effect=[stable, invalid]):
                    with self.assertRaises(ValueError):
                        release.latest()
            for version in ["../../wrong", "0.0.28-rc1", "0.00.28"]:
                invalid = json.loads(json.dumps(stable));invalid["release"]["version"] = version
                with patch.object(release, "fetch_json", side_effect=[invalid, github]):
                    with self.assertRaises(ValueError):
                        release.latest()
            for field, value in [("rollout_percent", 50), ("revoked_versions", ["0.0.28"])]:
                invalid = json.loads(json.dumps(stable));invalid["release"][field] = value
                with patch.object(release, "fetch_json", side_effect=[invalid, github]):
                    with self.assertRaises(ValueError):
                        release.latest()

    def test_low_disk_prevents_install(self):
        class Usage:
            free = 1
        with patch.object(release.shutil, "disk_usage", return_value=Usage()), patch.object(release, "invoke") as invoke:
            with self.assertRaisesRegex(ValueError, "disk reserve"):
                release.install(self.release, self.cache)
            invoke.assert_not_called()

    def test_smoke_requires_empty_structured_lint_and_expected_output(self):
        (self.sdk / "share/skill").mkdir(parents=True)
        (self.sdk / "share/skill/SKILL.md").write_text("Fixture")
        valid = {"count": 0, "errors": 0, "warnings": 0, "advice": 0, "findings": []}
        def outputs(lint, output="hello from sdk_smoke\n"):
            return ["blood 0.0.28", "new", "check", "test", "build", json.dumps(lint), output]
        with patch.object(release, "invoke", side_effect=outputs(valid)):
            self.assertIn("run", release.qualify(self.sdk, "0.0.28")["checks"])
        for bad in [{**valid, "advice": 1}, {**valid, "errors": False}, {**valid, "findings": ["warning"]}, {"count": 0}]:
            with patch.object(release, "invoke", side_effect=outputs(bad)):
                with self.assertRaisesRegex(ValueError, "lint"):
                    release.qualify(self.sdk, "0.0.28")
        with patch.object(release, "invoke", side_effect=outputs(valid, "wrong")):
            with self.assertRaisesRegex(ValueError, "output mismatch"):
                release.qualify(self.sdk, "0.0.28")


class GateTests(unittest.TestCase):
    def check(self, sdk, guide):
        with tempfile.TemporaryDirectory() as state:
            with patch.object(maintenance.release, "maintain", side_effect=sdk if isinstance(sdk, Exception) else None, return_value=sdk), patch.object(maintenance.upstream, "check", side_effect=guide if isinstance(guide, Exception) else None, return_value=guide):
                return maintenance.check(state=state)

    def test_both_unchanged_model_free(self):
        self.assertFalse(self.check({"status": "unchanged"}, {"status": "unchanged", "wakeAgent": False})["wakeAgent"])

    def test_sdk_update_not_masked_by_dirty_guidance(self):
        result = self.check({"status": "updated"}, ValueError("Parent checkout is dirty"))
        self.assertEqual(result["sdk"]["status"], "updated")
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(result["wakeAgent"])

    def test_guidance_not_skipped_on_sdk_failure(self):
        result = self.check(OSError("private fixture error"), {"status": "pending", "wakeAgent": True})
        self.assertEqual(result["guidance"]["status"], "pending")
        self.assertEqual(result["sdk"]["error"], "OSError")
        self.assertTrue(result["wakeAgent"])

    def test_malformed_metadata_still_checks_guidance(self):
        for bad in [None, [], "invalid"]:
            with patch.object(release, "fetch_json", return_value=bad):
                with self.assertRaises(ValueError):
                    release.latest()
        result = self.check(EOFError("synthetic truncated archive"), {"status": "unchanged", "wakeAgent": False})
        self.assertEqual(result["guidance"]["status"], "unchanged")
        self.assertTrue(result["wakeAgent"])

    def test_sdk_only_update_wakes_agent(self):
        result = self.check({"status": "updated"}, {"status": "unchanged", "wakeAgent": False})
        self.assertEqual(result["status"], "changes")
        self.assertTrue(result["wakeAgent"])


if __name__ == "__main__":
    unittest.main()
