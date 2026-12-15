import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestProfilingRunner(unittest.TestCase):
    def test_small_profile_run_writes_compact_report(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [
                    sys.executable, "profile_simulation.py",
                    "--episodes", "1",
                    "--diagnostic-episodes", "1",
                    "--max-actions", "5",
                    "--output-dir", directory,
                    "--run-id", "test_profile",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=True,
            )
            report_path = Path(directory) / "test_profile_profile.json"
            self.assertTrue(report_path.exists(), result.stdout + result.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["schema_version"], 1)
            self.assertEqual(report["timing_pass"]["actions"], 5)
            self.assertFalse(report["configuration"]["detailed_traces_enabled"])
            self.assertIn("tracemalloc_peak_bytes", report["instrumented_diagnostic_pass"])


if __name__ == "__main__":
    unittest.main()
