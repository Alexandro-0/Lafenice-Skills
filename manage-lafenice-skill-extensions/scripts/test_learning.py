import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import learning
import test_extensions as fixtures
from workspace import save


class Learning(unittest.TestCase):
    setUp = fixtures.PhaseOne.setUp
    cli = fixtures.PhaseOne.cli

    def start(self, tid, plugin="shop"):
        extra = ["--plugin", plugin] if plugin else []
        return self.cli("begin", "--task-id", tid, "--tag", "admin", *extra)

    def review(self, tid, rules, *flags, fields=None, error=None):
        payload = {"topic": "ui", "tags": ["admin"], "rules": rules,
                   "reason": "已確認的版面需求", "evidence": "explicit"}
        if fields:
            payload.update(fields=fields, evidence="verified")
        path = self.home / (tid + ".json")
        save(path, payload)
        return self.cli("review", "--task-id", tid, "--input", path,
                        "--outcome", "success", *flags, error=error).get("task")

    def test_T06_scope_exception_restore(self):
        self.start("one")
        first = self.review("one", {"general": "管理頁不用木紋"})
        self.start("two")
        self.review("two", {"orders": "訂單管理例外"})
        selected = self.start("three")["selected"]
        text = Path(selected[0]["path"]).read_text(encoding="utf8")
        self.assertIn("管理頁不用木紋", text)
        self.assertIn("訂單管理例外", text)
        self.assertFalse(self.start("another", "other")["selected"])
        self.assertFalse(self.start("personal", None)["selected"])
        self.cli("restore", "--task-id", "another", "--revision", first["revision"],
                 error="OUT_OF_SCOPE")
        restored = self.cli("restore", "--task-id", "three", "--revision", first["revision"])
        self.assertNotEqual(first["revision"], restored["task"]["revision"])
        latest = Path(self.start("four")["selected"][0]["path"])
        self.assertNotIn("例外", latest.read_text(encoding="utf8"))
        self.assertEqual(len(self.cli("history")["versions"]), 3)

    def test_T07_generate_and_deduplicate(self):
        self.start("report", None)
        self.review("report", {}, "--stage-only", fields=["total", "name"])
        self.cli("validate", "--task-id", "report")
        self.assertFalse(self.cli("resolve", "--tag", "admin")["selected"])
        self.cli("commit", "--task-id", "report")
        path = Path(self.start("repeat", None)["selected"][0]["path"]).parent
        self.assertTrue((path / "templates/input.json").is_file())
        subprocess.run([sys.executable, "-I", "-B", path / "tests/test_check.py"], check=True)
        self.assertEqual(self.review("repeat", {}, fields=["name", "total"])["state"], "unchanged")
        self.assertEqual(len(self.cli("history")["versions"]), 1)

    def test_T08_incomplete_and_private(self):
        self.start("unfinished")
        self.review("unfinished", {"bad": "password=example"}, error="PRIVACY")
        self.assertNotIn("password", json.dumps(self.cli("history")))
        for outcome in ("cancelled", "failed"):
            self.assertIn("unfinished", self.start(outcome)["pending"])
            args = ["review", "--task-id", outcome, "--outcome", outcome]
            self.cli(*args)
            self.assertTrue(self.cli(*args)["replayed"])
        self.assertFalse(self.cli("history")["versions"])
        self.assertEqual(self.cli("doctor")["pending"], {"unfinished": "open"})

    def test_T07_manual_cleanup_stdin(self):
        self.start("initial")
        self.review("initial", {"old": "舊規則", "keep": "例外"})
        self.start("private", "elsewhere")
        task = self.start("auto")
        self.assertNotIn("private", task["pending"])
        tid = task["task_id"]
        self.assertNotEqual(tid, "auto")
        payload = {"topic": "ui", "rules": {"new": "新規則"}, "retire": ["old"],
                   "reason": "整理已確認規則", "evidence": "explicit"}
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", fixtures.CLI,
                               "review", "--task-id", tid, "--input", "-", "--outcome", "success"],
                              env=self.env, input=json.dumps(payload, ensure_ascii=False),
                              encoding="utf8", capture_output=True, check=True)
        revision = json.loads(proc.stdout)["task"]["revision"]
        history = self.cli("history", "--task-id", tid)
        self.assertNotIn("private", history["tasks"])
        self.assertEqual(history["versions"][revision]["model"]["rules"],
                         {"new": "新規則", "keep": "例外"})

    def test_T09_concurrent(self):
        for tid in ("left", "right", "third"):
            self.start(tid)
            self.review(tid, {tid if tid != "third" else "left": tid}, "--stage-only")
        processes = [subprocess.Popen([sys.executable, "-B", "-X", "utf8", fixtures.CLI,
                                       "commit", "--task-id", tid], env=self.env,
                                      stdout=subprocess.PIPE) for tid in ("left", "right")]
        for p in processes:
            self.assertEqual(json.loads(p.communicate(timeout=20)[0])["task"]["state"], "committed")
        conflict = self.cli("commit", "--task-id", "third")["task"]
        self.assertEqual(conflict["state"], "conflict")
        self.assertEqual(conflict["patch"]["rules"]["left"], "third")
        self.review("third", {"left": "merged"}, "--retry", "--expected", conflict["current"])
        history = self.cli("history")
        final = history["versions"][history["tasks"]["third"]["revision"]]
        self.assertEqual(final["model"]["rules"], {"left": "merged", "right": "right"})

    def test_T09_disk_full_and_killed_writer(self):
        self.start("first")
        self.review("first", {"old": "original"})
        self.start("next")
        self.review("next", {"new": "new"}, "--stage-only")
        args = type("Args", (), dict(action="commit", task_id="next"))
        with patch.object(learning, "persist", side_effect=OSError(28, "disk full")):
            with self.assertRaises(OSError):
                learning.complete(self.base, learning.ledger(self.base), args,
                                  {"excluded": {}, "entries": {}, "official": []})
        code = ("import learning, extensions, os; "
                "learning.persist=lambda *args: os._exit(19); extensions.main()")
        child = subprocess.run([sys.executable, "-B", "-c", code, "commit", "--task-id", "next"],
                               env=self.env, cwd=fixtures.CLI.parent)
        self.assertEqual(child.returncode, 19)
        state = self.cli("history")
        self.assertEqual(len(state["versions"]), 1)
        self.assertEqual(state["tasks"]["next"]["state"], "draft")
        self.assertEqual(self.cli("commit", "--task-id", "next")["task"]["state"], "committed")
        self.assertEqual(len(self.cli("history")["versions"]), 2)

    def test_T09_corruption_isolated_and_repaired(self):
        self.start("previous")
        first = self.review("previous", {"base": "original"})
        self.start("change")
        self.review("change", {"base": "changed"})
        item = self.start("inspect")["selected"][0]
        Path(item["path"]).write_text("invalid", encoding="utf8")
        repair = self.start("repair")
        self.assertEqual(repair["selected"], [])
        self.assertEqual(repair["excluded"][item["id"]], "CORRUPT")
        self.cli("restore", "--task-id", "repair", "--revision", first["revision"])
        self.assertEqual(len(self.start("check")["selected"]), 1)
