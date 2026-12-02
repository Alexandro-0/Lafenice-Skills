"""Offline CLI encoding regressions. Run with python -X utf8 this_file.py."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TEXT = '繁體中文／日本語／😀／𠮷／e\u0301'


def run_cli(relative, *args, data=None):
    env = {**os.environ, 'PYTHONIOENCODING': 'cp950', 'PYTHONUTF8': '0'}
    return subprocess.run([sys.executable, str(ROOT / relative), *map(str, args)],
                          input=data, capture_output=True, env=env)


class Utf8CliTests(unittest.TestCase):
    def test_archive_output_under_legacy_stdio(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.tar.gz'
            body = json.dumps({'schema_version': 1, 'plugin': {'name': TEXT}}, ensure_ascii=False).encode('utf-8')
            with tarfile.open(path, 'w:gz') as archive:
                info = tarfile.TarInfo('manifest.json')
                info.size = len(body)
                archive.addfile(info, io.BytesIO(body))
            result = run_cli('transfer-lafenice-plugin/scripts/inspect_plugin_archive.py', path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout.decode('utf-8'))['plugin']['name'], TEXT)

    def test_mdc_stdin_and_bom_file_match_under_legacy_stdio(self):
        # An invalid key deliberately reaches a diagnostic containing original text.
        data = json.dumps({'key': TEXT}, ensure_ascii=False).encode('utf-8')
        script = 'manage-metadata-driven-collection/scripts/validate_mdc_config.py'
        stdin = run_cli(script, '-', data=data)
        self.assertEqual(stdin.returncode, 1)
        self.assertNotIn(b'Traceback', stdin.stderr)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.json'
            path.write_bytes(b'\xef\xbb\xbf' + data)
            file = run_cli(script, path)
            self.assertEqual((stdin.returncode, stdin.stdout, stdin.stderr),
                             (file.returncode, file.stdout, file.stderr))

    def test_mdc_rejects_invalid_utf8_cleanly(self):
        result = run_cli('manage-metadata-driven-collection/scripts/validate_mdc_config.py', '-', data=b'{"key":"\xff"}')
        self.assertEqual(result.returncode, 2)
        self.assertIn(b'cannot read config JSON', result.stderr)
        self.assertNotIn(b'Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
