import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from workspace import read, save
from bundles import fingerprint, tree

CLI = Path(__file__).with_name("extensions.py").resolve()
ENTRY = "develop-plugin-code"


class PhaseOne(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        self.env.pop("LAFENICE_HOME", None)
        self.base = self.home / "LaFenice" / "skills"
        self.marker = self.home / ".lafenice" / "skills-location.json"

    def cli(self, *args, error=None, cwd=None):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", CLI, *args],
                              env=self.env, cwd=cwd or self.home, capture_output=True, encoding="utf8")
        self.assertEqual(proc.returncode, int(bool(error)), proc.stderr + proc.stdout)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("code"), error, data)
        return data

    def sample(self, name, plugin=None, parents=(), tag="report", package=False):
        folder = self.base / "personal" / name
        if plugin:
            folder = self.base / "plugins" / plugin / "skills" / name
        if package:
            folder = self.base / "packages" / name / "1.0.0"
        save(folder / "manifest.json", {
            "schema_version": 1, "id": name, "version": "1.0.0",
            "scope": "plugin" if plugin else "personal", "triggers": [tag],
            "extends": [{"id": x} if isinstance(x, str) else x for x in parents]})
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: 測試報表\n---\n# 驗證欄位\n", encoding="utf8")

    def test_T01_default(self):
        uid = self.cli("begin")["workspace_id"]
        self.assertEqual(read(self.base / "workspace.json")["workspace_id"], uid)
        self.assertEqual(self.cli("locate", cwd=self.base)["workspace_id"], uid)
        self.cli("locate", "--home", self.base, error="ROOT")

    def test_T01_custom(self):
        root = self.home / "我的工作區"
        self.env["LAFENICE_HOME"] = str(root)
        uid = self.cli("init")["workspace_id"]
        del self.env["LAFENICE_HOME"]
        self.assertEqual(self.cli("locate")["path"], str(root / "skills"))
        self.assertEqual(self.cli("begin")["workspace_id"], uid)
        self.assertFalse(self.base.exists())

    def test_T02_recover(self):
        uid = self.cli("init")["workspace_id"]
        relocated = self.home / "moved"
        self.base.parent.rename(relocated)
        self.cli("begin", error="MISSING")
        self.assertFalse(self.base.exists())
        self.cli("bind", "--home", relocated, "--confirm-id", "wrong", error="CONFLICT")
        self.cli("bind", "--home", relocated, "--confirm-id", uid)
        self.marker.unlink()
        self.cli("locate", "--home", relocated)
        self.cli("bind", "--home", relocated, "--confirm-id", uid)
        old = read(self.marker)
        old["workspace_id"] = "00000000-0000-0000-0000-000000000000"
        save(self.marker, old)
        self.cli("begin", error="CONFLICT")

    def test_T03_scope(self):
        self.cli("init")
        for key in ("a", "b"):
            save(self.base / "plugins" / key / "plugin.json", {"name": "商店", "alias": key})
            self.sample(key, key, tag="admin")
        self.sample("common")
        self.sample("wrong", parents=["a"])
        self.cli("begin", "--plugin", "商店", error="AMBIGUOUS_PLUGIN")
        for key in ("a", "b"):
            data = self.cli("begin", "--plugin", key, "--tag", "admin", "--entry", ENTRY)
            self.assertEqual([m["id"] for m in data["selected"]], [key])
        data = self.cli("begin", "--tag", "report", "--entry",
                        "orchestrate-lafenice-plugin-lifecycle")
        self.assertEqual([m["id"] for m in data["selected"]], ["common"])
        self.assertIn("OUT_OF_SCOPE", data["excluded"]["wrong"])

    def test_T04_dependencies(self):
        self.cli("init")
        self.sample("parent", parents=[ENTRY], tag="other")
        self.sample("middle", parents=["parent"], tag="other")
        self.sample("child", parents=["middle", "parent"])
        self.sample("loop", parents=["cycle"])
        self.sample("cycle", parents=["loop"])
        self.sample("missing", parents=["unknown"])
        self.sample("old", parents=[{"id": "parent", "min": "2.0.0"}])
        result = self.cli("resolve", "--tag", "report")
        self.assertEqual([m["id"] for m in result["selected"]], ["parent", "middle", "child"])
        for name, code in (("loop", "CYCLE"), ("missing", "MISSING"), ("old", "VERSION")):
            self.assertIn(code, result["excluded"][name])

    def test_T05_index(self):
        self.cli("init")
        save(self.base / "plugins/shop/plugin.json", {"name": "shop"})
        self.sample("shared", plugin="shop", package=True)
        self.sample("unknown", package=True)
        self.sample("off")
        save(self.base / "settings/selection.json", {"disabled": ["off"], "packages": {
            "shared": {"trusted": True, "version": "1.0.0", "plugin_key": "shop",
                       "sha256": fingerprint(tree(self.base / "packages/shared/1.0.0"))}}})
        args = ("--tag", "report", "--plugin", "shop")
        before = self.cli("begin", *args)
        self.assertEqual([m["id"] for m in before["selected"]], ["shared"])
        path = self.base / "registry/index.json"
        original = read(path)
        path.unlink()
        self.cli("reindex")
        self.assertEqual(read(path), original)
        self.assertEqual(self.cli("begin", *args), before)

    def test_pilot_assets(self):
        self.cli("init")
        save(self.base / "plugins/shop/plugin.json", {"name": "shop", "alias": "shop-dev"})
        for tag, folder, entry, extra in (
            ("report", "personal", "orchestrate-lafenice-plugin-lifecycle", []),
            ("admin", "plugins/shop/skills", ENTRY, ["--plugin", "shop-dev"]),
        ):
            name = "demo." + tag
            dest = self.base / folder / name
            shutil.copytree(CLI.parents[1] / "assets" / tag, dest)
            (dest / "SKILL.md.example").rename(dest / "SKILL.md")
            result = self.cli("begin", "--entry", entry, "--tag", tag, "--task-id", tag, *extra)
            self.assertEqual(result["task_id"], tag)
            self.assertEqual([m["id"] for m in result["selected"]], [name])
            self.assertIn("需", Path(result["selected"][0]["path"]).read_text(encoding="utf8"))

    def test_duplicate_and_read_only(self):
        self.cli("init")
        self.sample("dup")
        self.sample("dup", plugin="test")
        save(self.base / "plugins/test/plugin.json", {"name": "test"})
        result = self.cli("resolve", "--tag", "report", "--plugin", "test")
        self.assertEqual(result["excluded"]["dup"], "DUPLICATE")
        self.assertEqual(result["selected"], [])
        self.cli("doctor")
        self.assertFalse((self.base / "registry/index.json").exists())
        selection = self.base / "settings/selection.json"
        selection.unlink()
        self.cli("begin", error="SETTINGS")
        self.assertFalse(selection.exists())
