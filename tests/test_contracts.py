"""Offline contracts and real local-Git update/recovery fixtures; no live writes."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import common
import lesson
import privacy
import sdk
import upstream
import validate as validator


def run(repo, *args):
    p = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.file.allow=always", "-C", str(repo), *args],
                       capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise AssertionError(p.stderr)
    return p.stdout.strip()


def identity(repo):
    run(repo, "config", "user.name", "Fixture Agent")
    run(repo, "config", "user.email", "fixture@example.invalid")
    run(repo, "config", "commit.gpgsign", "false")


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.values = {k: "Synthetic " + k for k in lesson.FIELDS}

    def test_record_private_permissions(self):
        uid = lesson.record(self.values, self.base)
        p = self.base / "lessons" / (uid + ".json")
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertFalse((ROOT / "references/lessons" / (uid + ".md")).exists())

    def test_promote_requires_review(self):
        uid = lesson.record(self.values, self.base)
        with self.assertRaises(ValueError):
            lesson.promote(uid, False, self.base, self.base / "public")

    def test_promote_public_candidate_no_duplicate(self):
        uid = lesson.record(self.values, self.base)
        p = Path(lesson.promote(uid, True, self.base, self.base / "public"))
        self.assertIn("Evidence", p.read_text())
        self.assertFalse(p.read_text().endswith("\n\n"))
        with self.assertRaises(FileExistsError):
            lesson.promote(uid, True, self.base, self.base / "public")

    def test_private_path_rejected(self):
        self.values["evidence"] = "/" + "home/" + "private-user/" + "credential.txt"
        uid = lesson.record(self.values, self.base)
        with self.assertRaisesRegex(ValueError, "privacy"):
            lesson.promote(uid, True, self.base, self.base / "public")

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            lesson.promote("../../outside", True, self.base)

    def test_empty_fields_rejected(self):
        self.values["limits"] = ""
        with self.assertRaises(ValueError):
            lesson.record(self.values, self.base)


class SDKTests(unittest.TestCase):
    def test_invalid_version_rejected(self):
        with patch.object(sdk, "load_config", return_value={}):
            with self.assertRaises(ValueError):
                sdk.discover("../../wrong")

    def test_missing_sdk_does_not_install(self):
        with patch.object(sdk, "load_config", return_value={}), patch.object(sdk.shutil, "which", return_value=None):
            with self.assertRaisesRegex(ValueError, "before downloading"):
                sdk.discover("9999.9999.9999")

    def test_registry_reuses_existing_version(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "share/skill").mkdir(parents=True)
            (p / "share/skill/SKILL.md").write_text("Fixture")
            (p / "blood").write_text("#!/bin/sh\nprintf 'blood 1.2.3 (fixture)\\n'\n")
            (p / "blood").chmod(0o700)
            cfg = {"default_version": "1.2.3", "sdks": {"1.2.3": d}}
            with patch.object(sdk, "load_config", return_value=cfg):
                result = sdk.discover()
                self.assertEqual(result["sdk"], str(p.resolve()))
                self.assertFalse(result["installation_performed"])


class UpdaterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = [p for p in ROOT.rglob("*") if p.is_file()
                        and ".git" not in p.relative_to(ROOT).parts
                        and "__pycache__" not in p.parts
                        and not p.is_relative_to(ROOT / "references/upstream")]

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "parent"
        self.repo.mkdir()
        self.source = self.base / "official"
        self.source.mkdir()
        self.remote = self.base / "parent.git"
        self.origin = self.base / "official.git"
        self.state = self.base / "state"
        run(self.source, "init", "-b", "dev")
        identity(self.source)
        (self.source / "skills/blood").mkdir(parents=True)
        (self.source / "skills/blood/SKILL.md").write_text("# Official fixture\n")
        (self.source / "LICENSE").write_text("MIT License\n")
        run(self.source, "add", "--", "skills/blood/SKILL.md", "LICENSE")
        run(self.source, "commit", "-m", "Fixture official")
        run(self.base, "clone", "--bare", str(self.source), str(self.origin))
        run(self.source, "remote", "add", "origin", str(self.origin))
        run(self.repo, "init", "-b", "main")
        identity(self.repo)
        names = []
        for p in self.template:
            name = p.relative_to(ROOT)
            if str(name) == ".gitmodules":
                continue
            dest = self.repo / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
            names.append(str(name))
        run(self.repo, "submodule", "add", "-b", "dev", str(self.origin), upstream.SUB)
        manifest = json.loads((self.repo / upstream.MANIFEST).read_text())
        manifest["url"] = str(self.origin)
        manifest["revision"] = run(self.source, "rev-parse", "HEAD")
        (self.repo / upstream.MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
        run(self.repo, "add", "--", *names, ".gitmodules", upstream.SUB)
        run(self.repo, "commit", "-m", "Fixture wrapper")
        run(self.base, "clone", "--bare", str(self.repo), str(self.remote))
        run(self.repo, "remote", "add", "origin", str(self.remote))
        self.patches = contextlib.ExitStack()
        self.addCleanup(self.patches.close)
        self.patches.enter_context(patch.object(upstream, "PARENT_URL", str(self.remote)))
        self.patches.enter_context(patch.object(validator, "URL", str(self.origin)))
        # The local-Git transport necessarily embeds this task-owned temp root
        # in fixture metadata. Normalize only that exact root for export scanning;
        # keep every production privacy rule active for all other content.
        self.patches.enter_context(patch.object(
            validator, "findings",
            side_effect=lambda text: privacy.findings(text.replace(str(self.base), "/fixture"))))

    def change(self):
        p = self.source / "skills/blood/SKILL.md"
        p.write_text(p.read_text() + "New guidance fixture.\n")
        run(self.source, "add", "--", "skills/blood/SKILL.md")
        run(self.source, "commit", "-m", "Fixture change")
        run(self.source, "push", "origin", "dev")
        return run(self.source, "rev-parse", "HEAD")

    def test_unchanged_model_free(self):
        self.assertFalse(upstream.check(self.repo, self.state)["wakeAgent"])

    def test_real_changed_review_apply_push_readback(self):
        candidate = self.change()
        packet = upstream.check(self.repo, self.state)
        self.assertEqual(packet["candidate"], candidate)
        review = upstream.review(self.repo, self.state, candidate)
        self.assertIn("New guidance", review["guidance_license_diff"])
        result = upstream.apply(self.repo, self.state, candidate, review["review_digest"])
        self.assertEqual(result["parent"], run(self.remote, "rev-parse", "main"))
        self.assertFalse(upstream.pending_path(self.state).exists())
        self.assertFalse(upstream.check(self.repo, self.state)["wakeAgent"])

    def test_push_failure_keeps_pending_and_resume_no_extra_commit(self):
        candidate = self.change()
        upstream.check(self.repo, self.state)
        review = upstream.review(self.repo, self.state, candidate)
        real_git = upstream.git
        def fail_push(repo, *args, **kwargs):
            if "push" in args:
                raise RuntimeError("Git operation failed: push")
            return real_git(repo, *args, **kwargs)
        with patch.object(upstream, "git", side_effect=fail_push):
            with self.assertRaises(RuntimeError):
                upstream.apply(self.repo, self.state, candidate, review["review_digest"])
        head = run(self.repo, "rev-parse", "HEAD")
        self.assertTrue(upstream.pending_path(self.state).exists())
        self.assertTrue(upstream.check(self.repo, self.state)["wakeAgent"])
        result = upstream.apply(self.repo, self.state, candidate, review["review_digest"])
        self.assertEqual(result["parent"], head)

    def test_dirty_parent_blocks(self):
        (self.repo / "README.md").write_text("Unrelated work\n")
        with self.assertRaisesRegex(ValueError, "dirty"):
            upstream.check(self.repo, self.state)

    def test_pin_tamper_fails(self):
        manifest = self.repo / upstream.MANIFEST
        data = json.loads(manifest.read_text())
        data["revision"] = "f" * 40
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            validator.validate(self.repo)

    def test_bad_review_digest_never_commits(self):
        candidate = self.change()
        upstream.check(self.repo, self.state)
        head = run(self.repo, "rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "digest"):
            upstream.apply(self.repo, self.state, candidate, "wrong")
        self.assertEqual(run(self.repo, "rev-parse", "HEAD"), head)

    def test_fetch_error_not_unchanged(self):
        self.change()
        real_git = upstream.git
        def fail_fetch(repo, *args, **kwargs):
            if args[0] == "fetch":
                raise RuntimeError("Git operation failed: fetch")
            return real_git(repo, *args, **kwargs)
        with patch.object(upstream, "git", side_effect=fail_fetch):
            with self.assertRaises(RuntimeError):
                upstream.check(self.repo, self.state)
        self.assertFalse(upstream.pending_path(self.state).exists())

    def test_root_safety_contract_negative(self):
        path = self.repo / "SKILL.md"
        path.write_text(path.read_text().replace("Pre-alpha", "Preview"))
        with self.assertRaisesRegex(ValueError, "contract"):
            validator.validate(self.repo)

    def test_root_byte_limit_boundary_and_utf8(self):
        path = self.repo / "SKILL.md"
        source = path.read_text()
        padding = 10000 - len(source.encode("utf-8"))
        self.assertGreaterEqual(padding, 2)
        path.write_text(source + " " * padding, encoding="utf-8")
        self.assertTrue(validator.validate(self.repo)["valid"])
        path.write_text(source + " " * padding + "x", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "10000-byte limit: 10001 bytes"):
            validator.validate(self.repo)
        path.write_text(source + " " * (padding - 1) + "é", encoding="utf-8")
        self.assertEqual(len(path.read_bytes()), 10001)
        with self.assertRaisesRegex(ValueError, "10000-byte limit: 10001 bytes"):
            validator.validate(self.repo)

    def test_service_gates_route_and_reference_required(self):
        path = self.repo / "SKILL.md"
        route = "references/service-port-gates.md"
        self.assertIn(f"]({route})", path.read_text())
        target = self.repo / route
        content = target.read_text()
        for gate in ["full contract matrix", "unknown outcomes", "dependency lock",
                     "changing live grants", "strict acceptance command"]:
            self.assertIn(gate, content)
        target.unlink()
        with self.assertRaisesRegex(ValueError, "Broken link"):
            validator.validate(self.repo)

    def test_docs_only_change_is_in_audited_diff(self):
        (self.source / "docs").mkdir()
        (self.source / "docs/style.md").write_text("Synthetic delegated guidance.\n")
        run(self.source, "add", "--", "docs/style.md")
        run(self.source, "commit", "-m", "Delegated docs only")
        run(self.source, "push", "origin", "dev")
        candidate = upstream.check(self.repo, self.state)["candidate"]
        report = upstream.review(self.repo, self.state, candidate)
        self.assertIn("Synthetic delegated guidance", report["guidance_license_diff"])

    def prepare_unpushed(self):
        candidate = self.change()
        upstream.check(self.repo, self.state)
        report = upstream.review(self.repo, self.state, candidate)
        real_git = upstream.git
        def fail(repo, *args, **kwargs):
            if "push" in args:
                raise RuntimeError("Git operation failed: push")
            return real_git(repo, *args, **kwargs)
        with patch.object(upstream, "git", side_effect=fail):
            with self.assertRaises(RuntimeError):
                upstream.apply(self.repo, self.state, candidate, report["review_digest"])
        return candidate, report

    def test_merge_parent_injection_rejected_before_push(self):
        candidate, report = self.prepare_unpushed()
        pending = upstream.get_pending(self.state)
        base = pending["base"]
        side = run(self.repo, "commit-tree", run(self.repo, "rev-parse", base + "^{tree}"),
                   "-p", base, "-m", "Unrelated synthetic history")
        tree = run(self.repo, "rev-parse", "HEAD^{tree}")
        forged = run(self.repo, "commit-tree", tree, "-p", base, "-p", side, "-m", "Synthetic merge")
        run(self.repo, "update-ref", "refs/heads/main", forged)
        with self.assertRaisesRegex(ValueError, "single parent"):
            upstream.apply(self.repo, self.state, candidate, report["review_digest"])
        self.assertEqual(run(self.remote, "rev-parse", "main"), base)

    def test_extra_manifest_change_rejected_on_resume(self):
        candidate, report = self.prepare_unpushed()
        p = self.repo / upstream.MANIFEST
        data = json.loads(p.read_text())
        data["license"] = "Unreviewed-change"
        p.write_text(json.dumps(data, indent=2) + "\n")
        run(self.repo, "add", "--", upstream.MANIFEST)
        run(self.repo, "commit", "--amend", "--no-edit")
        with self.assertRaisesRegex(ValueError, "other than revision"):
            upstream.apply(self.repo, self.state, candidate, report["review_digest"])

    def test_nonpublic_git_metadata_rejected(self):
        run(self.repo, "-c", "user.email=synthetic" + "@example.com", "commit", "--allow-empty", "-m", "Private metadata fixture")
        with self.assertRaisesRegex(ValueError, "email identity"):
            validator.validate(self.repo)

    def test_updater_uses_noreply_identity(self):
        candidate, report = self.prepare_unpushed()
        emails = run(self.repo, "log", "-1", "--format=%ae%n%ce").splitlines()
        self.assertTrue(all(e.endswith("@users.noreply.github.com") for e in emails))

    def test_environment_identity_cannot_leak_before_push(self):
        candidate = self.change()
        upstream.check(self.repo, self.state)
        report = upstream.review(self.repo, self.state, candidate)
        env = {"GIT_AUTHOR_EMAIL": "synthetic-author@example.com",
               "GIT_COMMITTER_EMAIL": "synthetic-committer@example.com"}
        with patch.dict(os.environ, env):
            result = upstream.apply(self.repo, self.state, candidate, report["review_digest"])
        self.assertEqual(result["remote"], run(self.remote, "rev-parse", "main"))
        emails = run(self.remote, "log", "-1", "--format=%ae%n%ce").splitlines()
        self.assertTrue(all(e.endswith("@users.noreply.github.com") for e in emails))

    def test_rewritten_default_branch_blocked(self):
        run(self.origin, "symbolic-ref", "HEAD", "refs/heads/other")
        with self.assertRaisesRegex(ValueError, "default branch"):
            upstream.check(self.repo, self.state)


if __name__ == "__main__":
    unittest.main()
