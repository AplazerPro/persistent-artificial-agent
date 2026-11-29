"""Reporting 001 tests."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from experiment_001.runner import ExperimentRunner
from experiment_001.reporting import aggregate_results,write_reports

class TestReporting(unittest.TestCase):
    def setUp(self):
        self.results=ExperimentRunner("baseline_001",exploration_rate=0.0).run_many([23,24],max_actions_per_episode=2)
    def test_aggregate_counts_interruption_separately(self):
        summary=aggregate_results(self.results)["summary"]
        self.assertEqual(summary["episode_count"],2)
        self.assertEqual(summary["interrupted_count"],2)
        self.assertEqual(summary["death_count"],0)
        self.assertEqual(summary["completed_count"],0)
        self.assertEqual(summary["total_actions"],4)
    def test_export_json_csv_and_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=write_reports(self.results,tmp,run_id="batch 6",learning_summary={"q_update_count":4})
            for p in paths.values(): self.assertTrue(Path(p).exists())
            payload=json.loads(Path(paths["episodes_json"]).read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["episode_count"],2)
            with open(paths["episodes_csv"],newline="",encoding="utf-8") as handle:
                rows=list(csv.DictReader(handle))
            self.assertEqual(len(rows),2)
            report=Path(paths["master_report_txt"]).read_text(encoding="utf-8")
            self.assertIn("Technical interruptions",report)
    def test_empty_report_safe(self):
        summary=aggregate_results([])["summary"]
        self.assertEqual(summary["episode_count"],0)
        self.assertIsNone(summary["completion_rate"])

if __name__=="__main__": unittest.main()
