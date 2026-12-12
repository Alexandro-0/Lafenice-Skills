import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "transfer-lafenice-plugin/scripts/inspect_plugin_archive.py"
SAMPLE = ROOT / "build-lafenice-plugin/assets/lafenice-status-example-1.0.0"


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "example.tar.gz"
        self.files = {p.relative_to(SAMPLE).as_posix(): p.read_bytes()
                      for p in SAMPLE.rglob("*") if p.is_file()}

    def inspect(self, expected=0):
        with tarfile.open(self.path, "w:gz") as archive:
            for name, data in self.files.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        result = subprocess.run([sys.executable, "-X", "utf8", str(CLI), str(self.path)],
                                capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_distributed_archive(self):
        result = subprocess.check_output([sys.executable, "-X", "utf8", str(CLI),
                                          str(SAMPLE) + ".tar.gz"])
        self.assertEqual(json.loads(result)["warnings"], [])

    def test_example(self):
        result = self.inspect()
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(result["counts"]["menu"], 2)
        self.assertEqual(result["counts"]["gateway_routes"], 2)

    def test_missing(self):
        del self.files["checksums.json"]
        self.assertIn("missing checksums.json", self.inspect()["warnings"][0])

    def test_partial(self):
        self.files["extra.txt"] = b"extra"
        self.assertIn("missing checksum: extra.txt", self.inspect()["warnings"])

    def test_count(self):
        manifest = json.loads(self.files["manifest.json"])
        manifest["counts"]["code"] = 3
        data = json.dumps(manifest).encode()
        self.files["manifest.json"] = data
        checks = json.loads(self.files["checksums.json"])
        checks["manifest.json"] = hashlib.sha256(data).hexdigest()
        self.files["checksums.json"] = json.dumps(checks).encode()
        self.assertEqual(self.inspect()["warnings"], ["count mismatch: code expected 3, actual 2"])

    def test_changed(self):
        self.files["README.md"] += b"!"
        self.assertIn("checksum mismatch", self.inspect(1)["error"])
