import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent

def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "runbooks.py"), *args],
                          capture_output=True, text=True, timeout=10)

class RunbooksTests(unittest.TestCase):
    def test_validate_examples(self):
        result = cli("validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["valid"], 2)

    def test_weighted_search_and_service_filter(self):
        result = cli("search", "disk capacity", "--service", "storage")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([r["id"] for r in json.loads(result.stdout)], ["disk-capacity"])
        self.assertEqual(json.loads(cli("search", "disk", "--service", "web").stdout), [])

    def test_show_contains_expected_outcomes(self):
        report = cli("show", "api-health")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn("Expected:", report.stdout)
        self.assertIn("## Escalate when", report.stdout)

    def test_duplicate_ids_and_unknown_id_rejected(self):
        self.assertEqual(cli("show", "unknown").returncode, 2)
        with TemporaryDirectory() as temp:
            path = Path(temp)
            contents = (ROOT / "api-health.json").read_bytes()
            for name in ("same.json", "another.json"):
                (path / name).write_bytes(contents)
            result = cli("--library", temp, "validate")
            self.assertEqual(result.returncode, 2)
            self.assertIn("duplicate runbook id", result.stderr)
