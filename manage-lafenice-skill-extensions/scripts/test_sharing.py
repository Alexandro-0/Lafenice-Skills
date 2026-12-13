import json
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

import test_extensions as fixtures
from bundles import fingerprint, tree
from workspace import read, save


class Sharing(unittest.TestCase):
    cli = fixtures.PhaseOne.cli
    sample = fixtures.PhaseOne.sample

    def setUp(self):
        fixtures.PhaseOne.setUp(self)
        self.account("alice")

    def account(self, name):
        self.env.update(HOME=str(self.home / name), USERPROFILE=str(self.home / name))
        self.base = self.home / name / "LaFenice/skills"
        self.cli("init")

    def share(self, name="alice.report", version="1.0.0", parents=()):
        self.sample(name, parents=parents)
        folder = self.base / "personal" / name
        m = read(folder / "manifest.json")
        m.update(author="Demo", license="MIT", version=version,
                 share_files=["SKILL.md", "scripts/demo.py"])
        save(folder / "manifest.json", m)
        (folder / "private.txt").write_text("PRIVATE-MARKER", encoding="utf8")
        (folder / "scripts").mkdir(exist_ok=True)
        (folder / "scripts/demo.py").write_text("raise RuntimeError('never run')", encoding="utf8")
        return self.cli("export", "--package", name)

    def enable(self, report, error=None):
        data = self.cli("import", "--input", report["archive"])
        self.assertEqual(report["sha256"], data["sha256"])
        return self.cli("enable", "--package", data["manifest"]["id"],
                        "--version", data["manifest"]["version"], "--trust", data["sha256"], error=error)

    def active(self):
        return [x["id"] for x in self.cli("resolve", "--tag", "report")["selected"]]

    def test_T10_share_and_extend(self):
        package = self.share()
        with zipfile.ZipFile(package["archive"]) as z:
            self.assertNotIn("private.txt", z.namelist())
            self.assertNotIn(b"PRIVATE-MARKER", b"".join(z.read(n) for n in z.namelist()))
        self.account("bob")
        report = self.cli("inspect", "--input", package["archive"])
        self.assertEqual(report["scripts"], ["scripts/demo.py"])
        self.cli("import", "--input", package["archive"])
        self.assertFalse(self.active())
        self.enable(package)
        child = self.share("bob.monthly", parents=["alice.report"])
        self.assertEqual(self.active(), ["alice.report", "bob.monthly"])
        self.account("charlie")
        self.enable(child, "DEPENDENCY")
        self.enable(package)
        self.enable(child)
        self.assertEqual(self.active(), ["alice.report", "bob.monthly"])

    def test_T10_learned(self):
        self.cli("begin", "--task-id", "learn", "--plugin", "private-shop")
        path = self.home / "input.json"
        save(path, {"topic": "ui", "tags": ["report"], "rules": {"page": "測試規則"},
                    "evidence": "explicit", "reason": "PRIVATE-MARKER"})
        self.cli("review", "--task-id", "learn", "--outcome", "success", "--input", path)
        name = next(iter(self.cli("history")["heads"]))
        result = self.cli("export", "--package", name, "--public-id", "demo.ui",
                          "--share-file", "SKILL.md", "--author", "Alice", "--license", "MIT")
        with zipfile.ZipFile(result["archive"]) as z:
            text = b"".join(z.read(n) for n in z.namelist())
            for private in (b"private-shop", b"PRIVATE-MARKER", name.encode()):
                self.assertNotIn(private, text)

    def test_T11_update_and_integrity(self):
        original = self.share()
        newer = self.share(version="2.0.0")
        self.account("bob")
        self.enable(original)
        self.sample("bob.report", parents=[{"id": "alice.report", "before": "2.0.0"}])
        self.enable(newer, "DEPENDENTS")
        self.cli("disable", "--package", "alice.report", error="DEPENDENTS")
        self.assertEqual(self.active(), ["alice.report", "bob.report"])
        path = self.base / "packages/alice.report/1.0.0/SKILL.md"
        path.write_text("changed", encoding="utf8")
        self.assertFalse(self.active())
        self.cli("import", "--input", original["archive"], error="VERSION_COLLISION")

    def test_T11_hostile(self):
        path = self.home / "bad.zip"
        for name in ("../outside", "C:/outside", "folder\\outside", "/outside", "aux.txt"):
            with zipfile.ZipFile(path, "w") as z:
                z.writestr(name, "test")
            # Windows ZipInfo normalizes separators when writing a fixture.
            if "\\" in name:
                path.write_bytes(path.read_bytes().replace(b"folder/outside", name.encode()))
            self.cli("import", "--input", path, error="UNSAFE_PATH")
        with zipfile.ZipFile(path, "w") as z:
            link = zipfile.ZipInfo("SKILL.md")
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(link, "../extra")
        self.cli("import", "--input", path, error="UNSAFE_MEMBER")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("SKILL.md", "one")
            z.writestr("skill.md", "two")
        self.cli("import", "--input", path, error="COLLISION")
        self.assertFalse(any((self.base / "packages").iterdir()))

    def test_T11_switch_and_rollback(self):
        first = self.share()
        newer = self.share(version="1.1.0")
        self.account("bob")
        self.enable(first)
        self.sample("child", parents=["alice.report"])
        self.cli("import", "--input", newer["archive"])
        args = ["enable", "--package", "alice.report", "--version", "1.1.0"]
        self.cli(*args, "--trust", "invalid", error="TRUST_REQUIRED")
        preview = self.cli(*args, "--trust", newer["sha256"], "--dry-run")
        self.assertEqual(preview["affected"], ["child"])
        def current():
            return self.cli("doctor")["entries"]["alice.report"]["version"]
        self.assertEqual(current(), "1.0.0")
        self.enable(newer)
        self.assertEqual(current(), "1.1.0")
        self.enable(first)
        self.assertEqual(current(), "1.0.0")

    def test_T10_reject_private_content(self):
        self.share()
        folder = self.base / "personal/alice.report"
        self.cli("export", "--package", "alice.report", "--share-file", "private.txt",
                 error="ALLOWLIST")
        (folder / "SKILL.md").write_text("---\nname: report\n---\npassword=example", encoding="utf8")
        self.cli("export", "--package", "alice.report", error="PRIVATE")
        self.cli("backup", error="PRIVATE")

    def test_T12_recover(self):
        package = self.share()
        self.account("bob")
        self.enable(package)
        self.sample("bob.report")
        self.cli("begin", "--task-id", "unfinished")
        result = self.cli("backup", "--destination", self.home / "external")
        self.cli("verify", "--input", result["archive"])
        self.env.update(HOME=str(self.home / "new"), USERPROFILE=str(self.home / "new"))
        dest = self.home / "restored"
        args = ["recover", "--destination", dest, "--trust", result["sha256"]]
        broken = self.home / "corrupt.zip"
        broken.write_bytes(Path(result["archive"]).read_bytes()[:50])
        self.cli(*args, "--input", broken, error="ARCHIVE")
        self.assertFalse(dest.exists())
        self.cli(*args, "--input", result["archive"])
        self.assertEqual(self.active(), ["bob.report"])
        self.assertIn("unfinished", self.cli("doctor")["pending"])
        self.enable(package)
        self.assertEqual(self.active(), ["alice.report", "bob.report"])
        self.cli(*args, "--input", result["archive"], error="EXISTS")
        self.assertEqual(self.cli("locate")["workspace_id"], result["workspace_id"])

    def test_T12_relocate(self):
        self.sample("my.report")
        dest = self.home / "moved"
        result = self.cli("relocate", "--destination", dest)
        self.assertEqual(self.cli("locate")["path"], str(dest / "skills"))
        self.assertTrue((self.base / "workspace.json").exists())
        self.assertEqual(result["entries"], self.active())

    def test_T13_plugin_fixture(self):
        self.sample("my.report")
        before = fingerprint(tree(self.base))
        root = fixtures.CLI.parents[2]
        example = root / "build-lafenice-plugin/assets/lafenice-status-example-1.0.0"
        path = self.home / "example.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for item in example.rglob("*"):
                if item.is_file():
                    archive.add(item, arcname=item.relative_to(example).as_posix())
        subprocess.run([sys.executable, "-B", "-X", "utf8",
                        root / "transfer-lafenice-plugin/scripts/inspect_plugin_archive.py", path],
                       env=self.env, check=True, capture_output=True)
        with tempfile.TemporaryDirectory(dir=self.home) as target, tarfile.open(path) as archive:
            for member in archive:
                self.assertNotIn("skills", Path(member.name).parts)
                self.assertTrue(member.isfile())
                dest = Path(target) / member.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.extractfile(member).read())
        self.assertEqual(before, fingerprint(tree(self.base)))
