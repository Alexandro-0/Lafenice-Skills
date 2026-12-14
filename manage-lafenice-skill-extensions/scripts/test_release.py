import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from bundles import tree, fingerprint
import test_extensions as fixtures
from learning import clean
from workspace import Problem, read, save

MANAGER = fixtures.CLI.parents[1]
ROOT = MANAGER.parent
ENTRY = "develop-plugin-code"
LIFECYCLE = "orchestrate-lafenice-plugin-lifecycle"


class Release(unittest.TestCase):
    setUp = fixtures.PhaseOne.setUp
    cli = fixtures.PhaseOne.cli
    sample = fixtures.PhaseOne.sample

    def install(self, name):
        dest = self.home / name
        shutil.copytree(MANAGER, dest / MANAGER.name, dirs_exist_ok=True)
        for skill in read(MANAGER / "references/official.json")["skills"]:
            path = dest / skill / "SKILL.md"
            path.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / skill / "SKILL.md", path)
        return dest / MANAGER.name / "scripts/extensions.py"

    def test_T14_overlay(self):
        cli = self.install("client")
        old = self.home / "client" / ENTRY / "SKILL.md"
        old.write_text("old instructions", encoding="utf8")
        with patch.object(fixtures, "CLI", cli):
            self.cli("init")
            self.sample("my.owned", parents=[ENTRY])
            self.sample("external", package=True)
            save(self.base / "settings/selection.json", {"disabled": [], "packages": {
                "external": {"trusted": True, "version": "1.0.0",
                             "sha256": fingerprint(tree(self.base / "packages/external/1.0.0"))}}})
            self.cli("reindex")
            before = {k: fingerprint(tree(self.base / k)) for k in ["personal", "packages", "settings"]}
            self.install("client")
            data = self.cli("begin", "--entry", ENTRY, "--tag", "report")
            self.assertEqual(data["official_changes"], {ENTRY: "changed"})
            self.assertEqual(len(data["selected"]), 2)
            old.unlink()
            issue = self.cli("doctor")
            self.assertIn(ENTRY, issue["missing_official"])
            self.assertIn("MISSING", issue["issues"]["my.owned"]["reason"])
            self.assertEqual(before, {k: fingerprint(tree(self.base / k)) for k in before})

    def test_T15_shared_cli_contract_only(self):
        first, second = self.install("one"), self.install("two")
        ids = set()
        for cli, label in [(first, "general"), (second, "exception")]:
            with patch.object(fixtures, "CLI", cli):
                result = self.cli("begin", "--task-id", "auto", "--plugin", "shop", "--tag", "admin")
                ids.add(result["workspace_id"])
                if label == "exception":
                    self.assertEqual(len(result["selected"]), 1)
                payload = self.home / "review.json"
                save(payload, {"topic": "ui", "rules": {label: "已確認 " + label},
                               "tags": ["admin"], "reason": "跨目錄接續", "evidence": "explicit"})
                self.cli("review", "--task-id", result["task_id"], "--input", payload, "--outcome", "success")
        self.assertEqual(len(ids), 1)
        selections = []
        for cli in (first, second):
            with patch.object(fixtures, "CLI", cli):
                selections.append(self.cli("resolve", "--plugin", "shop", "--tag", "admin")["selected"])
        self.assertEqual(selections[0], selections[1])
        content = Path(selections[0][0]["path"]).read_text(encoding="utf8")
        self.assertIn("general", content)
        self.assertIn("exception", content)

    def test_update_consent(self):
        for name in read(MANAGER / "references/official.json")["skills"]:
            text = (ROOT / name / "SKILL.md").read_text(encoding="utf8")
            self.assertIn("禁止自動更新", text)
            self.assertIn("references/update-policy.md", text)
        policy = (MANAGER / "references/update-policy.md").read_text(encoding="utf8")
        self.assertIn("https://github.com/Alexandro-0/Lafenice-Skills", policy)
        review = (MANAGER / "references/review.md").read_text(encoding="utf8")
        self.assertIn("禁止保存或沿用任何更新授權", review)

    def test_T16_entries(self):
        with self.assertRaises(Problem):
            clean(LIFECYCLE + "-private")
        expected = set(read(MANAGER / "references/official.json")["skills"])
        self.assertEqual(expected, {p.parent.name for p in ROOT.glob("*/SKILL.md")
                                    if not p.parent.name.startswith(".")})
        for name in expected - {MANAGER.name}:
            text = (ROOT / name / "SKILL.md").read_text(encoding="utf8")
            self.assertIn("native extension workflow", text)
            self.assertNotIn("--task-id auto", text)
            self.assertIn("`" + name + "`", text)
            self.assertIn("references/review.md", text)
        for outer in (LIFECYCLE, ENTRY):
            task = self.cli("begin", "--task-id", "auto", "--entry", outer)["task_id"]
            self.cli("begin", "--task-id", task, "--entry", "manage-plugin-settings")
            proposal = self.home / "candidate.json"
            save(proposal, {"topic": "ui", "rules": {"style": outer}, "tags": ["admin"],
                            "reason": "verified style", "evidence": "explicit"})
            args = ("review", "--task-id", task, "--input", proposal, "--outcome", "success")
            self.cli(*args)
            self.assertTrue(self.cli(*args)["replayed"])
        result = self.cli("history")
        self.assertEqual(len(result["tasks"]), 2)
        self.assertEqual(len(result["versions"]), 2)

    def test_T16_missing_python(self):
        commands = []
        powershell = shutil.which("pwsh") or shutil.which("powershell")
        if powershell:
            commands.append([powershell, "-NoProfile", "-File", MANAGER / "scripts/preflight.ps1"])
        shell = shutil.which("sh")
        if shell:
            commands.append([shell, MANAGER / "scripts/preflight.sh"])
        self.assertTrue(commands)
        for cmd in commands:
            result = subprocess.run(cmd, env=dict(self.env, PATH=str(self.home)),
                                    capture_output=True, encoding="utf8")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout)["code"], "PYTHON_UNAVAILABLE")
        self.assertFalse(self.base.exists())

    def test_diagnostics(self):
        self.cli("init")
        self.sample("demo")
        self.cli("begin", "--task-id", "unfinished")
        self.assertFalse(self.cli("doctor")["external_backup_verified"])
        backup = self.cli("backup", "--destination", self.home / "private")
        before = fingerprint(tree(self.base))
        data = self.cli("doctor")
        self.assertEqual(before, fingerprint(tree(self.base)))
        self.assertTrue(data["external_backup_verified"])
        self.assertIn("unfinished", data["pending"])
        self.assertEqual(data["versions"]["demo"], "1.0.0")
        self.assertEqual(self.cli("resolve", "--package", "demo")["explanation"]["reason"], "NO_TRIGGER")
        Path(backup["archive"]).write_bytes(b"damaged")
        self.assertEqual(self.cli("doctor")["backups"]["external"]["state"], "changed")
    def test_native_workflow_without_runtimes(self):
        for rel in ("SKILL.md", "references/native.md", "references/review.md", "references/operations.md"):
            text = (MANAGER / rel).read_text(encoding="utf8")
            for obsolete in ("extensions.py", "preflight.ps1", "preflight.sh", "--task-id", "Install Python"):
                self.assertNotIn(obsolete, text)
        for rel in ("scripts/preflight.sh", "scripts/preflight.ps1"):
            self.assertNotIn("Install Python", (MANAGER / rel).read_text(encoding="utf8"))
